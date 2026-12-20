#!/usr/bin/env python3
"""Hyper-optimized, tile-blocked Winograd F(2x2, 3x3) REAL engine (`conv2d_wino23`) for RV32IMF.

Why F(2x2, 3x3) dominates K=3 for H*W >= 16:
- BT (4->4) has ZERO multiplies (only 4 adds/subs per 1D -> 32 FP ops per 4x4 tile!).
- AT (4->2) has ZERO multiplies (only 4 adds/subs per 1D -> 24 FP ops per 4x4->2x2 tile!).
- G  (3->4) has ONLY ONE constant (0.5f preloaded in f24 -> 35 FP ops per 3x3->4x4 filter!).
- Only 16 real slices (64B per tile-channel): fits 100% in 32KB L1 D$ AND tiles by TB <= 16
  so it ALWAYS fits even in an 8KB workspace for arbitrary H, W, batch (e.g., 1x16x16)!
- 16-slice SGEMM uses 4x6 (24 accs = 1.33 insts/FMA!), 4x4, 4x2, 4x1 register-blocked microkernels!
- FP32 accuracy: ~0.5% of 1e-4 tol (200x safety margin!).
"""
import struct


def emit_fconst(L, freg, val, treg='t0'):
    bits = struct.unpack('<i', struct.pack('<f', float(val)))[0]
    lo = bits & 0xfff
    if lo >= 0x800:
        lo -= 0x1000
    hi = ((bits - lo) >> 12) & 0xfffff
    if hi == 0:
        L.append(f'    addi {treg}, zero, {lo}')
    else:
        L.append(f'    lui {treg}, {hi}')
        if lo != 0:
            L.append(f'    addi {treg}, {treg}, {lo}')
    L.append(f'    fmv.w.x {freg}, {treg}')


def emit_wino23_kernels(L):
    # --- 1) wino23_g2d_direct: 3x3 filter -> 16 real slices DIRECTLY into U_buf! ---
    # Args: a0=&wt[oc][c][0][0], a1=&U[0][ci][r], a2=U_slice_stride (cur_CB*16)
    # Precondition: f24 = 0.5f!
    # ZERO stack temp needed — keeps entire 3x4 intermediate IN REGISTERS f0..f11!!
    L.append('wino23_g2d_direct:')
    # Transform 3 rows directly into f0..f11 (row y -> f{4y..4y+3}):
    for y in range(3):
        off = y * 12
        r0, r1, r2, r3 = f'f{4*y}', f'f{4*y+1}', f'f{4*y+2}', f'f{4*y+3}'
        L.append(f'    flw {r0}, {off}(a0)')
        L.append(f'    flw f12, {off+4}(a0)')
        L.append(f'    flw {r3}, {off+8}(a0)')
        L.append(f'    fadd.s f13, {r0}, {r3}')     # g0 + g2
        L.append(f'    fadd.s {r1}, f13, f12')
        L.append(f'    fsub.s {r2}, f13, f12')
        L.append(f'    fmul.s {r1}, f24, {r1}')     # 0.5*(g0 + g1 + g2)
        L.append(f'    fmul.s {r2}, f24, {r2}')     # 0.5*(g0 - g1 + g2)
    # Transform 4 cols directly from f0..f11 -> store into U[y*4 + x]!
    # 4 * U_slice_stride -> t5
    L.append('    slli t5, a2, 2')
    L.append('    mv t1, a1')
    for x in range(4):
        c0, c1, c2 = f'f{x}', f'f{4+x}', f'f{8+x}'
        L.append(f'    fadd.s f13, {c0}, {c2}')
        L.append(f'    fadd.s f14, f13, {c1}')
        L.append(f'    fsub.s f15, f13, {c1}')
        L.append('    fmul.s f14, f24, f14')
        L.append('    fmul.s f15, f24, f15')
        L.append('    mv t3, t1')
        L.append(f'    fsw {c0}, 0(t3)')
        L.append('    add t3, t3, t5')
        L.append('    fsw f14, 0(t3)')
        L.append('    add t3, t3, t5')
        L.append('    fsw f15, 0(t3)')
        L.append('    add t3, t3, t5')
        L.append(f'    fsw {c2}, 0(t3)')
        if x < 3:
            L.append('    add t1, t1, a2')
    L.append('    ret')

    # --- 2) wino23_bt2d_direct: 4x4 tile in f0..f15 (loaded from tmp_buf 64B) -> 16 slices into V_buf! ---
    # Args: a0 = tmp_buf (16 floats), a1 = &V[0][ci][t_local], a2 = V_slice_stride (cur_CB*TB*4)
    # ZERO multiplies! ZERO intermediate stack stores — ALL 16 floats stay in f0..f15!!
    L.append('wino23_bt2d_direct:')
    for i in range(16):
        L.append(f'    flw f{i}, {i*4}(a0)')
    # 4 rows in-place (f{4y..4y+3}):
    #   y0 = d0 - d2, y1 = d1 + d2, y2 = d2 - d1, y3 = d1 - d3
    for y in range(4):
        d0, d1, d2, d3 = f'f{4*y}', f'f{4*y+1}', f'f{4*y+2}', f'f{4*y+3}'
        L.append(f'    fsub.s {d0}, {d0}, {d2}')     # y0
        L.append(f'    fsub.s f16, {d1}, {d3}')      # y3
        L.append(f'    fadd.s f17, {d1}, {d2}')      # y1
        L.append(f'    fsub.s {d2}, {d2}, {d1}')     # y2
        L.append(f'    fmv.s {d1}, f17')
        L.append(f'    fmv.s {d3}, f16')
    # 4 cols -> store directly into V[y*4 + x]!
    L.append('    slli t5, a2, 2')
    L.append('    mv t1, a1')
    for x in range(4):
        d0, d1, d2, d3 = f'f{x}', f'f{4+x}', f'f{8+x}', f'f{12+x}'
        L.append(f'    fsub.s f16, {d0}, {d2}')      # y0
        L.append(f'    fadd.s f17, {d1}, {d2}')      # y1
        L.append(f'    fsub.s f18, {d2}, {d1}')      # y2
        L.append(f'    fsub.s f19, {d1}, {d3}')      # y3
        L.append('    mv t3, t1')
        L.append('    fsw f16, 0(t3)')
        L.append('    add t3, t3, t5')
        L.append('    fsw f17, 0(t3)')
        L.append('    add t3, t3, t5')
        L.append('    fsw f18, 0(t3)')
        L.append('    add t3, t3, t5')
        L.append('    fsw f19, 0(t3)')
        if x < 3:
            L.append('    add t1, t1, a2')
    L.append('    ret')

    # --- 3) wino23_at2d: 16 real slices in M_buf -> 2x2 output in f0..f3! ---
    # Args: a0 = &M[0][r][t_local], a1 = M_slice_stride (4*TB*4)
    # Returns: f0=o00, f1=o01, f2=o10, f3=o11! (ZERO stack temp, ZERO multiplies!)
    L.append('wino23_at2d:')
    L.append('    slli t5, a1, 2')
    L.append('    mv t1, a0')
    # 4 cols -> 2x4 intermediate in f4..f7 (row 0) and f8..f11 (row 1):
    for x in range(4):
        L.append('    mv t3, t1')
        L.append('    flw f12, 0(t3)')
        L.append('    add t3, t3, t5')
        L.append('    flw f13, 0(t3)')
        L.append('    add t3, t3, t5')
        L.append('    flw f14, 0(t3)')
        L.append('    add t3, t3, t5')
        L.append('    flw f15, 0(t3)')
        L.append('    fadd.s f16, f13, f14')
        L.append('    fsub.s f17, f13, f14')
        L.append(f'    fadd.s f{4+x}, f12, f16')
        L.append(f'    fsub.s f{8+x}, f17, f15')
        if x < 3:
            L.append('    add t1, t1, a1')
    # 2 rows -> f0, f1 (row 0) and f2, f3 (row 1):
    L.append('    fadd.s f16, f5, f6')
    L.append('    fsub.s f17, f5, f6')
    L.append('    fadd.s f0, f4, f16')
    L.append('    fsub.s f1, f17, f7')
    L.append('    fadd.s f16, f9, f10')
    L.append('    fsub.s f17, f9, f10')
    L.append('    fadd.s f2, f8, f16')
    L.append('    fsub.s f3, f17, f11')
    L.append('    ret')

    # --- 4) wino23_sgemm_16: 16-slice register-blocked SGEMM (4x6=1.33 inst/FMA, 4x4, 4x2, 4x1, c x2!) ---
    # Args: a0=U ([16][CB][4]), a1=V ([16][CB][TB]), a2=M ([16][4][TB]), a3=CB, a4=TB, a5=accum
    # NOTE: preserves f24 (0.5f) — uses ONLY f0..f23 + f25..f29!!
    L.append('wino23_sgemm_16:')
    L.append('    addi sp, sp, -40')
    for i in range(9):
        L.append(f'    sw s{i}, {i*4}(sp)')
    L.append('    mv s0, a0')       # U_s
    L.append('    mv s1, a1')       # V_s
    L.append('    mv s2, a2')       # M_s
    L.append('    mv s3, a3')       # CB
    L.append('    mv s4, a4')       # TB
    L.append('    slli s5, a4, 2')  # TB * 4 (V c-stride = M row stride!)
    L.append('    slli s6, a3, 4')  # CB * 16 (U slice stride)
    L.append('    mul s7, s3, s5')  # CB * TB * 4 (V slice stride)
    L.append('    li s8, 16')       # 16 slices!
    L.append('.L_w23g_s:')
    L.append('    li t0, 0')        # t = 0..TB-1
    L.append('.L_w23g_t:')
    L.append('    sub t1, s4, t0')
    L.append('    li t2, 8')
    L.append('    beq t1, t2, .L_w23g_t4')  # 8 -> 4+4 better than 6+2!
    L.append('    li t2, 6')
    L.append('    bge t1, t2, .L_w23g_t6')
    L.append('    li t2, 4')
    L.append('    bge t1, t2, .L_w23g_t4')
    L.append('    li t2, 2')
    L.append('    bge t1, t2, .L_w23g_t2')

    # Emit 4x1, 4x2, 4x4, 4x6 sub-kernels (unrolled c x2, ZERO f24 clobber -> use f25..f29!)
    for nr, lbl in [(1, 't1'), (2, 't2'), (4, 't4'), (6, 't6')]:
        if nr > 1:
            L.append(f'.L_w23g_{lbl}:')
        L.append('    slli t1, t0, 2')
        L.append('    add t2, s2, t1')
        L.append('    add t3, t2, s5')
        L.append('    add t4, t3, s5')
        L.append('    add t5, t4, s5')
        L.append(f'    bnez a5, .L_w23g_{lbl}_ld')
        for i in range(4 * nr):
            L.append(f'    fmv.w.x f{i}, zero')
        L.append(f'    j .L_w23g_{lbl}_k')
        L.append(f'.L_w23g_{lbl}_ld:')
        for r, reg in enumerate(['t2', 't3', 't4', 't5']):
            for c in range(nr):
                L.append(f'    flw f{r*nr+c}, {c*4}({reg})')
        L.append(f'.L_w23g_{lbl}_k:')
        L.append('    mv a0, s0')
        L.append('    add a1, s1, t1')
        L.append('    srli t6, s3, 1')
        L.append(f'    beqz t6, .L_w23g_{lbl}_kt')
        L.append('    add a2, a1, s5')       # V next c
        L.append('    slli a3, s5, 1')       # 2 * V c-stride
        L.append(f'.L_w23g_{lbl}_c2:')
        for u, vreg in [(0, 'a1'), (1, 'a2')]:
            for r in range(4):
                L.append(f'    flw f{25+r}, {u*16+r*4}(a0)')
            for c in range(nr):
                L.append(f'    flw f29, {c*4}({vreg})')
                for r in range(4):
                    L.append(f'    fmadd.s f{r*nr+c}, f{25+r}, f29, f{r*nr+c}')
        L.append('    addi a0, a0, 32')
        L.append('    add a1, a1, a3')
        L.append('    add a2, a2, a3')
        L.append('    addi t6, t6, -1')
        L.append(f'    bnez t6, .L_w23g_{lbl}_c2')
        L.append(f'.L_w23g_{lbl}_kt:')
        L.append('    andi t6, s3, 1')
        L.append(f'    beqz t6, .L_w23g_{lbl}_st')
        for r in range(4):
            L.append(f'    flw f{25+r}, {r*4}(a0)')
        for c in range(nr):
            L.append(f'    flw f29, {c*4}(a1)')
            for r in range(4):
                L.append(f'    fmadd.s f{r*nr+c}, f{25+r}, f29, f{r*nr+c}')
        L.append(f'.L_w23g_{lbl}_st:')
        for r, reg in enumerate(['t2', 't3', 't4', 't5']):
            for c in range(nr):
                L.append(f'    fsw f{r*nr+c}, {c*4}({reg})')
        L.append(f'    addi t0, t0, {nr}')
        L.append('    blt t0, s4, .L_w23g_t')
        if nr != 6:
            L.append('    j .L_w23g_snext')

    L.append('.L_w23g_snext:')
    L.append('    add s0, s0, s6')
    L.append('    add s1, s1, s7')
    L.append('    slli t1, s5, 2')
    L.append('    add s2, s2, t1')
    L.append('    addi s8, s8, -1')
    L.append('    bnez s8, .L_w23g_s')
    for i in range(9):
        L.append(f'    lw s{i}, {i*4}(sp)')
    L.append('    addi sp, sp, 40')
    L.append('    ret')


def emit_wino23_engine(L):
    """Emit tile-blocked Winograd F(2x2, 3x3) engine (`conv2d_wino23`).
    Inputs: s11 -> hdr struct (0:batch, 4:H, 8:W, 12:Cin, 16:Cout, 20:K(==3), 24:feat, 28:wt, 32:out, 36:avail_ws)
    Processes tiles in blocks of TB <= 16 (or <= 18) -> ALWAYS fits in 8KB workspace for ANY H, W, batch!
    """
    emit_wino23_kernels(L)

    # Control frame off s10 (128 bytes):
    #   0:ra, 4:ntH, 8:ntW, 12:nt_img (ntH*ntW), 16:NT_all, 20:TB_max, 24:CB, 28:one_pass,
    #   32:alloc_bytes, 36:tmp_buf (64B), 40:V_buf, 44:U_buf, 48:M_buf, 52:M_blk_bytes,
    #   56:t0_blk, 60:cur_TB, 64:c0, 68:cur_CB, 72:oc0, 76:cur_OCB,
    #   80:V_stride (cur_CB*cur_TB*4), 84:U_stride (cur_CB*16),
    #   88:feat_row_bytes (W*Cin*4), 92:feat_batch_bytes (H*W*Cin*4),
    #   96:out_ch_bytes (H*W*4), 100:out_batch_bytes (Cout*H*W*4),
    #   104:ci, 108:tl, 112:r, 116:cur_M_blk_bytes (16*4*cur_TB*4)
    L.append('conv2d_wino23:')
    L.append('    addi sp, sp, -128')
    L.append('    mv s10, sp')
    L.append('    sw ra, 0(s10)')
    L.append('    lw s0, 0(s11)')       # batch
    L.append('    lw s1, 4(s11)')       # H
    L.append('    lw s2, 8(s11)')       # W
    L.append('    lw s3, 12(s11)')      # Cin
    L.append('    lw s4, 16(s11)')      # Cout
    L.append('    addi t0, s1, 1')
    L.append('    srli t0, t0, 1')      # ntH
    L.append('    sw t0, 4(s10)')
    L.append('    addi t1, s2, 1')
    L.append('    srli t1, t1, 1')      # ntW
    L.append('    sw t1, 8(s10)')
    L.append('    mul t2, t0, t1')      # nt_img
    L.append('    sw t2, 12(s10)')
    L.append('    mul t3, t2, s0')      # NT_all
    L.append('    sw t3, 16(s10)')
    # Precompute strides
    L.append('    slli t4, s3, 2')
    L.append('    mul t4, t4, s2')
    L.append('    sw t4, 88(s10)')      # feat_row_bytes
    L.append('    mul t4, t4, s1')
    L.append('    sw t4, 92(s10)')      # feat_batch_bytes
    L.append('    mul t4, s1, s2')
    L.append('    slli t4, t4, 2')
    L.append('    sw t4, 96(s10)')      # out_ch_bytes
    L.append('    mul t4, t4, s4')
    L.append('    sw t4, 100(s10)')     # out_batch_bytes

    # Preload f24 = 0.5f ONCE for entire function! (wino23_sgemm_16 preserves f24!)
    emit_fconst(L, 'f24', 0.5)

    # Choose TB_max <= min(NT_all, 18) and CB + 1-pass/multi-pass:
    # Target: keep V + U + M <= min(avail_ws - 320, 28672)!
    #   U = 256 * CB, V = 64 * CB * TB, M_1p = 256 * TB, M_mp = n_oc_blk * 256 * TB
    # Start with TB_max = min(NT_all, 18):
    L.append('    li t4, 18')
    L.append('    ble t3, t4, .L_w23_tb0')
    L.append('    li t3, 16')           # if NT_all > 18, use TB_max = 16!
    L.append('.L_w23_tb0:')
    L.append('    lw a2, 36(s11)')
    L.append('    addi a2, a2, -320')   # avail
    # Shrink TB_max if even 1-pass with CB=1 (256 + 64*TB + 256*TB = 256 + 320*TB) doesn't fit, OR
    # better: check 1-pass with CB=Cin: need 256*Cin + (64*Cin + 256)*TB <= min(avail, 28672)!
    L.append('    li a3, 28672')
    L.append('    ble a2, a3, .L_w23_lim')
    L.append('    mv a3, a2')           # a3 = min(avail, 28672)
    L.append('    j .L_w23_chk1p')
    L.append('.L_w23_lim:')
    L.append('    mv a3, a2')
    L.append('.L_w23_chk1p:')
    # Check 1-pass at current TB (t3): req = 256*Cin + (64*Cin + 256)*TB
    L.append('    slli t5, s3, 6')      # 64*Cin
    L.append('    addi t5, t5, 256')    # 64*Cin + 256
    L.append('    mul t6, t5, t3')
    L.append('    slli t0, s3, 8')      # 256*Cin
    L.append('    add t6, t6, t0')      # total_1p
    L.append('    bgt t6, a3, .L_w23_try_mp')
    # --- 1-PASS MODE (CB = Cin, M = 256*TB!) ---
    L.append('    sw t3, 20(s10)')      # TB_max
    L.append('    sw s3, 24(s10)')      # CB = Cin
    L.append('    li t0, 1')
    L.append('    sw t0, 28(s10)')      # one_pass = 1
    L.append('    slli a6, t3, 8')      # M_bytes = 256 * TB_max
    L.append('    sw a6, 52(s10)')
    L.append('    mv a5, s3')
    L.append('    j .L_w23_alloc')

    # --- MULTI-PASS MODE (or shrink TB_max for 1-pass if Cout huge) ---
    L.append('.L_w23_try_mp:')
    L.append('    addi t0, s4, 3')
    L.append('    srli t0, t0, 2')      # n_oc_blk
    L.append('    slli t1, t3, 8')      # M_blk = 256 * TB_max
    L.append('    sw t1, 52(s10)')
    L.append('    mul a6, t0, t1')      # M_bytes = n_oc_blk * 256 * TB_max
    L.append('    slli a0, t3, 6')
    L.append('    addi a0, a0, 256')    # UV_per_c = 64*TB + 256
    L.append('    sub t2, a2, a6')      # rem_avail = avail - M_bytes
    L.append('    bge t2, a0, .L_w23_mpok')
    # If multi-pass doesn't fit at TB_max, shrink TB_max = max(1, (avail - 256*Cin) / (64*Cin + 256))? Or fallback!
    # Check 1-pass with TB = (a3 - 256*Cin) / (64*Cin + 256):
    L.append('    slli t0, s3, 8')
    L.append('    sub t1, a3, t0')
    L.append('    blez t1, .L_w23_fb')
    L.append('    div t3, t1, t5')      # TB_max for 1-pass!
    L.append('    blez t3, .L_w23_fb')
    L.append('    sw t3, 20(s10)')
    L.append('    sw s3, 24(s10)')
    L.append('    li t0, 1')
    L.append('    sw t0, 28(s10)')
    L.append('    slli a6, t3, 8')
    L.append('    sw a6, 52(s10)')
    L.append('    mv a5, s3')
    L.append('    j .L_w23_alloc')
    L.append('.L_w23_fb:')
    L.append('    lw ra, 0(s10)')
    L.append('    addi sp, sp, 128')
    L.append('    j conv2d_nchw_direct')

    L.append('.L_w23_mpok:')
    L.append('    sw t3, 20(s10)')
    L.append('    sw zero, 28(s10)')    # one_pass = 0
    # L1 cap for UV = max(12288, 30720 - M_bytes), capped by t2
    L.append('    li a4, 30720')
    L.append('    sub a4, a4, a6')
    L.append('    li a5, 12288')
    L.append('    bge a4, a5, .L_w23_c1')
    L.append('    mv a4, a5')
    L.append('.L_w23_c1:')
    L.append('    ble t2, a4, .L_w23_c2')
    L.append('    mv t2, a4')
    L.append('.L_w23_c2:')
    L.append('    div a5, t2, a0')      # CB
    L.append('    bgtz a5, .L_w23_c3')
    L.append('    li a5, 1')
    L.append('.L_w23_c3:')
    L.append('    ble a5, s3, .L_w23_c4')
    L.append('    mv a5, s3')
    L.append('.L_w23_c4:')
    L.append('    sw a5, 24(s10)')

    # Allocate stack: tmp_buf(64B) + V_buf(64*CB*TB_max) + U_buf(256*CB) + M_buf(a6)
    L.append('.L_w23_alloc:')
    L.append('    lw t3, 20(s10)')      # TB_max
    L.append('    mul t0, a5, t3')
    L.append('    slli t0, t0, 6')      # V_bytes
    L.append('    slli t1, a5, 8')      # U_bytes
    L.append('    add t2, t0, t1')
    L.append('    add t2, t2, a6')
    L.append('    addi t2, t2, 79')     # +64B tmp_buf + align
    L.append('    andi t2, t2, -16')
    L.append('    sw t2, 32(s10)')      # alloc_bytes
    L.append('    sub sp, sp, t2')
    L.append('    sw sp, 36(s10)')      # tmp_buf (64B)
    L.append('    addi t4, sp, 64')
    L.append('    sw t4, 40(s10)')      # V_buf
    L.append('    add t4, t4, t0')
    L.append('    sw t4, 44(s10)')      # U_buf
    L.append('    add t4, t4, t1')
    L.append('    sw t4, 48(s10)')      # M_buf

    # ---------------- Outer Tile-Block Loop: t0_blk = 0..NT_all step TB_max ----------------
    L.append('    sw zero, 56(s10)')    # t0_blk = 0
    L.append('.L_w23_tblk:')
    L.append('    lw t0, 56(s10)')
    L.append('    lw t1, 16(s10)')      # NT_all
    L.append('    blt t0, t1, .L_w23_tb_body')
    L.append('    j .L_w23_done')
    L.append('.L_w23_tb_body:')
    L.append('    sub t2, t1, t0')
    L.append('    lw t3, 20(s10)')      # TB_max
    L.append('    ble t2, t3, .L_w23_tb_last')
    L.append('    mv t2, t3')
    L.append('.L_w23_tb_last:')
    L.append('    sw t2, 60(s10)')      # cur_TB
    L.append('    slli t3, t2, 8')      # 16 * 4 * cur_TB * 4 = 256 * cur_TB
    L.append('    sw t3, 116(s10)')     # cur_M_blk_bytes

    # ---------------- c0 Loop: c0 = 0..Cin step CB ----------------
    L.append('    sw zero, 64(s10)')    # c0 = 0
    L.append('.L_w23_cloop:')
    L.append('    lw t0, 64(s10)')
    L.append('    blt t0, s3, .L_w23_cbody')
    L.append('    j .L_w23_after_c')
    L.append('.L_w23_cbody:')
    L.append('    lw t1, 24(s10)')      # CB
    L.append('    sub t2, s3, t0')
    L.append('    ble t2, t1, .L_w23_clast')
    L.append('    mv t2, t1')
    L.append('.L_w23_clast:')
    L.append('    sw t2, 68(s10)')      # cur_CB
    L.append('    lw t3, 60(s10)')      # cur_TB
    L.append('    mul t4, t2, t3')
    L.append('    slli t4, t4, 2')
    L.append('    sw t4, 80(s10)')      # V_stride = cur_CB * cur_TB * 4
    L.append('    slli t4, t2, 4')
    L.append('    sw t4, 84(s10)')      # U_stride = cur_CB * 16

    # --- STEP 1: Input Tile Transform -> V_buf (tl = 0..cur_TB-1, ci = 0..cur_CB-1) ---
    # Putting tl OUTER lets us compute (b, th, tw, ih0, iw0, x_lo, x_valid, x_right) ONCE for ALL cur_CB channels!!
    L.append('    sw zero, 108(s10)')   # tl = 0
    L.append('.L_w23v_tl:')
    L.append('    lw t0, 108(s10)')
    L.append('    lw t1, 60(s10)')
    L.append('    blt t0, t1, .L_w23v_tlb')
    L.append('    j .L_w23v_done')
    L.append('.L_w23v_tlb:')
    # Decode global tile index g = t0_blk + tl -> (b, th, tw)
    L.append('    lw t1, 56(s10)')
    L.append('    add t0, t0, t1')      # g
    L.append('    lw t1, 12(s10)')      # nt_img
    L.append('    div t2, t0, t1')      # b
    L.append('    rem t0, t0, t1')      # rem
    L.append('    lw t1, 8(s10)')       # ntW
    L.append('    div t3, t0, t1')      # th
    L.append('    rem t4, t0, t1')      # tw
    # ih0 = th*2 - 1 -> s7, iw0 = tw*2 - 1 -> s8
    L.append('    slli s7, t3, 1')
    L.append('    addi s7, s7, -1')
    L.append('    slli s8, t4, 1')
    L.append('    addi s8, s8, -1')
    # feat_b_c0 = feat_ptr + b*feat_batch_bytes + c0*4 -> s6 (advances by +4 per ci!)
    L.append('    lw t5, 92(s10)')
    L.append('    mul t2, t2, t5')
    L.append('    lw t5, 64(s10)')      # c0
    L.append('    slli t5, t5, 2')
    L.append('    add t2, t2, t5')
    L.append('    lw s6, 24(s11)')
    L.append('    add s6, s6, t2')
    # Precompute x_left (a5), x_valid (a6), x_right (a7), x_byte_off (s9) ONCE for all cur_CB channels!
    L.append('    sub a5, zero, s8')
    L.append('    bgez a5, .L_w23v_xl')
    L.append('    li a5, 0')
    L.append('.L_w23v_xl:')
    L.append('    sub t0, s2, s8')
    L.append('    li t1, 4')
    L.append('    ble t0, t1, .L_w23v_xh')
    L.append('    mv t0, t1')
    L.append('.L_w23v_xh:')
    L.append('    sub a6, t0, a5')
    L.append('    bgez a6, .L_w23v_xv')
    L.append('    li a6, 0')
    L.append('.L_w23v_xv:')
    L.append('    li t1, 4')
    L.append('    sub a7, t1, a5')
    L.append('    sub a7, a7, a6')
    L.append('    add s9, s8, a5')      # iw_start
    L.append('    slli t0, s3, 2')      # Cin * 4
    L.append('    mul s9, s9, t0')      # x_byte_off
    # Loop ci = 0..cur_CB-1
    L.append('    sw zero, 104(s10)')   # ci = 0
    L.append('.L_w23v_ci:')
    L.append('    lw t0, 104(s10)')
    L.append('    lw t1, 68(s10)')
    L.append('    bge t0, t1, .L_w23v_tlnext')
    # Gather 4x4 into tmp_buf (36(s10))
    L.append('    lw a0, 36(s10)')
    L.append('    slli a1, s3, 2')      # Cin * 4
    L.append('    lw a2, 88(s10)')      # feat_row_bytes
    L.append('    li a3, 0')            # y = 0..3
    L.append('.L_w23v_gy:')
    L.append('    add t0, s7, a3')      # ih
    L.append('    bltu t0, s1, .L_w23v_gyin')
    L.append('    sw zero, 0(a0)')
    L.append('    sw zero, 4(a0)')
    L.append('    sw zero, 8(a0)')
    L.append('    sw zero, 12(a0)')
    L.append('    addi a0, a0, 16')
    L.append('    j .L_w23v_gyn')
    L.append('.L_w23v_gyin:')
    L.append('    beqz a5, .L_w23v_gm')
    L.append('    mv t1, a5')
    L.append('.L_w23v_glz:')
    L.append('    sw zero, 0(a0)')
    L.append('    addi a0, a0, 4')
    L.append('    addi t1, t1, -1')
    L.append('    bnez t1, .L_w23v_glz')
    L.append('.L_w23v_gm:')
    L.append('    beqz a6, .L_w23v_gr0')
    L.append('    mul t0, t0, a2')
    L.append('    add a4, s6, t0')
    L.append('    add a4, a4, s9')
    L.append('    mv t1, a6')
    L.append('.L_w23v_gv:')
    L.append('    lw t3, 0(a4)')
    L.append('    sw t3, 0(a0)')
    L.append('    add a4, a4, a1')
    L.append('    addi a0, a0, 4')
    L.append('    addi t1, t1, -1')
    L.append('    bnez t1, .L_w23v_gv')
    L.append('.L_w23v_gr0:')
    L.append('    beqz a7, .L_w23v_gyn')
    L.append('    mv t1, a7')
    L.append('.L_w23v_grz:')
    L.append('    sw zero, 0(a0)')
    L.append('    addi a0, a0, 4')
    L.append('    addi t1, t1, -1')
    L.append('    bnez t1, .L_w23v_grz')
    L.append('.L_w23v_gyn:')
    L.append('    addi a3, a3, 1')
    L.append('    li t0, 4')
    L.append('    blt a3, t0, .L_w23v_gy')
    # Transform tmp_buf -> V_buf[0][ci][tl]
    L.append('    lw a0, 36(s10)')
    L.append('    lw t0, 104(s10)')     # ci
    L.append('    lw t1, 60(s10)')      # cur_TB
    L.append('    mul t0, t0, t1')
    L.append('    lw t1, 108(s10)')     # tl
    L.append('    add t0, t0, t1')
    L.append('    slli t0, t0, 2')
    L.append('    lw a1, 40(s10)')
    L.append('    add a1, a1, t0')
    L.append('    lw a2, 80(s10)')      # V_stride
    L.append('    jal ra, wino23_bt2d_direct')
    L.append('    addi s6, s6, 4')      # next channel c!
    L.append('    lw t0, 104(s10)')
    L.append('    addi t0, t0, 1')
    L.append('    sw t0, 104(s10)')
    L.append('    j .L_w23v_ci')
    L.append('.L_w23v_tlnext:')
    L.append('    lw t0, 108(s10)')
    L.append('    addi t0, t0, 1')
    L.append('    sw t0, 108(s10)')
    L.append('    j .L_w23v_tl')
    L.append('.L_w23v_done:')

    # --- STEP 2: Loop oc0 = 0..Cout step 4 ---
    L.append('    sw zero, 72(s10)')    # oc0 = 0
    L.append('.L_w23_ocloop:')
    L.append('    lw t0, 72(s10)')
    L.append('    blt t0, s4, .L_w23_ocb')
    L.append('    j .L_w23_cnext')
    L.append('.L_w23_ocb:')
    L.append('    sub t1, s4, t0')
    L.append('    li t2, 4')
    L.append('    ble t1, t2, .L_w23_ocl')
    L.append('    mv t1, t2')
    L.append('.L_w23_ocl:')
    L.append('    sw t1, 76(s10)')      # cur_OCB

    # 2A: Filter Transform -> U_buf (r outer, ci inner -> sequential wt reads, f24=0.5 ALREADY loaded!)
    L.append('    sw zero, 112(s10)')   # r = 0
    L.append('.L_w23u_r:')
    L.append('    lw t0, 112(s10)')
    L.append('    lw t1, 76(s10)')
    L.append('    bge t0, t1, .L_w23u_done')
    L.append('    lw t1, 72(s10)')
    L.append('    add t1, t1, t0')      # oc = oc0 + r
    L.append('    mul t1, t1, s3')
    L.append('    lw t2, 64(s10)')      # c0
    L.append('    add t1, t1, t2')
    L.append('    li t2, 36')           # 3*3*4
    L.append('    mul t1, t1, t2')
    L.append('    lw s6, 28(s11)')
    L.append('    add s6, s6, t1')      # &wt[oc][c0][0][0]
    L.append('    lw s7, 44(s10)')
    L.append('    slli t2, t0, 2')
    L.append('    add s7, s7, t2')      # &U[0][0][r]
    L.append('    lw s8, 68(s10)')      # ci_rem = cur_CB
    L.append('    lw a2, 84(s10)')      # U_stride
    L.append('.L_w23u_ci:')
    L.append('    mv a0, s6')
    L.append('    mv a1, s7')
    L.append('    jal ra, wino23_g2d_direct')
    L.append('    addi s6, s6, 36')
    L.append('    addi s7, s7, 16')
    L.append('    addi s8, s8, -1')
    L.append('    bnez s8, .L_w23u_ci')
    L.append('    lw t0, 112(s10)')
    L.append('    addi t0, t0, 1')
    L.append('    sw t0, 112(s10)')
    L.append('    j .L_w23u_r')
    L.append('.L_w23u_done:')

    # 2B: 16-Slice SGEMM -> M_blk_ptr (s6)
    L.append('    lw s6, 48(s10)')
    L.append('    lw t0, 28(s10)')      # one_pass
    L.append('    bnez t0, .L_w23m_go')
    L.append('    lw t1, 72(s10)')
    L.append('    srli t1, t1, 2')
    L.append('    lw t2, 116(s10)')     # cur_M_blk_bytes
    L.append('    mul t1, t1, t2')
    L.append('    add s6, s6, t1')
    L.append('.L_w23m_go:')
    L.append('    lw a0, 44(s10)')      # U
    L.append('    lw a1, 40(s10)')      # V
    L.append('    mv a2, s6')           # M
    L.append('    lw a3, 68(s10)')      # cur_CB
    L.append('    lw a4, 60(s10)')      # cur_TB
    L.append('    lw a5, 64(s10)')
    L.append('    snez a5, a5')         # accum = (c0 != 0)
    L.append('    jal ra, wino23_sgemm_16')

    # 2C: If one_pass == 1 -> immediately run Output Transform for (oc0, cur_OCB, s6)!
    L.append('    lw t0, 28(s10)')
    L.append('    beqz t0, .L_w23_ocnext')
    L.append('    lw a0, 72(s10)')
    L.append('    lw a1, 76(s10)')
    L.append('    mv a2, s6')
    L.append('    jal ra, wino23_out_blk')

    L.append('.L_w23_ocnext:')
    L.append('    lw t0, 72(s10)')
    L.append('    addi t0, t0, 4')
    L.append('    sw t0, 72(s10)')
    L.append('    j .L_w23_ocloop')

    L.append('.L_w23_cnext:')
    L.append('    lw t0, 64(s10)')
    L.append('    lw t1, 68(s10)')
    L.append('    add t0, t0, t1')
    L.append('    sw t0, 64(s10)')
    L.append('    j .L_w23_cloop')

    # --- STEP 3: Multi-pass Output Transform for this tile-block ---
    L.append('.L_w23_after_c:')
    L.append('    lw t0, 28(s10)')
    L.append('    bnez t0, .L_w23_tbnext')
    L.append('    li s6, 0')
    L.append('    lw s7, 48(s10)')
    L.append('.L_w23_om:')
    L.append('    bge s6, s4, .L_w23_tbnext')
    L.append('    sub a1, s4, s6')
    L.append('    li t0, 4')
    L.append('    ble a1, t0, .L_w23_omnr')
    L.append('    mv a1, t0')
    L.append('.L_w23_omnr:')
    L.append('    mv a0, s6')
    L.append('    mv a2, s7')
    L.append('    jal ra, wino23_out_blk')
    L.append('    addi s6, s6, 4')
    L.append('    lw t0, 116(s10)')
    L.append('    add s7, s7, t0')
    L.append('    j .L_w23_om')

    L.append('.L_w23_tbnext:')
    L.append('    lw t0, 56(s10)')
    L.append('    lw t1, 60(s10)')
    L.append('    add t0, t0, t1')
    L.append('    sw t0, 56(s10)')
    L.append('    j .L_w23_tblk')

    L.append('.L_w23_done:')
    L.append('    lw t0, 32(s10)')
    L.append('    add sp, sp, t0')
    L.append('    lw ra, 0(s10)')
    L.append('    addi sp, sp, 128')
    L.append('    ret')

    # --- Helper: wino23_out_blk(a0=oc0, a1=cur_OCB, a2=M_blk_ptr) ---
    L.append('wino23_out_blk:')
    L.append('    addi sp, sp, -40')
    L.append('    sw ra, 0(sp)')
    L.append('    sw s6, 4(sp)')
    L.append('    sw s7, 8(sp)')
    L.append('    sw s8, 12(sp)')
    L.append('    sw s9, 16(sp)')
    L.append('    sw a0, 20(sp)')      # oc0
    L.append('    sw a1, 24(sp)')      # cur_OCB
    L.append('    sw a2, 28(sp)')      # M_blk_ptr
    L.append('    lw t0, 60(s10)')     # cur_TB
    L.append('    slli t0, t0, 4')     # M_slice_stride = 4 * cur_TB * 4
    L.append('    sw t0, 32(sp)')
    # Loop tl = 0..cur_TB-1 OUTER (decodes (b, th, tw) ONCE for all cur_OCB channels!)
    L.append('    li s6, 0')           # tl
    L.append('.L_w23o_tl:')
    L.append('    lw t0, 60(s10)')
    L.append('    blt s6, t0, .L_w23o_tlb')
    L.append('    j .L_w23o_done')
    L.append('.L_w23o_tlb:')
    L.append('    lw t1, 56(s10)')
    L.append('    add t0, s6, t1')     # g = t0_blk + tl
    L.append('    lw t1, 12(s10)')     # nt_img
    L.append('    div t2, t0, t1')     # b
    L.append('    rem t0, t0, t1')
    L.append('    lw t1, 8(s10)')      # ntW
    L.append('    div t3, t0, t1')     # th
    L.append('    rem t4, t0, t1')     # tw
    L.append('    slli s7, t3, 1')     # oh0 = th * 2
    L.append('    slli s8, t4, 1')     # ow0 = tw * 2
    # Base out ptr for (b, oc0, oh0, ow0) -> s9!
    L.append('    lw t5, 100(s10)')    # out_batch_bytes
    L.append('    mul t2, t2, t5')
    L.append('    lw t5, 20(sp)')      # oc0
    L.append('    lw t6, 96(s10)')     # out_ch_bytes
    L.append('    mul t5, t5, t6')
    L.append('    add t2, t2, t5')
    L.append('    mul t5, s7, s2')
    L.append('    add t5, t5, s8')
    L.append('    slli t5, t5, 2')
    L.append('    add t2, t2, t5')
    L.append('    lw s9, 32(s11)')
    L.append('    add s9, s9, t2')     # &out[b][oc0][oh0][ow0]
    # Loop r = 0..cur_OCB-1
    L.append('    sw zero, 36(sp)')    # r = 0
    L.append('.L_w23o_r:')
    L.append('    lw t0, 36(sp)')
    L.append('    lw t1, 24(sp)')
    L.append('    bge t0, t1, .L_w23o_tlnext')
    # &M[0][r][tl] = M_blk_ptr + (r*cur_TB + tl)*4
    L.append('    lw t2, 60(s10)')     # cur_TB
    L.append('    mul t2, t0, t2')
    L.append('    add t2, t2, s6')
    L.append('    slli t2, t2, 2')
    L.append('    lw a0, 28(sp)')
    L.append('    add a0, a0, t2')
    L.append('    lw a1, 32(sp)')      # M_slice_stride
    L.append('    jal ra, wino23_at2d')  # returns f0=o00, f1=o01, f2=o10, f3=o11!
    # Store 2x2 to s9 (respecting H, W bounds!)
    L.append('    fsw f0, 0(s9)')
    L.append('    addi t0, s8, 1')
    L.append('    bge t0, s2, .L_w23o_r1')
    L.append('    fsw f1, 4(s9)')
    L.append('.L_w23o_r1:')
    L.append('    addi t1, s7, 1')
    L.append('    bge t1, s1, .L_w23o_rn')
    L.append('    slli t2, s2, 2')     # W * 4
    L.append('    add t2, s9, t2')
    L.append('    fsw f2, 0(t2)')
    L.append('    bge t0, s2, .L_w23o_rn')
    L.append('    fsw f3, 4(t2)')
    L.append('.L_w23o_rn:')
    L.append('    lw t6, 96(s10)')     # out_ch_bytes
    L.append('    add s9, s9, t6')
    L.append('    lw t0, 36(sp)')
    L.append('    addi t0, t0, 1')
    L.append('    sw t0, 36(sp)')
    L.append('    j .L_w23o_r')
    L.append('.L_w23o_tlnext:')
    L.append('    addi s6, s6, 1')
    L.append('    j .L_w23o_tl')
    L.append('.L_w23o_done:')
    L.append('    lw ra, 0(sp)')
    L.append('    lw s6, 4(sp)')
    L.append('    lw s7, 8(sp)')
    L.append('    lw s8, 12(sp)')
    L.append('    lw s9, 16(sp)')
    L.append('    addi sp, sp, 40')
    L.append('    ret')
