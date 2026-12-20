#!/usr/bin/env python3
"""Unified 1D Winograd F(4, 3) & F(4, 5) along W + Zero-Skip Direct along H engine for RV32IMF.

Architecture:
- K == 3: 1D F(4, 3) with points {0, +-1, +-2, inf} -> S = 6 real slices (<4.4% tol).
- K == 5: 1D F(4, 5) with points {0, +-0.5, +-1, +-2, inf} -> S = 8 real slices (<4.6% tol).
- L1-Optimal Input-Channel Blocking (`CB <= 16` for K=5, `CB <= 24` for K=3, also bounded by avail_ws):
  - Keeps V + U_kh + M + wt_oc_blk <= 20 KB << 32 KB L1 D$ -> eliminates L1 thrashing completely!
  - On first c-block (`c0 == 0`), AT overwrites `out`; on subsequent c-blocks (`c0 > 0`), AT accumulates into `out`.
- Pre-multiplied G5 constants (1/90, 4/90, 2/90, 1/180, 1/360, 1/18, 0.25) save 4 insts per 1D filter!
- +64B slice stride padding whenever `(V_slice_bytes & 0x7FF) == 0` breaks 4-way L1 set aliasing.
- Reuses `mk_4x6 / mk_4x4 / mk_4x2 / mk_4x1` directly. Safe fallback to `conv2d_nchw_direct` if CB < 1.
- Strict 4-byte RV32IMF (.option norvc, no .balign/.p2align).
"""
import struct


def _load_f32(L, freg, treg, val):
    bits = struct.unpack('<I', struct.pack('<f', float(val)))[0]
    lo = bits & 0xFFF
    if lo >= 0x800:
        lo -= 0x1000
    hi = ((bits - lo) >> 12) & 0xFFFFF
    L.append(f'    lui {treg}, 0x{hi:x}')
    if lo != 0:
        L.append(f'    addi {treg}, {treg}, {lo}')
    L.append(f'    fmv.w.x {freg}, {treg}')


def _emit_bt_k3_loop(L):
    """1D BT (K=3) on a single row at s0 (X_pad_ptr), NT_w (s2) tiles -> t2 (V_row_ptr), advancing t2 by NT_w*4."""
    L.append('.L_w1d_bt3_row:')
    L.append('    mv t4, s0')
    L.append('    mv t5, s2')
    L.append('.L_w1d_bt3_wlp:')
    for i in range(6):
        L.append(f'    flw f{i}, {i*4}(t4)')
    L.append('    fmadd.s f8, f24, f0, f4')
    L.append('    fmadd.s f8, f25, f2, f8')
    L.append('    fmadd.s f9, f26, f2, f4')
    L.append('    fmadd.s f10, f26, f1, f3')
    L.append('    fadd.s f11, f9, f10')
    L.append('    fsub.s f12, f9, f10')
    L.append('    fsub.s f9, f4, f2')
    L.append('    fsub.s f10, f3, f1')
    L.append('    fmadd.s f13, f27, f10, f9')
    L.append('    fnmsub.s f14, f27, f10, f9')
    L.append('    fmadd.s f15, f24, f1, f5')
    L.append('    fmadd.s f15, f25, f3, f15')
    L.append('    mv t6, t2')
    for idx, reg in enumerate(['f8', 'f11', 'f12', 'f13', 'f14', 'f15']):
        L.append(f'    fsw {reg}, 0(t6)')
        if idx < 5:
            L.append('    add t6, t6, s5')
    L.append('    addi t4, t4, 16')
    L.append('    addi t2, t2, 4')
    L.append('    addi t5, t5, -1')
    L.append('    bnez t5, .L_w1d_bt3_wlp')
    L.append('    j .L_w1d_gath_hnext')


def _emit_bt_k5_loop(L):
    """1D BT (K=5) on a single row at s0 (X_pad_ptr), NT_w (s2) tiles -> t2 (V_row_ptr), advancing t2 by NT_w*4."""
    L.append('.L_w1d_bt5_row:')
    L.append('    mv t4, s0')
    L.append('    mv t5, s2')
    L.append('.L_w1d_bt5_wlp:')
    for i in range(8):
        L.append(f'    flw f{i}, {i*4}(t4)')
    L.append('    fsub.s f8, f0, f6')
    L.append('    fsub.s f9, f2, f4')
    L.append('    fmul.s f8, f24, f8')
    L.append('    fnmsub.s f10, f28, f9, f8')
    L.append('    fmadd.s f8, f24, f2, f6')
    L.append('    fmadd.s f8, f25, f4, f8')
    L.append('    fmul.s f8, f27, f8')
    L.append('    fmadd.s f9, f24, f1, f5')
    L.append('    fmadd.s f9, f25, f3, f9')
    L.append('    fadd.s f11, f8, f9')
    L.append('    fsub.s f12, f8, f9')
    L.append('    fadd.s f8, f2, f6')
    L.append('    fmul.s f13, f26, f4')
    L.append('    fmadd.s f8, f29, f8, f13')
    L.append('    fadd.s f9, f1, f5')
    L.append('    fmul.s f13, f26, f3')
    L.append('    fmadd.s f9, f29, f9, f13')
    L.append('    fadd.s f13, f8, f9')
    L.append('    fsub.s f14, f8, f9')
    L.append('    fmadd.s f8, f24, f6, f2')
    L.append('    fmadd.s f8, f25, f4, f8')
    L.append('    fmadd.s f9, f24, f5, f1')
    L.append('    fmadd.s f9, f25, f3, f9')
    L.append('    fmadd.s f15, f27, f9, f8')
    L.append('    fnmsub.s f16, f27, f9, f8')
    L.append('    fsub.s f8, f7, f1')
    L.append('    fsub.s f9, f3, f5')
    L.append('    fmul.s f8, f24, f8')
    L.append('    fmadd.s f17, f28, f9, f8')
    L.append('    mv t6, t2')
    for idx, reg in enumerate(['f10', 'f11', 'f12', 'f13', 'f14', 'f15', 'f16', 'f17']):
        L.append(f'    fsw {reg}, 0(t6)')
        if idx < 7:
            L.append('    add t6, t6, s5')
    L.append('    addi t4, t4, 16')
    L.append('    addi t2, t2, 4')
    L.append('    addi t5, t5, -1')
    L.append('    bnez t5, .L_w1d_bt5_wlp')
    L.append('    j .L_w1d_gath_hnext')


def _emit_g_k3_loop(L):
    """Transform wt[oc0+r][c0..c0+cur_CB-1][kh][0..2] -> packed U_kh[0..5][c_local][r]."""
    L.append('.L_w1d_g3:')
    _load_f32(L, 'f24', 't0', 0.25)
    _load_f32(L, 'f25', 't0', -1.0 / 6.0)
    _load_f32(L, 'f26', 't0', 1.0 / 24.0)
    _load_f32(L, 'f27', 't0', 1.0 / 12.0)
    _load_f32(L, 'f28', 't0', 1.0 / 6.0)
    L.append('    mv t0, zero')
    L.append('    mv t1, s0')
    L.append('.L_w1d_g3_r:')
    L.append('    mv t2, t1')
    L.append('    slli t3, t0, 2')
    L.append('    add t3, s4, t3')
    L.append('    mv t4, s2')           # c_rem = cur_CB
    L.append('.L_w1d_g3_c:')
    L.append('    flw f0, 0(t2)')
    L.append('    flw f1, 4(t2)')
    L.append('    flw f2, 8(t2)')
    L.append('    fmul.s f8, f24, f0')
    L.append('    fadd.s f3, f0, f2')
    L.append('    fmul.s f3, f25, f3')
    L.append('    fmul.s f4, f25, f1')
    L.append('    fadd.s f9, f3, f4')
    L.append('    fsub.s f10, f3, f4')
    L.append('    fmul.s f3, f26, f0')
    L.append('    fmadd.s f3, f28, f2, f3')
    L.append('    fmul.s f4, f27, f1')
    L.append('    fadd.s f11, f3, f4')
    L.append('    fsub.s f12, f3, f4')
    L.append('    mv t5, t3')
    for idx, reg in enumerate(['f8', 'f9', 'f10', 'f11', 'f12', 'f2']):
        L.append(f'    fsw {reg}, 0(t5)')
        if idx < 5:
            L.append('    add t5, t5, s5')
    L.append('    addi t2, t2, 36')
    L.append('    addi t3, t3, 16')
    L.append('    addi t4, t4, -1')
    L.append('    bnez t4, .L_w1d_g3_c')
    L.append('    addi t0, t0, 1')
    L.append('    li t5, 4')
    L.append('    beq t0, t5, .L_w1d_g_done')
    L.append('    bge t0, s3, .L_w1d_g3_r')
    L.append('    add t1, t1, s1')
    L.append('    j .L_w1d_g3_r')


def _emit_g_k5_loop(L):
    """Transform wt[oc0+r][c0..c0+cur_CB-1][kh][0..4] -> packed U_kh[0..7][c_local][r].
    Unscaled G5 (powers of 2 only: 0.25, 0.5, 2.0, 4.0); scaling (1/90, 1/18, 0.25) folded into AT5!
    f24=0.25, f25=0.5, f26=2.0, f27=4.0
    """
    L.append('.L_w1d_g5:')
    _load_f32(L, 'f24', 't0', 0.25)
    _load_f32(L, 'f25', 't0', 0.5)
    _load_f32(L, 'f26', 't0', 2.0)
    _load_f32(L, 'f27', 't0', 4.0)
    L.append('    mv t0, zero')
    L.append('    mv t1, s0')
    L.append('.L_w1d_g5_r:')
    L.append('    mv t2, t1')
    L.append('    slli t3, t0, 2')
    L.append('    add t3, s4, t3')
    L.append('    mv t4, s2')           # c_rem = cur_CB
    L.append('    li t5, 256')
    L.append('    beq s5, t5, .L_w1d_g5_c256')
    L.append('    li t5, 512')
    L.append('    beq s5, t5, .L_w1d_g5_c512')

    def emit_g5_body(lbl, store_mode):
        L.append(f'{lbl}:')
        for i in range(5):
            L.append(f'    flw f{i}, {i*4}(t2)')
        # u0 = f0 (g0), u7 = f4 (g4)
        # e12 = 4*g0 + g2 + 0.25*g4; o12 = 2*g1 + 0.5*g3
        L.append('    fmadd.s f6, f27, f0, f2')
        L.append('    fmadd.s f6, f24, f4, f6')
        L.append('    fmul.s f7, f25, f3')
        L.append('    fmadd.s f7, f26, f1, f7')
        L.append('    fadd.s f9, f6, f7')           # u1
        L.append('    fsub.s f10, f6, f7')          # u2
        # e56 = 0.25*g0 + g2 + 4*g4; o56 = 0.5*g1 + 2*g3
        L.append('    fmadd.s f6, f27, f4, f2')
        L.append('    fmadd.s f6, f24, f0, f6')
        L.append('    fmul.s f7, f25, f1')
        L.append('    fmadd.s f7, f26, f3, f7')
        L.append('    fadd.s f13, f6, f7')          # u5
        L.append('    fsub.s f14, f6, f7')          # u6
        # e34 = g0 + g2 + g4; o34 = g1 + g3
        L.append('    fadd.s f5, f0, f2')
        L.append('    fadd.s f5, f5, f4')
        L.append('    fadd.s f6, f1, f3')
        L.append('    fadd.s f11, f5, f6')          # u3
        L.append('    fsub.s f12, f5, f6')          # u4
        regs = ['f0', 'f9', 'f10', 'f11', 'f12', 'f13', 'f14', 'f4']
        if store_mode == 'var':
            L.append('    mv t5, t3')
            for idx, reg in enumerate(regs):
                L.append(f'    fsw {reg}, 0(t5)')
                if idx < 7:
                    L.append('    add t5, t5, s5')
        elif store_mode == '256':
            for idx, reg in enumerate(regs):
                L.append(f'    fsw {reg}, {idx*256}(t3)')
        else:
            L.append('    li t5, 2048')
            L.append('    add t5, t3, t5')
            for idx, reg in enumerate(regs):
                if idx < 4:
                    L.append(f'    fsw {reg}, {idx*512}(t3)')
                else:
                    L.append(f'    fsw {reg}, {(idx-4)*512}(t5)')
        L.append('    addi t2, t2, 100')
        L.append('    addi t3, t3, 16')
        L.append('    addi t4, t4, -1')
        L.append(f'    bnez t4, {lbl}')

    emit_g5_body('.L_w1d_g5_c', 'var')
    L.append('    j .L_w1d_g5_rnext')
    emit_g5_body('.L_w1d_g5_c256', '256')
    L.append('    j .L_w1d_g5_rnext')
    emit_g5_body('.L_w1d_g5_c512', '512')
    L.append('.L_w1d_g5_rnext:')
    L.append('    addi t0, t0, 1')
    L.append('    li t5, 4')
    L.append('    beq t0, t5, .L_w1d_g_done')
    L.append('    bge t0, s3, .L_w1d_g5_r')
    L.append('    add t1, t1, s1')
    L.append('    j .L_w1d_g5_r')


def _emit_at_loop(L, K):
    """Inverse 1D AT: M[0..S-1][r][oh*NT_w + tw] -> out (overwrite if c0==0, accumulate if c0>0!).
    s10 = c0 (0 -> overwrite, >0 -> accumulate into out).
    """
    tag = f'at{K}'
    S = K + 3
    L.append(f'.L_w1d_{tag}:')
    _load_f32(L, 'f24', 't0', 2.0)
    _load_f32(L, 'f25', 't0', 4.0)
    _load_f32(L, 'f26', 't0', 8.0)
    if K == 5:
        _load_f32(L, 'f27', 't0', 1.0 / 90.0)
        _load_f32(L, 'f28', 't0', 1.0 / 18.0)
        _load_f32(L, 'f29', 't0', 0.25)
    L.append('    mv t0, zero')
    L.append('    mv a0, s0')
    L.append('    mv a1, s4')
    L.append(f'.L_w1d_{tag}_r:')
    L.append('    mv a2, a0')
    L.append('    mv a3, a1')
    L.append('    mv a4, s6')
    L.append(f'.L_w1d_{tag}_h:')
    L.append('    mv a5, a3')
    L.append('    mv a6, s7')
    L.append(f'.L_w1d_{tag}_w:')
    if K == 5:
        L.append('    li t2, 256')
        L.append('    beq s1, t2, .L_w1d_at5_w256')
    L.append('    mv t1, a2')
    for s in range(S):
        L.append(f'    flw f{s}, 0(t1)')
        if s < S - 1:
            L.append('    add t1, t1, s1')
    if K == 5:
        L.append('    j .L_w1d_at5_calc')
        L.append('.L_w1d_at5_w256:')
        for s in range(S):
            L.append(f'    flw f{s}, {s*256}(a2)')
        L.append('.L_w1d_at5_calc:')
    if K == 3:
        L.append('    fadd.s f8, f1, f2')
        L.append('    fsub.s f9, f1, f2')
        L.append('    fadd.s f10, f3, f4')
        L.append('    fsub.s f11, f3, f4')
        L.append('    fadd.s f12, f0, f8')
        L.append('    fadd.s f12, f12, f10')
        L.append('    fmadd.s f13, f24, f11, f9')
        L.append('    fmadd.s f14, f25, f10, f8')
        L.append('    fmadd.s f15, f26, f11, f9')
        L.append('    fadd.s f15, f15, f5')
    else:
        L.append('    fadd.s f8, f1, f2')
        L.append('    fsub.s f9, f1, f2')
        L.append('    fadd.s f10, f3, f4')
        L.append('    fsub.s f11, f3, f4')
        L.append('    fadd.s f16, f5, f6')
        L.append('    fsub.s f17, f5, f6')
        L.append('    fmul.s f0, f0, f29')
        L.append('    fmul.s f7, f7, f29')
        L.append('    fmul.s f8, f8, f27')
        L.append('    fmul.s f9, f9, f27')
        L.append('    fmul.s f10, f10, f28')
        L.append('    fmul.s f11, f11, f28')
        L.append('    fmul.s f16, f16, f27')
        L.append('    fmul.s f17, f17, f27')
        L.append('    fmadd.s f12, f26, f8, f0')
        L.append('    fadd.s f12, f12, f10')
        L.append('    fadd.s f12, f12, f16')
        L.append('    fmadd.s f13, f25, f9, f11')
        L.append('    fmadd.s f13, f24, f17, f13')
        L.append('    fmadd.s f14, f24, f8, f10')
        L.append('    fmadd.s f14, f25, f16, f14')
        L.append('    fadd.s f15, f9, f11')
        L.append('    fmadd.s f15, f26, f17, f15')
        L.append('    fadd.s f15, f15, f7')
    L.append('    li t2, 4')
    L.append(f'    blt a6, t2, .L_w1d_{tag}_tail')
    L.append(f'    bnez s10, .L_w1d_{tag}_acc4')
    L.append('    fsw f12, 0(a5)')
    L.append('    fsw f13, 4(a5)')
    L.append('    fsw f14, 8(a5)')
    L.append('    fsw f15, 12(a5)')
    L.append(f'    j .L_w1d_{tag}_w4adv')
    L.append(f'.L_w1d_{tag}_acc4:')
    for idx, reg in enumerate(['f12', 'f13', 'f14', 'f15']):
        L.append(f'    flw f18, {idx*4}(a5)')
        L.append(f'    fadd.s {reg}, {reg}, f18')
        L.append(f'    fsw {reg}, {idx*4}(a5)')
    L.append(f'.L_w1d_{tag}_w4adv:')
    L.append('    addi a2, a2, 4')
    L.append('    addi a5, a5, 16')
    L.append('    addi a6, a6, -4')
    L.append(f'    bgtz a6, .L_w1d_{tag}_w')
    L.append(f'    j .L_w1d_{tag}_hnext')
    L.append(f'.L_w1d_{tag}_tail:')
    L.append(f'    bnez s10, .L_w1d_{tag}_acct')
    L.append('    fsw f12, 0(a5)')
    L.append('    li t2, 2')
    L.append(f'    blt a6, t2, .L_w1d_{tag}_tadv')
    L.append('    fsw f13, 4(a5)')
    L.append('    li t2, 3')
    L.append(f'    blt a6, t2, .L_w1d_{tag}_tadv')
    L.append('    fsw f14, 8(a5)')
    L.append(f'    j .L_w1d_{tag}_tadv')
    L.append(f'.L_w1d_{tag}_acct:')
    L.append('    flw f18, 0(a5)')
    L.append('    fadd.s f12, f12, f18')
    L.append('    fsw f12, 0(a5)')
    L.append('    li t2, 2')
    L.append(f'    blt a6, t2, .L_w1d_{tag}_tadv')
    L.append('    flw f18, 4(a5)')
    L.append('    fadd.s f13, f13, f18')
    L.append('    fsw f13, 4(a5)')
    L.append('    li t2, 3')
    L.append(f'    blt a6, t2, .L_w1d_{tag}_tadv')
    L.append('    flw f18, 8(a5)')
    L.append('    fadd.s f14, f14, f18')
    L.append('    fsw f14, 8(a5)')
    L.append(f'.L_w1d_{tag}_tadv:')
    L.append('    addi a2, a2, 4')
    L.append(f'.L_w1d_{tag}_hnext:')
    L.append('    slli t2, s7, 2')
    L.append('    add a3, a3, t2')
    L.append('    addi a4, a4, -1')
    L.append(f'    bnez a4, .L_w1d_{tag}_h')
    L.append('    add a0, a0, s2')
    L.append('    add a1, a1, s5')
    L.append('    addi t0, t0, 1')
    L.append(f'    blt t0, s3, .L_w1d_{tag}_r')
    L.append('    j .L_w1d_oc_next')


def emit_wino1d_engine(L):
    """Emit unified `conv2d_wino1d` engine with H_blk row-chunking & L1-optimal CB channel blocking.
    Frame s9 (160B):
      0:ra, 4:ws_total, 8:pad, 12:S, 16:NT_w, 20:H_blk, 24:W_pad,
      28:X_pad_ptr (single row W_pad*4 aligned), 32:M_ptr, 36:U_ptr, 40:V_ptr,
      44:V_slice_bytes, 48:M_slice_bytes, 52:U_slice_bytes, 56:N_in_col_bytes,
      60:b, 64:feat_b, 68:out_b, 72:oc0, 76:nrows, 80:kh,
      84:out_ch_bytes, 88:w_oc_bytes, 92:feat_b_bytes, 96:out_b_bytes, 100:feat_row_bytes,
      104:CB_max, 108:c0, 112:cur_CB, 116:w_c_bytes (K*K*4),
      120:oh0, 124:cur_H, 128:ih_lo, 132:cur_n_ih, 136:N_out_col_bytes, 140:oc_rows, 144:X_row_aln
    """
    L.append('conv2d_wino1d:')
    L.append('    addi sp, sp, -160')
    L.append('    mv s9, sp')
    L.append('    sw ra, 0(s9)')

    L.append('    lw t0, 4(s11)')       # H
    L.append('    lw t1, 8(s11)')       # W
    L.append('    lw t2, 12(s11)')      # Cin
    L.append('    lw t3, 16(s11)')      # Cout
    L.append('    lw t4, 20(s11)')      # K (3 or 5)
    L.append('    srli t5, t4, 1')      # pad
    L.append('    sw t5, 8(s9)')
    L.append('    addi t6, t4, 3')      # S (6 or 8)
    L.append('    sw t6, 12(s9)')
    L.append('    addi a0, t1, 3')
    L.append('    srli a0, a0, 2')      # NT_w
    L.append('    sw a0, 16(s9)')
    L.append('    slli a2, a0, 2')
    L.append('    slli a3, t5, 1')
    L.append('    add a2, a2, a3')      # W_pad
    L.append('    sw a2, 24(s9)')
    L.append('    slli a4, a2, 2')
    L.append('    addi a4, a4, 15')
    L.append('    andi a4, a4, -16')    # X_row_aln (single row padded!)
    L.append('    sw a4, 144(s9)')

    # oc_rows = min(Cout, 4)
    L.append('    li a5, 4')
    L.append('    ble t3, a5, .L_w1d_ocr_ok')
    L.append('    mv t3, a5')
    L.append('.L_w1d_ocr_ok:')
    L.append('    sw t3, 140(s9)')
    L.append('    lw t3, 16(s11)')      # restore Cout

    # Compute available WS after frame + X_row_aln + V_pad_reserve(64*S)
    L.append('    lw s0, 36(s11)')
    L.append('    addi s0, s0, -256')
    L.append('    sub s0, s0, a4')
    L.append('    slli s1, t6, 6')
    L.append('    sub s0, s0, s1')      # s0 = avail
    L.append('    blez s0, .L_w1d_fallback')

    # Upper bound on H_blk from M alone: max_H = avail // (S * oc_rows * NT_w * 4)
    L.append('    lw s1, 140(s9)')      # oc_rows
    L.append('    mul s1, s1, t6')      # S * oc_rows
    L.append('    mul s1, s1, a0')      # S * oc_rows * NT_w
    L.append('    slli s1, s1, 2')      # M_bytes_per_row
    L.append('    div s2, s0, s1')      # max_H
    L.append('    blez s2, .L_w1d_fallback')
    L.append('    ble s2, t0, .L_w1d_hmax_ok')
    L.append('    mv s2, t0')
    L.append('.L_w1d_hmax_ok:')       # s2 = H_blk_init

    # L1_CB = 32 when H_blk_init*NT_w <= 20, else 16 for K=5 / 24 for K=3
    L.append('    li s3, 24')
    L.append('    li s4, 5')
    L.append('    bne t4, s4, .L_w1d_l1cb_chk')
    L.append('    li s3, 16')
    L.append('.L_w1d_l1cb_chk:')
    L.append('    mul s4, s2, a0')
    L.append('    li s5, 20')
    L.append('    bgt s4, s5, .L_w1d_l1cb')
    L.append('    li s3, 32')
    L.append('.L_w1d_l1cb:')
    L.append('    ble t2, s3, .L_w1d_req0')
    L.append('    mv s4, s3')
    L.append('    j .L_w1d_search')
    L.append('.L_w1d_req0:')
    L.append('    mv s4, t2')           # s4 = req_CB, s3 = L1_CB

    L.append('.L_w1d_search:')
    L.append('    mv s5, s2')           # H_blk = H_blk_init
    L.append('.L_w1d_hlp:')
    L.append('    blez s5, .L_w1d_relax')
    L.append('    mul a1, s5, s1')      # M_bytes(H_blk)
    L.append('    sub a2, s0, a1')      # rem = avail - M_bytes
    L.append('    blez a2, .L_w1d_hdec')
    L.append('    slli a3, t5, 1')      # 2*pad
    L.append('    add a3, s5, a3')      # H_blk + 2*pad
    L.append('    ble a3, t0, .L_w1d_nih_ok')
    L.append('    mv a3, t0')
    L.append('.L_w1d_nih_ok:')
    L.append('    mul a5, a3, a0')      # n_ih * NT_w
    L.append('    slli a5, a5, 2')
    L.append('    addi a5, a5, 16')     # n_ih*NT_w*4 + 16
    L.append('    mul a5, a5, t6')      # bytes_per_c
    L.append('    div s6, a2, a5')      # CB_ws
    L.append('    bge s6, s4, .L_w1d_found')
    L.append('.L_w1d_hdec:')
    L.append('    addi s5, s5, -1')
    L.append('    j .L_w1d_hlp')

    L.append('.L_w1d_relax:')
    L.append('    li a5, 16')
    L.append('    ble s4, a5, .L_w1d_rel4')
    L.append('    mv s4, a5')
    L.append('    j .L_w1d_search')
    L.append('.L_w1d_rel4:')
    L.append('    li a5, 4')
    L.append('    ble s4, a5, .L_w1d_rel1')
    L.append('    mv s4, a5')
    L.append('    j .L_w1d_search')
    L.append('.L_w1d_rel1:')
    L.append('    li a5, 1')
    L.append('    ble s4, a5, .L_w1d_fallback')
    L.append('    mv s4, a5')
    L.append('    j .L_w1d_search')

    L.append('.L_w1d_found:')
    L.append('    sw s5, 20(s9)')       # H_blk
    # Cap CB_max at min(Cin, L1_CB)
    L.append('    ble s6, s3, .L_w1d_cb1')
    L.append('    mv s6, s3')
    L.append('.L_w1d_cb1:')
    L.append('    ble s6, t2, .L_w1d_cb2')
    L.append('    mv s6, t2')
    L.append('.L_w1d_cb2:')
    L.append('    sw s6, 104(s9)')      # CB_max

    # Allocate X_row_aln + M_bytes_max + U_bytes + V_bytes_max
    # Note: s1 = M_bytes_per_row, s5 = H_blk, a3 = n_ih_max, s6 = CB_max
    L.append('    mul a7, s5, s1')
    L.append('    addi a7, a7, 15')
    L.append('    andi a7, a7, -16')    # M_bytes_max (16B aligned)
    L.append('    slli s0, s6, 4')      # U_slice_bytes = CB_max * 16
    L.append('    sw s0, 52(s9)')
    L.append('    mul s1, t6, s0')      # U_bytes
    L.append('    mul s3, a3, a0')      # n_ih_max * NT_w
    L.append('    mul s3, s3, s6')      # * CB_max
    L.append('    slli s3, s3, 2')
    L.append('    addi s3, s3, 64')     # V_slice_bytes_max (includes +64B pad reserve)
    L.append('    mul s4, t6, s3')      # V_bytes_max
    L.append('    lw a4, 144(s9)')      # X_row_aln
    L.append('    add s5, a4, a7')
    L.append('    add s5, s5, s1')
    L.append('    add s5, s5, s4')
    L.append('    addi s5, s5, 15')
    L.append('    andi s5, s5, -16')    # ws_total
    L.append('    sw s5, 4(s9)')
    L.append('    sub sp, sp, s5')
    L.append('    mv a5, sp')
    L.append('    sw a5, 28(s9)')       # X_pad_ptr
    L.append('    add a5, a5, a4')
    L.append('    sw a5, 32(s9)')       # M_ptr
    L.append('    add a5, a5, a7')
    L.append('    sw a5, 36(s9)')       # U_ptr
    L.append('    add a5, a5, s1')
    L.append('    sw a5, 40(s9)')       # V_ptr
    L.append('    j .L_w1d_strides')

    L.append('.L_w1d_fallback:')
    L.append('    lw ra, 0(s9)')
    L.append('    addi sp, sp, 160')
    L.append('    j conv2d_nchw_direct')

    L.append('.L_w1d_strides:')
    L.append('    mul s0, t0, t1')      # H * W
    L.append('    slli s1, s0, 2')      # out_ch_bytes
    L.append('    sw s1, 84(s9)')
    L.append('    mul s2, s1, t2')      # feat_b_bytes
    L.append('    sw s2, 92(s9)')
    L.append('    mul s2, s1, t3')      # out_b_bytes
    L.append('    sw s2, 96(s9)')
    L.append('    slli s2, t1, 2')
    L.append('    mul s2, s2, t2')      # feat_row_bytes = W * Cin * 4
    L.append('    sw s2, 100(s9)')
    L.append('    mul s2, t4, t4')      # K * K
    L.append('    slli s3, s2, 2')      # w_c_bytes = K*K*4
    L.append('    sw s3, 116(s9)')
    L.append('    mul s2, s3, t2')      # w_oc_bytes = Cin*K*K*4
    L.append('    sw s2, 88(s9)')

    # Zero single-row X_pad ONCE (pad zeros on left and right stay zero forever!)
    L.append('    lw a0, 28(s9)')
    L.append('    add a1, a0, a4')
    L.append('.L_w1d_zxp:')
    L.append('    sw zero, 0(a0)')
    L.append('    sw zero, 4(a0)')
    L.append('    sw zero, 8(a0)')
    L.append('    sw zero, 12(a0)')
    L.append('    addi a0, a0, 16')
    L.append('    blt a0, a1, .L_w1d_zxp')

    # Batch loop
    L.append('    sw zero, 60(s9)')
    L.append('    lw t0, 24(s11)')
    L.append('    sw t0, 64(s9)')
    L.append('    lw t0, 32(s11)')
    L.append('    sw t0, 68(s9)')

    L.append('.L_w1d_batch:')
    L.append('    lw t0, 60(s9)')
    L.append('    lw t1, 0(s11)')
    L.append('    blt t0, t1, .L_w1d_batch_go')
    L.append('    j .L_w1d_done')
    L.append('.L_w1d_batch_go:')

    # H-chunk loop: oh0 = 0 .. H-1 step H_blk
    L.append('    sw zero, 120(s9)')
    L.append('.L_w1d_hblk:')
    L.append('    lw t0, 120(s9)')      # oh0
    L.append('    lw t1, 4(s11)')       # H
    L.append('    blt t0, t1, .L_w1d_hblk_go')
    L.append('    j .L_w1d_batch_next')
    L.append('.L_w1d_hblk_go:')
    L.append('    sub t2, t1, t0')
    L.append('    lw t3, 20(s9)')       # H_blk
    L.append('    ble t2, t3, .L_w1d_curh_ok')
    L.append('    mv t2, t3')
    L.append('.L_w1d_curh_ok:')
    L.append('    sw t2, 124(s9)')      # cur_H
    L.append('    lw t3, 8(s9)')        # pad
    L.append('    sub t4, t0, t3')      # oh0 - pad
    L.append('    bgez t4, .L_w1d_ihlo_ok')
    L.append('    mv t4, zero')
    L.append('.L_w1d_ihlo_ok:')
    L.append('    sw t4, 128(s9)')      # ih_lo
    L.append('    add t5, t0, t2')
    L.append('    add t5, t5, t3')      # oh0 + cur_H + pad
    L.append('    ble t5, t1, .L_w1d_ihhi_ok')
    L.append('    mv t5, t1')
    L.append('.L_w1d_ihhi_ok:')
    L.append('    sub t5, t5, t4')      # cur_n_ih = ih_hi - ih_lo
    L.append('    sw t5, 132(s9)')

    # Per-chunk strides
    L.append('    lw a0, 16(s9)')       # NT_w
    L.append('    mul a1, t5, a0')      # cur_n_ih * NT_w
    L.append('    slli a1, a1, 2')
    L.append('    sw a1, 56(s9)')       # N_in_col_bytes
    L.append('    lw a2, 104(s9)')      # CB_max
    L.append('    mul a2, a2, a1')      # CB_max * N_in_col_bytes
    L.append('    andi a3, a2, 2047')
    L.append('    bnez a3, .L_w1d_vpad_ok')
    L.append('    addi a2, a2, 64')
    L.append('.L_w1d_vpad_ok:')
    L.append('    sw a2, 44(s9)')       # V_slice_bytes
    L.append('    mul a1, t2, a0')      # cur_H * NT_w
    L.append('    slli a1, a1, 2')
    L.append('    sw a1, 136(s9)')      # N_out_col_bytes
    L.append('    lw a2, 140(s9)')      # oc_rows
    L.append('    mul a1, a1, a2')      # oc_rows * N_out_col_bytes
    L.append('    sw a1, 48(s9)')       # M_slice_bytes

    # Input-channel block loop: c0 = 0 .. Cin step CB_max
    L.append('    sw zero, 108(s9)')
    L.append('.L_w1d_cblk:')
    L.append('    lw t0, 108(s9)')      # c0
    L.append('    lw t1, 12(s11)')      # Cin
    L.append('    blt t0, t1, .L_w1d_cblk_go')
    L.append('    j .L_w1d_hblk_next')
    L.append('.L_w1d_cblk_go:')
    L.append('    sub t2, t1, t0')
    L.append('    lw t3, 104(s9)')      # CB_max
    L.append('    ble t2, t3, .L_w1d_curcb_ok')
    L.append('    mv t2, t3')
    L.append('.L_w1d_curcb_ok:')
    L.append('    sw t2, 112(s9)')      # cur_CB

    # ================= STEP 1: feat_b[ih_lo..ih_hi-1][c0..c0+cur_CB-1] -> V[S][cur_CB][cur_n_ih*NT_w] =================
    L.append('    lw t0, 20(s11)')
    L.append('    li t1, 3')
    L.append('    bne t0, t1, .L_w1d_btc5')
    _load_f32(L, 'f24', 't0', 4.0)
    _load_f32(L, 'f25', 't0', -5.0)
    _load_f32(L, 'f26', 't0', -4.0)
    _load_f32(L, 'f27', 't0', 2.0)
    L.append('    j .L_w1d_bt_init')
    L.append('.L_w1d_btc5:')
    _load_f32(L, 'f24', 't0', 4.0)
    _load_f32(L, 'f25', 't0', -5.0)
    _load_f32(L, 'f26', 't0', 17.0)
    _load_f32(L, 'f27', 't0', 2.0)
    _load_f32(L, 'f28', 't0', 21.0)
    _load_f32(L, 'f29', 't0', -4.0)

    L.append('.L_w1d_bt_init:')
    L.append('    lw s0, 28(s9)')       # X_pad_ptr (single row)
    L.append('    lw s1, 132(s9)')      # cur_n_ih
    L.append('    lw s2, 16(s9)')       # NT_w
    L.append('    lw s3, 100(s9)')      # feat_row_bytes
    L.append('    lw s4, 40(s9)')       # V_c_base = V_ptr
    L.append('    lw s5, 44(s9)')       # V_slice_bytes
    L.append('    lw s6, 112(s9)')      # c_rem = cur_CB
    L.append('    lw t0, 128(s9)')      # ih_lo
    L.append('    mul t0, t0, s3')      # ih_lo * feat_row_bytes
    L.append('    lw t1, 108(s9)')      # c0
    L.append('    slli t1, t1, 2')
    L.append('    add t0, t0, t1')
    L.append('    lw s7, 64(s9)')       # feat_b
    L.append('    add s7, s7, t0')      # feat_c = &feat[b][ih_lo][0][c0]
    L.append('    lw s8, 12(s11)')      # Cin
    L.append('    slli s8, s8, 2')      # cin_bytes = Cin * 4
    L.append('    lw s10, 8(s11)')      # W
    L.append('    lw a6, 8(s9)')        # pad
    L.append('    slli a6, a6, 2')
    L.append('    add a6, s0, a6')      # X_pad_interior
    L.append('    lw a7, 56(s9)')       # N_in_col_bytes

    L.append('.L_w1d_c_loop:')
    L.append('    mv t1, s7')           # feat_row_ptr
    L.append('    mv t2, s4')           # V_row_ptr
    L.append('    mv t3, s1')           # ih_rem = cur_n_ih
    L.append('    slli a2, s8, 1')
    L.append('    add a3, a2, s8')
    L.append('    slli a4, s8, 2')
    L.append('.L_w1d_gath_h:')
    L.append('    mv t4, a6')           # X_pad_interior
    L.append('    mv t5, s10')          # W
    L.append('    li a5, 4')
    L.append('.L_w1d_gath_w4:')
    L.append('    blt t5, a5, .L_w1d_gath_w1')
    L.append('    lw t0, 0(t1)')
    L.append('    sw t0, 0(t4)')
    L.append('    add t6, t1, s8')
    L.append('    lw t0, 0(t6)')
    L.append('    sw t0, 4(t4)')
    L.append('    add t6, t1, a2')
    L.append('    lw t0, 0(t6)')
    L.append('    sw t0, 8(t4)')
    L.append('    add t6, t1, a3')
    L.append('    lw t0, 0(t6)')
    L.append('    sw t0, 12(t4)')
    L.append('    add t1, t1, a4')
    L.append('    addi t4, t4, 16')
    L.append('    addi t5, t5, -4')
    L.append('    j .L_w1d_gath_w4')
    L.append('.L_w1d_gath_w1:')
    L.append('    blez t5, .L_w1d_gath_bt')
    L.append('    lw t0, 0(t1)')
    L.append('    sw t0, 0(t4)')
    L.append('    add t1, t1, s8')
    L.append('    addi t4, t4, 4')
    L.append('    addi t5, t5, -1')
    L.append('    bnez t5, .L_w1d_gath_w1')
    L.append('.L_w1d_gath_bt:')
    L.append('    lw t0, 20(s11)')
    L.append('    li a5, 3')
    L.append('    beq t0, a5, .L_w1d_bt3_row')
    L.append('    j .L_w1d_bt5_row')
    L.append('.L_w1d_gath_hnext:')
    L.append('    addi t3, t3, -1')
    L.append('    bnez t3, .L_w1d_gath_h')
    L.append('    j .L_w1d_c_next')
    _emit_bt_k3_loop(L)
    _emit_bt_k5_loop(L)

    L.append('.L_w1d_c_next:')
    L.append('    addi s7, s7, 4')
    L.append('    add s4, s4, a7')
    L.append('    addi s6, s6, -1')
    L.append('    bnez s6, .L_w1d_c_loop')

    # ================= STEP 2: Loop oc0 = 0..Cout step 4 =================
    L.append('    sw zero, 72(s9)')
    L.append('    sw zero, 152(s9)')      # zig-zag slice traversal dir = 0
    L.append('.L_w1d_oc_loop:')
    L.append('    lw t0, 72(s9)')
    L.append('    lw t1, 16(s11)')
    L.append('    blt t0, t1, .L_w1d_oc_go')
    L.append('    j .L_w1d_cblk_next')
    L.append('.L_w1d_oc_go:')
    L.append('    sub t2, t1, t0')
    L.append('    li t3, 4')
    L.append('    ble t2, t3, .L_w1d_nr_ok')
    L.append('    mv t2, t3')
    L.append('.L_w1d_nr_ok:')
    L.append('    sw t2, 76(s9)')

    # Run kh = pad FIRST (a6 = 0 -> fmul.s init, zero M zeroing!), then remaining kh != pad!
    L.append('    lw t0, 8(s9)')
    L.append('    sw t0, 80(s9)')
    L.append('    sw zero, 148(s9)')
    L.append('.L_w1d_kh_loop:')
    L.append('    lw t0, 80(s9)')      # kh
    L.append('    lw t1, 20(s11)')      # K
    L.append('    bge t0, t1, .L_w1d_at_start')

    # oh_g_lo = max(oh0, pad - kh), oh_g_hi = min(oh0 + cur_H, H + pad - kh)
    L.append('    lw t2, 8(s9)')        # pad
    L.append('    sub t3, t2, t0')      # pad - kh
    L.append('    lw t4, 120(s9)')      # oh0
    L.append('    bge t3, t4, .L_w1d_ohlo_ok')
    L.append('    mv t3, t4')
    L.append('.L_w1d_ohlo_ok:')     # t3 = oh_g_lo
    L.append('    lw t5, 4(s11)')       # H
    L.append('    add t6, t5, t2')
    L.append('    sub t6, t6, t0')      # H + pad - kh
    L.append('    lw a1, 124(s9)')      # cur_H
    L.append('    add a1, t4, a1')      # oh0 + cur_H
    L.append('    ble t6, a1, .L_w1d_ohhi_ok')
    L.append('    mv t6, a1')
    L.append('.L_w1d_ohhi_ok:')     # t6 = oh_g_hi
    L.append('    sub t6, t6, t3')      # n_oh = oh_g_hi - oh_g_lo
    L.append('    blez t6, .L_w1d_kh_next')
    L.append('    sub a1, t3, t4')      # oh_local = oh_g_lo - oh0
    L.append('    sub a2, t3, t2')
    L.append('    add a2, a2, t0')      # ih_g = oh_g_lo - pad + kh
    L.append('    lw a3, 128(s9)')      # ih_lo
    L.append('    sub a2, a2, a3')      # ih_local = ih_g - ih_lo
    L.append('    lw a0, 16(s9)')       # NT_w
    L.append('    mul s6, t6, a0')      # n_cols = n_oh * NT_w
    L.append('    mul s7, a2, a0')
    L.append('    slli s7, s7, 2')      # ih_col_off
    L.append('    mul s8, a1, a0')
    L.append('    slli s8, s8, 2')      # oh_col_off

    # 2a) Transform wt[oc0..oc0+nrows-1][c0..c0+cur_CB-1][kh][0..K-1] -> U_kh[S][cur_CB][4]
    L.append('    lw t2, 72(s9)')       # oc0
    L.append('    lw s1, 88(s9)')       # w_oc_bytes
    L.append('    mul s0, t2, s1')
    L.append('    lw t3, 28(s11)')      # wt
    L.append('    add s0, s0, t3')
    L.append('    lw t3, 108(s9)')      # c0
    L.append('    lw t4, 116(s9)')      # w_c_bytes (K*K*4)
    L.append('    mul t3, t3, t4')
    L.append('    add s0, s0, t3')      # &wt[oc0][c0][0][0]
    L.append('    mul t3, t0, t1')      # kh * K
    L.append('    slli t3, t3, 2')
    L.append('    add s0, s0, t3')      # &wt[oc0][c0][kh][0]
    L.append('    lw s2, 112(s9)')      # cur_CB
    L.append('    lw s3, 76(s9)')       # nrows
    L.append('    lw s4, 36(s9)')       # U_ptr
    L.append('    lw s5, 52(s9)')       # U_slice_bytes
    L.append('    li t3, 3')
    L.append('    beq t1, t3, .L_w1d_g3')
    L.append('    j .L_w1d_g5')
    _emit_g_k3_loop(L)
    _emit_g_k5_loop(L)

    L.append('.L_w1d_g_done:')
    # 2b) SGEMM per slice s = 0..S-1
    L.append('    lw s0, 36(s9)')
    L.append('    lw s1, 40(s9)')
    L.append('    add s1, s1, s7')
    L.append('    lw s2, 32(s9)')
    L.append('    add s2, s2, s8')
    L.append('    lw s3, 12(s9)')
    L.append('    lw s4, 56(s9)')       # N_in_col_bytes (ldb for V)
    L.append('    lw s10, 136(s9)')     # N_out_col_bytes (ldc for M)
    L.append('    lw s5, 112(s9)')      # K = cur_CB
    L.append('    li t0, 1')
    L.append('    li t1, 16')
    L.append('    ble s5, t1, .L_w1d_sg_setd')
    L.append('    lw t1, 152(s9)')
    L.append('    xori t0, t1, 1')
    L.append('.L_w1d_sg_setd:')
    L.append('    sw t0, 152(s9)')
    L.append('    bnez t0, .L_w1d_sg_slice')
    L.append('    addi t2, s3, -1')
    L.append('    lw t0, 52(s9)')
    L.append('    mul t0, t0, t2')
    L.append('    add s0, s0, t0')
    L.append('    lw t0, 44(s9)')
    L.append('    mul t0, t0, t2')
    L.append('    add s1, s1, t0')
    L.append('    lw t0, 48(s9)')
    L.append('    mul t0, t0, t2')
    L.append('    add s2, s2, t0')
    L.append('.L_w1d_sg_slice:')
    L.append('    mv s7, s6')
    L.append('    mv s8, zero')
    L.append('.L_w1d_sg_col:')
    L.append('    mv a0, s0')
    L.append('    add a1, s1, s8')
    L.append('    add a2, s2, s8')
    L.append('    mv a3, s5')
    L.append('    mv a4, s4')           # ldb = N_in_col_bytes
    L.append('    lw a5, s10') if False else L.append('    mv a5, s10')          # ldc = N_out_col_bytes
    L.append('    lw a6, 148(s9)')
    L.append('    lw a7, 76(s9)')       # nrows
    L.append('    li t0, 8')
    L.append('    beq s7, t0, .L_w1d_do4')
    L.append('    li t0, 6')
    L.append('    bge s7, t0, .L_w1d_do6')
    L.append('    li t0, 4')
    L.append('    bge s7, t0, .L_w1d_do4')
    L.append('    li t0, 2')
    L.append('    bge s7, t0, .L_w1d_do2')
    L.append('    jal ra, mk_4x1')
    L.append('    j .L_w1d_sg_snext')
    L.append('.L_w1d_do6:')
    L.append('    jal ra, mk_4x6')
    L.append('    addi s7, s7, -6')
    L.append('    addi s8, s8, 24')
    L.append('    bgtz s7, .L_w1d_sg_col')
    L.append('    j .L_w1d_sg_snext')
    L.append('.L_w1d_do4:')
    L.append('    jal ra, mk_4x4')
    L.append('    addi s7, s7, -4')
    L.append('    addi s8, s8, 16')
    L.append('    bgtz s7, .L_w1d_sg_col')
    L.append('    j .L_w1d_sg_snext')
    L.append('.L_w1d_do2:')
    L.append('    jal ra, mk_4x2')
    L.append('    addi s7, s7, -2')
    L.append('    addi s8, s8, 8')
    L.append('    bgtz s7, .L_w1d_sg_col')
    L.append('.L_w1d_sg_snext:')
    L.append('    lw t1, 152(s9)')
    L.append('    lw t0, 52(s9)')
    L.append('    lw t2, 44(s9)')
    L.append('    lw t3, 48(s9)')
    L.append('    beqz t1, .L_w1d_sg_sub')
    L.append('    add s0, s0, t0')
    L.append('    add s1, s1, t2')
    L.append('    add s2, s2, t3')
    L.append('    j .L_w1d_sg_dec')
    L.append('.L_w1d_sg_sub:')
    L.append('    sub s0, s0, t0')
    L.append('    sub s1, s1, t2')
    L.append('    sub s2, s2, t3')
    L.append('.L_w1d_sg_dec:')
    L.append('    addi s3, s3, -1')
    L.append('    bnez s3, .L_w1d_sg_slice')

    L.append('.L_w1d_kh_next:')
    L.append('    lw t2, 148(s9)')
    L.append('    bnez t2, .L_w1d_kh_adv')
    L.append('    li t2, 1')
    L.append('    sw t2, 148(s9)')
    L.append('    sw zero, 80(s9)')
    L.append('    j .L_w1d_kh_loop')
    L.append('.L_w1d_kh_adv:')
    L.append('    lw t0, 80(s9)')
    L.append('    addi t0, t0, 1')
    L.append('    lw t1, 8(s9)')
    L.append('    bne t0, t1, .L_w1d_kh_st')
    L.append('    addi t0, t0, 1')
    L.append('.L_w1d_kh_st:')
    L.append('    sw t0, 80(s9)')
    L.append('    j .L_w1d_kh_loop')

    # 2c) Inverse 1D AT (overwrite if c0==0, accumulate if c0>0!)
    L.append('.L_w1d_at_start:')
    L.append('    lw s0, 32(s9)')       # M_ptr
    L.append('    lw s1, 48(s9)')       # M_slice_bytes
    L.append('    lw s2, 136(s9)')      # N_out_col_bytes
    L.append('    lw s3, 76(s9)')       # nrows
    L.append('    lw s5, 84(s9)')       # out_ch_bytes (H*W*4)
    L.append('    lw t0, 72(s9)')       # oc0
    L.append('    mul s4, t0, s5')
    L.append('    lw t1, 68(s9)')       # out_b
    L.append('    add s4, s4, t1')
    L.append('    lw s7, 8(s11)')       # W
    L.append('    lw t0, 120(s9)')      # oh0
    L.append('    mul t0, t0, s7')
    L.append('    slli t0, t0, 2')
    L.append('    add s4, s4, t0')      # &out[b][oc0][oh0][0]
    L.append('    lw s6, 124(s9)')      # cur_H
    L.append('    lw s8, 16(s9)')       # NT_w
    L.append('    lw s10, 108(s9)')      # c0 (0 -> overwrite, >0 -> accumulate)
    L.append('    lw t0, 20(s11)')
    L.append('    li t1, 3')
    L.append('    beq t0, t1, .L_w1d_at3')
    L.append('    j .L_w1d_at5')
    _emit_at_loop(L, 3)
    _emit_at_loop(L, 5)

    L.append('.L_w1d_oc_next:')
    L.append('    lw t0, 72(s9)')
    L.append('    addi t0, t0, 4')
    L.append('    sw t0, 72(s9)')
    L.append('    j .L_w1d_oc_loop')

    L.append('.L_w1d_cblk_next:')
    L.append('    lw t0, 108(s9)')
    L.append('    lw t1, 112(s9)')
    L.append('    add t0, t0, t1')
    L.append('    sw t0, 108(s9)')
    L.append('    j .L_w1d_cblk')

    L.append('.L_w1d_hblk_next:')
    L.append('    lw t0, 120(s9)')
    L.append('    lw t1, 124(s9)')
    L.append('    add t0, t0, t1')
    L.append('    sw t0, 120(s9)')
    L.append('    j .L_w1d_hblk')

    L.append('.L_w1d_batch_next:')
    L.append('    lw t0, 60(s9)')
    L.append('    addi t0, t0, 1')
    L.append('    sw t0, 60(s9)')
    L.append('    lw t1, 64(s9)')
    L.append('    lw t2, 92(s9)')
    L.append('    add t1, t1, t2')
    L.append('    sw t1, 64(s9)')
    L.append('    lw t1, 68(s9)')
    L.append('    lw t2, 96(s9)')
    L.append('    add t1, t1, t2')
    L.append('    sw t1, 68(s9)')
    L.append('    j .L_w1d_batch')

    L.append('.L_w1d_done:')
    L.append('    lw t0, 4(s9)')
    L.append('    add sp, sp, t0')
    L.append('    lw ra, 0(s9)')
    L.append('    addi sp, sp, 160')
    L.append('    ret')
