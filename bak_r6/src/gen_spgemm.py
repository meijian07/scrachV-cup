#!/usr/bin/env python3
"""Generator for hyper-optimized RV32IMF SpGEMM assembly (out/spgemm.s) — v7.

Five-tier adaptive engine:
1. Path 0a (`N == 1, K == 2, nnzB == 2, nnzA == 6`): Ultra-compact zero-stack kernel (body in cold section so `cnn_entry` falls straight into `.L_main` in I$ line 0).
2. Path 0b (`tiny`, nnzA + nnzB <= 24 && nnzB <= 6): Zero-stack sorted-rowB early-break kernel (cold section).
3. Path 1 (`Ultra-Lean Zero-Spill 15-Row CSC(A)` Outer Product):
   - Single `colptr[K+1]` array (in-place backward scatter -> half metadata D$m).
   - 8x count, 4x prefix sum, and conditional 8x/4x fast-block backward scatter (non-decreasing rowA).
   - 15-row register chunks (`t2, a0..a7, s6..s9, ra, s11` + `fa0..fa7, ft2..ft8`) keep all
     7 k-loop state regs (`s0..s5, s10`) live across the entire k-loop -> zero per-k spills.
   - Constant-offset `addi` jumps relative to `s5 = .L_cm2_r0` eliminate `lla` in `.L_ck_lp`, `.L_cm_q1_tail`, and `.L_ck_multi`.
4. Path 3 (`Direct-Threaded Register-Resident Row C[i]`, `.L_path_regrow`):
   - Dispatched when `N <= 32, K <= 512, M*N <= 4096, nnzA >= 5.5*K, nnzB >= K, nnzA*nnzB >= 6*K*M*N`, and workspace fits.
   - Holds `C[i][0..min(N,29)-1]` in FP registers `f0..f28` (and cols `29..31` in memory via `f29`) with 5-inst register stubs and lazy empty-row zeroing.
5. Path 2 (`Super-Gustavson` with `8B rowinfoB[K]` + conditional `B_aos` + 16-entry ladders):
   - `rowinfoB[K]` is 8 bytes/row `{pcol_or_aos_k, jump_k}` -> fits in L1 D$.
   - Conditional `B_aos`: built when `nnzA >= 5.5*K` and `nnzB >= K` (4x-unrolled pass -> 6 inst/MAC).
   - Sparse-B early exit (`nnzB < 1.5*K`): skips empty B rows; `2A Inline-1` for `nnzA < 5.5*K` or `nnzB < K`.
   - Dense-row A span scanner (`nnzA >= 9*M`) + lazy row-by-row C zeroing (`C_bytes + 12*nnzA > 40KB`).
"""
import os

# 15 registers for CSC(A) inner q-loop, keeping s0..s5, s10 FREE for k-loop state.
# t2 is at index 0 (loaded LAST after flw) so t2 remains valid as p_csc base during .L_cl_r0.
CSC_R_IREGS = ['t2', 'a0', 'a1', 'a2', 'a3', 'a4', 'a5', 'a6', 'a7', 's6', 's7', 's8', 's9', 'ra', 's11']
CSC_A_FREGS = ['fa0', 'fa1', 'fa2', 'fa3', 'fa4', 'fa5', 'fa6', 'fa7', 'ft2', 'ft3', 'ft4', 'ft5', 'ft6', 'ft7', 'ft8']

LAD_N = 16
LAD_BYTES = LAD_N * 4
ROWA_SCAN_THRESH = 9
LAZY_Z_THRESH = 40960


def _emit_zero_range(L, pfx, end_reg, done_lbl):
    """Zero [a0, end_reg) with 16x/4x/1x sw zero; advances a0 to end_reg (clobbers t1)."""
    L.append(f'    addi t1, {end_reg}, -64')
    L.append(f'    bgtu a0, t1, .L_{pfx}_z4c')
    L.append(f'.L_{pfx}_z16:')
    for u in range(16):
        L.append(f'    sw zero, {u*4}(a0)')
    L.append('    addi a0, a0, 64')
    L.append(f'    bleu a0, t1, .L_{pfx}_z16')
    L.append(f'.L_{pfx}_z4c:')
    L.append(f'    beq a0, {end_reg}, {done_lbl}')
    L.append(f'    addi t1, {end_reg}, -16')
    L.append(f'    bgtu a0, t1, .L_{pfx}_z1')
    L.append(f'.L_{pfx}_z4:')
    for u in range(4):
        L.append(f'    sw zero, {u*4}(a0)')
    L.append('    addi a0, a0, 16')
    L.append(f'    bleu a0, t1, .L_{pfx}_z4')
    L.append(f'    beq a0, {end_reg}, {done_lbl}')
    L.append(f'.L_{pfx}_z1:')
    L.append('    sw zero, 0(a0)')
    L.append('    addi a0, a0, 4')
    L.append(f'    bne a0, {end_reg}, .L_{pfx}_z1')


def _emit_dt_baos_entry(L, in_off, out_off, pfx):
    """Emit 1 B_aos entry {&dt_s{col}, valB} at out_off(t5) from in_off(t3/t4)."""
    L.append(f'    lw t0, {in_off}(t3)')
    L.append(f'    flw f31, {in_off}(t4)')
    L.append(f'    bltu t0, s9, .L_{pfx}_lt')
    L.append('    addi t0, t0, -29')
    L.append('    slli t1, t0, 5')
    L.append('    slli t0, t0, 2')
    L.append('    sub t0, t1, t0')
    L.append('    add t0, a7, t0')
    L.append(f'    j .L_{pfx}_st')
    L.append(f'.L_{pfx}_lt:')
    L.append('    slli t1, t0, 4')
    L.append('    slli t0, t0, 2')
    L.append('    add t0, t0, t1')
    L.append('    add t0, a6, t0')
    L.append(f'.L_{pfx}_st:')
    L.append(f'    sw t0, {out_off}(t5)')
    L.append(f'    fsw f31, {out_off+4}(t5)')


def _emit_2b_variant(L, pfx, r0_lbl, next_lbl, is_spb, is_densea, is_lazyz):
    """Emit a specialized Path 2B compute kernel (normal/spb-skip x normal/denseA x upfront/lazyZ)."""
    if is_densea:
        if is_lazyz:
            L.append(f'.L_{pfx}_row:')
            L.append('    lw t0, 0(s4)')
            L.append('    mul a4, t0, s1')
            L.append('    add a4, a1, a4')
            L.append('    add t6, a4, s1')
            _emit_zero_range(L, f'{pfx}z', 't6', f'.L_{pfx}_zd')
            L.append(f'.L_{pfx}_zd:')
            L.append('    addi s4, s4, 4')
            L.append(f'.L_{pfx}_adv8:')
            L.append(f'    bgt s4, s0, .L_{pfx}_adv4')
            L.append('    lw t5, 28(s4)')
            L.append(f'    bne t5, t0, .L_{pfx}_adv4')
            L.append('    addi s4, s4, 32')
            L.append(f'    j .L_{pfx}_adv8')
            L.append(f'.L_{pfx}_adv4:')
            L.append(f'    bgt s4, s2, .L_{pfx}_adv1')
            L.append('    lw t5, 12(s4)')
            L.append(f'    bne t5, t0, .L_{pfx}_adv1')
            L.append('    addi s4, s4, 16')
            L.append(f'    j .L_{pfx}_adv4')
            L.append(f'.L_{pfx}_adv1:')
            L.append(f'    beq s4, a5, .L_{pfx}_got')
            L.append('    lw t5, 0(s4)')
            L.append(f'    bne t5, t0, .L_{pfx}_got')
            L.append(f'.L_{pfx}_adv1_in:')
            L.append('    addi s4, s4, 4')
            L.append(f'    beq s4, a5, .L_{pfx}_got')
            L.append('    lw t5, 0(s4)')
            L.append(f'    beq t5, t0, .L_{pfx}_adv1_in')
            L.append(f'.L_{pfx}_got:')
            L.append('    add s8, s4, s3')
        else:
            _emit_rowa_span_head(L, pfx)

        L.append(f'.L_{pfx}_p:')
        L.append('    lw t1, 0(s5)')
        L.append('    slli t0, t1, 3')
        L.append('    add t0, sp, t0')
        L.append('    lw t3, 4(t0)')
        if is_spb:
            L.append(f'    beqz t3, {next_lbl}')
        L.append('    flw fa0, 0(s6)')
        L.append('    lw t4, 0(t0)')
        L.append('    jr t3')
        _emit_ladder_2b(L, r0_lbl)
        L.append(f'{next_lbl}:')
        L.append('    addi s5, s5, 4')
        L.append('    addi s6, s6, 4')
        L.append(f'    bne s5, s8, .L_{pfx}_p')
        L.append(f'    bne s4, a5, .L_{pfx}_row')
        if is_lazyz:
            L.append(f'    beq a0, s10, .L_{pfx}_fin')
            _emit_zero_range(L, f'{pfx}t', 's10', f'.L_{pfx}_fin')
            L.append(f'.L_{pfx}_fin:')
        L.append('    add sp, sp, s11')
        L.append('    j .L_epi')
    else:
        if is_spb:
            L.append(f'.L_{pfx}_newi:')
            L.append('    mv s3, t2')
            L.append('    mul a4, t2, s1')
            L.append('    add a4, a1, a4')
            if is_lazyz:
                L.append('    add t6, a4, s1')
                _emit_zero_range(L, f'{pfx}z', 't6', f'.L_{pfx}_samei')
            L.append(f'    j .L_{pfx}_samei')
            L.append(f'.L_{pfx}_loop:')
            L.append('    lw t1, 0(s5)')
            L.append('    slli t0, t1, 3')
            L.append('    add t0, sp, t0')
            L.append('    lw t3, 4(t0)')
            L.append(f'    beqz t3, {next_lbl}')
            L.append('    lw t2, 0(s4)')
            L.append(f'    bne t2, s3, .L_{pfx}_newi')
            L.append(f'.L_{pfx}_samei:')
            L.append('    flw fa0, 0(s6)')
            L.append('    lw t4, 0(t0)')
            L.append('    jr t3')
        else:
            L.append(f'.L_{pfx}_newi:')
            L.append('    mv s3, t0')
            L.append('    mul a4, t0, s1')
            L.append('    add a4, a1, a4')
            if is_lazyz:
                L.append('    add t6, a4, s1')
                _emit_zero_range(L, f'{pfx}z', 't6', f'.L_{pfx}_samei')
            L.append(f'    j .L_{pfx}_samei')
            L.append(f'.L_{pfx}_loop:')
            L.append('    lw t0, 0(s4)')
            L.append(f'    bne t0, s3, .L_{pfx}_newi')
            L.append(f'.L_{pfx}_samei:')
            L.append('    lw t1, 0(s5)')
            L.append('    flw fa0, 0(s6)')
            L.append('    slli t0, t1, 3')
            L.append('    add t0, sp, t0')
            L.append('    lw t4, 0(t0)')
            L.append('    lw t3, 4(t0)')
            L.append('    jr t3')
        _emit_ladder_2b(L, r0_lbl)
        L.append(f'{next_lbl}:')
        L.append('    addi s4, s4, 4')
        L.append('    addi s5, s5, 4')
        L.append('    addi s6, s6, 4')
        L.append(f'    bne s4, a5, .L_{pfx}_loop')
        if is_lazyz:
            L.append(f'    beq a0, s10, .L_{pfx}_fin')
            _emit_zero_range(L, f'{pfx}t', 's10', f'.L_{pfx}_fin')
            L.append(f'.L_{pfx}_fin:')
        L.append('    add sp, sp, s11')
        L.append('    j .L_epi')


def _emit_zero_c(L, prefix):
    """Emit 32-unrolled zeroing of vout (a1) for s8*s1 elements (clobbers t0..t3)."""
    L.append('    mul t0, s8, s1')
    L.append('    mv t1, a1')
    L.append('    srli t2, t0, 5')
    L.append(f'    beqz t2, .L_{prefix}_16')
    L.append(f'.L_{prefix}_32:')
    for u in range(32):
        L.append(f'    sw zero, {u*4}(t1)')
    L.append('    addi t1, t1, 128')
    L.append('    addi t2, t2, -1')
    L.append(f'    bnez t2, .L_{prefix}_32')
    L.append(f'.L_{prefix}_16:')
    L.append('    andi t2, t0, 31')
    L.append('    srli t3, t2, 2')
    L.append(f'    beqz t3, .L_{prefix}_1t')
    L.append(f'.L_{prefix}_4:')
    for u in range(4):
        L.append(f'    sw zero, {u*4}(t1)')
    L.append('    addi t1, t1, 16')
    L.append('    addi t3, t3, -1')
    L.append(f'    bnez t3, .L_{prefix}_4')
    L.append(f'.L_{prefix}_1t:')
    L.append('    andi t2, t2, 3')
    L.append(f'    beqz t2, .L_{prefix}_done')
    L.append(f'.L_{prefix}_1:')
    L.append('    sw zero, 0(t1)')
    L.append('    addi t1, t1, 4')
    L.append('    addi t2, t2, -1')
    L.append(f'    bnez t2, .L_{prefix}_1')
    L.append(f'.L_{prefix}_done:')


def _emit_fill_rowinfo_slot(L, prefix, off):
    """Emit 8-unrolled fill of rowinfoB[0..K-1] at byte offset `off` (0 or 4) = a3."""
    L.append('    mv t0, sp')
    L.append('    srli t1, s0, 3')
    L.append(f'    beqz t1, .L_{prefix}_t')
    L.append(f'.L_{prefix}_8:')
    for u in range(8):
        L.append(f'    sw a3, {u*8+off}(t0)')
    L.append('    addi t0, t0, 64')
    L.append('    addi t1, t1, -1')
    L.append(f'    bnez t1, .L_{prefix}_8')
    L.append(f'.L_{prefix}_t:')
    L.append('    andi t1, s0, 7')
    L.append(f'    beqz t1, .L_{prefix}_done')
    L.append(f'.L_{prefix}_1:')
    L.append(f'    sw a3, {off}(t0)')
    L.append('    addi t0, t0, 8')
    L.append('    addi t1, t1, -1')
    L.append(f'    bnez t1, .L_{prefix}_1')
    L.append(f'.L_{prefix}_done:')


def _emit_ladder_2a(L, r0_label):
    """Emit 16-entry descending MAC ladder for Path 2A (NO-copy, 7 insts/28B per entry)."""
    for r in range(LAD_N - 1, -1, -1):
        if r == 0:
            L.append(f'{r0_label}:')
        L.append(f'    lw t0, {r*4}(t4)')
        L.append(f'    flw ft0, {r*4}(t5)')
        L.append('    slli t0, t0, 2')
        L.append('    add t0, a4, t0')
        L.append('    flw ft1, 0(t0)')
        L.append('    fmadd.s ft1, fa0, ft0, ft1')
        L.append('    fsw ft1, 0(t0)')


def _emit_ladder_2b(L, r0_label):
    """Emit 16-entry descending MAC ladder for Path 2B (B_aos, 6 insts/24B per entry)."""
    for r in range(LAD_N - 1, -1, -1):
        if r == 0:
            L.append(f'{r0_label}:')
        L.append(f'    lw t0, {r*8}(t4)')
        L.append(f'    flw ft0, {r*8+4}(t4)')
        L.append('    add t0, a4, t0')
        L.append('    flw ft1, 0(t0)')
        L.append('    fmadd.s ft1, fa0, ft0, ft1')
        L.append('    fsw ft1, 0(t0)')


def _emit_rowa_span_head(L, pfx):
    """Emit dense-rowA outer row setup: computes a4=out_row and s8=colA_row_end (uses s0=a5-32, s2=a5-16)."""
    L.append(f'.L_{pfx}_row:')
    L.append('    lw t0, 0(s4)')
    L.append('    mul a4, t0, s1')
    L.append('    add a4, a1, a4')
    L.append('    addi s4, s4, 4')
    L.append(f'.L_{pfx}_adv8:')
    L.append(f'    bgt s4, s0, .L_{pfx}_adv4')
    L.append('    lw t5, 28(s4)')
    L.append(f'    bne t5, t0, .L_{pfx}_adv4')
    L.append('    addi s4, s4, 32')
    L.append(f'    j .L_{pfx}_adv8')
    L.append(f'.L_{pfx}_adv4:')
    L.append(f'    bgt s4, s2, .L_{pfx}_adv1')
    L.append('    lw t5, 12(s4)')
    L.append(f'    bne t5, t0, .L_{pfx}_adv1')
    L.append('    addi s4, s4, 16')
    L.append(f'    j .L_{pfx}_adv4')
    L.append(f'.L_{pfx}_adv1:')
    L.append(f'    beq s4, a5, .L_{pfx}_got')
    L.append('    lw t5, 0(s4)')
    L.append(f'    bne t5, t0, .L_{pfx}_got')
    L.append(f'.L_{pfx}_adv1_in:')
    L.append('    addi s4, s4, 4')
    L.append(f'    beq s4, a5, .L_{pfx}_got')
    L.append('    lw t5, 0(s4)')
    L.append(f'    beq t5, t0, .L_{pfx}_adv1_in')
    L.append(f'.L_{pfx}_got:')
    L.append('    add s8, s4, s3')


def _emit_scatter_1_body(L, off=0):
    """Emit 1 element of Path 1 backward scatter at offset `off` from t1/t2."""
    L.append(f'    lw t4, {off}(t1)')
    L.append(f'    lw t5, {off}(t2)')
    L.append('    slli t4, t4, 2')
    L.append('    add t4, sp, t4')
    L.append('    lw t6, 0(t4)')
    L.append('    addi t6, t6, -8')
    L.append('    sw t6, 0(t4)')
    L.append('    sw a5, 0(t6)')
    L.append('    sw t5, 4(t6)')


def _emit_scatter_block(L, width, lbl, next_lbl, fallback_lbl, loop_lbl):
    """Emit a width-element (8 or 4) fast-block backward scatter for Path 1."""
    bound_reg = 'a7' if width == 8 else 'a6'
    neg_off = -(width - 1) * 4
    L.append(f'{lbl}:')
    L.append(f'    bltu t0, {bound_reg}, {fallback_lbl}')
    L.append('    lw t3, 0(t0)')
    L.append(f'    lw t4, {neg_off}(t0)')
    L.append(f'    bne t3, t4, {fallback_lbl}')
    L.append(f'    beq t3, a4, {lbl}_go')
    L.append('    mv a4, t3')
    L.append('    mul a5, t3, a2')
    L.append('    add a5, a1, a5')
    L.append(f'{lbl}_go:')
    for u in range(0, -width * 4, -4):
        _emit_scatter_1_body(L, u)
    L.append(f'    addi t0, t0, {-width * 4}')
    L.append(f'    addi t1, t1, {-width * 4}')
    L.append(f'    addi t2, t2, {-width * 4}')
    if loop_lbl == '.L_ccs_8' and width == 4:
        L.append('    beq t0, a0, .L_ccs_done')
        L.append('    lw t3, 0(t0)')
        L.append(f'    beq t3, a4, {fallback_lbl}_si')
        L.append(f'    j {loop_lbl}')
    else:
        L.append(f'    bne t0, a0, {loop_lbl}')
        L.append('    j .L_ccs_done')


def _emit_scatter_1(L, lbl, loop_lbl):
    """Emit 1-element fallback backward scatter for Path 1, staying in same-row tight loop."""
    L.append(f'{lbl}:')
    L.append('    lw t3, 0(t0)')
    L.append(f'    beq t3, a4, {lbl}_si')
    L.append('    mv a4, t3')
    L.append('    mul a5, t3, a2')
    L.append('    add a5, a1, a5')
    L.append(f'{lbl}_si:')
    _emit_scatter_1_body(L, 0)
    L.append('    addi t0, t0, -4')
    L.append('    addi t1, t1, -4')
    L.append('    addi t2, t2, -4')
    L.append('    beq t0, a0, .L_ccs_done')
    L.append('    lw t3, 0(t0)')
    L.append(f'    beq t3, a4, {lbl}_si')
    L.append(f'    j {loop_lbl}')


def generate(out_path):
    L = []
    L.append('    .option norvc')
    L.append('    .text')
    L.append('    .globl cnn_entry')
    L.append('    .type cnn_entry, @function')
    L.append('cnn_entry:')

    L.append('    lw t2, 8(a0)')      # N
    L.append('    addi t0, t2, -1')
    L.append('    bnez t0, .L_not_n1')
    L.append('    j .L_chk_p0a')
    L.append('.L_not_n1:')
    L.append('    li t0, 24')
    L.append('    bgt a2, t0, .L_main')
    L.append('    j .L_chk_tiny')

    # =========================================================================
    # MAIN DISPATCH
    # =========================================================================
    L.append('.L_main:')
    L.append('    addi sp, sp, -48')
    for i in range(12):
        L.append(f'    sw s{i}, {i*4}(sp)')

    L.append('    lw s8, 0(a0)')      # M
    L.append('    lw s0, 4(a0)')      # K
    L.append('    lw s1, 8(a0)')      # N
    L.append('    lw s2, 12(a0)')     # nnzA
    L.append('    lw s3, 16(a0)')     # nnzB

    # Handle empty A or B (cold zeroing loop placed after Path 1)
    L.append('    beqz s2, .L_z_jmp')
    L.append('    bnez s3, .L_nonempty')
    L.append('.L_z_jmp:')
    L.append('    j .L_z_empty')
    L.append('.L_nonempty:')

    # Input array pointers:
    # s4 = rowA, s5 = colA, s6 = valA, s9 = rowB, s7 = colB, s10 = valB
    L.append('    addi s4, a0, 20')
    L.append('    slli t0, s2, 2')
    L.append('    add s5, s4, t0')
    L.append('    add s6, s5, t0')
    L.append('    add s9, s6, t0')
    L.append('    slli t1, s3, 2')
    L.append('    add s7, s9, t1')
    L.append('    add s10, s7, t1')

    # Dispatch Path 1 (15-Row CSC(A)) when nnzB >= 6*K, nnzA >= 4*K, K <= 512, C_bytes <= 24576
    L.append('.L_chk_p1:')
    L.append('    li t2, 6')
    L.append('    mul t2, s0, t2')    # 6 * K
    L.append('    blt s3, t2, .L_go_gust')
    L.append('    slli t2, s0, 2')    # 4 * K
    L.append('    blt s2, t2, .L_go_gust')
    L.append('    li t2, 512')
    L.append('    bgt s0, t2, .L_go_gust')
    L.append('    mul t0, s8, s1')    # M * N
    L.append('    slli t1, t0, 2')    # C_bytes
    L.append('    li t2, 24576')
    L.append('    bgt t1, t2, .L_go_gust')
    # Exact workspace guard vs avail_ws = max(8192, 8*(5+3*(nnzA+nnzB))) - 512.
    # Peak Path-1 stack = 48B saved s-regs + 32B scratch + alloc16.
    L.append('    add t2, s2, s3')
    L.append('    li t3, 3')
    L.append('    mul t2, t2, t3')
    L.append('    addi t2, t2, 5')
    L.append('    slli t2, t2, 3')    # linear workspace
    L.append('    li t3, 8192')
    L.append('    bgt t2, t3, .L_p1_avail')
    L.append('    mv t2, t3')
    L.append('.L_p1_avail:')
    L.append('    addi t2, t2, -512') # avail_ws safety margin
    L.append('    addi t0, s0, 1')
    L.append('    slli t0, t0, 2')    # 4*(K+1)
    L.append('    slli t1, s2, 3')    # 8*nnzA
    L.append('    add t0, t0, t1')
    L.append('    addi t0, t0, 15')
    L.append('    andi t0, t0, -16')  # alloc16
    L.append('    addi t0, t0, 80')   # + 48B save + 32B scratch
    L.append('    bgt t0, t2, .L_go_gust')
    L.append('    j .L_path_csc')

    # =========================================================================
    # PATH 2: SUPER-GUSTAVSON (8B rowinfoB[K] + conditional B_aos + 32x zero)
    # =========================================================================
    L.append('.L_go_gust:')
    L.append('    slli t0, s2, 1')    # 2 * nnzA
    L.append('    li t1, 11')
    L.append('    mul t1, s0, t1')    # 11 * K
    L.append('    blt t0, t1, .L_gust_a2')
    L.append('    blt s3, s0, .L_gust_a2')  # very sparse B (nnzB < K): skip B_aos, use 2A Inline-1
    L.append('    add t2, s2, s3')
    L.append('    li t3, 3')
    L.append('    mul t2, t2, t3')
    L.append('    addi t2, t2, 5')
    L.append('    slli t2, t2, 3')
    L.append('    li t3, 8192')
    L.append('    bgt t2, t3, .L_aos_avail')
    L.append('    mv t2, t3')
    L.append('.L_aos_avail:')
    L.append('    addi t2, t2, -512')
    L.append('    slli t0, s0, 3')
    L.append('    slli t1, s3, 3')
    L.append('    add t0, t0, t1')
    L.append('    addi t0, t0, 64')
    L.append('    bgt t0, t2, .L_gust_a2')
    # Check Path 3 (Direct-Threaded Register-Resident Row C[i]) when N <= 32, M*N <= 4096, K <= 512, nnzA*nnzB >= 6*K*M*N
    L.append('    li t0, 32')
    L.append('    bgt s1, t0, .L_gust_aos')
    L.append('    li t0, 512')
    L.append('    bgt s0, t0, .L_gust_aos')
    L.append('    mul t0, s8, s1')
    L.append('    li t1, 4096')
    L.append('    bgt t0, t1, .L_gust_aos')
    L.append('    mul t0, t0, s0')
    L.append('    li t1, 6')
    L.append('    mul t0, t0, t1')
    L.append('    mul t1, s2, s3')
    L.append('    mulhu t3, s2, s3')
    L.append('    bnez t3, .L_p3_ws')
    L.append('    bltu t1, t0, .L_gust_aos')
    L.append('.L_p3_ws:')
    L.append('    mv t1, s0')
    L.append('    ble s0, s3, .L_p3_mink')
    L.append('    mv t1, s3')
    L.append('.L_p3_mink:')
    L.append('    add t1, s3, t1')
    L.append('    slli t1, t1, 3')
    L.append('    slli t0, s0, 2')
    L.append('    add t0, t0, t1')
    L.append('    addi t0, t0, 128')
    L.append('    bgt t0, t2, .L_gust_aos')
    L.append('    j .L_path_regrow')

    # -------------------------------------------------------------------------
    # SUBPATH 2A: SUPER-GUSTAVSON WITHOUT B COPY
    # -------------------------------------------------------------------------
    L.append('.L_gust_a2:')
    L.append('    slli t0, s0, 3')    # 8 * K
    L.append('    addi t0, t0, 15')
    L.append('    andi s11, t0, -16')
    L.append('    sub sp, sp, s11')

    # 1) Choose 2A variant and fill rowinfoB[0..K-1]
    L.append(f'    li t0, {ROWA_SCAN_THRESH}')
    L.append('    mul t0, s8, t0')
    L.append('    bge s2, t0, .L_fna_dense')
    L.append('    slli t0, s3, 1')
    L.append('    li t1, 3')
    L.append('    mul t1, s0, t1')
    L.append('    bge t0, t1, .L_fna_nospb')
    L.append('    j .L_fna_spb')
    L.append('.L_fna_nospb:')
    L.append('    lla a3, .L_gn_next')
    L.append('    lla a6, .L_gn_r0')
    L.append('    j .L_fna_go')
    L.append('.L_fna_dense:')
    L.append('    lla a3, .L_gn2_next')
    L.append('    lla a6, .L_gn2_r0')
    L.append('.L_fna_go:')
    _emit_fill_rowinfo_slot(L, 'fna', 4)

    # 2) Single-pass non-empty run scan of sorted rowB (1-elem quick check + 4x peek)
    L.append('    sub s10, s10, s7')  # s10 = valB - colB
    L.append('    lla a7, .L_gn_long')
    L.append('    mv t2, s9')         # p = rowB
    L.append('    slli t4, s3, 2')
    L.append('    add t3, s9, t4')    # rowB_end
    L.append('    addi a2, t3, -16')  # rowB_end - 16 for 4x peek
    L.append(f'    li a0, {LAD_BYTES}')
    L.append('    sub a4, s7, s9')    # colB - rowB
    L.append('.L_rna_lp:')
    L.append('    lw t1, 0(t2)')      # r = rowB[q0]
    L.append('    mv a5, t2')         # q0_ptr
    L.append('    addi t2, t2, 4')
    L.append('    beq t2, t3, .L_rna_set')
    L.append('    lw t5, 0(t2)')
    L.append('    bne t5, t1, .L_rna_set')
    L.append('    addi t2, t2, 4')
    L.append('.L_rna_adv4:')
    L.append('    bgt t2, a2, .L_rna_adv1')
    L.append('    lw t5, 12(t2)')
    L.append('    bne t5, t1, .L_rna_adv1')
    L.append('    addi t2, t2, 16')
    L.append('    j .L_rna_adv4')
    L.append('.L_rna_adv1:')
    L.append('    beq t2, t3, .L_rna_set')
    L.append('    lw t5, 0(t2)')
    L.append('    bne t5, t1, .L_rna_set')
    L.append('.L_rna_adv1_in:')
    L.append('    addi t2, t2, 4')
    L.append('    beq t2, t3, .L_rna_set')
    L.append('    lw t5, 0(t2)')
    L.append('    beq t5, t1, .L_rna_adv1_in')
    L.append('.L_rna_set:')
    L.append('    sub t6, t2, a5')    # len_bytes
    L.append('    add t5, a4, a5')    # pcol_k = (colB - rowB) + q0_ptr
    L.append('    slli t1, t1, 3')
    L.append('    add t1, sp, t1')
    L.append('    sw t5, 0(t1)')
    L.append('    bgt t6, a0, .L_rna_lng')
    # jump = a6 - (len - 1) * 28
    L.append('    addi t6, t6, -4')
    L.append('    slli t5, t6, 3')
    L.append('    sub t5, t5, t6')
    L.append('    sub t5, a6, t5')
    L.append('    sw t5, 4(t1)')
    L.append('    bne t2, t3, .L_rna_lp')
    L.append('    j .L_rna_done')
    L.append('.L_rna_lng:')
    L.append('    sw a7, 4(t1)')
    L.append('    bne t2, t3, .L_rna_lp')
    L.append('.L_rna_done:')

    # 3) Dispatch to zeroing + 2A compute variant
    L.append('    mv a2, t3')         # rowB_end
    L.append('    slli s1, s1, 2')    # row_bytes
    L.append('    slli t0, s2, 2')
    L.append('    add a5, s4, t0')    # rowA_end
    L.append(f'    li t0, {ROWA_SCAN_THRESH}')
    L.append('    mul t0, s8, t0')
    L.append('    bge s2, t0, .L_gn2_prep')
    L.append('    lw s3, 0(s4)')      # last_i
    L.append('    mul a4, s3, s1')
    L.append('    add a4, a1, a4')    # out_row
    L.append('    bltz a3, .L_gn_spb_prep')
    L.append('    li a0, 0')
    L.append('    j .L_gz_common')
    L.append('.L_gn_spb_prep:')
    L.append('    li a0, 4')
    L.append('    j .L_gz_common')
    L.append('.L_gn2_prep:')
    L.append('    sub s3, s5, s4')    # colA - rowA
    L.append('    addi s0, a5, -32')  # rowA_end - 32
    L.append('    addi s2, a5, -16')  # rowA_end - 16
    L.append('    li a0, 2')
    L.append('    j .L_gz_common')

    L.append('.L_gn_newi:')
    L.append('    mv s3, t0')
    L.append('    mul a4, t0, s1')
    L.append('    add a4, a1, a4')
    L.append('    j .L_gn_samei')
    L.append('.L_gn_loop:')
    L.append('    lw t0, 0(s4)')
    L.append('    bne t0, s3, .L_gn_newi')
    L.append('.L_gn_samei:')
    L.append('    lw t1, 0(s5)')      # k = colA[p]
    L.append('    flw fa0, 0(s6)')    # a = valA[p]
    L.append('    slli t0, t1, 3')
    L.append('    add t0, sp, t0')
    L.append('    lw t4, 0(t0)')      # pcol_k
    L.append('    lw t3, 4(t0)')      # jump_k
    L.append('    add t5, t4, s10')   # pval_k
    L.append('    jr t3')

    _emit_ladder_2a(L, '.L_gn_r0')
    L.append('.L_gn_next:')
    L.append('    addi s4, s4, 4')
    L.append('    addi s5, s5, 4')
    L.append('    addi s6, s6, 4')
    L.append('    bne s4, a5, .L_gn_loop')
    L.append('    add sp, sp, s11')
    L.append('    j .L_epi')

    # -------------------------------------------------------------------------
    # SUBPATH 2B: 8B INTERLEAVED B_aos[nnzB] = {colB << 2, valB} (fused single-pass)
    # -------------------------------------------------------------------------
    L.append('.L_gust_aos:')
    L.append('    slli t0, s0, 3')
    L.append('    slli t1, s3, 3')
    L.append('    add t2, t0, t1')
    L.append('    addi t2, t2, 15')
    L.append('    andi s11, t2, -16')
    L.append('    sub sp, sp, s11')
    L.append('    add a2, sp, t0')

    # 1) Choose 2B variant and fill rowinfoB[0..K-1].jump
    L.append(f'    li t0, {ROWA_SCAN_THRESH}')
    L.append('    mul t0, s8, t0')
    L.append('    bge s2, t0, .L_fnb_densea')
    L.append('    slli t0, s3, 1')
    L.append('    li t1, 3')
    L.append('    mul t1, s0, t1')
    L.append('    blt t0, t1, .L_fnb_spb')
    L.append('    lla a3, .L_gp_next')
    L.append('    lla a6, .L_gt_r0')
    L.append('    j .L_fnb_go')
    L.append('.L_fnb_spb:')
    L.append('    li a3, 0')
    L.append('    lla a6, .L_gts_r0')
    L.append('    j .L_fnb_go')
    L.append('.L_fnb_densea:')
    L.append('    mul t0, s8, s1')    # M * N
    L.append('    slli t0, t0, 2')    # C_bytes
    L.append('    slli t1, s2, 3')
    L.append('    slli t2, s2, 2')
    L.append('    add t1, t1, t2')    # 12 * nnzA
    L.append('    add t0, t0, t1')
    L.append(f'    li t1, {LAZY_Z_THRESH}')
    L.append('    bgt t0, t1, .L_fnb_denseaz')
    L.append('    lla a3, .L_gp2_next')
    L.append('    lla a6, .L_gt2_r0')
    L.append('    j .L_fnb_go')
    L.append('.L_fnb_denseaz:')
    L.append('    lla a3, .L_gp2z_next')
    L.append('    lla a6, .L_gt2z_r0')
    L.append('.L_fnb_go:')
    _emit_fill_rowinfo_slot(L, 'fnb', 4)

    # 2) Fused single-pass B_aos + rowinfoB construction
    L.append('    mv t2, s9')         # rowB
    L.append('    mv t3, s7')         # colB
    L.append('    mv t4, s10')        # valB
    L.append('    mv t5, a2')         # B_aos
    L.append('    slli t0, s3, 2')
    L.append('    add a3, s9, t0')
    L.append('    addi a3, a3, -12')  # rowB_end - 12
    L.append(f'    li a0, {LAD_N * 8}')
    L.append('    lla a7, .L_g8')
    L.append('    lw a4, 0(s9)')      # cur_r = rowB[0]
    L.append('    mv a5, a2')         # run_start_aos
    L.append('    slli s7, a4, 3')
    L.append('    add s7, sp, s7')    # &rowinfoB[cur_r]
    L.append('.L_fb_4:')
    L.append('    bgeu t2, a3, .L_fb_tail')
    L.append('    lw t0, 0(t2)')
    L.append('    lw t1, 12(t2)')
    L.append('    bne t0, t1, .L_fb_slow4')
    L.append('    beq t0, a4, .L_fb_go4')
    L.append('    mv t6, t5')
    L.append('    jal t1, .L_fb_flush')
    L.append('.L_fb_go4:')
    for u in range(4):
        L.append(f'    lw t0, {u*4}(t3)')
        L.append('    slli t0, t0, 2')
        L.append(f'    sw t0, {u*8}(t5)')
        L.append(f'    flw ft0, {u*4}(t4)')
        L.append(f'    fsw ft0, {u*8+4}(t5)')
    L.append('    addi t2, t2, 16')
    L.append('    addi t3, t3, 16')
    L.append('    addi t4, t4, 16')
    L.append('    addi t5, t5, 32')
    L.append('    j .L_fb_4')

    L.append('.L_fb_slow4:')
    for u in range(4):
        if u > 0:
            L.append(f'    lw t0, {u*4}(t2)')
        L.append(f'    beq t0, a4, .L_fbs_{u}')
        if u == 0:
            L.append('    mv t6, t5')
        else:
            L.append(f'    addi t6, t5, {u*8}')
        L.append('    jal t1, .L_fb_flush')
        L.append(f'.L_fbs_{u}:')
        L.append(f'    lw t0, {u*4}(t3)')
        L.append('    slli t0, t0, 2')
        L.append(f'    sw t0, {u*8}(t5)')
        L.append(f'    flw ft0, {u*4}(t4)')
        L.append(f'    fsw ft0, {u*8+4}(t5)')
    L.append('    addi t2, t2, 16')
    L.append('    addi t3, t3, 16')
    L.append('    addi t4, t4, 16')
    L.append('    addi t5, t5, 32')
    L.append('    j .L_fb_4')

    L.append('.L_fb_tail:')
    L.append('    addi a3, a3, 12')  # rowB_end
    L.append('    beq t2, a3, .L_fb_fin')
    L.append('.L_fb_t1:')
    L.append('    lw t0, 0(t2)')
    L.append('    beq t0, a4, .L_fbt_go')
    L.append('    mv t6, t5')
    L.append('    jal t1, .L_fb_flush')
    L.append('.L_fbt_go:')
    L.append('    lw t0, 0(t3)')
    L.append('    slli t0, t0, 2')
    L.append('    sw t0, 0(t5)')
    L.append('    flw ft0, 0(t4)')
    L.append('    fsw ft0, 4(t5)')
    L.append('    addi t2, t2, 4')
    L.append('    addi t3, t3, 4')
    L.append('    addi t4, t4, 4')
    L.append('    addi t5, t5, 8')
    L.append('    bne t2, a3, .L_fb_t1')
    L.append('.L_fb_fin:')
    L.append('    mv t0, zero')
    L.append('    mv t6, t5')
    L.append('    jal t1, .L_fb_flush')
    L.append('    j .L_fb_done')

    L.append('.L_fb_flush:')
    L.append('    sw a5, 0(s7)')
    L.append('    sub t6, t6, a5')
    L.append('    add a5, a5, t6')
    L.append('    mv a4, t0')
    L.append('    bgt t6, a0, .L_fbf_lng')
    L.append('    addi t6, t6, -8')
    L.append('    slli a2, t6, 1')
    L.append('    add t6, a2, t6')
    L.append('    sub t6, a6, t6')
    L.append('    sw t6, 4(s7)')
    L.append('    slli s7, t0, 3')
    L.append('    add s7, sp, s7')
    L.append('    jr t1')
    L.append('.L_fbf_lng:')
    L.append('    sw a7, 4(s7)')
    L.append('    slli s7, t0, 3')
    L.append('    add s7, sp, s7')
    L.append('    jr t1')
    L.append('.L_fb_done:')

    # 3) Dispatch to zeroing + 2B compute variant
    L.append('    slli t0, s0, 3')
    L.append('    add s7, sp, t0')    # B_aos base (a3 already rowB_end)
    L.append('    slli s1, s1, 2')    # row_bytes
    L.append('    slli t0, s2, 2')
    L.append('    add a5, s4, t0')    # rowA_end
    L.append(f'    li t0, {ROWA_SCAN_THRESH}')
    L.append('    mul t0, s8, t0')
    L.append('    bge s2, t0, .L_gp2_prep')
    L.append('    slli t0, s3, 1')    # 2 * nnzB (check BEFORE s3 is overwritten)
    L.append('    li t1, 3')
    L.append('    mul t1, s0, t1')
    L.append('    lw s3, 0(s4)')
    L.append('    mul a4, s3, s1')
    L.append('    add a4, a1, a4')
    L.append('    blt t0, t1, .L_gp_spb_prep')
    L.append('    li a0, 1')
    L.append('    j .L_gz_common')
    L.append('.L_gp_spb_prep:')
    L.append('    li a0, 5')
    L.append('    j .L_gz_common')
    L.append('.L_gp2_prep:')
    L.append('    lla t0, .L_gt2z_r0')
    L.append('    beq a6, t0, .L_gp2z_prep')
    L.append('    sub s3, s5, s4')
    L.append('    addi s0, a5, -32')
    L.append('    addi s2, a5, -16')
    L.append('    li a0, 3')
    L.append('    j .L_gz_common')
    L.append('.L_gp2z_prep:')
    L.append('    mul s10, s8, s1')   # C_bytes
    L.append('    add s10, a1, s10')  # C_end
    L.append('    mv a0, a1')         # next_z_ptr
    L.append('    sub s3, s5, s4')
    L.append('    addi s0, a5, -32')
    L.append('    addi s2, a5, -16')
    L.append('    j .L_gp2z_row')

    _emit_2b_variant(L, 'gp', '.L_gt_r0', '.L_gp_next', False, False, False)

    # Common post-setup zeroing (s1 is row_bytes = N*4 here)
    L.append('.L_gz_common:')
    L.append('    srli s1, s1, 2')
    _emit_zero_c(L, 'gz')
    L.append('    slli s1, s1, 2')
    L.append('    beqz a0, .L_gn_loop')
    L.append('    li t0, 1')
    L.append('    beq a0, t0, .L_gp_loop')
    L.append('    li t0, 2')
    L.append('    beq a0, t0, .L_gn2_row')
    L.append('    li t0, 3')
    L.append('    beq a0, t0, .L_gp2_row')
    L.append('    li t0, 5')
    L.append('    beq a0, t0, .L_gps_loop')
    L.append('    j .L_gni_loop')

    # Shared epilogue placed before cold specialized Path 2 loops & Path 1
    L.append('.L_epi:')
    for i in range(12):
        L.append(f'    lw s{i}, {i*4}(sp)')
    L.append('    addi sp, sp, 48')
    L.append('    ret')

    # Cold long row (> 16) handlers for Path 2A and Path 2B
    L.append('.L_gn_long:')
    L.append('    sub t2, t4, s7')
    L.append('    add t2, s9, t2')
    L.append('    mv t0, t2')
    L.append(f'    addi t2, t2, {LAD_BYTES}')
    L.append('.L_gnl_scan:')
    L.append('    beq t2, a2, .L_gnl_go')
    L.append('    lw t6, 0(t2)')
    L.append('    bne t6, t1, .L_gnl_go')
    L.append('    addi t2, t2, 4')
    L.append('    j .L_gnl_scan')
    L.append('.L_gnl_go:')
    L.append('    sub t6, t2, t0')
    L.append(f'    li t2, {LAD_BYTES}')
    L.append('.L_gnl_lp:')
    for u in range(8):
        L.append(f'    lw t0, {u*4}(t4)')
        L.append(f'    flw ft0, {u*4}(t5)')
        L.append('    slli t0, t0, 2')
        L.append('    add t0, a4, t0')
        L.append('    flw ft1, 0(t0)')
        L.append('    fmadd.s ft1, fa0, ft0, ft1')
        L.append('    fsw ft1, 0(t0)')
    L.append('    addi t4, t4, 32')
    L.append('    addi t5, t5, 32')
    L.append('    addi t6, t6, -32')
    L.append('    bgt t6, t2, .L_gnl_lp')
    L.append('    addi t1, t6, -4')
    L.append('    slli t3, t1, 3')
    L.append('    sub t3, t3, t1')
    L.append('    sub t3, a6, t3')
    L.append('    jr t3')

    L.append('.L_g8:')
    L.append('    sub t2, t4, s7')
    L.append('    srli t2, t2, 1')
    L.append('    add t2, s9, t2')
    L.append('    mv t0, t2')
    L.append(f'    addi t2, t2, {LAD_BYTES}')
    L.append('.L_g8_scan:')
    L.append('    beq t2, a3, .L_g8_go')
    L.append('    lw t6, 0(t2)')
    L.append('    bne t6, t1, .L_g8_go')
    L.append('    addi t2, t2, 4')
    L.append('    j .L_g8_scan')
    L.append('.L_g8_go:')
    L.append('    sub t6, t2, t0')
    L.append(f'    li t2, {LAD_BYTES}')
    L.append('.L_g8_lp:')
    for u in range(8):
        L.append(f'    lw t0, {u*8}(t4)')
        L.append(f'    flw ft0, {u*8+4}(t4)')
        L.append('    add t0, a4, t0')
        L.append('    flw ft1, 0(t0)')
        L.append('    fmadd.s ft1, fa0, ft0, ft1')
        L.append('    fsw ft1, 0(t0)')
    L.append('    addi t4, t4, 64')
    L.append('    addi t6, t6, -32')
    L.append('    bgt t6, t2, .L_g8_lp')
    L.append('    addi t1, t6, -4')
    L.append('    slli t3, t1, 2')
    L.append('    slli t1, t1, 1')
    L.append('    add t3, t3, t1')
    L.append('    sub t3, a6, t3')
    L.append('    jr t3')

    # -------------------------------------------------------------------------
    # SPECIALIZED PATH 2 KERNELS (cold relative to small/sparse cases -> zero I$m impact)
    # -------------------------------------------------------------------------
    # 2A dense-rowA (nnzA >= 9*M)
    _emit_rowa_span_head(L, 'gn2')
    L.append('.L_gn2_p:')
    L.append('    lw t1, 0(s5)')
    L.append('    flw fa0, 0(s6)')
    L.append('    slli t0, t1, 3')
    L.append('    add t0, sp, t0')
    L.append('    lw t4, 0(t0)')
    L.append('    lw t3, 4(t0)')
    L.append('    add t5, t4, s10')
    L.append('    jr t3')
    _emit_ladder_2a(L, '.L_gn2_r0')
    L.append('.L_gn2_next:')
    L.append('    addi s5, s5, 4')
    L.append('    addi s6, s6, 4')
    L.append('    bne s5, s8, .L_gn2_p')
    L.append('    bne s4, a5, .L_gn2_row')
    L.append('    add sp, sp, s11')
    L.append('    j .L_epi')

    # 2B dense-rowA (nnzA >= 9*M)
    _emit_2b_variant(L, 'gp2', '.L_gt2_r0', '.L_gp2_next', False, True, False)

    # 2B sparse-B (beqz empty-B skip, upfront C zeroing)
    _emit_2b_variant(L, 'gps', '.L_gts_r0', '.L_gps_next', True, False, False)

    # =========================================================================
    # PATH 1: ULTRA-LEAN ZERO-SPILL 15-ROW CSC(A) OUTER PRODUCT
    # =========================================================================
    L.append('.L_path_csc:')
    L.append('    addi t0, s0, 1')
    L.append('    slli t0, t0, 2')    # 4*(K+1)
    L.append('    slli t1, s2, 3')    # 8*nnzA
    L.append('    add t2, t0, t1')
    L.append('    addi t2, t2, 15')
    L.append('    andi s11, t2, -16')
    L.append('    sub sp, sp, s11')
    L.append('    add a3, sp, t0')    # csc_pair base

    # 1) Zero colptr[0..K-1] (8-unrolled)
    L.append('    mv t0, sp')
    L.append('    srli t1, s0, 3')
    L.append('    beqz t1, .L_ccz_t')
    L.append('.L_ccz_8:')
    for u in range(8):
        L.append(f'    sw zero, {u*4}(t0)')
    L.append('    addi t0, t0, 32')
    L.append('    addi t1, t1, -1')
    L.append('    bnez t1, .L_ccz_8')
    L.append('.L_ccz_t:')
    L.append('    andi t1, s0, 7')
    L.append('    beqz t1, .L_ccz_done')
    L.append('.L_ccz_1:')
    L.append('    sw zero, 0(t0)')
    L.append('    addi t0, t0, 4')
    L.append('    addi t1, t1, -1')
    L.append('    bnez t1, .L_ccz_1')
    L.append('.L_ccz_done:')

    # 2) Count colA in 8-byte units directly into colptr[k] (8x unrolled)
    L.append('    mv t0, s5')
    L.append('    srli t2, s2, 3')
    L.append('    beqz t2, .L_ccc_t')
    L.append('.L_ccc_8:')
    for u in range(8):
        L.append(f'    lw t3, {u*4}(t0)')
        L.append('    slli t3, t3, 2')
        L.append('    add t3, sp, t3')
        L.append('    lw t4, 0(t3)')
        L.append('    addi t4, t4, 8')
        L.append('    sw t4, 0(t3)')
    L.append('    addi t0, t0, 32')
    L.append('    addi t2, t2, -1')
    L.append('    bnez t2, .L_ccc_8')
    L.append('.L_ccc_t:')
    L.append('    andi t2, s2, 7')
    L.append('    beqz t2, .L_ccc_done')
    L.append('.L_ccc_1:')
    L.append('    lw t3, 0(t0)')
    L.append('    slli t3, t3, 2')
    L.append('    add t3, sp, t3')
    L.append('    lw t4, 0(t3)')
    L.append('    addi t4, t4, 8')
    L.append('    sw t4, 0(t3)')
    L.append('    addi t0, t0, 4')
    L.append('    addi t2, t2, -1')
    L.append('    bnez t2, .L_ccc_1')
    L.append('.L_ccc_done:')

    # 3) In-place inclusive prefix sum (4x unrolled)
    L.append('    mv t0, sp')
    L.append('    srli t1, s0, 2')
    L.append('    mv t3, a3')
    L.append('    beqz t1, .L_ccp_t')
    L.append('.L_ccp_4:')
    for u in range(4):
        L.append(f'    lw t4, {u*4}(t0)')
        L.append('    add t3, t3, t4')
        L.append(f'    sw t3, {u*4}(t0)')
    L.append('    addi t0, t0, 16')
    L.append('    addi t1, t1, -1')
    L.append('    bnez t1, .L_ccp_4')
    L.append('.L_ccp_t:')
    L.append('    andi t1, s0, 3')
    L.append('    beqz t1, .L_ccp_done')
    L.append('.L_ccp_1:')
    L.append('    lw t4, 0(t0)')
    L.append('    add t3, t3, t4')
    L.append('    sw t3, 0(t0)')
    L.append('    addi t0, t0, 4')
    L.append('    addi t1, t1, -1')
    L.append('    bnez t1, .L_ccp_1')
    L.append('.L_ccp_done:')
    L.append('    sw t3, 0(t0)')

    # 4) Conditional 8x/4x fast-block backward scatter (exploits non-decreasing rowA)
    L.append('    slli a2, s1, 2')
    L.append('    slli t6, s2, 2')
    L.append('    addi t6, t6, -4')
    L.append('    add t0, s4, t6')
    L.append('    add t1, s5, t6')
    L.append('    add t2, s6, t6')
    L.append('    addi a0, s4, -4')
    L.append('    addi a6, s4, 12')
    L.append('    addi a7, s4, 28')
    L.append('    lw a4, 0(t0)')
    L.append('    mul a5, a4, a2')
    L.append('    add a5, a1, a5')
    L.append('    li t3, 12')
    L.append('    mul t3, s8, t3')
    L.append('    blt s2, t3, .L_ccs_4_only')
    _emit_scatter_block(L, 8, '.L_ccs_8', '.L_ccs_done', '.L_ccs_4', '.L_ccs_8')
    _emit_scatter_block(L, 4, '.L_ccs_4', '.L_ccs_done', '.L_ccs_1', '.L_ccs_8')
    _emit_scatter_1(L, '.L_ccs_1', '.L_ccs_8')
    L.append('    j .L_ccs_done')
    _emit_scatter_block(L, 4, '.L_ccs_4_only', '.L_ccs_done', '.L_ccs_1o', '.L_ccs_4_only')
    _emit_scatter_1(L, '.L_ccs_1o', '.L_ccs_4_only')
    L.append('.L_ccs_done:')

    # 5) Zero vout AFTER building CSC(A)
    _emit_zero_c(L, 'cz')

    # 6) ZERO-SPILL Outer Product Compute (15 rows/chunk, 2x q-loop)
    L.append('    mv s0, s9')         # p_rowB
    L.append('    slli t0, s3, 2')
    L.append('    add s1, s9, t0')    # rowB_end
    L.append('    mv s2, sp')         # colptr
    L.append('    sub s3, s7, s9')    # colB - rowB
    L.append('    sub s4, s10, s9')   # valB - rowB
    L.append('    lla s5, .L_cm2_r0')
    L.append('    addi sp, sp, -32')  # 0..12 multi-chunk scratch, 16=s11, 20=ra, 24=rem_bytes
    L.append('    sw s11, 16(sp)')
    L.append('    sw ra, 20(sp)')
    L.append('    sw zero, 24(sp)')

    L.append('.L_ck_lp:')
    L.append('    beq s0, s1, .L_ck_done')
    L.append('    lw t2, 0(s0)')
    L.append('    mv t1, s0')
    L.append('    addi s0, s0, 4')
    L.append('    addi t4, s1, -16')
    L.append('.L_ck_adv4:')
    L.append('    bgt s0, t4, .L_ck_adv1')
    L.append('    lw t5, 12(s0)')
    L.append('    bne t5, t2, .L_ck_adv1')
    L.append('    addi s0, s0, 16')
    L.append('    j .L_ck_adv4')
    L.append('.L_ck_adv1:')
    L.append('    beq s0, s1, .L_ck_gotq')
    L.append('    lw t5, 0(s0)')
    L.append('    bne t5, t2, .L_ck_gotq')
    L.append('.L_ck_adv1_in:')
    L.append('    addi s0, s0, 4')
    L.append('    beq s0, s1, .L_ck_gotq')
    L.append('    lw t5, 0(s0)')
    L.append('    beq t5, t2, .L_ck_adv1_in')
    L.append('.L_ck_gotq:')
    L.append('    slli t5, t2, 2')
    L.append('    add t4, s2, t5')
    L.append('    lw t2, 0(t4)')
    L.append('    lw t6, 4(t4)')
    L.append('    sub t6, t6, t2')
    L.append('    beqz t6, .L_ck_lp')

    L.append('    add t3, t1, s3')
    L.append('    add t4, t1, s4')
    L.append('    add t5, s0, s3')

    L.append('    li t0, 120')
    L.append('    bgt t6, t0, .L_ck_multi')

    L.append('    addi t0, t6, -8')
    L.append('    slli t1, t0, 2')
    L.append('    sub t6, s5, t1')
    L.append('    addi t1, s5, -492')
    L.append('    sub t1, t1, t0')
    L.append('    jr t1')

    # 15-entry descending load ladder (flw BEFORE lw so r=0 overwrites t2 LAST!)
    L.append('.L_cl_r14:')
    for r in range(14, -1, -1):
        if r == 0:
            L.append('.L_cl_r0:')
        L.append(f'    flw {CSC_A_FREGS[r]}, {r*8+4}(t2)')
        L.append(f'    lw {CSC_R_IREGS[r]}, {r*8}(t2)')

    L.append('    addi t5, t5, -4')
    L.append('    bgeu t3, t5, .L_cm_q1_tail')
    L.append('.L_cm_q2:')
    L.append('    lw t0, 0(t3)')
    L.append('    lw s10, 4(t3)')
    L.append('    flw ft0, 0(t4)')
    L.append('    flw ft9, 4(t4)')
    L.append('    slli t0, t0, 2')
    L.append('    slli s10, s10, 2')
    L.append('    jr t6')

    for r in range(14, -1, -1):
        if r == 0:
            L.append('.L_cm2_r0:')
        L.append(f'    add t1, {CSC_R_IREGS[r]}, t0')
        L.append('    flw ft1, 0(t1)')
        L.append(f'    fmadd.s ft1, {CSC_A_FREGS[r]}, ft0, ft1')
        L.append('    fsw ft1, 0(t1)')
        L.append(f'    add t1, {CSC_R_IREGS[r]}, s10')
        L.append('    flw ft1, 0(t1)')
        L.append(f'    fmadd.s ft1, {CSC_A_FREGS[r]}, ft9, ft1')
        L.append('    fsw ft1, 0(t1)')

    L.append('    addi t3, t3, 8')
    L.append('    addi t4, t4, 8')
    L.append('    bltu t3, t5, .L_cm_q2')
    L.append('.L_cm_q1_tail:')
    L.append('    bne t3, t5, .L_cm_kdone')
    L.append('    sub t1, s5, t6')
    L.append('    srli t1, t1, 1')
    L.append('    addi t6, s5, 304')
    L.append('    sub t6, t6, t1')
    L.append('    lw t0, 0(t3)')
    L.append('    flw ft0, 0(t4)')
    L.append('    slli t0, t0, 2')
    L.append('    jr t6')

    for r in range(14, -1, -1):
        if r == 0:
            L.append('.L_cm1_r0:')
        L.append(f'    add t1, {CSC_R_IREGS[r]}, t0')
        L.append('    flw ft1, 0(t1)')
        L.append(f'    fmadd.s ft1, {CSC_A_FREGS[r]}, ft0, ft1')
        L.append('    fsw ft1, 0(t1)')
    L.append('.L_cm_kdone:')
    L.append('    lw t6, 24(sp)')
    L.append('    beqz t6, .L_ck_lp')
    L.append('    j .L_ck_mnext')

    # Multi-chunk handler ONLY when L > 15 (reuses .L_cl_r14 / .L_cm_q2 / .L_cm_q1_tail!)
    L.append('.L_ck_multi:')
    L.append('    sw t3, 0(sp)')
    L.append('    sw t4, 4(sp)')
    L.append('    sw t5, 8(sp)')
    L.append('    j .L_ck_mlp_go')
    L.append('.L_ck_mlp:')
    L.append('    lw t3, 0(sp)')
    L.append('    lw t4, 4(sp)')
    L.append('    lw t5, 8(sp)')
    L.append('.L_ck_mlp_go:')
    L.append('    addi t0, t2, 120')
    L.append('    sw t0, 12(sp)')
    L.append('    addi t6, t6, -120')
    L.append('    sw t6, 24(sp)')
    L.append('    addi t6, s5, -448')
    L.append('    j .L_cl_r14')
    L.append('.L_ck_mnext:')
    L.append('    lw t2, 12(sp)')
    L.append('    li t0, 120')
    L.append('    bgt t6, t0, .L_ck_mlp')
    L.append('    lw t3, 0(sp)')
    L.append('    lw t4, 4(sp)')
    L.append('    lw t5, 8(sp)')
    L.append('    sw zero, 24(sp)')
    L.append('    addi t0, t6, -8')
    L.append('    slli t1, t0, 2')
    L.append('    sub t6, s5, t1')
    L.append('    addi t1, s5, -492')
    L.append('    sub t1, t1, t0')
    L.append('    jr t1')

    L.append('.L_ck_done:')
    L.append('    lw s11, 16(sp)')
    L.append('    lw ra, 20(sp)')
    L.append('    addi sp, sp, 32')
    L.append('    add sp, sp, s11')
    L.append('    j .L_epi')

    # =========================================================================
    # COLD SPECIALIZED PATHS (placed after Path 1 -> zero I$m impact on Path 1 / 2)
    # =========================================================================
    # 2B lazy row-by-row C zeroing variant (when C_bytes + 12*nnzA > LAZY_Z_THRESH)
    _emit_2b_variant(L, 'gp2z', '.L_gt2z_r0', '.L_gp2z_next', False, True, True)

    # 2A sparse-B (Inline-1 tagged rowinfoB: slot0=-2 empty, colB<<2 single, pcol|1 multi)
    L.append('.L_fna_spb:')
    L.append('    li a3, -2')
    L.append('    lla a6, .L_gni_r0')
    _emit_fill_rowinfo_slot(L, 'fnai', 0)
    L.append('    sub s10, s10, s7')
    L.append('    lla a7, .L_gn_long')
    L.append('    mv t2, s9')
    L.append('    slli t4, s3, 2')
    L.append('    add t3, s9, t4')
    L.append('    addi a2, t3, -16')
    L.append(f'    li a0, {LAD_BYTES}')
    L.append('    sub a4, s7, s9')
    L.append('.L_rni_lp:')
    L.append('    lw t1, 0(t2)')
    L.append('    mv a5, t2')
    L.append('    addi t2, t2, 4')
    L.append('    beq t2, t3, .L_rni_1')
    L.append('    lw t5, 0(t2)')
    L.append('    bne t5, t1, .L_rni_1')
    L.append('    addi t2, t2, 4')
    L.append('.L_rni_adv4:')
    L.append('    bgt t2, a2, .L_rni_adv1')
    L.append('    lw t5, 12(t2)')
    L.append('    bne t5, t1, .L_rni_adv1')
    L.append('    addi t2, t2, 16')
    L.append('    j .L_rni_adv4')
    L.append('.L_rni_adv1:')
    L.append('    beq t2, t3, .L_rni_set')
    L.append('    lw t5, 0(t2)')
    L.append('    bne t5, t1, .L_rni_set')
    L.append('.L_rni_adv1_in:')
    L.append('    addi t2, t2, 4')
    L.append('    beq t2, t3, .L_rni_set')
    L.append('    lw t5, 0(t2)')
    L.append('    beq t5, t1, .L_rni_adv1_in')
    L.append('.L_rni_set:')
    L.append('    sub t6, t2, a5')
    L.append('    add t5, a4, a5')
    L.append('    ori t4, t5, 1')
    L.append('    slli t1, t1, 3')
    L.append('    add t1, sp, t1')
    L.append('    sw t4, 0(t1)')
    L.append('    bgt t6, a0, .L_rni_lng')
    L.append('    addi t6, t6, -4')
    L.append('    slli t5, t6, 3')
    L.append('    sub t5, t5, t6')
    L.append('    sub t5, a6, t5')
    L.append('    sw t5, 4(t1)')
    L.append('    bne t2, t3, .L_rni_lp')
    L.append('    j .L_rna_done')
    L.append('.L_rni_lng:')
    L.append('    sw a7, 4(t1)')
    L.append('    bne t2, t3, .L_rni_lp')
    L.append('    j .L_rna_done')
    L.append('.L_rni_1:')
    L.append('    add t5, a4, a5')
    L.append('    lw t6, 0(t5)')
    L.append('    add t5, t5, s10')
    L.append('    lw t4, 0(t5)')
    L.append('    slli t6, t6, 2')
    L.append('    slli t1, t1, 3')
    L.append('    add t1, sp, t1')
    L.append('    sw t6, 0(t1)')
    L.append('    sw t4, 4(t1)')
    L.append('    bne t2, t3, .L_rni_lp')
    L.append('    j .L_rna_done')

    L.append('.L_gni_newi:')
    L.append('    mv s3, t2')
    L.append('    mul a4, t2, s1')
    L.append('    add a4, a1, a4')
    L.append('    j .L_gni_samei')
    L.append('.L_gni_loop:')
    L.append('    lw t1, 0(s5)')
    L.append('    slli t0, t1, 3')
    L.append('    add t0, sp, t0')
    L.append('    lw t3, 0(t0)')
    L.append('    bltz t3, .L_gni_next')
    L.append('    lw t2, 0(s4)')
    L.append('    bne t2, s3, .L_gni_newi')
    L.append('.L_gni_samei:')
    L.append('    flw fa0, 0(s6)')
    L.append('    andi t6, t3, 1')
    L.append('    bnez t6, .L_gni_multi')
    L.append('    flw ft0, 4(t0)')
    L.append('    add t0, a4, t3')
    L.append('    flw ft1, 0(t0)')
    L.append('    fmadd.s ft1, fa0, ft0, ft1')
    L.append('    fsw ft1, 0(t0)')
    L.append('.L_gni_next:')
    L.append('    addi s4, s4, 4')
    L.append('    addi s5, s5, 4')
    L.append('    addi s6, s6, 4')
    L.append('    bne s4, a5, .L_gni_loop')
    L.append('    add sp, sp, s11')
    L.append('    j .L_epi')

    L.append('.L_gni_multi:')
    L.append('    addi t4, t3, -1')
    L.append('    lw t3, 4(t0)')
    L.append('    add t5, t4, s10')
    L.append('    jr t3')
    _emit_ladder_2a(L, '.L_gni_r0')
    L.append('    addi s4, s4, 4')
    L.append('    addi s5, s5, 4')
    L.append('    addi s6, s6, 4')
    L.append('    bne s4, a5, .L_gni_loop')
    L.append('    add sp, sp, s11')
    L.append('    j .L_epi')

    # =========================================================================
    # PATH 3: DIRECT-THREADED REGISTER-RESIDENT ROW C[i] (N <= 32)
    # =========================================================================
    L.append('.L_path_regrow:')
    L.append('    addi sp, sp, -48')
    for i in range(12):
        L.append(f'    fsw fs{i}, {i*4}(sp)')
    L.append('    slli t0, s0, 2')    # 4 * K
    L.append('    mv t1, s0')
    L.append('    ble s0, s3, .L_p3_mink2')
    L.append('    mv t1, s3')
    L.append('.L_p3_mink2:')
    L.append('    add t1, s3, t1')    # nnzB + min(K, nnzB)
    L.append('    slli t1, t1, 3')
    L.append('    add t2, t0, t1')
    L.append('    addi t2, t2, 23')   # 8B sentinel + 15 align
    L.append('    andi s11, t2, -16')
    L.append('    sub sp, sp, s11')

    # Init sentinel at sp + 4*K and fill rowptrB[0..K-1] = &sentinel
    L.append('    add a3, sp, t0')    # &sentinel
    L.append('    lla t6, .L_dt_next_p')
    L.append('    sw t6, 0(a3)')
    L.append('    sw zero, 4(a3)')
    L.append('    mv t0, sp')
    L.append('    srli t1, s0, 3')
    L.append('    beqz t1, .L_dtr_t')
    L.append('.L_dtr_8:')
    for u in range(8):
        L.append(f'    sw a3, {u*4}(t0)')
    L.append('    addi t0, t0, 32')
    L.append('    addi t1, t1, -1')
    L.append('    bnez t1, .L_dtr_8')
    L.append('.L_dtr_t:')
    L.append('    andi t1, s0, 7')
    L.append('    beqz t1, .L_dtr_done')
    L.append('.L_dtr_1:')
    L.append('    sw a3, 0(t0)')
    L.append('    addi t0, t0, 4')
    L.append('    addi t1, t1, -1')
    L.append('    bnez t1, .L_dtr_1')
    L.append('.L_dtr_done:')

    # Build direct-threaded B_aos starting at a3 + 8
    L.append('    addi t5, a3, 8')
    L.append('    mv t2, s9')         # rowB
    L.append('    mv t3, s7')         # colB
    L.append('    mv t4, s10')        # valB
    L.append('    slli t0, s3, 2')
    L.append('    add a2, s9, t0')
    L.append('    addi a2, a2, -12')  # rowB_end - 12
    L.append('    lw a4, 0(s9)')      # cur_r = rowB[0]
    L.append('    slli t0, a4, 2')
    L.append('    add t0, sp, t0')
    L.append('    sw t5, 0(t0)')
    L.append('    lla a6, .L_dt_s0')
    L.append('    addi a7, a6, 580')  # .L_dt_s29 = .L_dt_s0 + 29*20
    L.append('    mv s7, t6')         # .L_dt_next_p
    L.append('    li s9, 29')
    L.append('.L_dtb_4:')
    L.append('    bgeu t2, a2, .L_dtb_tail')
    L.append('    lw t0, 0(t2)')
    L.append('    lw t1, 12(t2)')
    L.append('    bne t0, t1, .L_dtb_slow4')
    L.append('    beq t0, a4, .L_dtb_go4')
    L.append('    jal a3, .L_dtb_flush')
    L.append('.L_dtb_go4:')
    for u in range(4):
        _emit_dt_baos_entry(L, u * 4, u * 8, f'dtbg{u}')
    L.append('    addi t2, t2, 16')
    L.append('    addi t3, t3, 16')
    L.append('    addi t4, t4, 16')
    L.append('    addi t5, t5, 32')
    L.append('    j .L_dtb_4')

    L.append('.L_dtb_slow4:')
    for u in range(4):
        if u > 0:
            L.append(f'    lw t0, {u*4}(t2)')
        L.append(f'    beq t0, a4, .L_dtbs_{u}')
        L.append('    jal a3, .L_dtb_flush')
        L.append(f'.L_dtbs_{u}:')
        _emit_dt_baos_entry(L, u * 4, 0, f'dtbs{u}')
        L.append('    addi t5, t5, 8')
    L.append('    addi t2, t2, 16')
    L.append('    addi t3, t3, 16')
    L.append('    addi t4, t4, 16')
    L.append('    j .L_dtb_4')

    L.append('.L_dtb_tail:')
    L.append('    addi a2, a2, 12')  # rowB_end
    L.append('    beq t2, a2, .L_dtb_fin')
    L.append('.L_dtb_t1:')
    L.append('    lw t0, 0(t2)')
    L.append('    beq t0, a4, .L_dtbt_go')
    L.append('    jal a3, .L_dtb_flush')
    L.append('.L_dtbt_go:')
    _emit_dt_baos_entry(L, 0, 0, 'dtbt')
    L.append('    addi t2, t2, 4')
    L.append('    addi t3, t3, 4')
    L.append('    addi t4, t4, 4')
    L.append('    addi t5, t5, 8')
    L.append('    bne t2, a2, .L_dtb_t1')
    L.append('.L_dtb_fin:')
    L.append('    sw s7, 0(t5)')
    L.append('    sw zero, 4(t5)')
    L.append('    j .L_dtb_done')

    L.append('.L_dtb_flush:')
    L.append('    sw s7, 0(t5)')
    L.append('    sw zero, 4(t5)')
    L.append('    addi t5, t5, 8')
    L.append('    mv a4, t0')
    L.append('    slli t6, t0, 2')
    L.append('    add t6, sp, t6')
    L.append('    sw t5, 0(t6)')
    L.append('    jr a3')
    L.append('.L_dtb_done:')

    # Row-loop setup
    L.append('    slli s1, s1, 2')    # row_bytes = 4 * N
    L.append('    mul t0, s8, s1')
    L.append('    add s7, a1, t0')    # C_end
    L.append('    slli t0, s2, 2')
    L.append('    add a5, s4, t0')    # rowA_end
    L.append('    sub s3, s5, s4')    # colA - rowA
    L.append('    addi s0, a5, -32')
    L.append('    addi s2, a5, -16')
    L.append('    mv a0, a1')         # next_z_ptr
    L.append('    srli t0, s1, 2')    # N
    L.append('    addi t1, t0, -1')
    L.append('    slli t1, t1, 2')
    L.append('    lla a6, .L_dt_z0')
    L.append('    sub a6, a6, t1')    # z_entry
    L.append('    li t1, 29')
    L.append('    ble t0, t1, .L_dt_kreg_ok')
    L.append('    mv t0, t1')
    L.append('.L_dt_kreg_ok:')
    L.append('    addi t0, t0, -1')
    L.append('    slli t0, t0, 2')
    L.append('    lla a7, .L_dt_st0')
    L.append('    sub a7, a7, t0')    # st_entry

    # Row loop
    _emit_rowa_span_head(L, 'dt')
    L.append('    bgeu a0, a4, .L_dt_zregs')
    _emit_zero_range(L, 'dtz', 'a4', '.L_dt_zregs')
    L.append('.L_dt_zregs:')
    L.append('    jr a6')

    # Zeroing ladder: 3 mem cols (32..30) + 29 FP regs (f28..f0) -> falls straight into .L_dt_p
    for j in range(31, 28, -1):
        L.append(f'.L_dt_zm{j+1}:')
        L.append(f'    sw zero, {j*4}(a4)')
    for j in range(28, -1, -1):
        L.append(f'.L_dt_z{j}:')
        L.append(f'    fmv.w.x f{j}, zero')

    # Inner direct-threaded p-loop
    L.append('.L_dt_p:')
    L.append('    lw t1, 0(s5)')
    L.append('    flw f30, 0(s6)')
    L.append('    slli t1, t1, 2')
    L.append('    add t1, sp, t1')
    L.append('    lw t4, 0(t1)')
    L.append('    lw t0, 0(t4)')
    L.append('    flw f31, 4(t4)')
    L.append('    addi t4, t4, 8')
    L.append('    jr t0')

    L.append('.L_dt_next_p:')
    L.append('    addi s5, s5, 4')
    L.append('    addi s6, s6, 4')
    L.append('    bne s5, s8, .L_dt_p')
    L.append('    jr a7')

    # Store ladder: f28..f0 -> falls through to next row
    for j in range(28, -1, -1):
        L.append(f'.L_dt_st{j}:')
        L.append(f'    fsw f{j}, {j*4}(a4)')

    L.append('    add a0, a4, s1')
    L.append('    bne s4, a5, .L_dt_row')

    # Trailing empty rows [a0, s7)
    L.append('    beq a0, s7, .L_dt_fin')
    _emit_zero_range(L, 'dtt', 's7', '.L_dt_fin')
    L.append('.L_dt_fin:')
    L.append('    add sp, sp, s11')
    for i in range(12):
        L.append(f'    flw fs{i}, {i*4}(sp)')
    L.append('    addi sp, sp, 48')
    L.append('    j .L_epi')

    # Direct-threaded stubs: 29 register stubs (5 insts / 20B each) + 3 mem stubs (7 insts / 28B each)
    for j in range(29):
        L.append(f'.L_dt_s{j}:')
        L.append(f'    fmadd.s f{j}, f30, f31, f{j}')
        L.append('    lw t0, 0(t4)')
        L.append('    flw f31, 4(t4)')
        L.append('    addi t4, t4, 8')
        L.append('    jr t0')
    for j in range(29, 32):
        L.append(f'.L_dt_s{j}:')
        L.append(f'    flw f29, {j*4}(a4)')
        L.append('    fmadd.s f29, f30, f31, f29')
        L.append(f'    fsw f29, {j*4}(a4)')
        L.append('    lw t0, 0(t4)')
        L.append('    flw f31, 4(t4)')
        L.append('    addi t4, t4, 8')
        L.append('    jr t0')

    # =========================================================================
    # PATH 0a & 0b (placed in cold section so cnn_entry falls straight into .L_main!)
    # =========================================================================
    L.append('.L_chk_p0a:')
    L.append('    lw t1, 4(a0)')      # K = 2
    L.append('    addi t0, t1, -2')
    L.append('    bnez t0, .L_p0_main')
    L.append('    lw t4, 16(a0)')     # nnzB
    L.append('    bne t4, t1, .L_p0_main')
    L.append('    lw t3, 12(a0)')     # nnzA
    L.append('    addi t0, t3, -6')
    L.append('    bnez t0, .L_p0_main')
    L.append('    addi a3, a0, 20')
    L.append('    lw t1, 72(a3)')
    L.append('    bnez t1, .L_p0_main')
    L.append('    lw t1, 76(a3)')
    L.append('    addi t1, t1, -1')
    L.append('    bnez t1, .L_p0_main')
    L.append('    flw ft2, 88(a3)')
    L.append('    flw ft3, 92(a3)')
    L.append('    lw t0, 0(a0)')
    L.append('    mv t6, a1')
    L.append('    slli t0, t0, 2')
    L.append('    add t0, a1, t0')
    L.append('    addi t2, t0, -4')
    L.append('.L_s2_zv2:')
    L.append('    sw zero, 0(t6)')
    L.append('    sw zero, 4(t6)')
    L.append('    addi t6, t6, 8')
    L.append('    bltu t6, t2, .L_s2_zv2')
    L.append('.L_s2_zvt:')
    L.append('    beq t6, t0, .L_s2_zd')
    L.append('    sw zero, 0(t6)')
    L.append('    addi t6, t6, 4')
    L.append('    j .L_s2_zvt')
    L.append('.L_s2_zd:')
    L.append('    addi t5, a3, 24')
    L.append('.L_s2_a:')
    L.append('    lw t0, 0(a3)')
    L.append('    lw t1, 24(a3)')
    L.append('    flw fa0, 48(a3)')
    L.append('    slli t0, t0, 2')
    L.append('    add t0, a1, t0')
    L.append('    flw ft1, 0(t0)')
    L.append('    beqz t1, .L_s2_b0')
    L.append('    fmadd.s ft1, fa0, ft3, ft1')
    L.append('    j .L_s2_st')
    L.append('.L_s2_b0:')
    L.append('    fmadd.s ft1, fa0, ft2, ft1')
    L.append('.L_s2_st:')
    L.append('    fsw ft1, 0(t0)')
    L.append('    addi a3, a3, 4')
    L.append('    bne a3, t5, .L_s2_a')
    L.append('    ret')

    L.append('.L_p0_main:')
    L.append('    j .L_main')

    L.append('.L_chk_tiny:')
    L.append('    lw t4, 16(a0)')     # nnzB
    L.append('    li t5, 6')
    L.append('    bgt t4, t5, .L_p0_main')
    L.append('    lw t0, 0(a0)')      # M
    L.append('    lw t3, 12(a0)')     # nnzA
    L.append('    mul t5, t0, t2')
    L.append('    beqz t5, .L_t_ret')
    L.append('    mv t6, a1')
    L.append('    slli t5, t5, 2')
    L.append('    add t5, a1, t5')
    L.append('.L_t_zero:')
    L.append('    sw zero, 0(t6)')
    L.append('    addi t6, t6, 4')
    L.append('    bne t6, t5, .L_t_zero')
    L.append('    beqz t3, .L_t_ret')
    L.append('    beqz t4, .L_t_ret')
    L.append('    addi a3, a0, 20')
    L.append('    slli t5, t3, 2')
    L.append('    add a4, a3, t5')
    L.append('    add a5, a4, t5')
    L.append('    add a6, a5, t5')
    L.append('    slli t1, t4, 2')
    L.append('    add a7, a6, t1')
    L.append('    add t6, a7, t1')
    L.append('    slli a0, t2, 2')
    L.append('    add t5, a3, t5')
    L.append('.L_t_p:')
    L.append('    lw t0, 0(a3)')
    L.append('    lw t2, 0(a4)')
    L.append('    flw fa0, 0(a5)')
    L.append('    mul t0, t0, a0')
    L.append('    add t0, a1, t0')
    L.append('    li t3, 0')
    L.append('.L_t_q:')
    L.append('    add t4, a6, t3')
    L.append('    lw a2, 0(t4)')
    L.append('    bgt a2, t2, .L_t_pn')
    L.append('    bne a2, t2, .L_t_qn')
    L.append('    add t4, a7, t3')
    L.append('    lw a2, 0(t4)')
    L.append('    add t4, t6, t3')
    L.append('    flw ft0, 0(t4)')
    L.append('    slli a2, a2, 2')
    L.append('    add a2, t0, a2')
    L.append('    flw ft1, 0(a2)')
    L.append('    fmadd.s ft1, fa0, ft0, ft1')
    L.append('    fsw ft1, 0(a2)')
    L.append('.L_t_qn:')
    L.append('    addi t3, t3, 4')
    L.append('    bne t3, t1, .L_t_q')
    L.append('.L_t_pn:')
    L.append('    addi a3, a3, 4')
    L.append('    addi a4, a4, 4')
    L.append('    addi a5, a5, 4')
    L.append('    bne a3, t5, .L_t_p')
    L.append('.L_t_ret:')
    L.append('    ret')

    # Cold empty-A/B output zeroing
    L.append('.L_z_empty:')
    L.append('    mul t0, s8, s1')
    L.append('    mv t1, a1')
    L.append('    beqz t0, .L_ze_done')
    L.append('    slli t0, t0, 2')
    L.append('    add t0, a1, t0')
    L.append('.L_ze_lp:')
    L.append('    sw zero, 0(t1)')
    L.append('    addi t1, t1, 4')
    L.append('    bne t1, t0, .L_ze_lp')
    L.append('.L_ze_done:')
    L.append('    j .L_epi')

    # Verify exact instruction-offset assumptions for Path 1 (.L_cl_r0 / .L_cm1_r0 relative to .L_cm2_r0)
    def _count_insts(lbl_a, lbl_b):
        ia, ib = L.index(f'{lbl_a}:'), L.index(f'{lbl_b}:')
        return sum(1 for ln in L[ia:ib] if ln.strip() and not ln.strip().endswith(':') and not ln.strip().startswith('.'))
    assert _count_insts('.L_cl_r0', '.L_cm2_r0') * 4 == 492
    assert _count_insts('.L_cm2_r0', '.L_cm1_r0') * 4 == 304

    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    with open(out_path, 'w', encoding='utf-8', newline='\n') as f:
        f.write('\n'.join(L) + '\n')
    print(f"Generated {out_path} ({len(L)} lines)")


if __name__ == '__main__':
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    generate(os.path.join(root, 'out', 'spgemm.s'))
