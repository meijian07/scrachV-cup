#!/usr/bin/env python3
"""RV32IMF assembly emitters for Winograd F(4x4, 3x3) REAL and F(4x4, 5x5) HYBRID {0,+-1,+-1.5,inf,+-i}.

All transform constants are preloaded ONCE into f24..f28 before outer loops -> ZERO constant reloads!
Register conventions:
  - f0..f23: caller-saved scratch / accumulators (f0..f15 = SGEMM/CGEMM accs; ZERO fs* spills!)
  - f24..f28: preloaded transform constants (note: f24..f27 are fs8..fs11, saved ONCE in cnn_entry!)
  - All functions obey 4-byte RV32IMF only (.option norvc, no .balign).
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


# =============================================================================
# 1. F(4x4, 3x3) REAL {0, +-0.5, +-2, inf} Transforms
# =============================================================================
def emit_wino3_transforms(L):
    # --- Constants loaders ---
    # G3 uses: f24 = 0.25, f25 = 0.5
    L.append('wino3_load_g_consts:')
    emit_fconst(L, 'f24', 0.25)
    emit_fconst(L, 'f25', 0.5)
    L.append('    ret')

    # BT3 uses: f24 = -4.25, f25 = 4.0, f26 = 2.0, f27 = 0.25
    L.append('wino3_load_bt_consts:')
    emit_fconst(L, 'f24', -4.25)
    emit_fconst(L, 'f25', 4.0)
    emit_fconst(L, 'f26', 2.0)
    emit_fconst(L, 'f27', 0.25)
    L.append('    ret')

    # AT3 uses: f24 = 4/15, f25 = 2/15, f26 = 0.25, f27 = 4.0
    L.append('wino3_load_at_consts:')
    emit_fconst(L, 'f24', 4.0 / 15.0)
    emit_fconst(L, 'f25', 2.0 / 15.0)
    emit_fconst(L, 'f26', 0.25)
    emit_fconst(L, 'f27', 4.0)
    L.append('    ret')

    # --- wino3_g2d_direct: 3x3 filter -> 36 real slices DIRECTLY into U_r! ---
    # 100% REGISTER-RESIDENT: holds 3x6 intermediate in f0..f17 -> ZERO tmp_buf loads/stores!!
    # Args:
    #   a0 = &wt[oc][c][0][0] (9 contiguous floats)
    #   a1 = &U_r[0][ci][r] (destination for slice 0)
    #   a2 = U_slice_stride_bytes (cur_CB * 16)
    # Precondition: f24 = 0.25, f25 = 0.5
    # Clobbers: f0..f23, t0..t6
    L.append('wino3_g2d_direct:')
    # 3 rows (fully unrolled into f0..f5, f6..f11, f12..f17; scratch f18..f23)
    for y in range(3):
        off = y * 12
        b = y * 6
        L.append(f'    flw f{b}, {off}(a0)')          # g0 -> y0
        L.append(f'    flw f18, {off+4}(a0)')         # g1
        L.append(f'    flw f{b+5}, {off+8}(a0)')      # g2 -> y5
        L.append(f'    fmadd.s f19, f24, f{b+5}, f{b}')  # t0 = g0 + 0.25*g2
        L.append('    fmul.s f20, f25, f18')             # t1 = 0.5*g1
        L.append(f'    fmadd.s f21, f24, f{b}, f{b+5}')  # t2 = g2 + 0.25*g0
        L.append(f'    fadd.s f{b+1}, f19, f20')         # y1
        L.append(f'    fsub.s f{b+2}, f19, f20')         # y2
        L.append(f'    fadd.s f{b+3}, f21, f20')         # y3
        L.append(f'    fsub.s f{b+4}, f21, f20')         # y4
    # 6 cols fully unrolled -> directly into U_r[y*6+x]!
    L.append('    slli t5, a2, 2')
    L.append('    slli t6, a2, 1')
    L.append('    add t5, t5, t6')             # t5 = 6 * U_slice_stride
    L.append('    mv t1, a1')
    for x in range(6):
        r0, r1, r2 = x, 6 + x, 12 + x
        L.append(f'    fmadd.s f18, f24, f{r2}, f{r0}')
        L.append(f'    fmul.s f19, f25, f{r1}')
        L.append(f'    fmadd.s f20, f24, f{r0}, f{r2}')
        L.append('    fadd.s f21, f18, f19')
        L.append('    fsub.s f22, f18, f19')
        L.append('    fadd.s f23, f20, f19')
        L.append('    fsub.s f18, f20, f19')
        L.append('    mv t3, t1')
        L.append(f'    fsw f{r0}, 0(t3)')
        L.append('    add t3, t3, t5')
        L.append('    fsw f21, 0(t3)')
        L.append('    add t3, t3, t5')
        L.append('    fsw f22, 0(t3)')
        L.append('    add t3, t3, t5')
        L.append('    fsw f23, 0(t3)')
        L.append('    add t3, t3, t5')
        L.append('    fsw f18, 0(t3)')
        L.append('    add t3, t3, t5')
        L.append(f'    fsw f{r2}, 0(t3)')
        if x < 5:
            L.append('    add t1, t1, a2')
    L.append('    ret')

    # --- wino3_bt2d_direct: 6x6 tile DIRECTLY from X_pad (row stride a3) -> 36 real slices in V_r! ---
    # Args:
    #   a0 = &X_pad[th*4][tw*4] (6 rows, each 6 contiguous floats, row stride a3 bytes!)
    #   a1 = &V_r[0][ci][tile]
    #   a2 = V_slice_stride_bytes (cur_CB * NT * 4)
    #   a3 = x_pad_row_stride_bytes
    #   a4 = tmp_buf (144B = 6x6 floats)
    # Precondition: f24 = -4.25, f25 = 4.0, f26 = 2.0, f27 = 0.25
    L.append('wino3_bt2d_direct:')
    # 6 rows: load directly from X_pad -> write transformed rows into tmp_buf!
    L.append('    mv t0, a0')
    L.append('    mv t4, a4')
    L.append('    li t1, 6')
    L.append('.L_w3bt_row:')
    L.append('    flw f0, 0(t0)')
    L.append('    flw f1, 4(t0)')
    L.append('    flw f2, 8(t0)')
    L.append('    flw f3, 12(t0)')
    L.append('    flw f4, 16(t0)')
    L.append('    flw f5, 20(t0)')
    L.append('    fadd.s f6, f0, f4')
    L.append('    fmadd.s f6, f24, f2, f6')
    L.append('    fadd.s f7, f1, f5')
    L.append('    fmadd.s f7, f24, f3, f7')
    L.append('    fmsub.s f8, f25, f2, f4')
    L.append('    fmsub.s f9, f25, f1, f3')
    L.append('    fmadd.s f10, f26, f8, f9')
    L.append('    fmsub.s f11, f26, f8, f9')
    L.append('    fnmsub.s f8, f27, f2, f4')
    L.append('    fnmsub.s f9, f27, f1, f3')
    L.append('    fmadd.s f12, f26, f9, f8')
    L.append('    fnmsub.s f13, f26, f9, f8')
    L.append('    fsw f6, 0(t4)')
    L.append('    fsw f10, 4(t4)')
    L.append('    fsw f11, 8(t4)')
    L.append('    fsw f12, 12(t4)')
    L.append('    fsw f13, 16(t4)')
    L.append('    fsw f7, 20(t4)')
    L.append('    add t0, t0, a3')
    L.append('    addi t4, t4, 24')
    L.append('    addi t1, t1, -1')
    L.append('    bnez t1, .L_w3bt_row')
    # 6 cols -> directly into V_r!
    L.append('    slli t5, a2, 2')
    L.append('    slli t6, a2, 1')
    L.append('    add t5, t5, t6')
    L.append('    mv t0, a4')
    L.append('    mv t1, a1')
    L.append('    li t2, 6')
    L.append('.L_w3bt_col:')
    L.append('    flw f0, 0(t0)')
    L.append('    flw f1, 24(t0)')
    L.append('    flw f2, 48(t0)')
    L.append('    flw f3, 72(t0)')
    L.append('    flw f4, 96(t0)')
    L.append('    flw f5, 120(t0)')
    L.append('    fadd.s f6, f0, f4')
    L.append('    fmadd.s f6, f24, f2, f6')
    L.append('    fadd.s f7, f1, f5')
    L.append('    fmadd.s f7, f24, f3, f7')
    L.append('    fmsub.s f8, f25, f2, f4')
    L.append('    fmsub.s f9, f25, f1, f3')
    L.append('    fmadd.s f10, f26, f8, f9')
    L.append('    fmsub.s f11, f26, f8, f9')
    L.append('    fnmsub.s f8, f27, f2, f4')
    L.append('    fnmsub.s f9, f27, f1, f3')
    L.append('    fmadd.s f12, f26, f9, f8')
    L.append('    fnmsub.s f13, f26, f9, f8')
    L.append('    mv t3, t1')
    L.append('    fsw f6, 0(t3)')
    L.append('    add t3, t3, t5')
    L.append('    fsw f10, 0(t3)')
    L.append('    add t3, t3, t5')
    L.append('    fsw f11, 0(t3)')
    L.append('    add t3, t3, t5')
    L.append('    fsw f12, 0(t3)')
    L.append('    add t3, t3, t5')
    L.append('    fsw f13, 0(t3)')
    L.append('    add t3, t3, t5')
    L.append('    fsw f7, 0(t3)')
    L.append('    addi t0, t0, 4')
    L.append('    add t1, t1, a2')
    L.append('    addi t2, t2, -1')
    L.append('    bnez t2, .L_w3bt_col')
    L.append('    ret')

    # --- wino3_at2d: 36 real slices in M_r -> 4x4 output DIRECTLY to dst (row stride a4)! ---
    # Args:
    #   a0 = &M_r[0][r][tile]
    #   a1 = M_slice_stride_bytes (4 * NT * 4)
    #   a2 = dst_ptr (either out_tile with stride 16, OR &out[b][oc][oh0][ow0] with stride W*4!)
    #   a3 = tmp_buf (96B = 4x6 floats)
    #   a4 = dst_row_stride_bytes (16 for out_tile, W*4 for direct-to-out!)
    # Precondition: f24 = 4/15, f25 = 2/15, f26 = 0.25, f27 = 4.0
    L.append('wino3_at2d:')
    L.append('    slli t5, a1, 2')
    L.append('    slli t6, a1, 1')
    L.append('    add t5, t5, t6')
    L.append('    mv t0, a0')
    L.append('    mv t1, a3')
    L.append('    li t2, 6')
    L.append('.L_w3at_col:')
    L.append('    mv t3, t0')
    L.append('    flw f0, 0(t3)')
    L.append('    add t3, t3, t5')
    L.append('    flw f1, 0(t3)')
    L.append('    add t3, t3, t5')
    L.append('    flw f2, 0(t3)')
    L.append('    add t3, t3, t5')
    L.append('    flw f3, 0(t3)')
    L.append('    add t3, t3, t5')
    L.append('    flw f4, 0(t3)')
    L.append('    add t3, t3, t5')
    L.append('    flw f5, 0(t3)')
    L.append('    fadd.s f6, f1, f2')
    L.append('    fsub.s f7, f1, f2')
    L.append('    fmul.s f6, f24, f6')
    L.append('    fmul.s f7, f25, f7')
    L.append('    fadd.s f8, f3, f4')
    L.append('    fsub.s f9, f3, f4')
    L.append('    fmul.s f8, f25, f8')
    L.append('    fmul.s f9, f24, f9')
    L.append('    fadd.s f10, f0, f6')
    L.append('    fadd.s f10, f10, f8')
    L.append('    fadd.s f11, f7, f9')
    L.append('    fmul.s f12, f26, f6')
    L.append('    fmadd.s f12, f27, f8, f12')
    L.append('    fmadd.s f13, f26, f7, f5')
    L.append('    fmadd.s f13, f27, f9, f13')
    L.append('    fsw f10, 0(t1)')
    L.append('    fsw f11, 24(t1)')
    L.append('    fsw f12, 48(t1)')
    L.append('    fsw f13, 72(t1)')
    L.append('    add t0, t0, a1')
    L.append('    addi t1, t1, 4')
    L.append('    addi t2, t2, -1')
    L.append('    bnez t2, .L_w3at_col')
    L.append('    mv t0, a3')
    L.append('    mv t1, a2')
    L.append('    li t2, 4')
    L.append('.L_w3at_row:')
    L.append('    flw f0, 0(t0)')
    L.append('    flw f1, 4(t0)')
    L.append('    flw f2, 8(t0)')
    L.append('    flw f3, 12(t0)')
    L.append('    flw f4, 16(t0)')
    L.append('    flw f5, 20(t0)')
    L.append('    fadd.s f6, f1, f2')
    L.append('    fsub.s f7, f1, f2')
    L.append('    fmul.s f6, f24, f6')
    L.append('    fmul.s f7, f25, f7')
    L.append('    fadd.s f8, f3, f4')
    L.append('    fsub.s f9, f3, f4')
    L.append('    fmul.s f8, f25, f8')
    L.append('    fmul.s f9, f24, f9')
    L.append('    fadd.s f10, f0, f6')
    L.append('    fadd.s f10, f10, f8')
    L.append('    fadd.s f11, f7, f9')
    L.append('    fmul.s f12, f26, f6')
    L.append('    fmadd.s f12, f27, f8, f12')
    L.append('    fmadd.s f13, f26, f7, f5')
    L.append('    fmadd.s f13, f27, f9, f13')
    L.append('    fsw f10, 0(t1)')
    L.append('    fsw f11, 4(t1)')
    L.append('    fsw f12, 8(t1)')
    L.append('    fsw f13, 12(t1)')
    L.append('    addi t0, t0, 24')
    L.append('    add t1, t1, a4')
    L.append('    addi t2, t2, -1')
    L.append('    bnez t2, .L_w3at_row')
    L.append('    ret')


# =============================================================================
# 2. F(4x4, 5x5) HYBRID {0, +1, -1, +1.5, -1.5, inf, +i(re,im)} Transforms
#    36 real slices: y*6 + x (y,x in 0..5)
#    14 complex slices:
#      0..5:  (y=0..5, x=+i)
#      6..11: (y=+i, x=0..5)
#      12:    (+i, +i)
#      13:    (-i, +i)
# =============================================================================
def _emit_f45_g1d_regs(L):
    """Inline core: inputs f0..f4 (g0..g4), consts f24=4/9, f25=2.25, f26=2/3, f27=1.5.
    Outputs: f0=y0(g0), f6=y1(+1), f7=y2(-1), f8=y3(+1.5), f9=y4(-1.5), f4=y5(g4), f10=cr, f11=ci."""
    L.append('    fadd.s f5, f0, f4')          # t0 = g0 + g4
    L.append('    fadd.s f12, f5, f2')         # e0 = t0 + g2
    L.append('    fsub.s f10, f5, f2')         # cr = t0 - g2
    L.append('    fadd.s f13, f1, f3')         # o0 = g1 + g3
    L.append('    fsub.s f11, f1, f3')         # ci = g1 - g3
    L.append('    fadd.s f6, f12, f13')        # y1 = e0 + o0
    L.append('    fsub.s f7, f12, f13')        # y2 = e0 - o0
    L.append('    fmadd.s f14, f24, f0, f2')   # (4/9)*g0 + g2
    L.append('    fmadd.s f14, f25, f4, f14')  # e1 = (4/9)*g0 + g2 + 2.25*g4
    L.append('    fmul.s f15, f26, f1')        # (2/3)*g1
    L.append('    fmadd.s f15, f27, f3, f15')  # o1 = (2/3)*g1 + 1.5*g3
    L.append('    fadd.s f8, f14, f15')        # y3 = e1 + o1
    L.append('    fsub.s f9, f14, f15')        # y4 = e1 - o1


def _emit_f45_bt1d_regs(L):
    """Inline core: inputs f0..f7 (d0..d7), consts f24=4/9, f25=2.25, f26=1.5, f27=0.8, f28=4/13.
    Outputs: f8=y0, f9=y1, f10=y2, f11=y3, f12=y4, f13=y5, f14=cr, f15=ci."""
    L.append('    fsub.s f16, f6, f2')         # t62 = d6 - d2
    L.append('    fsub.s f17, f5, f1')         # t51 = d5 - d1
    L.append('    fsub.s f8, f0, f4')
    L.append('    fmadd.s f8, f24, f16, f8')   # y0 = (d0 - d4) + (4/9)*t62
    L.append('    fsub.s f13, f7, f3')
    L.append('    fnmsub.s f13, f25, f17, f13') # y5 = (d7 - d3) - 2.25*t51
    L.append('    fmadd.s f11, f26, f17, f16') # y3 = t62 + 1.5*t51
    L.append('    fnmsub.s f12, f26, f17, f16') # y4 = t62 - 1.5*t51
    L.append('    fadd.s f18, f4, f2')
    L.append('    fnmsub.s f18, f27, f16, f18') # e1 = (d4 + d2) - 0.8*t62
    L.append('    fadd.s f19, f3, f1')
    L.append('    fnmsub.s f19, f27, f17, f19') # o1 = (d3 + d1) - 0.8*t51
    L.append('    fadd.s f9, f18, f19')        # y1 = e1 + o1
    L.append('    fsub.s f10, f18, f19')       # y2 = e1 - o1
    L.append('    fsub.s f14, f4, f2')
    L.append('    fnmsub.s f14, f28, f16, f14') # cr = (d4 - d2) - (4/13)*t62
    L.append('    fsub.s f15, f3, f1')
    L.append('    fnmsub.s f15, f28, f17, f15') # ci = (d3 - d1) - (4/13)*t51


def _emit_f45_at1d_regs(L):
    """Inline core: inputs f0..f7 ([m0..m5, mr, mi]), consts f24=0.25, f25=8/65, f26=12/65, f27=0.5, f28=2.25.
    Outputs: f10=o0, f11=o1, f12=o2, f13=o3."""
    L.append('    fadd.s f8, f1, f2')
    L.append('    fsub.s f9, f1, f2')
    L.append('    fmul.s f8, f24, f8')         # p1 = 0.25*(m1+m2)
    L.append('    fmul.s f9, f24, f9')         # q1 = 0.25*(m1-m2)
    L.append('    fadd.s f14, f3, f4')
    L.append('    fsub.s f15, f3, f4')
    L.append('    fmul.s f14, f25, f14')       # p3 = (8/65)*(m3+m4)
    L.append('    fmul.s f15, f26, f15')       # q3 = (12/65)*(m3-m4)
    L.append('    fmul.s f16, f27, f6')        # hr = 0.5*mr
    L.append('    fmul.s f17, f27, f7')        # hi = 0.5*mi
    L.append('    fadd.s f10, f0, f8')
    L.append('    fadd.s f10, f10, f14')
    L.append('    fadd.s f10, f10, f16')       # o0 = m0 + p1 + p3 + hr
    L.append('    fadd.s f11, f9, f15')
    L.append('    fsub.s f11, f11, f17')       # o1 = q1 + q3 - hi
    L.append('    fmadd.s f12, f28, f14, f8')
    L.append('    fsub.s f12, f12, f16')       # o2 = p1 + 2.25*p3 - hr
    L.append('    fadd.s f13, f5, f9')
    L.append('    fmadd.s f13, f28, f15, f13')
    L.append('    fadd.s f13, f13, f17')       # o3 = m5 + q1 + 2.25*q3 + hi


def emit_wino5_transforms(L):
    # --- Constants loaders ---
    L.append('wino5_load_g_consts:')
    emit_fconst(L, 'f24', 4.0 / 9.0)
    emit_fconst(L, 'f25', 2.25)
    emit_fconst(L, 'f26', 2.0 / 3.0)
    emit_fconst(L, 'f27', 1.5)
    L.append('    ret')

    L.append('wino5_load_bt_consts:')
    emit_fconst(L, 'f24', 4.0 / 9.0)
    emit_fconst(L, 'f25', 2.25)
    emit_fconst(L, 'f26', 1.5)
    emit_fconst(L, 'f27', 0.8)
    emit_fconst(L, 'f28', 4.0 / 13.0)
    L.append('    ret')

    L.append('wino5_load_at_consts:')
    emit_fconst(L, 'f24', 0.25)
    emit_fconst(L, 'f25', 8.0 / 65.0)
    emit_fconst(L, 'f26', 12.0 / 65.0)
    emit_fconst(L, 'f27', 0.5)
    emit_fconst(L, 'f28', 2.25)
    L.append('    ret')

    # --- wino5_g2d_direct: 5x5 filter -> 36 real + 14 complex DIRECTLY into U_r & U_c! ---
    # Args:
    #   a0 = &wt[oc][c][0][0] (25 contiguous floats)
    #   a1 = &U_r[0][ci][r]
    #   a2 = &U_c[0][ci][r]
    #   a3 = U_r_stride (cur_CB * 16)
    #   a4 = U_c_stride (cur_CB * 32)
    #   a5 = tmp_buf (160B = 5 rows x 8 floats)
    # Precondition: f24..f27 loaded via wino5_load_g_consts
    L.append('wino5_g2d_direct:')
    # Step 1: 5 rows FULLY UNROLLED -> tmp_buf[0..4][0..7] (saves 20 loop insts/filter!)
    for y in range(5):
        ro = y * 20
        bo = y * 32
        for i in range(5):
            L.append(f'    flw f{i}, {ro+i*4}(a0)')
        _emit_f45_g1d_regs(L)
        L.append(f'    fsw f0, {bo}(a5)')
        L.append(f'    fsw f6, {bo+4}(a5)')
        L.append(f'    fsw f7, {bo+8}(a5)')
        L.append(f'    fsw f8, {bo+12}(a5)')
        L.append(f'    fsw f9, {bo+16}(a5)')
        L.append(f'    fsw f4, {bo+20}(a5)')
        L.append(f'    fsw f10, {bo+24}(a5)')
        L.append(f'    fsw f11, {bo+28}(a5)')
    # Step 2: 6 real cols x = 0..5 -> U_r[y*6+x] and U_c[6+x]
    L.append('    slli t5, a3, 2')
    L.append('    slli t6, a3, 1')
    L.append('    add t5, t5, t6')             # t5 = 6 * U_r_stride
    L.append('    slli t4, a4, 2')
    L.append('    slli t6, a4, 1')
    L.append('    add t4, t4, t6')             # 6 * U_c_stride
    L.append('    add t4, a2, t4')             # t4 = &U_c[6]
    L.append('    mv t0, a5')                  # &tmp[0][x]
    L.append('    mv t1, a1')                  # &U_r[x]
    L.append('    li t2, 6')
    L.append('.L_w5g_rcol:')
    for i in range(5):
        L.append(f'    flw f{i}, {i*32}(t0)')
    _emit_f45_g1d_regs(L)
    L.append('    mv t3, t1')
    L.append('    fsw f0, 0(t3)')
    L.append('    add t3, t3, t5')
    L.append('    fsw f6, 0(t3)')
    L.append('    add t3, t3, t5')
    L.append('    fsw f7, 0(t3)')
    L.append('    add t3, t3, t5')
    L.append('    fsw f8, 0(t3)')
    L.append('    add t3, t3, t5')
    L.append('    fsw f9, 0(t3)')
    L.append('    add t3, t3, t5')
    L.append('    fsw f4, 0(t3)')
    L.append('    fsw f10, 0(t4)')             # U_c[6+x].re
    L.append('    fsw f11, 4(t4)')             # U_c[6+x].im
    L.append('    addi t0, t0, 4')
    L.append('    add t1, t1, a3')
    L.append('    add t4, t4, a4')
    L.append('    addi t2, t2, -1')
    L.append('    bnez t2, .L_w5g_rcol')
    # Step 3: Col x=6 (Cr -> U_c[0..5].re, save f10=Cr6->f18, f11=Cr7->f19)
    L.append('    addi t0, a5, 24')
    for i in range(5):
        L.append(f'    flw f{i}, {i*32}(t0)')
    _emit_f45_g1d_regs(L)
    L.append('    mv t3, a2')                  # &U_c[0]
    L.append('    fsw f0, 0(t3)')
    L.append('    add t3, t3, a4')
    L.append('    fsw f6, 0(t3)')
    L.append('    add t3, t3, a4')
    L.append('    fsw f7, 0(t3)')
    L.append('    add t3, t3, a4')
    L.append('    fsw f8, 0(t3)')
    L.append('    add t3, t3, a4')
    L.append('    fsw f9, 0(t3)')
    L.append('    add t3, t3, a4')
    L.append('    fsw f4, 0(t3)')
    L.append('    fmv.s f18, f10')             # Cr[6]
    L.append('    fmv.s f19, f11')             # Cr[7]
    # Step 4: Col x=7 (Ci -> U_c[0..5].im, and combine into U_c[12] & U_c[13]!)
    L.append('    addi t0, a5, 28')
    for i in range(5):
        L.append(f'    flw f{i}, {i*32}(t0)')
    _emit_f45_g1d_regs(L)
    L.append('    mv t3, a2')
    L.append('    fsw f0, 4(t3)')
    L.append('    add t3, t3, a4')
    L.append('    fsw f6, 4(t3)')
    L.append('    add t3, t3, a4')
    L.append('    fsw f7, 4(t3)')
    L.append('    add t3, t3, a4')
    L.append('    fsw f8, 4(t3)')
    L.append('    add t3, t3, a4')
    L.append('    fsw f9, 4(t3)')
    L.append('    add t3, t3, a4')
    L.append('    fsw f4, 4(t3)')
    # t4 is ALREADY pointing at &U_c[12] (after 6 advances from &U_c[6]!)
    L.append('    fsub.s f20, f18, f11')       # zpp.re = Cr6 - Ci7
    L.append('    fadd.s f21, f19, f10')       # zpp.im = Cr7 + Ci6
    L.append('    fadd.s f22, f18, f11')       # zmp.re = Cr6 + Ci7
    L.append('    fsub.s f23, f10, f19')       # zmp.im = Ci6 - Cr7
    L.append('    fsw f20, 0(t4)')
    L.append('    fsw f21, 4(t4)')
    L.append('    add t4, t4, a4')             # &U_c[13]
    L.append('    fsw f22, 0(t4)')
    L.append('    fsw f23, 4(t4)')
    L.append('    ret')

    # --- wino5_bt2d_direct: 8x8 tile DIRECTLY from X_pad (row stride a5) -> 36 real + 14 complex! ---
    # Args:
    #   a0 = &X_pad[th*4][tw*4] (8 rows, row stride a5 bytes)
    #   a1 = &V_r[0][ci][tile]
    #   a2 = &V_c[0][ci][tile]
    #   a3 = V_r_stride (cur_CB * NT * 4)
    #   a4 = V_c_stride (cur_CB * NT * 8)
    #   a5 = x_pad_row_stride_bytes
    #   a6 = tmp_buf (256B = 8x8 floats)
    # Precondition: f24..f28 loaded via wino5_load_bt_consts
    L.append('wino5_bt2d_direct:')
    # Step 1: 8 rows directly from X_pad -> tmp_buf!
    L.append('    mv t0, a0')
    L.append('    mv t4, a6')
    L.append('    li t1, 8')
    L.append('.L_w5bt_row:')
    for i in range(8):
        L.append(f'    flw f{i}, {i*4}(t0)')
    _emit_f45_bt1d_regs(L)
    for i in range(8):
        L.append(f'    fsw f{8+i}, {i*4}(t4)')
    L.append('    add t0, t0, a5')
    L.append('    addi t4, t4, 32')
    L.append('    addi t1, t1, -1')
    L.append('    bnez t1, .L_w5bt_row')
    # Step 2: 6 real cols x = 0..5 -> V_r[y*6+x] and V_c[6+x]
    L.append('    slli t5, a3, 2')
    L.append('    slli t6, a3, 1')
    L.append('    add t5, t5, t6')
    L.append('    slli t4, a4, 2')
    L.append('    slli t6, a4, 1')
    L.append('    add t4, t4, t6')
    L.append('    add t4, a2, t4')
    L.append('    mv t0, a6')
    L.append('    mv t1, a1')
    L.append('    li t2, 6')
    L.append('.L_w5bt_rcol:')
    for i in range(8):
        L.append(f'    flw f{i}, {i*32}(t0)')
    _emit_f45_bt1d_regs(L)
    L.append('    mv t3, t1')
    for i in range(6):
        L.append(f'    fsw f{8+i}, 0(t3)')
        if i < 5:
            L.append('    add t3, t3, t5')
    L.append('    fsw f14, 0(t4)')
    L.append('    fsw f15, 4(t4)')
    L.append('    addi t0, t0, 4')
    L.append('    add t1, t1, a3')
    L.append('    add t4, t4, a4')
    L.append('    addi t2, t2, -1')
    L.append('    bnez t2, .L_w5bt_rcol')
    # Step 3: Col x=6
    L.append('    addi t0, a6, 24')
    for i in range(8):
        L.append(f'    flw f{i}, {i*32}(t0)')
    _emit_f45_bt1d_regs(L)
    L.append('    mv t3, a2')
    for i in range(6):
        L.append(f'    fsw f{8+i}, 0(t3)')
        if i < 5:
            L.append('    add t3, t3, a4')
    L.append('    fmv.s f20, f14')
    L.append('    fmv.s f21, f15')
    # Step 4: Col x=7
    L.append('    addi t0, a6, 28')
    for i in range(8):
        L.append(f'    flw f{i}, {i*32}(t0)')
    _emit_f45_bt1d_regs(L)
    L.append('    mv t3, a2')
    for i in range(6):
        L.append(f'    fsw f{8+i}, 4(t3)')
        if i < 5:
            L.append('    add t3, t3, a4')
    L.append('    fsub.s f22, f20, f15')
    L.append('    fadd.s f23, f21, f14')
    L.append('    fsw f22, 0(t4)')
    L.append('    fsw f23, 4(t4)')
    L.append('    fadd.s f22, f20, f15')
    L.append('    fsub.s f23, f14, f21')
    L.append('    add t4, t4, a4')
    L.append('    fsw f22, 0(t4)')
    L.append('    fsw f23, 4(t4)')
    L.append('    ret')

    # --- wino5_at2d: 36 real + 14 complex -> 4x4 output DIRECTLY to dst (row stride a6)! ---
    # Args:
    #   a0 = &M_r[0][r][tile], a1 = &M_c[0][r][tile], a2 = M_r_stride, a3 = M_c_stride
    #   a4 = dst_ptr (out_tile or &out[b][oc][oh0][ow0]), a5 = tmp_buf (128B), a6 = dst_row_stride_bytes
    L.append('wino5_at2d:')
    # Step 1: 6 real cols x = 0..5 (M_r[y*6+x] + M_c[6+x]) -> tmp[0..3][x]
    L.append('    slli t5, a2, 2')
    L.append('    slli t6, a2, 1')
    L.append('    add t5, t5, t6')             # 6 * M_r_stride
    L.append('    slli t4, a3, 2')
    L.append('    slli t6, a3, 1')
    L.append('    add t4, t4, t6')
    L.append('    add t4, a1, t4')             # &M_c[6]
    L.append('    mv t0, a0')                  # &M_r[x]
    L.append('    mv t1, a5')                  # &tmp[0][x]
    L.append('    li t2, 6')
    L.append('.L_w5at_rcol:')
    L.append('    mv t3, t0')
    for i in range(6):
        L.append(f'    flw f{i}, 0(t3)')
        if i < 5:
            L.append('    add t3, t3, t5')
    L.append('    flw f6, 0(t4)')
    L.append('    flw f7, 4(t4)')
    _emit_f45_at1d_regs(L)
    L.append('    fsw f10, 0(t1)')
    L.append('    fsw f11, 32(t1)')
    L.append('    fsw f12, 64(t1)')
    L.append('    fsw f13, 96(t1)')
    L.append('    add t0, t0, a2')
    L.append('    add t4, t4, a3')
    L.append('    addi t1, t1, 4')
    L.append('    addi t2, t2, -1')
    L.append('    bnez t2, .L_w5at_rcol')
    # Step 2: Load zpp = M_c[12] (t4!), zmp = M_c[13] (t4+a3) -> compute col_cr & col_ci tail pairs!
    L.append('    flw f18, 0(t4)')             # p_r
    L.append('    flw f19, 4(t4)')             # p_i
    L.append('    add t4, t4, a3')
    L.append('    flw f20, 0(t4)')             # m_r
    L.append('    flw f21, 4(t4)')             # m_i
    # Col x=6 (real part of col +i_x): M_c[0..5].re, f6=0.5*(p_r+m_r), f7=0.5*(p_i-m_i)
    L.append('    mv t3, a1')
    for i in range(6):
        L.append(f'    flw f{i}, 0(t3)')
        if i < 5:
            L.append('    add t3, t3, a3')
    L.append('    fadd.s f6, f18, f20')
    L.append('    fmul.s f6, f27, f6')
    L.append('    fsub.s f7, f19, f21')
    L.append('    fmul.s f7, f27, f7')
    _emit_f45_at1d_regs(L)
    L.append('    fsw f10, 24(a5)')
    L.append('    fsw f11, 56(a5)')
    L.append('    fsw f12, 88(a5)')
    L.append('    fsw f13, 120(a5)')
    # Col x=7 (imag part of col +i_x): M_c[0..5].im, f6=0.5*(p_i+m_i), f7=0.5*(m_r-p_r)
    L.append('    mv t3, a1')
    for i in range(6):
        L.append(f'    flw f{i}, 4(t3)')
        if i < 5:
            L.append('    add t3, t3, a3')
    L.append('    fadd.s f6, f19, f21')
    L.append('    fmul.s f6, f27, f6')
    L.append('    fsub.s f7, f20, f18')
    L.append('    fmul.s f7, f27, f7')
    _emit_f45_at1d_regs(L)
    L.append('    fsw f10, 28(a5)')
    L.append('    fsw f11, 60(a5)')
    L.append('    fsw f12, 92(a5)')
    L.append('    fsw f13, 124(a5)')
    # Step 3: 4 rows (tmp[y][0..7] -> out_tile[y][0..3])
    L.append('    mv t0, a5')
    L.append('    mv t1, a4')
    L.append('    li t2, 4')
    L.append('.L_w5at_row:')
    for i in range(8):
        L.append(f'    flw f{i}, {i*4}(t0)')
    _emit_f45_at1d_regs(L)
    L.append('    fsw f10, 0(t1)')
    L.append('    fsw f11, 4(t1)')
    L.append('    fsw f12, 8(t1)')
    L.append('    fsw f13, 12(t1)')
    L.append('    addi t0, t0, 32')
    L.append('    add t1, t1, a6')
    L.append('    addi t2, t2, -1')
    L.append('    bnez t2, .L_w5at_row')
    L.append('    ret')


# =============================================================================
# 3. Shared 36-Slice REAL SGEMM & 14-Slice COMPLEX CGEMM Microkernels
#    ZERO per-slice call/ret overhead! Loops over ALL slices inside a SINGLE call!
# =============================================================================
def emit_wino_gemm_kernels(L):
    """
    1. wino_sgemm_36_nt1: specialized NT==1 (4x1, unrolled c x2 -> 9 insts/c!)
       Args: a0=U_r ([36][CB][4]), a1=V_r ([36][CB][1]), a2=M_r ([36][4][1]), a3=CB, a4=accum, a5=nrows(1..4)
    2. wino_sgemm_36_nt4: specialized NT==4 (4x4, 16 accs f0..f15, unrolled c x2 -> 24 insts/c = 1.5 insts/FMA!)
       Args: a0=U_r ([36][CB][4]), a1=V_r ([36][CB][4]), a2=M_r ([36][4][4]), a3=CB, a4=accum, a5=nrows(1..4)
    3. wino_sgemm_36_gen: general NT (handles any NT in chunks of 4, 2, 1!)
       Args: a0=U_r, a1=V_r, a2=M_r, a3=CB, a4=NT, a5=accum, a6=nrows
    4. wino_cgemm_14_nt1: specialized NT==1 (4x1 complex = 8 accs f0..f7, unrolled c x2!)
       Args: a0=U_c ([14][CB][4][2]), a1=V_c ([14][CB][1][2]), a2=M_c ([14][4][1][2]), a3=CB, a4=accum, a5=nrows
    5. wino_cgemm_14_gen: general NT >= 2 (processes 2 tiles at a time with 16 accs f0..f15 -> 1.375 insts/FMA!, plus 1-tile tail!)
       Args: a0=U_c, a1=V_c, a2=M_c, a3=CB, a4=NT, a5=accum, a6=nrows
    """
    # --- 1) wino_sgemm_36_nt1 ---
    L.append('wino_sgemm_36_nt1:')
    L.append('    li t0, 36')
    L.append('.L_ws1_s:')
    L.append('    bnez a4, .L_ws1_ld')
    for r in range(4):
        L.append(f'    fmv.w.x f{r}, zero')
    L.append('    j .L_ws1_k')
    L.append('.L_ws1_ld:')
    for r in range(4):
        L.append(f'    flw f{r}, {r*4}(a2)')
    L.append('.L_ws1_k:')
    L.append('    srli t1, a3, 1')
    L.append('    beqz t1, .L_ws1_kt')
    L.append('.L_ws1_c2:')
    for u in range(2):
        L.append(f'    flw f4, {u*4}(a1)')
        for r in range(4):
            L.append(f'    flw f{5+r}, {u*16+r*4}(a0)')
        for r in range(4):
            L.append(f'    fmadd.s f{r}, f{5+r}, f4, f{r}')
    L.append('    addi a0, a0, 32')
    L.append('    addi a1, a1, 8')
    L.append('    addi t1, t1, -1')
    L.append('    bnez t1, .L_ws1_c2')
    L.append('.L_ws1_kt:')
    L.append('    andi t1, a3, 1')
    L.append('    beqz t1, .L_ws1_st')
    L.append('    flw f4, 0(a1)')
    for r in range(4):
        L.append(f'    flw f{5+r}, {r*4}(a0)')
    for r in range(4):
        L.append(f'    fmadd.s f{r}, f{5+r}, f4, f{r}')
    L.append('    addi a0, a0, 16')
    L.append('    addi a1, a1, 4')
    L.append('.L_ws1_st:')
    for r in range(4):
        L.append(f'    fsw f{r}, {r*4}(a2)')
    L.append('    addi a2, a2, 16')
    L.append('    addi t0, t0, -1')
    L.append('    bnez t0, .L_ws1_s')
    L.append('    ret')

    # --- 2) wino_sgemm_36_nt4 ---
    # M_r layout: [36][4][4] (each slice = 64B, row r at offset r*16, tile t at offset t*4)
    L.append('wino_sgemm_36_nt4:')
    L.append('    li t0, 36')
    L.append('.L_ws4_s:')
    L.append('    bnez a4, .L_ws4_ld')
    for i in range(16):
        L.append(f'    fmv.w.x f{i}, zero')
    L.append('    j .L_ws4_k')
    L.append('.L_ws4_ld:')
    for i in range(16):
        L.append(f'    flw f{i}, {i*4}(a2)')
    L.append('.L_ws4_k:')
    L.append('    srli t1, a3, 1')
    L.append('    beqz t1, .L_ws4_kt')
    L.append('.L_ws4_c2:')
    for u in range(2):
        for r in range(4):
            L.append(f'    flw f{16+r}, {u*16+r*4}(a0)')
        for c in range(4):
            L.append(f'    flw f20, {u*16+c*4}(a1)')
            for r in range(4):
                L.append(f'    fmadd.s f{r*4+c}, f{16+r}, f20, f{r*4+c}')
    L.append('    addi a0, a0, 32')
    L.append('    addi a1, a1, 32')
    L.append('    addi t1, t1, -1')
    L.append('    bnez t1, .L_ws4_c2')
    L.append('.L_ws4_kt:')
    L.append('    andi t1, a3, 1')
    L.append('    beqz t1, .L_ws4_st')
    for r in range(4):
        L.append(f'    flw f{16+r}, {r*4}(a0)')
    for c in range(4):
        L.append(f'    flw f20, {c*4}(a1)')
        for r in range(4):
            L.append(f'    fmadd.s f{r*4+c}, f{16+r}, f20, f{r*4+c}')
    L.append('    addi a0, a0, 16')
    L.append('    addi a1, a1, 16')
    L.append('.L_ws4_st:')
    for i in range(16):
        L.append(f'    fsw f{i}, {i*4}(a2)')
    L.append('    addi a2, a2, 64')
    L.append('    addi t0, t0, -1')
    L.append('    bnez t0, .L_ws4_s')
    L.append('    ret')

    # --- 3) wino_sgemm_36_gen ---
    # Args: a0=U_r ([36][CB][4]), a1=V_r ([36][CB][NT]), a2=M_r ([36][4][NT]), a3=CB, a4=NT, a5=accum
    L.append('wino_sgemm_36_gen:')
    L.append('    addi sp, sp, -40')
    for i in range(9):
        L.append(f'    sw s{i}, {i*4}(sp)')
    L.append('    mv s0, a0')       # U_s
    L.append('    mv s1, a1')       # V_s
    L.append('    mv s2, a2')       # M_s
    L.append('    mv s3, a3')       # CB
    L.append('    mv s4, a4')       # NT
    L.append('    slli s5, a4, 2')  # NT * 4 (V c-stride = M row stride!)
    L.append('    slli s6, a3, 4')  # CB * 16 (U slice stride)
    L.append('    mul s7, s3, s5')  # CB * NT * 4 (V slice stride)
    L.append('    li s8, 36')       # s_rem
    L.append('.L_wsg_s:')
    L.append('    li t0, 0')        # t = 0..NT-1
    L.append('.L_wsg_t:')
    L.append('    sub t1, s4, t0')
    L.append('    li t2, 4')
    L.append('    bge t1, t2, .L_wsg_t4')
    L.append('    li t2, 2')
    L.append('    bge t1, t2, .L_wsg_t2')
    # --- 4x1 tile ---
    L.append('    slli t1, t0, 2')
    L.append('    add t2, s2, t1')
    L.append('    add t3, t2, s5')
    L.append('    add t4, t3, s5')
    L.append('    add t5, t4, s5')
    L.append('    bnez a5, .L_wsg1_ld')
    for r in range(4):
        L.append(f'    fmv.w.x f{r}, zero')
    L.append('    j .L_wsg1_k')
    L.append('.L_wsg1_ld:')
    for r, reg in enumerate(['t2', 't3', 't4', 't5']):
        L.append(f'    flw f{r}, 0({reg})')
    L.append('.L_wsg1_k:')
    L.append('    mv a0, s0')
    L.append('    add a1, s1, t1')
    L.append('    mv t6, s3')
    L.append('.L_wsg1_c:')
    L.append('    flw f4, 0(a1)')
    for r in range(4):
        L.append(f'    flw f{5+r}, {r*4}(a0)')
    for r in range(4):
        L.append(f'    fmadd.s f{r}, f{5+r}, f4, f{r}')
    L.append('    addi a0, a0, 16')
    L.append('    add a1, a1, s5')
    L.append('    addi t6, t6, -1')
    L.append('    bnez t6, .L_wsg1_c')
    for r, reg in enumerate(['t2', 't3', 't4', 't5']):
        L.append(f'    fsw f{r}, 0({reg})')
    L.append('    addi t0, t0, 1')
    L.append('    blt t0, s4, .L_wsg_t')
    L.append('    j .L_wsg_snext')

    # --- 4x2 tiles ---
    L.append('.L_wsg_t2:')
    L.append('    slli t1, t0, 2')
    L.append('    add t2, s2, t1')
    L.append('    add t3, t2, s5')
    L.append('    add t4, t3, s5')
    L.append('    add t5, t4, s5')
    L.append('    bnez a5, .L_wsg2_ld')
    for i in range(8):
        L.append(f'    fmv.w.x f{i}, zero')
    L.append('    j .L_wsg2_k')
    L.append('.L_wsg2_ld:')
    for r, reg in enumerate(['t2', 't3', 't4', 't5']):
        L.append(f'    flw f{2*r}, 0({reg})')
        L.append(f'    flw f{2*r+1}, 4({reg})')
    L.append('.L_wsg2_k:')
    L.append('    mv a0, s0')
    L.append('    add a1, s1, t1')
    L.append('    mv t6, s3')
    L.append('.L_wsg2_c:')
    for r in range(4):
        L.append(f'    flw f{8+r}, {r*4}(a0)')
    for c in range(2):
        L.append(f'    flw f12, {c*4}(a1)')
        for r in range(4):
            L.append(f'    fmadd.s f{2*r+c}, f{8+r}, f12, f{2*r+c}')
    L.append('    addi a0, a0, 16')
    L.append('    add a1, a1, s5')
    L.append('    addi t6, t6, -1')
    L.append('    bnez t6, .L_wsg2_c')
    for r, reg in enumerate(['t2', 't3', 't4', 't5']):
        L.append(f'    fsw f{2*r}, 0({reg})')
        L.append(f'    fsw f{2*r+1}, 4({reg})')
    L.append('    addi t0, t0, 2')
    L.append('    blt t0, s4, .L_wsg_t')
    L.append('    j .L_wsg_snext')

    # --- 4x4 tiles ---
    L.append('.L_wsg_t4:')
    L.append('    slli t1, t0, 2')
    L.append('    add t2, s2, t1')
    L.append('    add t3, t2, s5')
    L.append('    add t4, t3, s5')
    L.append('    add t5, t4, s5')
    L.append('    bnez a5, .L_wsg4_ld')
    for i in range(16):
        L.append(f'    fmv.w.x f{i}, zero')
    L.append('    j .L_wsg4_k')
    L.append('.L_wsg4_ld:')
    for r, reg in enumerate(['t2', 't3', 't4', 't5']):
        for c in range(4):
            L.append(f'    flw f{4*r+c}, {c*4}({reg})')
    L.append('.L_wsg4_k:')
    L.append('    mv a0, s0')
    L.append('    add a1, s1, t1')
    L.append('    mv t6, s3')
    L.append('.L_wsg4_c:')
    for r in range(4):
        L.append(f'    flw f{16+r}, {r*4}(a0)')
    for c in range(4):
        L.append(f'    flw f20, {c*4}(a1)')
        for r in range(4):
            L.append(f'    fmadd.s f{4*r+c}, f{16+r}, f20, f{4*r+c}')
    L.append('    addi a0, a0, 16')
    L.append('    add a1, a1, s5')
    L.append('    addi t6, t6, -1')
    L.append('    bnez t6, .L_wsg4_c')
    for r, reg in enumerate(['t2', 't3', 't4', 't5']):
        for c in range(4):
            L.append(f'    fsw f{4*r+c}, {c*4}({reg})')
    L.append('    addi t0, t0, 4')
    L.append('    blt t0, s4, .L_wsg_t')

    L.append('.L_wsg_snext:')
    L.append('    add s0, s0, s6')
    L.append('    add s1, s1, s7')
    L.append('    slli t1, s5, 2')
    L.append('    add s2, s2, t1')
    L.append('    addi s8, s8, -1')
    L.append('    bnez s8, .L_wsg_s')
    for i in range(9):
        L.append(f'    lw s{i}, {i*4}(sp)')
    L.append('    addi sp, sp, 40')
    L.append('    ret')

    # --- 4) wino_cgemm_14_nt1 ---
    # Args: a0=U_c ([14][CB][4][2]), a1=V_c ([14][CB][1][2]), a2=M_c ([14][4][1][2]), a3=CB, a4=accum
    L.append('wino_cgemm_14_nt1:')
    L.append('    li t0, 14')
    L.append('.L_wc1_s:')
    L.append('    bnez a4, .L_wc1_ld')
    for i in range(8):
        L.append(f'    fmv.w.x f{i}, zero')
    L.append('    j .L_wc1_k')
    L.append('.L_wc1_ld:')
    for i in range(8):
        L.append(f'    flw f{i}, {i*4}(a2)')
    L.append('.L_wc1_k:')
    L.append('    srli t1, a3, 1')
    L.append('    beqz t1, .L_wc1_kt')
    L.append('.L_wc1_c2:')
    for u in range(2):
        L.append(f'    flw f8, {u*8}(a1)')
        L.append(f'    flw f9, {u*8+4}(a1)')
        for r in range(4):
            L.append(f'    flw f10, {u*32+r*8}(a0)')
            L.append(f'    flw f11, {u*32+r*8+4}(a0)')
            L.append(f'    fmadd.s f{2*r}, f10, f8, f{2*r}')
            L.append(f'    fnmsub.s f{2*r}, f11, f9, f{2*r}')
            L.append(f'    fmadd.s f{2*r+1}, f10, f9, f{2*r+1}')
            L.append(f'    fmadd.s f{2*r+1}, f11, f8, f{2*r+1}')
    L.append('    addi a0, a0, 64')
    L.append('    addi a1, a1, 16')
    L.append('    addi t1, t1, -1')
    L.append('    bnez t1, .L_wc1_c2')
    L.append('.L_wc1_kt:')
    L.append('    andi t1, a3, 1')
    L.append('    beqz t1, .L_wc1_st')
    L.append('    flw f8, 0(a1)')
    L.append('    flw f9, 4(a1)')
    for r in range(4):
        L.append(f'    flw f10, {r*8}(a0)')
        L.append(f'    flw f11, {r*8+4}(a0)')
        L.append(f'    fmadd.s f{2*r}, f10, f8, f{2*r}')
        L.append(f'    fnmsub.s f{2*r}, f11, f9, f{2*r}')
        L.append(f'    fmadd.s f{2*r+1}, f10, f9, f{2*r+1}')
        L.append(f'    fmadd.s f{2*r+1}, f11, f8, f{2*r+1}')
    L.append('    addi a0, a0, 32')
    L.append('    addi a1, a1, 8')
    L.append('.L_wc1_st:')
    for i in range(8):
        L.append(f'    fsw f{i}, {i*4}(a2)')
    L.append('    addi a2, a2, 32')
    L.append('    addi t0, t0, -1')
    L.append('    bnez t0, .L_wc1_s')
    L.append('    ret')

    # --- 4b) wino_cgemm_14_nt4: specialized NT==4 (two 4x2 complex passes per slice, unrolled c x2!) ---
    # Args: a0=U_c ([14][CB][4][2]), a1=V_c ([14][CB][4][2]), a2=M_c ([14][4][4][2]), a3=CB, a4=accum
    # Zero s* saves! Uses t0..t6 + f0..f21!
    L.append('wino_cgemm_14_nt4:')
    L.append('    li t0, 14')        # s_rem
    L.append('    slli t6, a3, 5')   # CB * 32 (slice stride for BOTH U_c and V_c since NT==4!)
    L.append('.L_wc4_s:')
    # Pass A: tiles 0, 1 (offset +0 in V_c and M_c); Pass B: tiles 2, 3 (offset +16 in V_c and M_c)
    for half_idx, off in enumerate([0, 16]):
        lbl = f'.L_wc4_h{half_idx}'
        L.append(f'    bnez a4, {lbl}_ld')
        for i in range(16):
            L.append(f'    fmv.w.x f{i}, zero')
        L.append(f'    j {lbl}_k')
        L.append(f'{lbl}_ld:')
        for r in range(4):
            for c in range(4):
                L.append(f'    flw f{4*r+c}, {r*32+off+c*4}(a2)')
        L.append(f'{lbl}_k:')
        L.append('    mv t1, a0')
        L.append(f'    addi t2, a1, {off}')
        L.append('    srli t3, a3, 1')
        L.append(f'    beqz t3, {lbl}_kt')
        L.append(f'{lbl}_c2:')
        for u in range(2):
            L.append(f'    flw f16, {u*32}(t2)')
            L.append(f'    flw f17, {u*32+4}(t2)')
            L.append(f'    flw f18, {u*32+8}(t2)')
            L.append(f'    flw f19, {u*32+12}(t2)')
            for r in range(4):
                L.append(f'    flw f20, {u*32+r*8}(t1)')
                L.append(f'    flw f21, {u*32+r*8+4}(t1)')
                L.append(f'    fmadd.s f{4*r}, f20, f16, f{4*r}')
                L.append(f'    fnmsub.s f{4*r}, f21, f17, f{4*r}')
                L.append(f'    fmadd.s f{4*r+1}, f20, f17, f{4*r+1}')
                L.append(f'    fmadd.s f{4*r+1}, f21, f16, f{4*r+1}')
                L.append(f'    fmadd.s f{4*r+2}, f20, f18, f{4*r+2}')
                L.append(f'    fnmsub.s f{4*r+2}, f21, f19, f{4*r+2}')
                L.append(f'    fmadd.s f{4*r+3}, f20, f19, f{4*r+3}')
                L.append(f'    fmadd.s f{4*r+3}, f21, f18, f{4*r+3}')
        L.append('    addi t1, t1, 64')
        L.append('    addi t2, t2, 64')
        L.append('    addi t3, t3, -1')
        L.append(f'    bnez t3, {lbl}_c2')
        L.append(f'{lbl}_kt:')
        L.append('    andi t3, a3, 1')
        L.append(f'    beqz t3, {lbl}_st')
        L.append('    flw f16, 0(t2)')
        L.append('    flw f17, 4(t2)')
        L.append('    flw f18, 8(t2)')
        L.append('    flw f19, 12(t2)')
        for r in range(4):
            L.append(f'    flw f20, {r*8}(t1)')
            L.append(f'    flw f21, {r*8+4}(t1)')
            L.append(f'    fmadd.s f{4*r}, f20, f16, f{4*r}')
            L.append(f'    fnmsub.s f{4*r}, f21, f17, f{4*r}')
            L.append(f'    fmadd.s f{4*r+1}, f20, f17, f{4*r+1}')
            L.append(f'    fmadd.s f{4*r+1}, f21, f16, f{4*r+1}')
            L.append(f'    fmadd.s f{4*r+2}, f20, f18, f{4*r+2}')
            L.append(f'    fnmsub.s f{4*r+2}, f21, f19, f{4*r+2}')
            L.append(f'    fmadd.s f{4*r+3}, f20, f19, f{4*r+3}')
            L.append(f'    fmadd.s f{4*r+3}, f21, f18, f{4*r+3}')
        L.append(f'{lbl}_st:')
        for r in range(4):
            for c in range(4):
                L.append(f'    fsw f{4*r+c}, {r*32+off+c*4}(a2)')
    L.append('    add a0, a0, t6')
    L.append('    add a1, a1, t6')
    L.append('    addi a2, a2, 128')
    L.append('    addi t0, t0, -1')
    L.append('    bnez t0, .L_wc4_s')
    L.append('    ret')

    # --- 5) wino_cgemm_14_gen ---
    # Args: a0=U_c ([14][CB][4][2]), a1=V_c ([14][CB][NT][2]), a2=M_c ([14][4][NT][2]), a3=CB, a4=NT, a5=accum
    # 4x2 complex microkernel = 16 accs (f0..f15) -> 44 insts / 32 FMAs = 1.375 insts/FMA!!
    L.append('wino_cgemm_14_gen:')
    L.append('    addi sp, sp, -40')
    for i in range(9):
        L.append(f'    sw s{i}, {i*4}(sp)')
    L.append('    mv s0, a0')       # U_s
    L.append('    mv s1, a1')       # V_s
    L.append('    mv s2, a2')       # M_s
    L.append('    mv s3, a3')       # CB
    L.append('    mv s4, a4')       # NT
    L.append('    slli s5, a4, 3')  # NT * 8 (V c-stride = M row stride!)
    L.append('    slli s6, a3, 5')  # CB * 32 (U slice stride)
    L.append('    mul s7, s3, s5')  # CB * NT * 8 (V slice stride)
    L.append('    li s8, 14')
    L.append('.L_wcg_s:')
    L.append('    li t0, 0')
    L.append('.L_wcg_t:')
    L.append('    sub t1, s4, t0')
    L.append('    li t2, 2')
    L.append('    blt t1, t2, .L_wcg_t1')
    # --- 4x2 complex tiles ---
    L.append('    slli t1, t0, 3')
    L.append('    add t2, s2, t1')
    L.append('    add t3, t2, s5')
    L.append('    add t4, t3, s5')
    L.append('    add t5, t4, s5')
    L.append('    bnez a5, .L_wcg2_ld')
    for i in range(16):
        L.append(f'    fmv.w.x f{i}, zero')
    L.append('    j .L_wcg2_k')
    L.append('.L_wcg2_ld:')
    for r, reg in enumerate(['t2', 't3', 't4', 't5']):
        for c in range(4):
            L.append(f'    flw f{4*r+c}, {c*4}({reg})')
    L.append('.L_wcg2_k:')
    L.append('    mv a0, s0')
    L.append('    add a1, s1, t1')
    L.append('    mv t6, s3')
    L.append('.L_wcg2_c:')
    L.append('    flw f16, 0(a1)')
    L.append('    flw f17, 4(a1)')
    L.append('    flw f18, 8(a1)')
    L.append('    flw f19, 12(a1)')
    for r in range(4):
        L.append(f'    flw f20, {r*8}(a0)')
        L.append(f'    flw f21, {r*8+4}(a0)')
        L.append(f'    fmadd.s f{4*r}, f20, f16, f{4*r}')
        L.append(f'    fnmsub.s f{4*r}, f21, f17, f{4*r}')
        L.append(f'    fmadd.s f{4*r+1}, f20, f17, f{4*r+1}')
        L.append(f'    fmadd.s f{4*r+1}, f21, f16, f{4*r+1}')
        L.append(f'    fmadd.s f{4*r+2}, f20, f18, f{4*r+2}')
        L.append(f'    fnmsub.s f{4*r+2}, f21, f19, f{4*r+2}')
        L.append(f'    fmadd.s f{4*r+3}, f20, f19, f{4*r+3}')
        L.append(f'    fmadd.s f{4*r+3}, f21, f18, f{4*r+3}')
    L.append('    addi a0, a0, 32')
    L.append('    add a1, a1, s5')
    L.append('    addi t6, t6, -1')
    L.append('    bnez t6, .L_wcg2_c')
    for r, reg in enumerate(['t2', 't3', 't4', 't5']):
        for c in range(4):
            L.append(f'    fsw f{4*r+c}, {c*4}({reg})')
    L.append('    addi t0, t0, 2')
    L.append('    blt t0, s4, .L_wcg_t')
    L.append('    j .L_wcg_snext')

    # --- 4x1 complex tail ---
    L.append('.L_wcg_t1:')
    L.append('    slli t1, t0, 3')
    L.append('    add t2, s2, t1')
    L.append('    add t3, t2, s5')
    L.append('    add t4, t3, s5')
    L.append('    add t5, t4, s5')
    L.append('    bnez a5, .L_wcg1_ld')
    for i in range(8):
        L.append(f'    fmv.w.x f{i}, zero')
    L.append('    j .L_wcg1_k')
    L.append('.L_wcg1_ld:')
    for r, reg in enumerate(['t2', 't3', 't4', 't5']):
        L.append(f'    flw f{2*r}, 0({reg})')
        L.append(f'    flw f{2*r+1}, 4({reg})')
    L.append('.L_wcg1_k:')
    L.append('    mv a0, s0')
    L.append('    add a1, s1, t1')
    L.append('    mv t6, s3')
    L.append('.L_wcg1_c:')
    L.append('    flw f16, 0(a1)')
    L.append('    flw f17, 4(a1)')
    for r in range(4):
        L.append(f'    flw f20, {r*8}(a0)')
        L.append(f'    flw f21, {r*8+4}(a0)')
        L.append(f'    fmadd.s f{2*r}, f20, f16, f{2*r}')
        L.append(f'    fnmsub.s f{2*r}, f21, f17, f{2*r}')
        L.append(f'    fmadd.s f{2*r+1}, f20, f17, f{2*r+1}')
        L.append(f'    fmadd.s f{2*r+1}, f21, f16, f{2*r+1}')
    L.append('    addi a0, a0, 32')
    L.append('    add a1, a1, s5')
    L.append('    addi t6, t6, -1')
    L.append('    bnez t6, .L_wcg1_c')
    for r, reg in enumerate(['t2', 't3', 't4', 't5']):
        L.append(f'    fsw f{2*r}, 0({reg})')
        L.append(f'    fsw f{2*r+1}, 4({reg})')

    L.append('.L_wcg_snext:')
    L.append('    add s0, s0, s6')
    L.append('    add s1, s1, s7')
    L.append('    slli t1, s5, 2')
    L.append('    add s2, s2, t1')
    L.append('    addi s8, s8, -1')
    L.append('    bnez s8, .L_wcg_s')
    for i in range(9):
        L.append(f'    lw s{i}, {i*4}(sp)')
    L.append('    addi sp, sp, 40')
    L.append('    ret')


def emit_all_wino(L):
    emit_wino3_transforms(L)
    emit_wino5_transforms(L)
    emit_wino_gemm_kernels(L)
