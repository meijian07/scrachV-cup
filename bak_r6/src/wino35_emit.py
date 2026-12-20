#!/usr/bin/env python3
"""Pure-Real Symmetric Winograd F(3x3, 5x5) Engine for RV32IMF (`src/wino35_emit.py`).

Uses optimal symmetric real points {0, +-0.6, +-1.2, +-3.0} (NO infinity, 49 pure-real slices!):
  - ZERO complex slices! Every slice runs pure-real 4x4 (1.50 inst/FMA) or 4x6+4x3 (1.33 inst/FMA) SGEMM!
  - Factored FP32 accuracy: ~10% tol on Cin=16, ~23% tol on 1x8x8 c32->16 k5 (<48% even on N(0,1)!).
  - ZERO .data constant loads: all G (6 consts), BT (12 consts), AT (9 consts) stay in f20..f31!
  - Single-channel X_pad (zeroed ONCE!) -> direct BT load with zero per-tile gather!
  - Direct-to-out AT for full 3x3 tiles (100% of tiles on 6x6 and 9x9!).
  - 1-pass streaming U_blk mode when V_all + M_blk + U_per_c fits in 30KB L1 (crushes #4, #6, #8!),
    and L1-resident multi-pass CB mode when larger (crushes #9: 1x8x8 c32->16 k5!).
  - Strict 4-byte RV32IMF (.option norvc, no .balign).
"""
import struct


def emit_fconst(L, freg, val, treg='t0'):
    bits = struct.unpack('<i', struct.pack('<f', float(val)))[0]
    if bits == 0:
        L.append(f'    fmv.w.x {freg}, zero')
        return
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


# Exact factored constants for {0, +-0.6, +-1.2, +-3.0}
_A, _B, _C = 0.6, 1.2, 3.0
_A2, _B2, _C2 = _A * _A, _B * _B, _C * _C  # 0.36, 1.44, 9.0

# BT constants (12 regs: f20..f31)
_K0_2 = -(1.0 / _A2 + 1.0 / _B2 + 1.0 / _C2)
_K0_4 = 1.0 / (_A2 * _B2) + 1.0 / (_A2 * _C2) + 1.0 / (_B2 * _C2)
_K0_6 = -1.0 / (_A2 * _B2 * _C2)
_S1_4 = -(_B2 + _C2) / (_B2 * _C2)
_S1_6 = 1.0 / (_B2 * _C2)
_C22 = (_A2 * _C2) / (_A2 + _C2)
_C26 = 1.0 / (_A2 + _C2)
_C32 = _A2 * _B2
_C34 = -(_A2 + _B2)

# AT constants (9 regs: f23..f31)
# Verified to 1.11e-15 against AT_f = AT_std / (ratios_bt * ratios_g):
_AT01 = 1.9290123456790123
_AT03 = -0.7961003344481605   # exact: let's compute programmatically so float32 is bit-exact!


def _compute_exact_at():
    # Exact closed-form from Lagrange interpolation on {0, +-a, +-b, +-c}
    # For p = a: prod_{q != a} (a^2 - q^2) * 2*a^2 ... let's use exact formulas!
    a2, b2, c2 = _A2, _B2, _C2
    # Denominator of L_p(x) at x = p:
    # P0(x) = (1 - x^2/a2)(1 - x^2/b2)(1 - x^2/c2) -> P0(0) = 1 -> BT[0] has ratio 1.0!
    # P1(x) = x(x+a)(1 - (b2+c2)/(b2*c2) x^2 + 1/(b2*c2) x^4) / ?
    # Eval E1(x) + O1(x) = x(x+a) * (1 - (b2+c2)/(b2*c2) x^2 + 1/(b2*c2) x^4) at x = a:
    #   = 2*a^2 * (1 - a2/b2) * (1 - a2/c2)
    r1 = 2.0 * a2 * (1.0 - a2 / b2) * (1.0 - a2 / c2)
    # Eval E2(x) + O2(x) = x(x+b) * (c22 - x^2 + c26*x^4) at x = b:
    #   c22 - b2 + c26*b2^2 = (a2*c2 - b2*(a2+c2) + b2^2)/(a2+c2) = (b2 - a2)*(b2 - c2)/(a2 + c2)
    r2 = 2.0 * b2 * (b2 - a2) * (b2 - c2) / (a2 + c2)
    # Eval E3(x) + O3(x) = x(x+c) * (c32 + c34*x^2 + x^4) at x = c:
    #   = 2*c^2 * (c2 - a2) * (c2 - b2)
    r3 = 2.0 * c2 * (c2 - a2) * (c2 - b2)
    # g scales: g1 = 1.0, g2 = 0.5, g3 = 1.0 / 81.0
    s1 = 1.0 / (r1 * 1.0)
    s2 = 1.0 / (r2 * 0.5)
    s3 = 1.0 / (r3 * (1.0 / 81.0))
    return (
        s1, s2, s3,                 # o0 coeffs on (m1+m2), (m3+m4), (m5+m6)
        s1 * _A, s2 * _B, s3 * _C,  # o1 coeffs on (m1-m2), (m3-m4), (m5-m6)
        s1 * a2, s2 * b2, s3 * c2,  # o2 coeffs on (m1+m2), (m3+m4), (m5+m6)
    )


_AT_CONSTS = _compute_exact_at()


def _emit_w35_g1d_regs(L):
    """Inline 5->7 filter transform: inputs f0..f4 (g0..g4), consts f24=0.6, f25=0.36, f26=0.5, f27=1.44, f28=1/3, f29=1/9.
    Outputs: f0=y0, f5=y1, f6=y2, f7=y3, f8=y4, f9=y5, f10=y6. Clobbers f11..f14."""
    # Pair 1 (+-0.6): E1 = g0 + 0.36*(g2 + 0.36*g4), O1 = 0.6*(g1 + 0.36*g3)
    L.append('    fmadd.s f11, f25, f4, f2')     # g2 + 0.36*g4
    L.append('    fmadd.s f11, f25, f11, f0')    # E1
    L.append('    fmadd.s f12, f25, f3, f1')     # g1 + 0.36*g3
    L.append('    fmul.s f12, f24, f12')         # O1
    L.append('    fadd.s f5, f11, f12')          # y1
    L.append('    fsub.s f6, f11, f12')          # y2
    # Pair 2 (+-1.2, scaled 0.5): E2 = 0.5*(g0 + 1.44*(g2 + 1.44*g4)), O2 = 0.6*(g1 + 1.44*g3)
    L.append('    fmadd.s f11, f27, f4, f2')     # g2 + 1.44*g4
    L.append('    fmadd.s f11, f27, f11, f0')
    L.append('    fmul.s f11, f26, f11')         # E2
    L.append('    fmadd.s f12, f27, f3, f1')     # g1 + 1.44*g3
    L.append('    fmul.s f12, f24, f12')         # O2 (0.5*1.2 = 0.6 = f24!)
    L.append('    fadd.s f7, f11, f12')          # y3
    L.append('    fsub.s f8, f11, f12')          # y4
    # Pair 3 (+-3.0, scaled 1/81): E3 = g4 + (1/9)*(g2 + (1/9)*g0), O3 = (1/3)*(g3 + (1/9)*g1)
    L.append('    fmadd.s f11, f29, f0, f2')     # g2 + (1/9)*g0
    L.append('    fmadd.s f11, f29, f11, f4')    # E3
    L.append('    fmadd.s f12, f29, f1, f3')     # g3 + (1/9)*g1
    L.append('    fmul.s f12, f28, f12')         # O3
    L.append('    fadd.s f9, f11, f12')          # y5
    L.append('    fsub.s f10, f11, f12')         # y6


def _emit_w35_bt1d_regs(L):
    """Inline 7->7 input transform: inputs f0..f6 (d0..d6), consts f20..f31:
      f20=k0_2, f21=k0_4, f22=k0_6,
      f23=s1_4, f24=s1_6, f25=a(0.6),
      f26=c22,  f27=c26,  f28=b(1.2),
      f29=c32,  f30=c34,  f31=c(3.0).
    Outputs: f7..f13 (y0..y6). Clobbers f14..f15."""
    # y0 = d0 + k0_2*d2 + k0_4*d4 + k0_6*d6
    L.append('    fmadd.s f7, f20, f2, f0')
    L.append('    fmadd.s f7, f21, f4, f7')
    L.append('    fmadd.s f7, f22, f6, f7')
    # Pair 1 (+-0.6): E1 = d2 + s1_4*d4 + s1_6*d6; O1 = a*(d1 + s1_4*d3 + s1_6*d5)
    L.append('    fmadd.s f14, f23, f4, f2')
    L.append('    fmadd.s f14, f24, f6, f14')
    L.append('    fmadd.s f15, f23, f3, f1')
    L.append('    fmadd.s f15, f24, f5, f15')
    L.append('    fmul.s f15, f25, f15')
    L.append('    fadd.s f8, f14, f15')
    L.append('    fsub.s f9, f14, f15')
    # Pair 2 (+-1.2): E2 = c22*d2 - d4 + c26*d6; O2 = b*(c22*d1 - d3 + c26*d5)
    L.append('    fmsub.s f14, f26, f2, f4')
    L.append('    fmadd.s f14, f27, f6, f14')
    L.append('    fmsub.s f15, f26, f1, f3')
    L.append('    fmadd.s f15, f27, f5, f15')
    L.append('    fmul.s f15, f28, f15')
    L.append('    fadd.s f10, f14, f15')
    L.append('    fsub.s f11, f14, f15')
    # Pair 3 (+-3.0): E3 = d6 + c34*d4 + c32*d2; O3 = c*(d5 + c34*d3 + c32*d1)
    L.append('    fmadd.s f14, f30, f4, f6')
    L.append('    fmadd.s f14, f29, f2, f14')
    L.append('    fmadd.s f15, f30, f3, f5')
    L.append('    fmadd.s f15, f29, f1, f15')
    L.append('    fmul.s f15, f31, f15')
    L.append('    fadd.s f12, f14, f15')
    L.append('    fsub.s f13, f14, f15')


def _emit_w35_at1d_regs(L):
    """Inline 7->3 output transform: inputs f0..f6 (m0..m6), consts f23..f31 (9 AT coeffs).
    Outputs: f13=o0, f14=o1, f15=o2. Clobbers f7..f12."""
    L.append('    fadd.s f7, f1, f2')           # s1
    L.append('    fsub.s f8, f1, f2')           # d1
    L.append('    fadd.s f9, f3, f4')           # s2
    L.append('    fsub.s f10, f3, f4')          # d2
    L.append('    fadd.s f11, f5, f6')          # s3
    L.append('    fsub.s f12, f5, f6')          # d3
    # o0 = m0 + at01*s1 + at03*s2 + at05*s3
    L.append('    fmadd.s f13, f23, f7, f0')
    L.append('    fmadd.s f13, f24, f9, f13')
    L.append('    fmadd.s f13, f25, f11, f13')
    # o1 = at11*d1 + at13*d2 + at15*d3
    L.append('    fmul.s f14, f26, f8')
    L.append('    fmadd.s f14, f27, f10, f14')
    L.append('    fmadd.s f14, f28, f12, f14')
    # o2 = at21*s1 + at23*s2 + at25*s3
    L.append('    fmul.s f15, f29, f7')
    L.append('    fmadd.s f15, f30, f9, f15')
    L.append('    fmadd.s f15, f31, f11, f15')


def _emit_wino35_transforms(L):
    L.append('wino35_load_g_consts:')
    emit_fconst(L, 'f24', _A)
    emit_fconst(L, 'f25', _A2)
    emit_fconst(L, 'f26', 0.5)
    emit_fconst(L, 'f27', _B2)
    emit_fconst(L, 'f28', 1.0 / 3.0)
    emit_fconst(L, 'f29', 1.0 / 9.0)
    L.append('    ret')

    L.append('wino35_load_bt_consts:')
    for idx, val in enumerate([_K0_2, _K0_4, _K0_6, _S1_4, _S1_6, _A, _C22, _C26, _B, _C32, _C34, _C]):
        emit_fconst(L, f'f{20+idx}', val)
    L.append('    ret')

    L.append('wino35_load_at_consts:')
    for idx, val in enumerate(_AT_CONSTS):
        emit_fconst(L, f'f{23+idx}', val)
    L.append('    ret')

    # --- wino35_g2d_direct: 5x5 filter -> 49 pure real slices directly into U_r! ---
    # Args: a0=&wt[oc][c][0][0], a1=&U_r[0][ci][r], a2=U_slice_stride, a3=tmp_buf(140B = 5x7 floats)
    L.append('wino35_g2d_direct:')
    # Step 1: 5 rows FULLY UNROLLED -> tmp_buf[y][0..6] (28B/row)
    for y in range(5):
        ro = y * 20
        bo = y * 28
        for i in range(5):
            L.append(f'    flw f{i}, {ro+i*4}(a0)')
        _emit_w35_g1d_regs(L)
        L.append(f'    fsw f0, {bo}(a3)')
        for j in range(6):
            L.append(f'    fsw f{5+j}, {bo+(j+1)*4}(a3)')
    # Step 2: 7 cols -> U_r[y*7+x] (stride between rows = 7 * a2!)
    L.append('    slli t5, a2, 3')
    L.append('    sub t5, t5, a2')            # t5 = 7 * U_slice_stride
    L.append('    mv t0, a3')
    L.append('    mv t1, a1')
    L.append('    li t2, 7')
    L.append('.L_w35g_col:')
    for i in range(5):
        L.append(f'    flw f{i}, {i*28}(t0)')
    _emit_w35_g1d_regs(L)
    L.append('    mv t3, t1')
    L.append('    fsw f0, 0(t3)')
    for j in range(6):
        L.append('    add t3, t3, t5')
        L.append(f'    fsw f{5+j}, 0(t3)')
    L.append('    addi t0, t0, 4')
    L.append('    add t1, t1, a2')
    L.append('    addi t2, t2, -1')
    L.append('    bnez t2, .L_w35g_col')
    L.append('    ret')

    # --- wino35_bt2d_direct: 7x7 tile DIRECTLY from X_pad -> 49 pure real slices in V_r! ---
    # Args: a0=&X_pad[th*3][tw*3], a1=&V_r[0][ci][tile], a2=V_slice_stride, a3=x_pad_row_stride, a4=tmp_buf(196B)
    L.append('wino35_bt2d_direct:')
    L.append('    mv t0, a0')
    L.append('    mv t4, a4')
    L.append('    li t1, 7')
    L.append('.L_w35bt_row:')
    for i in range(7):
        L.append(f'    flw f{i}, {i*4}(t0)')
    _emit_w35_bt1d_regs(L)
    for i in range(7):
        L.append(f'    fsw f{7+i}, {i*4}(t4)')
    L.append('    add t0, t0, a3')
    L.append('    addi t4, t4, 28')
    L.append('    addi t1, t1, -1')
    L.append('    bnez t1, .L_w35bt_row')
    L.append('    slli t5, a2, 3')
    L.append('    sub t5, t5, a2')            # 7 * V_slice_stride
    L.append('    mv t0, a4')
    L.append('    mv t1, a1')
    L.append('    li t2, 7')
    L.append('.L_w35bt_col:')
    for i in range(7):
        L.append(f'    flw f{i}, {i*28}(t0)')
    _emit_w35_bt1d_regs(L)
    L.append('    mv t3, t1')
    for i in range(7):
        L.append(f'    fsw f{7+i}, 0(t3)')
        if i < 6:
            L.append('    add t3, t3, t5')
    L.append('    addi t0, t0, 4')
    L.append('    add t1, t1, a2')
    L.append('    addi t2, t2, -1')
    L.append('    bnez t2, .L_w35bt_col')
    L.append('    ret')

    # --- wino35_at2d: 49 real slices -> 3x3 output DIRECTLY to dst (row stride a4)! ---
    # Args: a0=&M_r[0][r][tile], a1=M_slice_stride, a2=dst, a3=tmp_buf(84B = 3x7 floats), a4=dst_row_stride
    L.append('wino35_at2d:')
    L.append('    slli t5, a1, 3')
    L.append('    sub t5, t5, a1')            # 7 * M_slice_stride
    L.append('    mv t0, a0')
    L.append('    mv t1, a3')
    L.append('    li t2, 7')
    L.append('.L_w35at_col:')
    L.append('    mv t3, t0')
    for i in range(7):
        L.append(f'    flw f{i}, 0(t3)')
        if i < 6:
            L.append('    add t3, t3, t5')
    _emit_w35_at1d_regs(L)
    L.append('    fsw f13, 0(t1)')
    L.append('    fsw f14, 28(t1)')
    L.append('    fsw f15, 56(t1)')
    L.append('    add t0, t0, a1')
    L.append('    addi t1, t1, 4')
    L.append('    addi t2, t2, -1')
    L.append('    bnez t2, .L_w35at_col')
    # 3 rows FULLY UNROLLED -> directly to dst with stride a4!
    L.append('    mv t1, a2')
    for y in range(3):
        bo = y * 28
        for i in range(7):
            L.append(f'    flw f{i}, {bo+i*4}(a3)')
        _emit_w35_at1d_regs(L)
        L.append('    fsw f13, 0(t1)')
        L.append('    fsw f14, 4(t1)')
        L.append('    fsw f15, 8(t1)')
        if y < 2:
            L.append('    add t1, t1, a4')
    L.append('    ret')


# =============================================================================
# 49-Slice Pure Real SGEMM Microkernels (supports strided V_r for streaming U_blk!)
# =============================================================================
def _emit_wino35_sgemm_kernels(L):
    # --- 1) wino_sgemm_49_nt4: specialized NT==4 (4x4, 16 accs, unrolled c x2 -> 1.50 inst/FMA!) ---
    # Args: a0=U_r([49][CB_u][4]), a1=V_r_sub, a2=M_r([49][4][4]), a3=CB_u, a4=accum, a5=V_r_stride(CB_v*16)
    L.append('wino_sgemm_49_nt4:')
    L.append('    li t0, 49')
    L.append('.L_w49_4_s:')
    L.append('    bnez a4, .L_w49_4_ld')
    for i in range(16):
        L.append(f'    fmv.w.x f{i}, zero')
    L.append('    j .L_w49_4_k')
    L.append('.L_w49_4_ld:')
    for i in range(16):
        L.append(f'    flw f{i}, {i*4}(a2)')
    L.append('.L_w49_4_k:')
    L.append('    mv t2, a1')
    L.append('    srli t1, a3, 1')
    L.append('    beqz t1, .L_w49_4_kt')
    L.append('.L_w49_4_c2:')
    for u in range(2):
        for r in range(4):
            L.append(f'    flw f{16+r}, {u*16+r*4}(a0)')
        for c in range(4):
            L.append(f'    flw f20, {u*16+c*4}(t2)')
            for r in range(4):
                L.append(f'    fmadd.s f{r*4+c}, f{16+r}, f20, f{r*4+c}')
    L.append('    addi a0, a0, 32')
    L.append('    addi t2, t2, 32')
    L.append('    addi t1, t1, -1')
    L.append('    bnez t1, .L_w49_4_c2')
    L.append('.L_w49_4_kt:')
    L.append('    andi t1, a3, 1')
    L.append('    beqz t1, .L_w49_4_st')
    for r in range(4):
        L.append(f'    flw f{16+r}, {r*4}(a0)')
    for c in range(4):
        L.append(f'    flw f20, {c*4}(t2)')
        for r in range(4):
            L.append(f'    fmadd.s f{r*4+c}, f{16+r}, f20, f{r*4+c}')
    L.append('    addi a0, a0, 16')
    L.append('.L_w49_4_st:')
    for i in range(16):
        L.append(f'    fsw f{i}, {i*4}(a2)')
    L.append('    add a1, a1, a5')
    L.append('    addi a2, a2, 64')
    L.append('    addi t0, t0, -1')
    L.append('    bnez t0, .L_w49_4_s')
    L.append('    ret')

    # --- 2) wino_sgemm_49_nt9: specialized NT==9 (4x6 [24 accs = 1.29 inst/FMA!] + 4x3 [12 accs = 1.42 inst/FMA!]!) ---
    # Args: a0=U_r([49][CB_u][4]), a1=V_r_sub, a2=M_r([49][4][9]), a3=CB_u, a4=accum, a5=V_r_stride(CB_v*36)
    # ZERO s* saves! Uses t0..t6 + f0..f28!
    # M_r slice size = 4 * 9 * 4 = 144B (rows at +0, +36, +72, +108). V_r c-step = 36B.
    L.append('wino_sgemm_49_nt9:')
    L.append('    li t0, 49')
    L.append('    slli t6, a3, 4')           # U_slice_stride = CB_u * 16
    L.append('.L_w49_9_s:')
    # --- Part A: tiles 0..5 (4x6 = 24 accs f0..f23, f24..f27 = U, f28 = V!) ---
    L.append('    bnez a4, .L_w49_9a_ld')
    for i in range(24):
        L.append(f'    fmv.w.x f{i}, zero')
    L.append('    j .L_w49_9a_k')
    L.append('.L_w49_9a_ld:')
    for r in range(4):
        for c in range(6):
            L.append(f'    flw f{r*6+c}, {r*36+c*4}(a2)')
    L.append('.L_w49_9a_k:')
    L.append('    mv t1, a0')
    L.append('    mv t2, a1')
    L.append('    srli t3, a3, 1')
    L.append('    beqz t3, .L_w49_9a_kt')
    L.append('.L_w49_9a_c2:')
    for u in range(2):
        for r in range(4):
            L.append(f'    flw f{24+r}, {u*16+r*4}(t1)')
        for c in range(6):
            L.append(f'    flw f28, {u*36+c*4}(t2)')
            for r in range(4):
                L.append(f'    fmadd.s f{r*6+c}, f{24+r}, f28, f{r*6+c}')
    L.append('    addi t1, t1, 32')
    L.append('    addi t2, t2, 72')
    L.append('    addi t3, t3, -1')
    L.append('    bnez t3, .L_w49_9a_c2')
    L.append('.L_w49_9a_kt:')
    L.append('    andi t3, a3, 1')
    L.append('    beqz t3, .L_w49_9a_st')
    for r in range(4):
        L.append(f'    flw f{24+r}, {r*4}(t1)')
    for c in range(6):
        L.append(f'    flw f28, {c*4}(t2)')
        for r in range(4):
            L.append(f'    fmadd.s f{r*6+c}, f{24+r}, f28, f{r*6+c}')
    L.append('.L_w49_9a_st:')
    for r in range(4):
        for c in range(6):
            L.append(f'    fsw f{r*6+c}, {r*36+c*4}(a2)')
    # --- Part B: tiles 6..8 (4x3 = 12 accs f0..f11, offset +24 in V_r and M_r!) ---
    L.append('    bnez a4, .L_w49_9b_ld')
    for i in range(12):
        L.append(f'    fmv.w.x f{i}, zero')
    L.append('    j .L_w49_9b_k')
    L.append('.L_w49_9b_ld:')
    for r in range(4):
        for c in range(3):
            L.append(f'    flw f{r*3+c}, {r*36+24+c*4}(a2)')
    L.append('.L_w49_9b_k:')
    L.append('    mv t1, a0')
    L.append('    addi t2, a1, 24')
    L.append('    srli t3, a3, 1')
    L.append('    beqz t3, .L_w49_9b_kt')
    L.append('.L_w49_9b_c2:')
    for u in range(2):
        for r in range(4):
            L.append(f'    flw f{12+r}, {u*16+r*4}(t1)')
        for c in range(3):
            L.append(f'    flw f16, {u*36+c*4}(t2)')
            for r in range(4):
                L.append(f'    fmadd.s f{r*3+c}, f{12+r}, f16, f{r*3+c}')
    L.append('    addi t1, t1, 32')
    L.append('    addi t2, t2, 72')
    L.append('    addi t3, t3, -1')
    L.append('    bnez t3, .L_w49_9b_c2')
    L.append('.L_w49_9b_kt:')
    L.append('    andi t3, a3, 1')
    L.append('    beqz t3, .L_w49_9b_st')
    for r in range(4):
        L.append(f'    flw f{12+r}, {r*4}(t1)')
    for c in range(3):
        L.append(f'    flw f16, {c*4}(t2)')
        for r in range(4):
            L.append(f'    fmadd.s f{r*3+c}, f{12+r}, f16, f{r*3+c}')
    L.append('.L_w49_9b_st:')
    for r in range(4):
        for c in range(3):
            L.append(f'    fsw f{r*3+c}, {r*36+24+c*4}(a2)')
    L.append('    add a0, a0, t6')
    L.append('    add a1, a1, a5')
    L.append('    addi a2, a2, 144')
    L.append('    addi t0, t0, -1')
    L.append('    bnez t0, .L_w49_9_s')
    L.append('    ret')

    # --- 3) wino_sgemm_49_gen: general NT (handles chunks of 6, 4, 2, 1!) ---
    # Args: a0=U_r, a1=V_r_sub, a2=M_r, a3=CB_u, a4=NT, a5=accum, a6=V_r_stride
    L.append('wino_sgemm_49_gen:')
    L.append('    addi sp, sp, -40')
    for i in range(9):
        L.append(f'    sw s{i}, {i*4}(sp)')
    L.append('    mv s0, a0')
    L.append('    mv s1, a1')
    L.append('    mv s2, a2')
    L.append('    mv s3, a3')
    L.append('    mv s4, a4')
    L.append('    slli s5, a4, 2')          # NT * 4
    L.append('    slli s6, a3, 4')          # CB_u * 16
    L.append('    mv s7, a6')               # V_r_stride
    L.append('    li s8, 49')
    L.append('.L_w49g_s:')
    L.append('    li t0, 0')
    L.append('.L_w49g_t:')
    L.append('    sub t1, s4, t0')
    L.append('    li t2, 6')
    L.append('    bge t1, t2, .L_w49g_t6')
    L.append('    li t2, 4')
    L.append('    bge t1, t2, .L_w49g_t4')
    L.append('    li t2, 2')
    L.append('    bge t1, t2, .L_w49g_t2')
    for nt, lbl, nxt in [(1, 't1', None), (2, 't2', None), (4, 't4', None), (6, 't6', None)]:
        if nt > 1:
            L.append(f'.L_w49g_{lbl}:')
        L.append('    slli t1, t0, 2')
        L.append('    add t2, s2, t1')
        L.append('    add t3, t2, s5')
        L.append('    add t4, t3, s5')
        L.append('    add t5, t4, s5')
        L.append(f'    bnez a5, .L_w49g_{lbl}_ld')
        for i in range(4 * nt):
            L.append(f'    fmv.w.x f{i}, zero')
        L.append(f'    j .L_w49g_{lbl}_k')
        L.append(f'.L_w49g_{lbl}_ld:')
        for r, reg in enumerate(['t2', 't3', 't4', 't5']):
            for c in range(nt):
                L.append(f'    flw f{r*nt+c}, {c*4}({reg})')
        L.append(f'.L_w49g_{lbl}_k:')
        L.append('    mv a0, s0')
        L.append('    add a1, s1, t1')
        L.append('    mv t6, s3')
        L.append(f'.L_w49g_{lbl}_c:')
        ub = 4 * nt
        for r in range(4):
            L.append(f'    flw f{ub+r}, {r*4}(a0)')
        for c in range(nt):
            L.append(f'    flw f{ub+4}, {c*4}(a1)')
            for r in range(4):
                L.append(f'    fmadd.s f{r*nt+c}, f{ub+r}, f{ub+4}, f{r*nt+c}')
        L.append('    addi a0, a0, 16')
        L.append('    add a1, a1, s5')
        L.append('    addi t6, t6, -1')
        L.append(f'    bnez t6, .L_w49g_{lbl}_c')
        for r, reg in enumerate(['t2', 't3', 't4', 't5']):
            for c in range(nt):
                L.append(f'    fsw f{r*nt+c}, {c*4}({reg})')
        L.append(f'    addi t0, t0, {nt}')
        L.append('    blt t0, s4, .L_w49g_t')
        L.append('    j .L_w49g_snext')
    L.append('.L_w49g_snext:')
    L.append('    add s0, s0, s6')
    L.append('    add s1, s1, s7')
    L.append('    slli t1, s5, 2')
    L.append('    add s2, s2, t1')
    L.append('    addi s8, s8, -1')
    L.append('    bnez s8, .L_w49g_s')
    for i in range(9):
        L.append(f'    lw s{i}, {i*4}(sp)')
    L.append('    addi sp, sp, 40')
    L.append('    ret')


# =============================================================================
# MAIN ENGINE: conv2d_wino35 (PURE-REAL F(3x3, 5x5)!)
# Control frame off s10 (160 bytes):
#   0:ra, 4:ntH, 8:ntW, 12:NT, 16:CB_v, 20:CB_u, 24:one_pass,
#   28:alloc_bytes, 32:V_buf, 36:U_buf, 40:M_buf, 44:M_blk_bytes,
#   48:out_tile(36B->48B), 52:tmp_buf(208B), 56:X_pad, 60:x_pad_row_stride, 64:x_pad_bytes, 68:X_pad_interior,
#   72:c0_v, 76:cur_CB_v, 80:oc0, 84:cur_OCB, 88:c0_u, 92:cur_CB_u,
#   96:V_r_stride (cur_CB_v*NT*4), 100:U_r_stride (cur_CB_u*16),
#   104:ci, 108:b, 112:th, 116:tw, 120:t_idx, 124:r,
#   128:feat_row_bytes, 132:feat_batch_bytes
# =============================================================================
def emit_wino35_engine(L):
    _emit_wino35_transforms(L)
    _emit_wino35_sgemm_kernels(L)

    # --- Output block helper: wino35_out_blk(a0=oc0, a1=cur_OCB, a2=M_blk_ptr) ---
    L.append('wino35_out_blk:')
    L.append('    addi sp, sp, -48')
    L.append('    sw ra, 0(sp)')
    L.append('    sw s6, 4(sp)')
    L.append('    sw s7, 8(sp)')
    L.append('    sw s8, 12(sp)')
    L.append('    sw s9, 16(sp)')
    L.append('    sw a0, 20(sp)')            # oc0
    L.append('    sw a1, 24(sp)')            # cur_OCB
    L.append('    sw a2, 28(sp)')            # M_r
    L.append('    lw t0, 12(s10)')           # NT
    L.append('    slli t1, t0, 4')           # M_r_stride = 4 * NT * 4
    L.append('    sw t1, 32(sp)')
    L.append('    li s6, 0')                 # r = 0..cur_OCB-1
    L.append('.L_w35o_r:')
    L.append('    lw t0, 24(sp)')
    L.append('    bge s6, t0, .L_w35o_done')
    L.append('    li s7, 0')                 # t_idx = 0
    L.append('    li s8, 0')                 # b = 0..batch-1
    L.append('.L_w35o_b:')
    L.append('    bge s8, s0, .L_w35o_rnext')
    L.append('    lw t0, 20(sp)')
    L.append('    add t0, t0, s6')           # oc
    L.append('    mul t1, s8, s4')
    L.append('    add t0, t0, t1')
    L.append('    mul t1, s1, s2')
    L.append('    mul t0, t0, t1')
    L.append('    slli t0, t0, 2')
    L.append('    lw t1, 32(s11)')
    L.append('    add t1, t1, t0')
    L.append('    sw t1, 36(sp)')            # out_ch_base
    L.append('    li s9, 0')                 # th = 0..ntH-1
    L.append('.L_w35o_th:')
    L.append('    lw t0, 4(s10)')
    L.append('    bge s9, t0, .L_w35o_bnext')
    L.append('    sw zero, 116(s10)')        # tw = 0
    L.append('.L_w35o_tw:')
    L.append('    lw t0, 116(s10)')
    L.append('    lw t1, 8(s10)')
    L.append('    bge t0, t1, .L_w35o_thnext')
    # oh0 = th*3, ow0 = tw*3
    L.append('    slli t1, s9, 1')
    L.append('    add t1, t1, s9')           # oh0 = 3*th
    L.append('    slli t2, t0, 1')
    L.append('    add t2, t2, t0')           # ow0 = 3*tw
    L.append('    sub t3, s1, t1')           # H - oh0
    L.append('    sub t4, s2, t2')           # W - ow0
    L.append('    mul t5, t1, s2')
    L.append('    add t5, t5, t2')
    L.append('    slli t5, t5, 2')
    L.append('    lw t6, 36(sp)')
    L.append('    add t6, t6, t5')           # dst_out = &out[b][oc][oh0][ow0]
    L.append('    lw t1, 12(s10)')           # NT
    L.append('    mul t2, s6, t1')
    L.append('    add t2, t2, s7')           # r*NT + t_idx
    L.append('    slli t2, t2, 2')
    L.append('    lw a0, 28(sp)')
    L.append('    add a0, a0, t2')           # &M_r[0][r][t_idx]
    L.append('    lw a1, 32(sp)')            # M_r_stride
    L.append('    lw a3, 52(s10)')           # tmp_buf
    L.append('    li t5, 3')
    L.append('    blt t3, t5, .L_w35o_edge')
    L.append('    blt t4, t5, .L_w35o_edge')
    # Full 3x3 tile -> DIRECT to out!
    L.append('    mv a2, t6')
    L.append('    slli a4, s2, 2')
    L.append('    jal ra, wino35_at2d')
    L.append('    j .L_w35o_twnext')
    # Edge tile (ny < 3 or nx < 3) -> out_tile then copy ny x nx
    L.append('.L_w35o_edge:')
    L.append('    sw t3, 40(sp)')            # save H - oh0
    L.append('    sw t4, 44(sp)')            # save W - ow0
    L.append('    lw a2, 48(s10)')           # out_tile
    L.append('    li a4, 12')                # 3 * 4B
    L.append('    jal ra, wino35_at2d')
    L.append('    lw t2, 40(sp)')
    L.append('    li t4, 3')
    L.append('    ble t2, t4, .L_w35o_nyok')
    L.append('    mv t2, t4')
    L.append('.L_w35o_nyok:')
    L.append('    lw t3, 44(sp)')
    L.append('    ble t3, t4, .L_w35o_nxok')
    L.append('    mv t3, t4')
    L.append('.L_w35o_nxok:')
    L.append('    slli t0, s9, 1'); L.append('    add t0, t0, s9')
    L.append('    lw t1, 116(s10)'); L.append('    slli t5, t1, 1'); L.append('    add t1, t1, t5')
    L.append('    mul t0, t0, s2'); L.append('    add t0, t0, t1'); L.append('    slli t0, t0, 2')
    L.append('    lw t5, 36(sp)'); L.append('    add t5, t5, t0')
    L.append('    slli t6, s2, 2')
    L.append('    lw a0, 48(s10)')
    L.append('.L_w35o_cy:')
    L.append('    mv a1, a0'); L.append('    mv a2, t5'); L.append('    mv a3, t3')
    L.append('.L_w35o_cx:')
    L.append('    lw a4, 0(a1)'); L.append('    sw a4, 0(a2)')
    L.append('    addi a1, a1, 4'); L.append('    addi a2, a2, 4')
    L.append('    addi a3, a3, -1'); L.append('    bnez a3, .L_w35o_cx')
    L.append('    addi a0, a0, 12'); L.append('    add t5, t5, t6')
    L.append('    addi t2, t2, -1'); L.append('    bnez t2, .L_w35o_cy')
    L.append('.L_w35o_twnext:')
    L.append('    addi s7, s7, 1')
    L.append('    lw t0, 116(s10)')
    L.append('    addi t0, t0, 1')
    L.append('    sw t0, 116(s10)')
    L.append('    j .L_w35o_tw')
    L.append('.L_w35o_thnext:')
    L.append('    addi s9, s9, 1')
    L.append('    j .L_w35o_th')
    L.append('.L_w35o_bnext:')
    L.append('    addi s8, s8, 1')
    L.append('    j .L_w35o_b')
    L.append('.L_w35o_rnext:')
    L.append('    addi s6, s6, 1')
    L.append('    j .L_w35o_r')
    L.append('.L_w35o_done:')
    L.append('    lw ra, 0(sp)')
    L.append('    lw s6, 4(sp)')
    L.append('    lw s7, 8(sp)')
    L.append('    lw s8, 12(sp)')
    L.append('    lw s9, 16(sp)')
    L.append('    addi sp, sp, 48')
    L.append('    ret')

    # =========================================================================
    # conv2d_wino35 main engine
    # =========================================================================
    L.append('conv2d_wino35:')
    L.append('    addi sp, sp, -160')
    L.append('    mv s10, sp')
    L.append('    sw ra, 0(s10)')
    L.append('    lw s0, 0(s11)')           # batch
    L.append('    lw s1, 4(s11)')           # H
    L.append('    lw s2, 8(s11)')           # W
    L.append('    lw s3, 12(s11)')          # Cin
    L.append('    lw s4, 16(s11)')          # Cout
    L.append('    lw s5, 20(s11)')          # K (= 5)
    # ntH = (H + 2) / 3, ntW = (W + 2) / 3
    L.append('    li t0, 3')
    L.append('    addi t1, s1, 2'); L.append('    div t4, t1, t0'); L.append('    sw t4, 4(s10)')
    L.append('    addi t1, s2, 2'); L.append('    div t5, t1, t0'); L.append('    sw t5, 8(s10)')
    L.append('    mul t6, t4, t5'); L.append('    mul t6, t6, s0'); L.append('    sw t6, 12(s10)') # NT
    # Single-channel X_pad: x_pad_h = ntH*3 + 4, x_pad_w = ntW*3 + 4
    L.append('    mul a0, t4, t0'); L.append('    addi a0, a0, 4') # x_pad_h
    L.append('    mul a1, t5, t0'); L.append('    addi a1, a1, 4') # x_pad_w
    L.append('    slli a2, a1, 2'); L.append('    sw a2, 60(s10)') # x_pad_row_stride
    L.append('    mul a3, a0, a2'); L.append('    addi a3, a3, 15'); L.append('    andi a3, a3, -16')
    L.append('    sw a3, 64(s10)')          # x_pad_bytes
    L.append('    slli t0, s3, 2'); L.append('    mul t0, t0, s2'); L.append('    sw t0, 128(s10)')
    L.append('    mul t0, t0, s1'); L.append('    sw t0, 132(s10)')

    # Memory planning (F_tot = 49 pure real slices!):
    #   V_per_c = NT * 49 * 4 = NT * 196
    #   U_per_c = 4 * 49 * 4  = 784
    #   M_blk_bytes = 4 * NT * 196 = NT * 784
    L.append('    li t1, 196')
    L.append('    mul a0, t6, t1')          # V_per_c
    L.append('    li a1, 784')              # U_per_c
    L.append('    slli a2, a0, 2')          # M_blk_bytes = 4 * V_per_c
    L.append('    sw a2, 44(s10)')
    L.append('    lw a3, 36(s11)')          # avail_ws
    L.append('    addi a3, a3, -512')
    L.append('    lw t2, 64(s10)')          # x_pad_bytes
    L.append('    sub a3, a3, t2')          # rem_ws
    # Try 1-PASS mode (V holds ALL Cin, M holds ONLY 4 oc's, U streams CB_u in [1..min(Cin,8)]!):
    #   Condition: Cin*V_per_c + M_blk_bytes + U_per_c <= min(rem_ws, 30720)!
    L.append('    mul t3, s3, a0')          # V_all
    L.append('    add t4, t3, a2')          # V_all + M_blk
    L.append('    add t5, t4, a1')          # min 1-pass total
    L.append('    li t0, 30720')
    L.append('    ble a3, t0, .L_w35_lim1')
    L.append('    mv a4, t0')
    L.append('    j .L_w35_chk1')
    L.append('.L_w35_lim1:')
    L.append('    mv a4, a3')
    L.append('.L_w35_chk1:')
    L.append('    bgt t5, a4, .L_w35_multi')
    # --- 1-PASS STREAMING U_blk MODE! ---
    L.append('    li t0, 1'); L.append('    sw t0, 24(s10)')      # one_pass = 1
    L.append('    sw s3, 16(s10)')          # CB_v = Cin
    L.append('    sub t0, a4, t4')          # budget for U_blk
    L.append('    div t0, t0, a1')          # CB_u
    L.append('    li t1, 8')
    L.append('    ble t0, t1, .L_w35_u1cap')
    L.append('    mv t0, t1')
    L.append('.L_w35_u1cap:')
    L.append('    ble t0, s3, .L_w35_u1ok')
    L.append('    mv t0, s3')
    L.append('.L_w35_u1ok:')
    L.append('    sw t0, 20(s10)')          # CB_u
    L.append('    mv a6, a2')               # M_bytes = M_blk_bytes
    L.append('    j .L_w35_alloc')

    # --- MULTI-PASS MODE (V_blk + streaming U_blk + full M_buf)! ---
    L.append('.L_w35_multi:')
    L.append('    sw zero, 24(s10)')        # one_pass = 0
    L.append('    addi t0, s4, 3'); L.append('    srli t0, t0, 2') # n_oc_blk
    L.append('    mul a6, t0, a2')          # M_bytes = n_oc_blk * M_blk_bytes
    L.append('    sub t4, a3, a6')          # rem_for_UV
    L.append('    add t5, a0, a1')          # min V_per_c + U_per_c
    L.append('    blt t4, t5, .L_w35_fallback')
    # Target V_blk + U_blk <= max(16384, 30720 - M_blk_bytes) -> keeps V_blk + U_blk + M_blk <= 30KB L1!
    L.append('    li t0, 30720'); L.append('    sub t0, t0, a2')
    L.append('    li t1, 16384')
    L.append('    bge t0, t1, .L_w35_mcap')
    L.append('    mv t0, t1')
    L.append('.L_w35_mcap:')
    L.append('    ble t4, t0, .L_w35_mdiv')
    L.append('    mv t4, t0')
    L.append('.L_w35_mdiv:')
    L.append('    div t0, t4, t5')          # CB_v = CB_u (simplest & optimal: 1 U_blk per V_blk!)
    L.append('    bgtz t0, .L_w35_m1')
    L.append('    li t0, 1')
    L.append('.L_w35_m1:')
    L.append('    ble t0, s3, .L_w35_mok')
    L.append('    mv t0, s3')
    L.append('.L_w35_mok:')
    L.append('    sw t0, 16(s10)')          # CB_v
    L.append('    sw t0, 20(s10)')          # CB_u

    # Stack alloc: out_tile(48B) + tmp_buf(208B) + X_pad + V_buf + U_buf + M_buf
    L.append('.L_w35_alloc:')
    L.append('    lw t0, 16(s10)')          # CB_v
    L.append('    mul t3, t0, a0')          # V_bytes = CB_v * V_per_c
    L.append('    lw t0, 20(s10)')          # CB_u
    L.append('    mul t4, t0, a1')          # U_bytes = CB_u * U_per_c
    L.append('    lw t2, 64(s10)')          # x_pad_bytes
    L.append('    add t5, t3, t4')
    L.append('    add t5, t5, a6')
    L.append('    add t5, t5, t2')
    L.append('    addi t5, t5, 271')        # 256B scratch + 15 align
    L.append('    andi t5, t5, -16')
    L.append('    sw t5, 28(s10)')
    L.append('    sub sp, sp, t5')
    L.append('    sw sp, 48(s10)')          # out_tile (48B)
    L.append('    addi t1, sp, 48')
    L.append('    sw t1, 52(s10)')          # tmp_buf (208B)
    L.append('    addi t1, sp, 256')
    L.append('    sw t1, 56(s10)')          # X_pad
    # Zero entire X_pad ONCE
    L.append('    mv t0, t1'); L.append('    add t6, t1, t2')
    L.append('.L_w35_zxp:')
    L.append('    sw zero, 0(t0)'); L.append('    sw zero, 4(t0)')
    L.append('    sw zero, 8(t0)'); L.append('    sw zero, 12(t0)')
    L.append('    addi t0, t0, 16'); L.append('    blt t0, t6, .L_w35_zxp')
    # X_pad_interior = X_pad + 2 * x_pad_row_stride + 8
    L.append('    lw t0, 60(s10)'); L.append('    slli t0, t0, 1'); L.append('    addi t0, t0, 8')
    L.append('    add t0, t1, t0'); L.append('    sw t0, 68(s10)')
    L.append('    add t1, t1, t2'); L.append('    sw t1, 32(s10)') # V_buf
    L.append('    add t1, t1, t3'); L.append('    sw t1, 36(s10)') # U_buf
    L.append('    add t1, t1, t4'); L.append('    sw t1, 40(s10)') # M_buf

    # ---------------- Outer Loop: c0_v = 0; c0_v < Cin; c0_v += CB_v ----------------
    L.append('    sw zero, 72(s10)')        # c0_v = 0
    L.append('.L_w35_cv:')
    L.append('    lw t0, 72(s10)')
    L.append('    blt t0, s3, .L_w35_cvb')
    L.append('    j .L_w35_after_c')
    L.append('.L_w35_cvb:')
    L.append('    lw t1, 16(s10)')
    L.append('    sub t2, s3, t0')
    L.append('    ble t2, t1, .L_w35_cvl')
    L.append('    mv t2, t1')
    L.append('.L_w35_cvl:')
    L.append('    sw t2, 76(s10)')          # cur_CB_v
    L.append('    lw t3, 12(s10)')          # NT
    L.append('    mul t4, t2, t3'); L.append('    slli t4, t4, 2')
    L.append('    sw t4, 96(s10)')          # V_r_stride = cur_CB_v * NT * 4

    # STEP 1: Input Transform (ci = 0..cur_CB_v-1, b = 0..batch-1) -> V_buf!
    L.append('    jal ra, wino35_load_bt_consts')
    L.append('    sw zero, 104(s10)')       # ci = 0
    L.append('.L_w35v_ci:')
    L.append('    lw t0, 104(s10)'); L.append('    lw t1, 76(s10)')
    L.append('    blt t0, t1, .L_w35v_cib'); L.append('    j .L_w35v_done')
    L.append('.L_w35v_cib:')
    L.append('    sw zero, 120(s10)')       # t_idx = 0
    L.append('    sw zero, 108(s10)')       # b = 0
    L.append('.L_w35v_b:')
    L.append('    lw t0, 108(s10)'); L.append('    blt t0, s0, .L_w35v_bb'); L.append('    j .L_w35v_cinext')
    L.append('.L_w35v_bb:')
    # s6 = &feat[b][0][0][c0_v + ci]
    L.append('    lw t1, 132(s10)'); L.append('    mul t1, t0, t1')
    L.append('    lw t2, 72(s10)'); L.append('    lw t3, 104(s10)'); L.append('    add t2, t2, t3')
    L.append('    slli t2, t2, 2'); L.append('    add t1, t1, t2')
    L.append('    lw s6, 24(s11)'); L.append('    add s6, s6, t1')
    # Copy H x W into X_pad_interior (4x unrolled along W)
    L.append('    lw a0, 68(s10)'); L.append('    lw a2, 60(s10)'); L.append('    slli a1, s3, 2')
    L.append('    mv t4, s6'); L.append('    mv t5, s1')
    L.append('.L_w35v_cph:')
    L.append('    mv t0, a0'); L.append('    srli t1, s2, 2'); L.append('    beqz t1, .L_w35v_cpwt')
    L.append('.L_w35v_cpw4:')
    for u in range(4):
        L.append('    lw t2, 0(t4)'); L.append(f'    sw t2, {u*4}(t0)'); L.append('    add t4, t4, a1')
    L.append('    addi t0, t0, 16'); L.append('    addi t1, t1, -1'); L.append('    bnez t1, .L_w35v_cpw4')
    L.append('.L_w35v_cpwt:')
    L.append('    andi t1, s2, 3'); L.append('    beqz t1, .L_w35v_cphn')
    L.append('.L_w35v_cpw1:')
    L.append('    lw t2, 0(t4)'); L.append('    sw t2, 0(t0)'); L.append('    add t4, t4, a1')
    L.append('    addi t0, t0, 4'); L.append('    addi t1, t1, -1'); L.append('    bnez t1, .L_w35v_cpw1')
    L.append('.L_w35v_cphn:')
    L.append('    add a0, a0, a2'); L.append('    addi t5, t5, -1'); L.append('    bnez t5, .L_w35v_cph')
    # Transform all tiles (th, tw)
    L.append('    sw zero, 112(s10)')
    L.append('.L_w35v_th:')
    L.append('    lw t0, 112(s10)'); L.append('    lw t1, 4(s10)'); L.append('    bge t0, t1, .L_w35v_bnext')
    L.append('    sw zero, 116(s10)')
    L.append('.L_w35v_tw:')
    L.append('    lw t0, 116(s10)'); L.append('    lw t1, 8(s10)'); L.append('    bge t0, t1, .L_w35v_thnext')
    # a0 = X_pad + (th*3)*x_pad_row_stride + (tw*3)*4
    L.append('    lw t2, 112(s10)'); L.append('    slli t3, t2, 1'); L.append('    add t2, t2, t3')
    L.append('    lw a3, 60(s10)'); L.append('    mul t2, t2, a3')
    L.append('    slli t3, t0, 1'); L.append('    add t0, t0, t3'); L.append('    slli t0, t0, 2')
    L.append('    add t2, t2, t0'); L.append('    lw a0, 56(s10)'); L.append('    add a0, a0, t2')
    L.append('    lw t0, 104(s10)'); L.append('    lw t1, 12(s10)'); L.append('    mul t0, t0, t1')
    L.append('    lw t1, 120(s10)'); L.append('    add t0, t0, t1'); L.append('    slli t0, t0, 2')
    L.append('    lw a1, 32(s10)'); L.append('    add a1, a1, t0')
    L.append('    lw a2, 96(s10)'); L.append('    lw a4, 52(s10)')
    L.append('    jal ra, wino35_bt2d_direct')
    L.append('    lw t0, 120(s10)'); L.append('    addi t0, t0, 1'); L.append('    sw t0, 120(s10)')
    L.append('    lw t0, 116(s10)'); L.append('    addi t0, t0, 1'); L.append('    sw t0, 116(s10)')
    L.append('    j .L_w35v_tw')
    L.append('.L_w35v_thnext:')
    L.append('    lw t0, 112(s10)'); L.append('    addi t0, t0, 1'); L.append('    sw t0, 112(s10)')
    L.append('    j .L_w35v_th')
    L.append('.L_w35v_bnext:')
    L.append('    lw t0, 108(s10)'); L.append('    addi t0, t0, 1'); L.append('    sw t0, 108(s10)')
    L.append('    j .L_w35v_b')
    L.append('.L_w35v_cinext:')
    L.append('    lw t0, 104(s10)'); L.append('    addi t0, t0, 1'); L.append('    sw t0, 104(s10)')
    L.append('    j .L_w35v_ci')
    L.append('.L_w35v_done:')

    # STEP 2: Loop oc0 = 0..Cout step 4, streaming c0_u = 0..cur_CB_v step CB_u!
    L.append('    lw t0, 24(s10)'); L.append('    bnez t0, .L_w35_ocinit')
    L.append('    jal ra, wino35_load_g_consts')
    L.append('.L_w35_ocinit:')
    L.append('    sw zero, 80(s10)')        # oc0 = 0
    L.append('.L_w35_oc:')
    L.append('    lw t0, 80(s10)'); L.append('    blt t0, s4, .L_w35_ocb'); L.append('    j .L_w35_cvnext')
    L.append('.L_w35_ocb:')
    L.append('    sub t1, s4, t0'); L.append('    li t2, 4')
    L.append('    ble t1, t2, .L_w35_ocnr'); L.append('    mv t1, t2')
    L.append('.L_w35_ocnr:')
    L.append('    sw t1, 84(s10)')          # cur_OCB
    L.append('    lw t0, 24(s10)'); L.append('    beqz t0, .L_w35_cuinit')
    L.append('    jal ra, wino35_load_g_consts')
    L.append('.L_w35_cuinit:')
    # M_blk_ptr -> s6 (saved across c0_u loop!)
    L.append('    lw s6, 40(s10)')
    L.append('    lw t0, 24(s10)'); L.append('    bnez t0, .L_w35_mptr')
    L.append('    lw t1, 80(s10)'); L.append('    srli t1, t1, 2')
    L.append('    lw t2, 44(s10)'); L.append('    mul t1, t1, t2'); L.append('    add s6, s6, t1')
    L.append('.L_w35_mptr:')
    L.append('    sw zero, 88(s10)')        # c0_u = 0 (offset within cur_CB_v!)
    L.append('.L_w35_cu:')
    L.append('    lw t0, 88(s10)'); L.append('    lw t1, 76(s10)')
    L.append('    blt t0, t1, .L_w35_cub'); L.append('    j .L_w35_ocpost')
    L.append('.L_w35_cub:')
    L.append('    sub t2, t1, t0'); L.append('    lw t3, 20(s10)') # CB_u
    L.append('    ble t2, t3, .L_w35_cul'); L.append('    mv t2, t3')
    L.append('.L_w35_cul:')
    L.append('    sw t2, 92(s10)')          # cur_CB_u
    L.append('    slli t3, t2, 4'); L.append('    sw t3, 100(s10)') # U_r_stride = cur_CB_u * 16

    # 2A: Filter Transform (r = 0..cur_OCB-1, ci = 0..cur_CB_u-1) -> U_buf!
    L.append('    sw zero, 124(s10)')       # r = 0
    L.append('.L_w35u_r:')
    L.append('    lw t0, 124(s10)'); L.append('    lw t1, 84(s10)')
    L.append('    blt t0, t1, .L_w35u_rb'); L.append('    j .L_w35u_done')
    L.append('.L_w35u_rb:')
    # s7 = &wt[oc0+r][c0_v+c0_u][0][0], s8 = &U_r[0][0][r]
    L.append('    lw t1, 80(s10)'); L.append('    add t1, t1, t0'); L.append('    mul t1, t1, s3')
    L.append('    lw t2, 72(s10)'); L.append('    lw t3, 88(s10)'); L.append('    add t2, t2, t3')
    L.append('    add t1, t1, t2')
    L.append('    li t4, 100'); L.append('    mul t1, t1, t4') # 25 * 4 = 100B per 5x5 filter!
    L.append('    lw s7, 28(s11)'); L.append('    add s7, s7, t1')
    L.append('    lw s8, 36(s10)'); L.append('    slli t2, t0, 2'); L.append('    add s8, s8, t2')
    L.append('    lw s9, 92(s10)')          # ci_rem = cur_CB_u
    L.append('.L_w35u_ci:')
    L.append('    mv a0, s7')
    L.append('    mv a1, s8')
    L.append('    lw a2, 100(s10)')
    L.append('    lw a3, 52(s10)')
    L.append('    jal ra, wino35_g2d_direct')
    L.append('    addi s7, s7, 100')
    L.append('    addi s8, s8, 16')
    L.append('    addi s9, s9, -1')
    L.append('    bnez s9, .L_w35u_ci')
    L.append('    lw t0, 124(s10)'); L.append('    addi t0, t0, 1'); L.append('    sw t0, 124(s10)')
    L.append('    j .L_w35u_r')
    L.append('.L_w35u_done:')

    # 2B: 49-Slice Pure Real SGEMM!
    # V_r_sub = V_buf + c0_u * NT * 4; accum = ((c0_v + c0_u) != 0)
    L.append('    lw a0, 36(s10)')          # U_r
    L.append('    lw t0, 88(s10)')          # c0_u
    L.append('    lw t1, 12(s10)')          # NT
    L.append('    mul t2, t0, t1'); L.append('    slli t2, t2, 2')
    L.append('    lw a1, 32(s10)'); L.append('    add a1, a1, t2')
    L.append('    mv a2, s6')               # M_r
    L.append('    lw a3, 92(s10)')          # cur_CB_u
    L.append('    lw t2, 72(s10)'); L.append('    add t2, t2, t0'); L.append('    snez t2, t2') # accum
    L.append('    li t3, 4')
    L.append('    bne t1, t3, .L_w35m_9')
    L.append('    mv a4, t2'); L.append('    lw a5, 96(s10)')
    L.append('    jal ra, wino_sgemm_49_nt4')
    L.append('    j .L_w35_cunext')
    L.append('.L_w35m_9:')
    L.append('    li t3, 9')
    L.append('    bne t1, t3, .L_w35m_gen')
    L.append('    mv a4, t2'); L.append('    lw a5, 96(s10)')
    L.append('    jal ra, wino_sgemm_49_nt9')
    L.append('    j .L_w35_cunext')
    L.append('.L_w35m_gen:')
    L.append('    mv a4, t1'); L.append('    mv a5, t2'); L.append('    lw a6, 96(s10)')
    L.append('    jal ra, wino_sgemm_49_gen')

    L.append('.L_w35_cunext:')
    L.append('    lw t0, 88(s10)'); L.append('    lw t1, 92(s10)')
    L.append('    add t0, t0, t1'); L.append('    sw t0, 88(s10)')
    # If streaming (cur_CB_u < cur_CB_v), note wino_sgemm_49_nt9 clobbers f24..f28!
    # Reload G consts BEFORE next c0_u chunk if more chunks remain!
    L.append('    lw t1, 76(s10)')
    L.append('    bge t0, t1, .L_w35_ocpost')
    L.append('    jal ra, wino35_load_g_consts')
    L.append('    j .L_w35_cu')

    # 2C: If one_pass == 1, immediately run wino35_out_blk!
    L.append('.L_w35_ocpost:')
    L.append('    lw t0, 24(s10)'); L.append('    beqz t0, .L_w35_ocnext')
    L.append('    jal ra, wino35_load_at_consts')
    L.append('    lw a0, 80(s10)'); L.append('    lw a1, 84(s10)'); L.append('    mv a2, s6')
    L.append('    jal ra, wino35_out_blk')
    L.append('.L_w35_ocnext:')
    L.append('    lw t0, 80(s10)'); L.append('    addi t0, t0, 4'); L.append('    sw t0, 80(s10)')
    # In multi-pass mode, wino_sgemm_49_nt9/gen clobbers f24..f28 -> reload G consts for next oc0!
    L.append('    lw t1, 24(s10)'); L.append('    bnez t1, .L_w35_oc')
    L.append('    bge t0, s4, .L_w35_cvnext')
    L.append('    jal ra, wino35_load_g_consts')
    L.append('    j .L_w35_oc')

    L.append('.L_w35_cvnext:')
    L.append('    lw t0, 72(s10)'); L.append('    lw t1, 76(s10)')
    L.append('    add t0, t0, t1'); L.append('    sw t0, 72(s10)')
    L.append('    j .L_w35_cv')

    # STEP 3: Multi-pass Output Transform
    L.append('.L_w35_after_c:')
    L.append('    lw t0, 24(s10)'); L.append('    bnez t0, .L_w35_done')
    L.append('    jal ra, wino35_load_at_consts')
    L.append('    li s6, 0'); L.append('    lw s7, 40(s10)')
    L.append('.L_w35_omlp:')
    L.append('    bge s6, s4, .L_w35_done')
    L.append('    sub a1, s4, s6'); L.append('    li t0, 4')
    L.append('    ble a1, t0, .L_w35_omnr'); L.append('    mv a1, t0')
    L.append('.L_w35_omnr:')
    L.append('    mv a0, s6'); L.append('    mv a2, s7')
    L.append('    jal ra, wino35_out_blk')
    L.append('    addi s6, s6, 4')
    L.append('    lw t0, 44(s10)'); L.append('    add s7, s7, t0')
    L.append('    j .L_w35_omlp')

    L.append('.L_w35_done:')
    L.append('    lw t0, 28(s10)'); L.append('    add sp, sp, t0')
    L.append('    lw ra, 0(s10)'); L.append('    addi sp, sp, 160')
    L.append('    ret')

    L.append('.L_w35_fallback:')
    L.append('    lw ra, 0(s10)'); L.append('    addi sp, sp, 160')
    L.append('    j conv2d_nchw_direct')
