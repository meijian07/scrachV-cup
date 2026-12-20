#!/usr/bin/env python3
"""Weight-Stationary K=3 Horizontal Sliding-Window Conv2D Engine (`conv2d_ws_k3`) for RV32IMF.

Architecture (for K == 3, H >= 3, W >= 3):
- Transposes feat[b] (NHWC) -> unpadded X_nchw[Cin][H][W] (skips transpose when Cin == 1).
- NR = 2, NH = 2 primary kernel:
    * Holds all 18 weights of 2 OCs in f0..f17 ONCE per (oc0, c).
    * Holds 4 rows x 3 cols sliding input window in f18..f29; 2 accums in f30, f31 (ZERO spills!).
    * 3x unrolled along ow so the 3 window columns rotate statically with ZERO fmv.s!
    * Stackless row-pair loop using t4, t5, t6, t1, t2 (zero stack loads/stores per pair!).
    * c == 0 interior pairs use fmul.s init (44 insts / 36 FMAs = 1.222 insts/FMA);
      c > 0 interior pairs use flw+fmadd+fsw (48 insts / 36 FMAs = 1.333 insts/FMA).
- NR = 1, NH = 3 tail kernel (for odd remaining Cout):
    * Holds all 9 weights of 1 OC in f0..f8; 5 rows x 3 cols window in f9..f23; 3 accums in f24..f26.
    * Stackless row-triple loop; 3x unrolled along ow with static column rotation.
- Compact 1x sliding-window loops for top (oh=0), bot (oh=H-1), and int1 tail rows.
- All code is strict 4-byte RV32IMF (.option norvc, no .balign/.p2align).
"""


def _emit_zero_row(L):
    """Helper .L_ws_zero_row: zero a1 words at a0 (4x unrolled + tail). Clobbers a0, a1, t0."""
    L.append('.L_ws_zero_row:')
    L.append('    srli t0, a1, 2')
    L.append('    beqz t0, .L_ws_zr_t')
    L.append('.L_ws_zr_4:')
    for u in range(4):
        L.append(f'    sw zero, {u*4}(a0)')
    L.append('    addi a0, a0, 16')
    L.append('    addi t0, t0, -1')
    L.append('    bnez t0, .L_ws_zr_4')
    L.append('.L_ws_zr_t:')
    L.append('    andi t0, a1, 3')
    L.append('    beqz t0, .L_ws_zr_d')
    L.append('.L_ws_zr_1:')
    L.append('    sw zero, 0(a0)')
    L.append('    addi a0, a0, 4')
    L.append('    addi t0, t0, -1')
    L.append('    bnez t0, .L_ws_zr_1')
    L.append('.L_ws_zr_d:')
    L.append('    ret')


def _emit_ws_row_body(L, nr, nh, kh_range, kw_range, c_zero, slots_kw,
                      in_ptrs, out_ptrs, in_off, out_off, load_slot=None):
    """Emit one ow-step for `nr` OCs and `nh` output rows."""
    kh_min = min(kh_range)
    n_in_rows = max(kh + h - kh_min for kh in kh_range for h in range(nh)) + 1
    if load_slot is not None:
        base_f = (18 if nr == 2 else 9) + load_slot * (4 if nr == 2 else 5)
        for r in range(n_in_rows):
            L.append(f'    flw f{base_f+r}, {in_off}({in_ptrs[r]})')

    def w_reg(oc, kh, kw):
        return f'f{oc*9 + kh*3 + kw}'

    def x_reg(ih_rel, kw_idx):
        slot = slots_kw[kw_idx]
        if nr == 2:
            return f'f{18 + slot*4 + ih_rel}'
        else:
            return f'f{9 + slot*5 + ih_rel}'

    if nr == 2:
        for h in range(nh):
            o0 = out_ptrs[h * 2]
            o1 = out_ptrs[h * 2 + 1]
            if not c_zero:
                L.append(f'    flw f30, {out_off}({o0})')
                L.append(f'    flw f31, {out_off}({o1})')
            first = True
            for kh in kh_range:
                ih_rel = h + kh - kh_min
                for kw_idx, kw in enumerate(kw_range):
                    xr = x_reg(ih_rel, kw_idx)
                    if first and c_zero:
                        L.append(f'    fmul.s f30, {w_reg(0, kh, kw)}, {xr}')
                        L.append(f'    fmul.s f31, {w_reg(1, kh, kw)}, {xr}')
                        first = False
                    else:
                        L.append(f'    fmadd.s f30, {w_reg(0, kh, kw)}, {xr}, f30')
                        L.append(f'    fmadd.s f31, {w_reg(1, kh, kw)}, {xr}, f31')
            L.append(f'    fsw f30, {out_off}({o0})')
            L.append(f'    fsw f31, {out_off}({o1})')
    else:
        for h in range(nh):
            acc = f'f{24 + h}'
            if not c_zero:
                L.append(f'    flw {acc}, {out_off}({out_ptrs[h]})')
        first = [True] * nh
        for kh in kh_range:
            for kw_idx, kw in enumerate(kw_range):
                wr = w_reg(0, kh, kw)
                for h in range(nh):
                    acc = f'f{24 + h}'
                    xr = x_reg(h + kh - kh_min, kw_idx)
                    if first[h] and c_zero:
                        L.append(f'    fmul.s {acc}, {wr}, {xr}')
                        first[h] = False
                    else:
                        L.append(f'    fmadd.s {acc}, {wr}, {xr}, {acc}')
        for h in range(nh):
            L.append(f'    fsw f{24+h}, {out_off}({out_ptrs[h]})')


def _emit_ws_ow_compact(L, tag, nr, kh_range, in_ptrs, out_ptrs):
    """Compact 1x sliding-window loop for single-row edge/tail kernels (top, bot, int1).
    Saves ~20KB code size & ~25 I$ lines while keeping weights resident in f0..f17/f0..f8!
    Precondition: in_ptrs at iw=0, out_ptrs at ow=0, t0 = W - 2 (>= 1).
    """
    kh_min = min(kh_range)
    n_in_rows = max(kh - kh_min for kh in kh_range) + 1
    stride_f = 4 if nr == 2 else 5
    base_0 = 18 if nr == 2 else 9

    def sreg(slot, r):
        return f'f{base_0 + slot*stride_f + r}'

    # ow = 0: load col0 -> S1, col1 -> S2
    for r in range(n_in_rows):
        L.append(f'    flw {sreg(1, r)}, 0({in_ptrs[r]})')
    for r in range(n_in_rows):
        L.append(f'    flw {sreg(2, r)}, 4({in_ptrs[r]})')
    _emit_ws_row_body(L, nr, 1, kh_range, (1, 2), False, (1, 2),
                      in_ptrs, out_ptrs, 0, 0, load_slot=None)
    for r in range(n_in_rows):
        L.append(f'    addi {in_ptrs[r]}, {in_ptrs[r]}, 8')
    for p in out_ptrs:
        L.append(f'    addi {p}, {p}, 4')

    # ow = 1..W-2: shift S1->S0, S2->S1, load 0(in)->S2, compute (S0, S1, S2)
    L.append(f'.L_{tag}_lp:')
    for r in range(n_in_rows):
        L.append(f'    fmv.s {sreg(0, r)}, {sreg(1, r)}')
    for r in range(n_in_rows):
        L.append(f'    fmv.s {sreg(1, r)}, {sreg(2, r)}')
    _emit_ws_row_body(L, nr, 1, kh_range, (0, 1, 2), False, (0, 1, 2),
                      in_ptrs, out_ptrs, 0, 0, load_slot=2)
    for r in range(n_in_rows):
        L.append(f'    addi {in_ptrs[r]}, {in_ptrs[r]}, 4')
    for p in out_ptrs:
        L.append(f'    addi {p}, {p}, 4')
    L.append('    addi t0, t0, -1')
    L.append(f'    bnez t0, .L_{tag}_lp')

    # ow = W - 1: right border uses (S1, S2)
    _emit_ws_row_body(L, nr, 1, kh_range, (0, 1), False, (1, 2),
                      in_ptrs, out_ptrs, 0, 0, load_slot=None)
    L.append('    ret')


def _emit_ws_ow_strip(L, tag, nr, nh, kh_range, c_zero, in_ptrs, out_ptrs, done_lbl):
    """Emit 3x-unrolled static-rotation ow strip (zero fmv.s!) for interior multi-row kernels.
    Preserves t1, t2, t4, t5, t6, s0..s11! Jumps to `done_lbl` when finished.
    """
    kh_min = min(kh_range)
    n_in_rows = max(kh + h - kh_min for kh in kh_range for h in range(nh)) + 1
    stride_f = 4 if nr == 2 else 5
    base_0 = 18 if nr == 2 else 9

    for r in range(n_in_rows):
        L.append(f'    flw f{base_0 + 1*stride_f + r}, 0({in_ptrs[r]})')
    for r in range(n_in_rows):
        L.append(f'    flw f{base_0 + 2*stride_f + r}, 4({in_ptrs[r]})')
    _emit_ws_row_body(L, nr, nh, kh_range, (1, 2), c_zero, (1, 2),
                      in_ptrs, out_ptrs, 0, 0, load_slot=None)
    for r in range(n_in_rows):
        L.append(f'    addi {in_ptrs[r]}, {in_ptrs[r]}, 8')
    for p in out_ptrs:
        L.append(f'    addi {p}, {p}, 4')

    L.append('    li t3, 3')
    L.append(f'    blt t0, t3, .L_{tag}_tail')
    L.append(f'.L_{tag}_lp3:')
    _emit_ws_row_body(L, nr, nh, kh_range, (0, 1, 2), c_zero, (1, 2, 0),
                      in_ptrs, out_ptrs, 0, 0, load_slot=0)
    _emit_ws_row_body(L, nr, nh, kh_range, (0, 1, 2), c_zero, (2, 0, 1),
                      in_ptrs, out_ptrs, 4, 4, load_slot=1)
    _emit_ws_row_body(L, nr, nh, kh_range, (0, 1, 2), c_zero, (0, 1, 2),
                      in_ptrs, out_ptrs, 8, 8, load_slot=2)
    for r in range(n_in_rows):
        L.append(f'    addi {in_ptrs[r]}, {in_ptrs[r]}, 12')
    for p in out_ptrs:
        L.append(f'    addi {p}, {p}, 12')
    L.append('    addi t0, t0, -3')
    L.append(f'    bge t0, t3, .L_{tag}_lp3')

    L.append(f'.L_{tag}_tail:')
    L.append(f'    beqz t0, .L_{tag}_rb0')
    _emit_ws_row_body(L, nr, nh, kh_range, (0, 1, 2), c_zero, (1, 2, 0),
                      in_ptrs, out_ptrs, 0, 0, load_slot=0)
    L.append('    li t3, 1')
    L.append(f'    bne t0, t3, .L_{tag}_t2')
    for p in out_ptrs:
        L.append(f'    addi {p}, {p}, 4')
    L.append(f'    j .L_{tag}_rb1')
    L.append(f'.L_{tag}_t2:')
    _emit_ws_row_body(L, nr, nh, kh_range, (0, 1, 2), c_zero, (2, 0, 1),
                      in_ptrs, out_ptrs, 4, 4, load_slot=1)
    for p in out_ptrs:
        L.append(f'    addi {p}, {p}, 8')
    _emit_ws_row_body(L, nr, nh, kh_range, (0, 1), c_zero, (0, 1),
                      in_ptrs, out_ptrs, 0, 0, load_slot=None)
    L.append(f'    j {done_lbl}')
    L.append(f'.L_{tag}_rb0:')
    _emit_ws_row_body(L, nr, nh, kh_range, (0, 1), c_zero, (1, 2),
                      in_ptrs, out_ptrs, 0, 0, load_slot=None)
    L.append(f'    j {done_lbl}')
    L.append(f'.L_{tag}_rb1:')
    _emit_ws_row_body(L, nr, nh, kh_range, (0, 1), c_zero, (2, 0),
                      in_ptrs, out_ptrs, 0, 0, load_slot=None)


def _emit_ws_nr2_kernels(L):
    for c_zero, tag in ((True, 'c0'), (False, 'cn')):
        ret_lbl = f'.L_wn2_top_{tag}_ret'
        L.append(f'.L_ws_nr2_top_{tag}:')
        L.append('    add a1, a0, s5')
        L.append('    mv t0, s9')
        _emit_ws_ow_strip(L, f'wn2_top_{tag}', 2, 1, (1, 2), c_zero, ['a0', 'a1'], ['a4', 'a6'], ret_lbl)
        L.append(f'{ret_lbl}:')
        L.append('    ret')

        ret_lbl = f'.L_wn2_bot_{tag}_ret'
        L.append(f'.L_ws_nr2_bot_{tag}:')
        L.append('    add a1, a0, s5')
        L.append('    mv t0, s9')
        _emit_ws_ow_strip(L, f'wn2_bot_{tag}', 2, 1, (0, 1), c_zero, ['a0', 'a1'], ['a4', 'a6'], ret_lbl)
        L.append(f'{ret_lbl}:')
        L.append('    ret')

    L.append('.L_ws_nr2_int1:')
    L.append('    add a1, a0, s5')
    L.append('    add a2, a1, s5')
    L.append('    mv t0, s9')
    _emit_ws_ow_compact(L, 'wn2_int1', 2, (0, 1, 2), ['a0', 'a1', 'a2'], ['a4', 'a6'])

    # Stackless int2 (t4=x_cur, t5=o0_cur, t6=o1_cur, t2=pair_rem, t1=2*s5)
    for c_zero, tag in ((True, 'c0'), (False, 'cn')):
        next_lbl = f'.L_wn2_i2_{tag}_next'
        L.append(f'.L_ws_nr2_int2_{tag}:')
        L.append('    mv t4, a0')
        L.append('    mv t5, a4')
        L.append('    mv t6, a6')
        L.append('    mv t2, s7')
        L.append('    slli t1, s5, 1')
        L.append(f'.L_wn2_i2_{tag}_lp:')
        L.append('    mv a0, t4')
        L.append('    mv a4, t5')
        L.append('    mv a6, t6')
        L.append('    add a1, a0, s5')
        L.append('    add a2, a1, s5')
        L.append('    add a3, a2, s5')
        L.append('    add a5, a4, s5')
        L.append('    add a7, a6, s5')
        L.append('    mv t0, s9')
        _emit_ws_ow_strip(L, f'wn2_i2_{tag}', 2, 2, (0, 1, 2), c_zero,
                          ['a0', 'a1', 'a2', 'a3'], ['a4', 'a6', 'a5', 'a7'], next_lbl)
        L.append(f'{next_lbl}:')
        L.append('    add t4, t4, t1')
        L.append('    add t5, t5, t1')
        L.append('    add t6, t6, t1')
        L.append('    addi t2, t2, -1')
        L.append(f'    bnez t2, .L_wn2_i2_{tag}_lp')
        L.append('    ret')


def _emit_ws_nr1_kernels(L):
    for name, tag, kh_r, in_p in (
        ('.L_ws_nr1_top', 'wn1_top', (1, 2), ['a0', 'a1']),
        ('.L_ws_nr1_bot', 'wn1_bot', (0, 1), ['a0', 'a1']),
        ('.L_ws_nr1_int1', 'wn1_int1', (0, 1, 2), ['a0', 'a1', 'a2']),
    ):
        ret_lbl = f'.L_{tag}_ret'
        L.append(f'{name}:')
        for r in range(1, len(in_p)):
            L.append(f'    add {in_p[r]}, {in_p[r-1]}, s5')
        L.append('    mv t0, s9')
        _emit_ws_ow_strip(L, tag, 1, 1, kh_r, False, in_p, ['a5'], ret_lbl)
        L.append(f'{ret_lbl}:')
        L.append('    ret')

    # Stackless int3 (t4=x_cur, t5=o0_cur, t2=triple_rem, t1=3*s5)
    for c_zero, tag in ((True, 'c0'), (False, 'cn')):
        next_lbl = f'.L_wn1_i3_{tag}_next'
        L.append(f'.L_ws_nr1_int3_{tag}:')
        L.append('    mv t4, a0')
        L.append('    mv t5, a5')
        L.append('    mv t2, s7')
        L.append('    slli t1, s5, 1')
        L.append('    add t1, t1, s5')
        L.append(f'.L_wn1_i3_{tag}_lp:')
        L.append('    mv a0, t4')
        L.append('    mv a5, t5')
        L.append('    add a1, a0, s5')
        L.append('    add a2, a1, s5')
        L.append('    add a3, a2, s5')
        L.append('    add a4, a3, s5')
        L.append('    add a6, a5, s5')
        L.append('    add a7, a6, s5')
        L.append('    mv t0, s9')
        _emit_ws_ow_strip(L, f'wn1_i3_{tag}', 1, 3, (0, 1, 2), c_zero,
                          ['a0', 'a1', 'a2', 'a3', 'a4'], ['a5', 'a6', 'a7'], next_lbl)
        L.append(f'{next_lbl}:')
        L.append('    add t4, t4, t1')
        L.append('    add t5, t5, t1')
        L.append('    addi t2, t2, -1')
        L.append(f'    bnez t2, .L_wn1_i3_{tag}_lp')
        L.append('    ret')


def emit_ws_k3_engine(L):
    """Emit Weight-Stationary K=3 engine `conv2d_ws_k3`.
    Inputs: s11 -> hdr struct (0:batch, 4:H, 8:W, 12:Cin, 16:Cout, 20:K, 24:feat, 28:wt, 32:out, 36:avail_ws)
    Precondition: K == 3, H >= 3, W >= 3. Falls back to conv2d_nchw_direct if X_buf exceeds avail_ws.
    """
    _emit_zero_row(L)
    _emit_ws_nr2_kernels(L)
    _emit_ws_nr1_kernels(L)

    L.append('conv2d_ws_k3:')
    L.append('    addi sp, sp, -96')
    L.append('    mv s10, sp')
    L.append('    sw ra, 0(s10)')
    L.append('    lw s0, 0(s11)')
    L.append('    lw s1, 4(s11)')
    L.append('    lw s2, 8(s11)')
    L.append('    lw s3, 12(s11)')
    L.append('    lw s4, 16(s11)')

    L.append('    slli s5, s2, 2')
    L.append('    mul s6, s1, s5')
    L.append('    mul t0, s3, s6')
    L.append('    li t1, 1')
    L.append('    bne s3, t1, .L_ws_alloc')
    L.append('    li t0, 0')
    L.append('.L_ws_alloc:')
    L.append('    addi t0, t0, 15')
    L.append('    andi t0, t0, -16')
    L.append('    lw t1, 36(s11)')
    L.append('    addi t1, t1, -320')
    L.append('    ble t0, t1, .L_ws_wsok')
    L.append('    lw ra, 0(s10)')
    L.append('    addi sp, sp, 96')
    L.append('    j conv2d_nchw_direct')
    L.append('.L_ws_wsok:')
    L.append('    sw t0, 4(s10)')
    L.append('    sub sp, sp, t0')
    L.append('    sw sp, 8(s10)')
    L.append('    li t1, 36')
    L.append('    mul t1, s3, t1')
    L.append('    sw t1, 20(s10)')
    L.append('    mul t2, s3, s6')
    L.append('    sw t2, 28(s10)')
    L.append('    mul t2, s4, s6')
    L.append('    sw t2, 32(s10)')
    L.append('    addi s9, s2, -2')
    L.append('    sw s0, 36(s10)')
    L.append('    lw t0, 24(s11)')
    L.append('    sw t0, 40(s10)')
    L.append('    lw t0, 32(s11)')
    L.append('    sw t0, 44(s10)')

    # ---------------- Batch Loop ----------------
    L.append('.L_ws_b:')
    L.append('    li t0, 1')
    L.append('    bne s3, t0, .L_ws_tr')
    L.append('    lw t0, 40(s10)')
    L.append('    sw t0, 8(s10)')
    L.append('    j .L_ws_tr_done')

    L.append('.L_ws_tr:')
    L.append('    lw a0, 8(s10)')
    L.append('    lw a1, 40(s10)')
    L.append('    slli a2, s3, 2')
    L.append('    mul t3, s1, s2')
    L.append('    andi t4, t3, 3')
    L.append('    bnez t4, .L_ws_tr_gen')
    for ci_fast in (2, 3, 4):
        dst_ptrs = ['a0', 'a3', 'a4', 'a5'][:ci_fast]
        L.append(f'    li t4, {ci_fast}')
        L.append(f'    bne s3, t4, .L_ws_tr_n{ci_fast}')
        L.append('    mv t1, a1')
        for r in range(1, ci_fast):
            L.append(f'    add {dst_ptrs[r]}, {dst_ptrs[r-1]}, s6')
        L.append('    srli t5, t3, 2')
        L.append(f'.L_ws_trc{ci_fast}_lp:')
        for u in range(4):
            for c in range(ci_fast):
                L.append(f'    lw t4, {(u*ci_fast+c)*4}(t1)')
                L.append(f'    sw t4, {u*4}({dst_ptrs[c]})')
        L.append(f'    addi t1, t1, {4*ci_fast*4}')
        for p in dst_ptrs:
            L.append(f'    addi {p}, {p}, 16')
        L.append('    addi t5, t5, -1')
        L.append(f'    bnez t5, .L_ws_trc{ci_fast}_lp')
        L.append('    j .L_ws_tr_done')
        L.append(f'.L_ws_tr_n{ci_fast}:')
    L.append('.L_ws_tr_gen:')
    L.append('    mv t0, s3')
    L.append('    andi t4, t3, 7')
    L.append('    bnez t4, .L_ws_tu4_c')
    L.append('    srli t6, t3, 3')
    L.append('.L_ws_tu8_c:')
    L.append('    mv t1, a1')
    L.append('    mv t5, t6')
    L.append('.L_ws_tu8_lp:')
    for u in range(8):
        L.append('    lw t4, 0(t1)')
        L.append(f'    sw t4, {u*4}(a0)')
        L.append('    add t1, t1, a2')
    L.append('    addi a0, a0, 32')
    L.append('    addi t5, t5, -1')
    L.append('    bnez t5, .L_ws_tu8_lp')
    L.append('    addi a1, a1, 4')
    L.append('    addi t0, t0, -1')
    L.append('    bnez t0, .L_ws_tu8_c')
    L.append('    j .L_ws_tr_done')

    L.append('.L_ws_tu4_c:')
    L.append('    mv t1, a1')
    L.append('    srli t5, t3, 2')
    L.append('    beqz t5, .L_ws_tu_t')
    L.append('.L_ws_tu4_lp:')
    for u in range(4):
        L.append('    lw t4, 0(t1)')
        L.append(f'    sw t4, {u*4}(a0)')
        L.append('    add t1, t1, a2')
    L.append('    addi a0, a0, 16')
    L.append('    addi t5, t5, -1')
    L.append('    bnez t5, .L_ws_tu4_lp')
    L.append('.L_ws_tu_t:')
    L.append('    andi t5, t3, 3')
    L.append('    beqz t5, .L_ws_tu_n')
    L.append('.L_ws_tu1_lp:')
    L.append('    lw t4, 0(t1)')
    L.append('    sw t4, 0(a0)')
    L.append('    add t1, t1, a2')
    L.append('    addi a0, a0, 4')
    L.append('    addi t5, t5, -1')
    L.append('    bnez t5, .L_ws_tu1_lp')
    L.append('.L_ws_tu_n:')
    L.append('    addi a1, a1, 4')
    L.append('    addi t0, t0, -1')
    L.append('    bnez t0, .L_ws_tu4_c')

    L.append('.L_ws_tr_done:')
    L.append('    sw zero, 48(s10)')
    L.append('    lw t0, 44(s10)')
    L.append('    sw t0, 52(s10)')
    L.append('    lw t0, 28(s11)')
    L.append('    sw t0, 60(s10)')

    # ---------------- OC Pair Loop (NR = 2) ----------------
    L.append('.L_ws_oc2_lp:')
    L.append('    lw t0, 48(s10)')
    L.append('    sub t1, s4, t0')
    L.append('    li t2, 2')
    L.append('    blt t1, t2, .L_ws_oc1_chk')

    L.append('    addi t0, s1, -2')
    L.append('    srli s7, t0, 1')
    L.append('    andi s8, t0, 1')

    L.append('    lw t0, 52(s10)')
    L.append('    add t1, t0, s6')
    L.append('    sw t1, 56(s10)')
    L.append('    lw t2, 60(s10)')
    L.append('    lw t3, 20(s10)')
    L.append('    add t4, t2, t3')
    L.append('    sw t4, 64(s10)')

    L.append('    mv a0, t0')
    L.append('    beqz s8, .L_ws_nr2_cinit')
    L.append('    slli t1, s7, 1')
    L.append('    addi t1, t1, 1')
    L.append('    mul t1, t1, s5')
    L.append('    lw t0, 52(s10)')
    L.append('    add a0, t0, t1')
    L.append('    mv a1, s2')
    L.append('    jal ra, .L_ws_zero_row')
    L.append('    lw t0, 56(s10)')
    L.append('    add a0, t0, t1')
    L.append('    mv a1, s2')
    L.append('    jal ra, .L_ws_zero_row')

    L.append('.L_ws_nr2_cinit:')
    L.append('    lw t0, 8(s10)')
    L.append('    sw t0, 72(s10)')
    L.append('    lw t0, 60(s10)')
    L.append('    sw t0, 76(s10)')
    L.append('    lw t0, 64(s10)')
    L.append('    sw t0, 80(s10)')
    L.append('    sw zero, 68(s10)')
    L.append('    sw s3, 84(s10)')

    L.append('.L_ws_nr2_clp:')
    L.append('    lw t0, 76(s10)')
    L.append('    lw t1, 80(s10)')
    for i in range(9):
        L.append(f'    flw f{i}, {i*4}(t0)')
        L.append(f'    flw f{9+i}, {i*4}(t1)')

    L.append('    lw a0, 72(s10)')
    L.append('    lw a4, 52(s10)')
    L.append('    lw a6, 56(s10)')
    L.append('    lw t0, 68(s10)')
    L.append('    bnez t0, .L_ws_nr2_tcn')
    L.append('    jal ra, .L_ws_nr2_top_c0')
    L.append('    j .L_ws_nr2_doint2')
    L.append('.L_ws_nr2_tcn:')
    L.append('    jal ra, .L_ws_nr2_top_cn')
    L.append('.L_ws_nr2_doint2:')

    L.append('    lw a0, 72(s10)')
    L.append('    lw a4, 52(s10)')
    L.append('    add a4, a4, s5')
    L.append('    lw a6, 56(s10)')
    L.append('    add a6, a6, s5')
    L.append('    beqz s7, .L_ws_nr2_chk1')
    L.append('    lw t0, 68(s10)')
    L.append('    bnez t0, .L_ws_nr2_i2cn')
    L.append('    jal ra, .L_ws_nr2_int2_c0')
    L.append('    j .L_ws_nr2_chk1')
    L.append('.L_ws_nr2_i2cn:')
    L.append('    jal ra, .L_ws_nr2_int2_cn')
    L.append('.L_ws_nr2_chk1:')
    L.append('    beqz s8, .L_ws_nr2_dobot')
    L.append('    slli t0, s7, 1')
    L.append('    mul t0, t0, s5')
    L.append('    lw a0, 72(s10)')
    L.append('    add a0, a0, t0')
    L.append('    add t0, t0, s5')
    L.append('    lw a4, 52(s10)')
    L.append('    add a4, a4, t0')
    L.append('    lw a6, 56(s10)')
    L.append('    add a6, a6, t0')
    L.append('    jal ra, .L_ws_nr2_int1')
    L.append('.L_ws_nr2_dobot:')
    L.append('    slli t0, s5, 1')
    L.append('    sub t0, s6, t0')
    L.append('    lw a0, 72(s10)')
    L.append('    add a0, a0, t0')
    L.append('    add t0, t0, s5')
    L.append('    lw a4, 52(s10)')
    L.append('    add a4, a4, t0')
    L.append('    lw a6, 56(s10)')
    L.append('    add a6, a6, t0')
    L.append('    lw t0, 68(s10)')
    L.append('    bnez t0, .L_ws_nr2_bcn')
    L.append('    jal ra, .L_ws_nr2_bot_c0')
    L.append('    j .L_ws_nr2_cadv')
    L.append('.L_ws_nr2_bcn:')
    L.append('    jal ra, .L_ws_nr2_bot_cn')
    L.append('.L_ws_nr2_cadv:')

    L.append('    lw t0, 72(s10)');  L.append('    add t0, t0, s6');  L.append('    sw t0, 72(s10)')
    L.append('    lw t0, 76(s10)');  L.append('    addi t0, t0, 36'); L.append('    sw t0, 76(s10)')
    L.append('    lw t0, 80(s10)');  L.append('    addi t0, t0, 36'); L.append('    sw t0, 80(s10)')
    L.append('    lw t0, 68(s10)');  L.append('    addi t0, t0, 1');  L.append('    sw t0, 68(s10)')
    L.append('    lw t1, 84(s10)');  L.append('    addi t1, t1, -1'); L.append('    sw t1, 84(s10)')
    L.append('    bnez t1, .L_ws_nr2_clp')

    L.append('    lw t0, 48(s10)');  L.append('    addi t0, t0, 2');  L.append('    sw t0, 48(s10)')
    L.append('    lw t0, 52(s10)');  L.append('    slli t1, s6, 1');  L.append('    add t0, t0, t1'); L.append('    sw t0, 52(s10)')
    L.append('    lw t0, 60(s10)');  L.append('    lw t1, 20(s10)');  L.append('    slli t1, t1, 1'); L.append('    add t0, t0, t1'); L.append('    sw t0, 60(s10)')
    L.append('    j .L_ws_oc2_lp')

    # ---------------- Odd Cout Tail (NR = 1, NH = 3) ----------------
    L.append('.L_ws_oc1_chk:')
    L.append('    beqz t1, .L_ws_bnext')
    L.append('    addi t0, s1, -2')
    L.append('    li t1, 3')
    L.append('    div s7, t0, t1')
    L.append('    rem s8, t0, t1')

    L.append('    lw a0, 52(s10)')
    L.append('    mv a1, s2')
    L.append('    jal ra, .L_ws_zero_row')
    L.append('    sub t1, s6, s5')
    L.append('    lw t0, 52(s10)')
    L.append('    add a0, t0, t1')
    L.append('    mv a1, s2')
    L.append('    jal ra, .L_ws_zero_row')
    L.append('    beqz s8, .L_ws_nr1_cinit')
    L.append('    slli t1, s7, 1')
    L.append('    add t1, t1, s7')
    L.append('    addi t1, t1, 1')
    L.append('    mul t1, t1, s5')
    L.append('    lw t0, 52(s10)')
    L.append('    add a0, t0, t1')
    L.append('    mul a1, s8, s2')
    L.append('    jal ra, .L_ws_zero_row')

    L.append('.L_ws_nr1_cinit:')
    L.append('    lw t0, 8(s10)');  L.append('    sw t0, 72(s10)')
    L.append('    lw t0, 60(s10)'); L.append('    sw t0, 76(s10)')
    L.append('    sw zero, 68(s10)')
    L.append('    sw s3, 84(s10)')

    L.append('.L_ws_nr1_clp:')
    L.append('    lw t0, 76(s10)')
    for i in range(9):
        L.append(f'    flw f{i}, {i*4}(t0)')
    L.append('    lw a0, 72(s10)')
    L.append('    lw a5, 52(s10)')
    L.append('    jal ra, .L_ws_nr1_top')

    L.append('    lw a0, 72(s10)')
    L.append('    lw a5, 52(s10)')
    L.append('    add a5, a5, s5')
    L.append('    beqz s7, .L_ws_nr1_chk1')
    L.append('    lw t0, 68(s10)')
    L.append('    bnez t0, .L_ws_nr1_i3cn')
    L.append('    jal ra, .L_ws_nr1_int3_c0')
    L.append('    j .L_ws_nr1_chk1')
    L.append('.L_ws_nr1_i3cn:')
    L.append('    jal ra, .L_ws_nr1_int3_cn')
    L.append('.L_ws_nr1_chk1:')
    L.append('    beqz s8, .L_ws_nr1_dobot')
    L.append('    slli t0, s7, 1')
    L.append('    add t0, t0, s7')
    L.append('    mul t0, t0, s5')
    L.append('    lw a0, 72(s10)')
    L.append('    add a0, a0, t0')
    L.append('    add t0, t0, s5')
    L.append('    lw a5, 52(s10)')
    L.append('    add a5, a5, t0')
    L.append('    jal ra, .L_ws_nr1_int1')
    L.append('    li t0, 2')
    L.append('    blt s8, t0, .L_ws_nr1_dobot')
    L.append('    slli t0, s7, 1')
    L.append('    add t0, t0, s7')
    L.append('    addi t0, t0, 1')
    L.append('    mul t0, t0, s5')
    L.append('    lw a0, 72(s10)')
    L.append('    add a0, a0, t0')
    L.append('    add t0, t0, s5')
    L.append('    lw a5, 52(s10)')
    L.append('    add a5, a5, t0')
    L.append('    jal ra, .L_ws_nr1_int1')
    L.append('.L_ws_nr1_dobot:')
    L.append('    slli t0, s5, 1')
    L.append('    sub t0, s6, t0')
    L.append('    lw a0, 72(s10)')
    L.append('    add a0, a0, t0')
    L.append('    add t0, t0, s5')
    L.append('    lw a5, 52(s10)')
    L.append('    add a5, a5, t0')
    L.append('    jal ra, .L_ws_nr1_bot')

    L.append('    lw t0, 72(s10)'); L.append('    add t0, t0, s6');  L.append('    sw t0, 72(s10)')
    L.append('    lw t0, 76(s10)'); L.append('    addi t0, t0, 36'); L.append('    sw t0, 76(s10)')
    L.append('    lw t0, 68(s10)'); L.append('    addi t0, t0, 1');  L.append('    sw t0, 68(s10)')
    L.append('    lw t1, 84(s10)'); L.append('    addi t1, t1, -1'); L.append('    sw t1, 84(s10)')
    L.append('    bnez t1, .L_ws_nr1_clp')

    L.append('.L_ws_bnext:')
    L.append('    lw t0, 40(s10)'); L.append('    lw t1, 28(s10)'); L.append('    add t0, t0, t1'); L.append('    sw t0, 40(s10)')
    L.append('    lw t0, 44(s10)'); L.append('    lw t1, 32(s10)'); L.append('    add t0, t0, t1'); L.append('    sw t0, 44(s10)')
    L.append('    lw t0, 36(s10)'); L.append('    addi t0, t0, -1'); L.append('    sw t0, 36(s10)')
    L.append('    beqz t0, .L_ws_done')
    L.append('    j .L_ws_b')

    L.append('.L_ws_done:')
    L.append('    lw t0, 4(s10)')
    L.append('    add sp, sp, t0')
    L.append('    lw ra, 0(s10)')
    L.append('    addi sp, sp, 96')
    L.append('    ret')
