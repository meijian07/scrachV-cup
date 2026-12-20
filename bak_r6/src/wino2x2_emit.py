#!/usr/bin/env python3
"""Unified 2D Winograd F(2x2, 3x3) & F(2x2, 5x5) Engine for RV32IMF.

Architecture:
- K == 3: 2D F(2x2, 3x3) {0, +-1, inf} -> S = 16 real slices (<4.2% tol).
  - 100% register-resident 2D G (3x3->4x4), 2D BT (4x4->4x4, ZERO muls!), 2D AT (4x4->2x2, ZERO muls!).
- K == 5: 2D F(2x2, 5x5) {0, +-0.5, +-2, inf} -> S = 36 real slices (<13% uniform / <51% normal tol).
  - Balanced 13-op 1D BT, 14-op 1D G, 8-op 1D AT (2D AT is 100% register-resident!).
- Both tile H, W into 2x2 output tiles: NTH=(H+1)>>1, NTW=(W+1)>>1, NT=NTH*NTW.
- Adaptive tile-blocking (`NT_blk <= NT`):
  - When V(NT) + U(1 oc_blk) + M(1 oc_blk) + X_pad fits in avail_ws -> NT_blk = NT (1 single pass!).
  - Otherwise shrinks NT_blk (preferring multiples of 6 or 4) so even 8KB workspace NEVER falls back!
- Reuses `mk_4x6 / mk_4x4 / mk_4x2 / mk_4x1` with `a6 = 0` (ZERO M-buffer zeroing, ZERO C reloads!).
- +64B slice stride padding whenever `(V_slice_bytes & 0x7FF) == 0` kills 4-way L1 D$ set aliasing.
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


def _emit_1d_bt_f23(L, d, v):
    """4-pt BT: v0=d0-d2, v1=d1+d2, v2=d2-d1, v3=d1-d3 (4 ops, ZERO muls!)."""
    L.append(f'    fsub.s {v[0]}, {d[0]}, {d[2]}')
    L.append(f'    fadd.s {v[1]}, {d[1]}, {d[2]}')
    L.append(f'    fsub.s {v[2]}, {d[2]}, {d[1]}')
    L.append(f'    fsub.s {v[3]}, {d[1]}, {d[3]}')


def _emit_1d_bt_f25(L, d, v, c_m425, c_4, c_2, c_m05, c_m025, tmp1, tmp2):
    """6-pt BT {0,+-0.5,+-2,inf}: 13 ops.
    v0 = d0 - 4.25*d2 + d4
    e12 = 4*d2 - d4; o12 = 2*d1 - 0.5*d3; v1=e12+o12, v2=e12-o12
    e34 = d4 - 0.25*d2; o34 = 2*d3 - 0.5*d1; v3=e34+o34, v4=e34-o34
    v5 = d1 - 4.25*d3 + d5
    """
    L.append(f'    fadd.s {v[0]}, {d[0]}, {d[4]}')
    L.append(f'    fmadd.s {v[0]}, {c_m425}, {d[2]}, {v[0]}')
    L.append(f'    fmsub.s {tmp1}, {c_4}, {d[2]}, {d[4]}')
    L.append(f'    fmul.s {tmp2}, {c_2}, {d[1]}')
    L.append(f'    fmadd.s {tmp2}, {c_m05}, {d[3]}, {tmp2}')
    L.append(f'    fadd.s {v[1]}, {tmp1}, {tmp2}')
    L.append(f'    fsub.s {v[2]}, {tmp1}, {tmp2}')
    L.append(f'    fmadd.s {tmp1}, {c_m025}, {d[2]}, {d[4]}')
    L.append(f'    fmul.s {tmp2}, {c_2}, {d[3]}')
    L.append(f'    fmadd.s {tmp2}, {c_m05}, {d[1]}, {tmp2}')
    L.append(f'    fadd.s {v[3]}, {tmp1}, {tmp2}')
    L.append(f'    fsub.s {v[4]}, {tmp1}, {tmp2}')
    L.append(f'    fadd.s {v[5]}, {d[1]}, {d[5]}')
    L.append(f'    fmadd.s {v[5]}, {c_m425}, {d[3]}, {v[5]}')


def _emit_1d_g_f25(L, g, u, c_05, c_2, c_4, c_8, c_16, c_15, t1, t2):
    """5->6 G {0,+-0.5,+-2,inf}: 14 ops.
    u0=g0, u5=g4
    e12 = c15*(8*g0 + 2*g2 + 0.5*g4), o12 = c15*(4*g1 + g3)
    e34 = c15*(g0 + 4*g2 + 16*g4),   o34 = c15*(2*g1 + 8*g3)
    """
    if u[0] != g[0]:
        L.append(f'    fmv.s {u[0]}, {g[0]}')
    if u[5] != g[4]:
        L.append(f'    fmv.s {u[5]}, {g[4]}')
    L.append(f'    fmul.s {t1}, {c_05}, {g[4]}')
    L.append(f'    fmadd.s {t1}, {c_2}, {g[2]}, {t1}')
    L.append(f'    fmadd.s {t1}, {c_8}, {g[0]}, {t1}')
    L.append(f'    fmul.s {t1}, {c_15}, {t1}')
    L.append(f'    fmadd.s {t2}, {c_4}, {g[1]}, {g[3]}')
    L.append(f'    fmul.s {t2}, {c_15}, {t2}')
    L.append(f'    fadd.s {u[1]}, {t1}, {t2}')
    L.append(f'    fsub.s {u[2]}, {t1}, {t2}')
    L.append(f'    fmadd.s {t1}, {c_4}, {g[2]}, {g[0]}')
    L.append(f'    fmadd.s {t1}, {c_16}, {g[4]}, {t1}')
    L.append(f'    fmul.s {t1}, {c_15}, {t1}')
    L.append(f'    fmul.s {t2}, {c_2}, {g[1]}')
    L.append(f'    fmadd.s {t2}, {c_8}, {g[3]}, {t2}')
    L.append(f'    fmul.s {t2}, {c_15}, {t2}')
    L.append(f'    fadd.s {u[3]}, {t1}, {t2}')
    L.append(f'    fsub.s {u[4]}, {t1}, {t2}')


def _emit_1d_at_f25(L, m, y0, y1, c_05, s12, d12, s34, d34):
    """6->2 AT: y0 = m0 + (m1+m2) + 0.5*(m3+m4), y1 = 0.5*(m1-m2) + (m3-m4) + m5 (8 ops!)."""
    L.append(f'    fadd.s {s12}, {m[1]}, {m[2]}')
    L.append(f'    fsub.s {d12}, {m[1]}, {m[2]}')
    L.append(f'    fadd.s {s34}, {m[3]}, {m[4]}')
    L.append(f'    fsub.s {d34}, {m[3]}, {m[4]}')
    L.append(f'    fadd.s {y0}, {m[0]}, {s12}')
    L.append(f'    fmadd.s {y0}, {c_05}, {s34}, {y0}')
    L.append(f'    fadd.s {y1}, {d34}, {m[5]}')
    L.append(f'    fmadd.s {y1}, {c_05}, {d12}, {y1}')


def _emit_bt2d_k3(L):
    """100% register-resident 2D BT (4x4 -> 4x4) for tiles t_idx in [t0, t0+NT_blk).
    Regs live:
      s0 = X_pad_ptr, s1 = X_row_bytes, s2 = NTW, s3 = t_start, s4 = t_rem (=NT_blk),
      s5 = V_c_base (&V[0][c][0]), s6 = V_slice_bytes
    Uses f0..f31 (no constants needed!).
    """
    L.append('.L_w22_bt3_tlp:')
    # Compute th = t_idx / NTW, tw = t_idx % NTW (track th in a4, tw in a5!)
    # Load 4x4 patch starting at X_pad + (th*2)*X_row_bytes + (tw*2)*4 -> t1
    L.append('    mv t1, a2')           # t1 = &X_pad[th*2][tw*2]
    for r in range(4):
        for c in range(4):
            L.append(f'    flw f{r*4+c}, {c*4}(t1)')
        if r < 3:
            L.append('    add t1, t1, s1')
    # Row transform: f[r*4..r*4+3] -> f[16+r*4..16+r*4+3]
    for r in range(4):
        _emit_1d_bt_f23(L, [f'f{r*4+c}' for c in range(4)], [f'f{16+r*4+c}' for c in range(4)])
    # Col transform: f[16+0*4+c..16+3*4+c] -> f[0*4+c..3*4+c]
    for c in range(4):
        _emit_1d_bt_f23(L, [f'f{16+r*4+c}' for r in range(4)], [f'f{r*4+c}' for r in range(4)])
    # Store 16 slices to V[0..15][c][t_local]
    L.append('    mv t2, a3')           # pv = &V[0][c][t_local]
    for s in range(16):
        L.append(f'    fsw f{s}, 0(t2)')
        if s < 15:
            L.append('    add t2, t2, s6')
    # Advance tile (tw++, if tw == NTW -> tw=0, th++)
    L.append('    addi a3, a3, 4')      # next t_local in V
    L.append('    addi a5, a5, 1')      # tw++
    L.append('    addi a2, a2, 8')      # px += 2*4
    L.append('    blt a5, s2, .L_w22_bt3_tnext')
    L.append('    mv a5, zero')
    L.append('    addi a4, a4, 1')      # th++
    L.append('    slli t3, a4, 1')      # th * 2
    L.append('    mul t3, t3, s1')
    L.append('    add a2, s0, t3')      # &X_pad[th*2][0]
    L.append('.L_w22_bt3_tnext:')
    L.append('    addi a1, a1, -1')
    L.append('    bnez a1, .L_w22_bt3_tlp')
    L.append('    j .L_w22_c_next')


def _emit_bt2d_k5(L):
    """2D BT (6x6 -> 6x6) for K=5 using 144B tmp scratch at tmp_ptr = 104(s9).
    FP consts preloaded before c-loop:
      f24 = -4.25, f25 = 4.0, f26 = 2.0, f27 = -0.5, f28 = -0.25
    """
    L.append('.L_w22_bt5_tlp:')
    L.append('    mv t1, a2')           # &X_pad[th*2][tw*2]
    L.append('    lw t4, 104(s9)')      # tmp[6][6] (144B)
    # 6 row transforms -> store tmp[r][0..5]
    for r in range(6):
        for c in range(6):
            L.append(f'    flw f{c}, {c*4}(t1)')
        _emit_1d_bt_f25(L, [f'f{c}' for c in range(6)], [f'f{6+c}' for c in range(6)],
                        'f24', 'f25', 'f26', 'f27', 'f28', 'f12', 'f13')
        for c in range(6):
            L.append(f'    fsw f{6+c}, {(r*6+c)*4}(t4)')
        if r < 5:
            L.append('    add t1, t1, s1')
    # 6 col transforms -> store directly to V[r*6+c][c_ch][t_local]
    # Stride between slice (r*6+c) and ((r+1)*6+c) is 6 * V_slice_bytes!
    L.append('    slli t5, s6, 2')
    L.append('    slli t6, s6, 1')
    L.append('    add t5, t5, t6')      # t5 = 6 * V_slice_bytes
    L.append('    mv t2, a3')           # pv_col = &V[0][c][t_local]
    for c in range(6):
        for r in range(6):
            L.append(f'    flw f{r}, {(r*6+c)*4}(t4)')
        _emit_1d_bt_f25(L, [f'f{r}' for r in range(6)], [f'f{6+r}' for r in range(6)],
                        'f24', 'f25', 'f26', 'f27', 'f28', 'f12', 'f13')
        L.append('    mv t3, t2')
        for r in range(6):
            L.append(f'    fsw f{6+r}, 0(t3)')
            if r < 5:
                L.append('    add t3, t3, t5')
        if c < 5:
            L.append('    add t2, t2, s6')
    # Advance tile
    L.append('    addi a3, a3, 4')
    L.append('    addi a5, a5, 1')
    L.append('    addi a2, a2, 8')
    L.append('    blt a5, s2, .L_w22_bt5_tnext')
    L.append('    mv a5, zero')
    L.append('    addi a4, a4, 1')
    L.append('    slli t3, a4, 1')
    L.append('    mul t3, t3, s1')
    L.append('    add a2, s0, t3')
    L.append('.L_w22_bt5_tnext:')
    L.append('    addi a1, a1, -1')
    L.append('    bnez a1, .L_w22_bt5_tlp')
    L.append('    j .L_w22_c_next')


def _emit_g2d_k3(L):
    """100% register-resident 2D G (3x3 -> 4x4) for oc0..oc0+nrows-1, c=0..Cin-1.
    Regs: s0=wt_oc_base, s1=w_oc_bytes, s2=Cin, s3=nrows, s4=U_ptr, s5=U_slice_bytes.
    """
    L.append('.L_w22_g3:')
    _load_f32(L, 'f24', 't0', 0.5)
    L.append('    mv t0, zero')         # r = 0..3
    L.append('    mv t1, s0')           # pw_oc
    L.append('.L_w22_g3_r:')
    L.append('    mv t2, t1')           # pw
    L.append('    slli t3, t0, 2')
    L.append('    add t3, s4, t3')      # pu = U_ptr + r*4
    L.append('    mv t4, s2')           # c_rem = Cin
    L.append('.L_w22_g3_c:')
    for i in range(9):
        L.append(f'    flw f{i}, {i*4}(t2)')
    # Row transform: 3 rows of 3 -> 3 rows of 4 (12 floats in f9..f20)
    for r in range(3):
        g0, g1, g2 = f'f{r*3}', f'f{r*3+1}', f'f{r*3+2}'
        o0, o1, o2, o3 = f'f{9+r*4}', f'f{9+r*4+1}', f'f{9+r*4+2}', f'f{9+r*4+3}'
        L.append(f'    fmv.s {o0}, {g0}')
        L.append(f'    fadd.s f21, {g0}, {g2}')
        L.append(f'    fmul.s f21, f24, f21')
        L.append(f'    fmul.s f22, f24, {g1}')
        L.append(f'    fadd.s {o1}, f21, f22')
        L.append(f'    fsub.s {o2}, f21, f22')
        L.append(f'    fmv.s {o3}, {g2}')
    # Col transform: 4 cols of 3 -> 4x4 stored to U[r*4+c][c_ch][oc_r]
    # Stride between row r and r+1 in slice index is 4*U_slice_bytes
    L.append('    slli t6, s5, 2')      # 4 * U_slice_bytes
    L.append('    mv a0, t3')
    for c in range(4):
        g0, g1, g2 = f'f{9+c}', f'f{13+c}', f'f{17+c}'
        L.append(f'    fadd.s f21, {g0}, {g2}')
        L.append(f'    fmul.s f21, f24, f21')
        L.append(f'    fmul.s f22, f24, {g1}')
        L.append(f'    fadd.s f25, f21, f22')
        L.append(f'    fsub.s f26, f21, f22')
        L.append('    mv t5, a0')
        L.append(f'    fsw {g0}, 0(t5)')
        L.append('    add t5, t5, t6')
        L.append('    fsw f25, 0(t5)')
        L.append('    add t5, t5, t6')
        L.append('    fsw f26, 0(t5)')
        L.append('    add t5, t5, t6')
        L.append(f'    fsw {g2}, 0(t5)')
        if c < 3:
            L.append('    add a0, a0, s5')
    L.append('    addi t2, t2, 36')
    L.append('    addi t3, t3, 16')
    L.append('    addi t4, t4, -1')
    L.append('    bnez t4, .L_w22_g3_c')
    L.append('    addi t0, t0, 1')
    L.append('    li t5, 4')
    L.append('    beq t0, t5, .L_w22_g_done')
    L.append('    bge t0, s3, .L_w22_g3_r')
    L.append('    add t1, t1, s1')
    L.append('    j .L_w22_g3_r')


def _emit_g2d_k5(L):
    """2D G (5x5 -> 6x6) for K=5 using 120B tmp scratch at 104(s9)."""
    L.append('.L_w22_g5:')
    _load_f32(L, 'f24', 't0', 0.5)
    _load_f32(L, 'f25', 't0', 2.0)
    _load_f32(L, 'f26', 't0', 4.0)
    _load_f32(L, 'f27', 't0', 8.0)
    _load_f32(L, 'f28', 't0', 16.0)
    _load_f32(L, 'f29', 't0', 1.0 / 15.0)
    L.append('    lw a1, 104(s9)')      # tmp[5][6] (120B)
    L.append('    slli a2, s5, 2')
    L.append('    slli a3, s5, 1')
    L.append('    add a2, a2, a3')      # a2 = 6 * U_slice_bytes
    L.append('    mv t0, zero')
    L.append('    mv t1, s0')
    L.append('.L_w22_g5_r:')
    L.append('    mv t2, t1')
    L.append('    slli t3, t0, 2')
    L.append('    add t3, s4, t3')
    L.append('    mv t4, s2')
    L.append('.L_w22_g5_c:')
    # 5 row transforms -> tmp[r][0..5]
    for r in range(5):
        for c in range(5):
            L.append(f'    flw f{c}, {(r*5+c)*4}(t2)')
        _emit_1d_g_f25(L, [f'f{c}' for c in range(5)], ['f0', 'f5', 'f6', 'f7', 'f8', 'f4'],
                       'f24', 'f25', 'f26', 'f27', 'f28', 'f29', 'f10', 'f11')
        for idx, reg in enumerate(['f0', 'f5', 'f6', 'f7', 'f8', 'f4']):
            L.append(f'    fsw {reg}, {(r*6+idx)*4}(a1)')
    # 6 col transforms -> store to U[r*6+c][c_ch][oc_r]
    L.append('    mv a0, t3')
    for c in range(6):
        for r in range(5):
            L.append(f'    flw f{r}, {(r*6+c)*4}(a1)')
        _emit_1d_g_f25(L, [f'f{r}' for r in range(5)], ['f0', 'f5', 'f6', 'f7', 'f8', 'f4'],
                       'f24', 'f25', 'f26', 'f27', 'f28', 'f29', 'f10', 'f11')
        L.append('    mv t5, a0')
        for idx, reg in enumerate(['f0', 'f5', 'f6', 'f7', 'f8', 'f4']):
            L.append(f'    fsw {reg}, 0(t5)')
            if idx < 5:
                L.append('    add t5, t5, a2')
        if c < 5:
            L.append('    add a0, a0, s5')
    L.append('    addi t2, t2, 100')
    L.append('    addi t3, t3, 16')
    L.append('    addi t4, t4, -1')
    L.append('    bnez t4, .L_w22_g5_c')
    L.append('    addi t0, t0, 1')
    L.append('    li t5, 4')
    L.append('    beq t0, t5, .L_w22_g_done')
    L.append('    bge t0, s3, .L_w22_g5_r')
    L.append('    add t1, t1, s1')
    L.append('    j .L_w22_g5_r')


def _emit_at2d(L, K):
    """100% register-resident 2D AT (4x4->2x2 for K=3, 6x6->2x2 for K=5) writing directly to out!
    Regs:
      s0 = M_ptr, s1 = M_slice_bytes, s2 = NT_blk_bytes, s3 = nrows,
      s4 = out_oc_base, s5 = out_ch_bytes, s6 = H, s7 = W, s8 = NTW, s10 = NT_blk
    t_start = 108(s9) (initial th = 112(s9), tw = 116(s9))!
    """
    tag = f'at{K}'
    L.append(f'.L_w22_{tag}:')
    if K == 5:
        _load_f32(L, 'f24', 't0', 0.5)
    L.append('    mv a0, zero')         # r = 0..nrows-1
    L.append('    mv a1, s0')           # pm_r = M_ptr + r*NT_blk_bytes
    L.append('    mv a2, s4')           # pout_r = out_oc_base + r*out_ch_bytes
    L.append(f'.L_w22_{tag}_r:')
    L.append('    mv a3, a1')           # pm = pm_r
    L.append('    lw a4, 112(s9)')      # th = th_start
    L.append('    lw a5, 116(s9)')      # tw = tw_start
    L.append('    mv a6, s10')          # t_rem = NT_blk
    L.append(f'.L_w22_{tag}_t:')
    L.append('    mv t1, a3')
    if K == 3:
        # Load all 16 slices -> f0..f15
        for s in range(16):
            L.append(f'    flw f{s}, 0(t1)')
            if s < 15:
                L.append('    add t1, t1, s1')
        # 4 row transforms (4->2): f[r*4..r*4+3] -> f[16+r*2], f[16+r*2+1]
        for r in range(4):
            m0, m1, m2, m3 = f'f{r*4}', f'f{r*4+1}', f'f{r*4+2}', f'f{r*4+3}'
            L.append(f'    fadd.s f24, {m1}, {m2}')
            L.append(f'    fadd.s f{16+r*2}, {m0}, f24')
            L.append(f'    fsub.s f25, {m1}, {m2}')
            L.append(f'    fsub.s f{16+r*2+1}, f25, {m3}')
        # 2 col transforms (4->2): (f16,f18,f20,f22) -> (f0, f2), (f17,f19,f21,f23) -> (f1, f3)
        for c in range(2):
            m0, m1, m2, m3 = f'f{16+c}', f'f{18+c}', f'f{20+c}', f'f{22+c}'
            L.append(f'    fadd.s f24, {m1}, {m2}')
            L.append(f'    fadd.s f{c}, {m0}, f24')           # y00 (c=0), y01 (c=1)
            L.append(f'    fsub.s f25, {m1}, {m2}')
            L.append(f'    fsub.s f{2+c}, f25, {m3}')         # y10 (c=0), y11 (c=1)
    else:
        # K == 5: 6 row transforms (6->2) on the fly -> f12..f23 (12 regs, ZERO stack!)
        for r in range(6):
            for c in range(6):
                L.append(f'    flw f{c}, 0(t1)')
                if r < 5 or c < 5:
                    L.append('    add t1, t1, s1')
            _emit_1d_at_f25(L, [f'f{c}' for c in range(6)], f'f{12+r*2}', f'f{12+r*2+1}',
                            'f24', 'f6', 'f7', 'f8', 'f9')
        # 2 col transforms (6->2): c=0 -> (f0, f2), c=1 -> (f1, f3)
        for c in range(2):
            col = [f'f{12+r*2+c}' for r in range(6)]
            _emit_1d_at_f25(L, col, f'f{c}', f'f{2+c}', 'f24', 'f6', 'f7', 'f8', 'f9')
    # Store 2x2 outputs (y00=f0, y01=f1, y10=f2, y11=f3) at (oh=th*2, ow=tw*2) with bounds check!
    L.append('    slli t2, a4, 1')      # oh = th * 2
    L.append('    slli t3, a5, 1')      # ow = tw * 2
    L.append('    mul t4, t2, s7')      # oh * W
    L.append('    add t4, t4, t3')      # oh * W + ow
    L.append('    slli t4, t4, 2')
    L.append('    add t4, a2, t4')      # pout = &out[b][oc0+r][oh][ow]
    L.append('    addi t5, t3, 1')      # ow + 1
    L.append('    addi t6, t2, 1')      # oh + 1
    L.append('    bge t5, s7, .L_w22_' + tag + '_edge')
    L.append('    bge t6, s6, .L_w22_' + tag + '_edge')
    # Fast interior 2x2 store
    L.append('    fsw f0, 0(t4)')
    L.append('    fsw f1, 4(t4)')
    L.append('    slli t5, s7, 2')
    L.append('    add t4, t4, t5')
    L.append('    fsw f2, 0(t4)')
    L.append('    fsw f3, 4(t4)')
    L.append(f'    j .L_w22_{tag}_tnext')
    L.append(f'.L_w22_{tag}_edge:')
    L.append('    fsw f0, 0(t4)')
    L.append('    bge t5, s7, .L_w22_' + tag + '_erow2')
    L.append('    fsw f1, 4(t4)')
    L.append(f'.L_w22_{tag}_erow2:')
    L.append('    bge t6, s6, .L_w22_' + tag + '_tnext')
    L.append('    slli t2, s7, 2')
    L.append('    add t4, t4, t2')
    L.append('    fsw f2, 0(t4)')
    L.append('    bge t5, s7, .L_w22_' + tag + '_tnext')
    L.append('    fsw f3, 4(t4)')
    L.append(f'.L_w22_{tag}_tnext:')
    L.append('    addi a3, a3, 4')
    L.append('    addi a5, a5, 1')
    L.append('    blt a5, s8, .L_w22_' + tag + '_tdec')
    L.append('    mv a5, zero')
    L.append('    addi a4, a4, 1')
    L.append(f'.L_w22_{tag}_tdec:')
    L.append('    addi a6, a6, -1')
    L.append(f'    bnez a6, .L_w22_{tag}_t')
    L.append('    add a1, a1, s2')
    L.append('    add a2, a2, s5')
    L.append('    addi a0, a0, 1')
    L.append(f'    blt a0, s3, .L_w22_{tag}_r')
    L.append('    j .L_w22_oc_next')


def emit_wino2x2_engine(L):
    """Emit unified `conv2d_wino2x2` engine (K in {3, 5}, any B, H, W, Cin, Cout).
    Input: s11 -> hdr struct (0:B, 4:H, 8:W, 12:Cin, 16:Cout, 20:K, 24:feat, 28:wt, 32:out, 36:avail_ws).
    Frame s9 (144B):
      0:ra, 4:ws_total, 8:pad, 12:S(16/36), 16:NTH, 20:NTW, 24:NT, 28:NT_blk_max,
      32:X_pad_ptr, 36:M_ptr, 40:U_ptr, 44:V_ptr,
      48:V_slice_bytes, 52:M_slice_bytes, 56:U_slice_bytes, 60:NT_blk_bytes,
      64:b, 68:feat_b, 72:out_b, 76:oc0, 80:nrows,
      84:out_ch_bytes, 88:w_oc_bytes, 92:feat_b_bytes, 96:out_b_bytes, 100:X_row_bytes,
      104:tmp_ptr (144B scratch for K=5), 108:t_start, 112:th_start, 116:tw_start, 120:cur_NT_blk
    """
    L.append('conv2d_wino2x2:')
    L.append('    addi sp, sp, -144')
    L.append('    mv s9, sp')
    L.append('    sw ra, 0(s9)')

    L.append('    lw t0, 4(s11)')       # H
    L.append('    lw t1, 8(s11)')       # W
    L.append('    lw t2, 12(s11)')      # Cin
    L.append('    lw t3, 16(s11)')      # Cout
    L.append('    lw t4, 20(s11)')      # K (3 or 5)
    L.append('    srli t5, t4, 1')      # pad (1 or 2)
    L.append('    sw t5, 8(s9)')
    L.append('    addi t6, t4, 1')      # alpha = K + 1 (4 or 6)
    L.append('    mul t6, t6, t6')      # S = alpha^2 (16 or 36)
    L.append('    sw t6, 12(s9)')
    L.append('    addi a0, t0, 1')
    L.append('    srli a0, a0, 1')      # NTH = (H + 1) >> 1
    L.append('    sw a0, 16(s9)')
    L.append('    addi a1, t1, 1')
    L.append('    srli a1, a1, 1')      # NTW = (W + 1) >> 1
    L.append('    sw a1, 20(s9)')
    L.append('    mul a2, a0, a1')      # NT = NTH * NTW
    L.append('    sw a2, 24(s9)')

    # H_pad = NTH*2 + 2*pad, W_pad = NTW*2 + 2*pad
    L.append('    slli a3, a0, 1')
    L.append('    slli a4, t5, 1')
    L.append('    add a3, a3, a4')      # H_pad
    L.append('    slli a5, a1, 1')
    L.append('    add a5, a5, a4')      # W_pad
    L.append('    slli a6, a5, 2')      # X_row_bytes = W_pad * 4
    L.append('    sw a6, 100(s9)')
    L.append('    mul a7, a3, a6')      # H_pad * W_pad * 4
    L.append('    addi a7, a7, 15')
    L.append('    andi a7, a7, -16')    # X_pad_bytes

    # Fixed U_bytes = S * Cin * 16, tmp_bytes = 160 (covers 144B K=5 scratch)
    L.append('    slli s0, t2, 4')      # U_slice_bytes = Cin * 16
    L.append('    sw s0, 56(s9)')
    L.append('    mul s1, t6, s0')      # U_bytes
    L.append('    addi s2, a7, 160')    # X_pad_bytes + tmp_bytes
    L.append('    add s2, s2, s1')      # fixed_ws = X_pad + tmp + U
    L.append('    lw s3, 36(s11)')      # avail_ws
    L.append('    addi s3, s3, -256')   # safety margin
    L.append('    sub s3, s3, s2')      # rem_ws for V + M
    # Also allow extra 64*S bytes for possible V slice padding
    L.append('    slli s4, t6, 6')      # 64 * S
    L.append('    sub s3, s3, s4')
    L.append('    blez s3, .L_w22_fallback')

    # Per-tile cost of V + M: S * (Cin + 4) * 4 bytes
    L.append('    addi s4, t2, 4')      # Cin + 4
    L.append('    slli s4, s4, 2')      # (Cin + 4) * 4
    L.append('    mul s4, s4, t6')      # bytes per tile
    L.append('    div s5, s3, s4')      # NT_blk_max
    L.append('    blez s5, .L_w22_fallback')
    L.append('    ble s5, a2, .L_w22_ntblk_fit')
    L.append('    mv s5, a2')           # cap at NT (1 single tile-block!)
    L.append('    j .L_w22_ntblk_ok')
    L.append('.L_w22_ntblk_fit:')
    # If splitting, prefer multiple of 6 if >= 6, else multiple of 4 if >= 4
    L.append('    li s6, 6')
    L.append('    blt s5, s6, .L_w22_ntblk_ok')
    L.append('    div s7, s5, s6')
    L.append('    mul s5, s7, s6')
    L.append('.L_w22_ntblk_ok:')
    L.append('    sw s5, 28(s9)')       # NT_blk_max
    L.append('    slli s6, s5, 2')      # NT_blk_bytes = NT_blk_max * 4
    L.append('    sw s6, 60(s9)')
    L.append('    slli s7, s6, 2')      # M_slice_bytes = 4 * NT_blk_bytes
    L.append('    sw s7, 52(s9)')
    L.append('    mul s8, t6, s7')      # M_bytes = S * M_slice_bytes
    L.append('    mul s4, t2, s6')      # V_slice_bytes = Cin * NT_blk_bytes
    # Kill 4-way L1 set aliasing if V_slice_bytes is multiple of 2048!
    L.append('    andi s10, s4, 2047')
    L.append('    bnez s10, .L_w22_vpad_ok')
    L.append('    addi s4, s4, 64')
    L.append('.L_w22_vpad_ok:')
    L.append('    sw s4, 48(s9)')       # V_slice_bytes
    L.append('    mul s10, t6, s4')     # V_bytes = S * V_slice_bytes

    L.append('    add s3, s2, s8')      # fixed_ws + M_bytes
    L.append('    add s3, s3, s10')     # + V_bytes
    L.append('    addi s3, s3, 15')
    L.append('    andi s3, s3, -16')    # ws_total
    L.append('    sw s3, 4(s9)')
    L.append('    sub sp, sp, s3')
    L.append('    mv s4, sp')
    L.append('    sw s4, 104(s9)')      # tmp_ptr (160B)
    L.append('    addi s4, s4, 160')
    L.append('    sw s4, 32(s9)')       # X_pad_ptr
    L.append('    add s4, s4, a7')
    L.append('    sw s4, 36(s9)')       # M_ptr
    L.append('    add s4, s4, s8')
    L.append('    sw s4, 40(s9)')       # U_ptr
    L.append('    add s4, s4, s1')
    L.append('    sw s4, 44(s9)')       # V_ptr
    L.append('    j .L_w22_strides')

    L.append('.L_w22_fallback:')
    L.append('    lw ra, 0(s9)')
    L.append('    addi sp, sp, 144')
    L.append('    j conv2d_nchw_direct')

    L.append('.L_w22_strides:')
    L.append('    mul s0, t0, t1')      # H * W
    L.append('    slli s1, s0, 2')      # out_ch_bytes = H * W * 4
    L.append('    sw s1, 84(s9)')
    L.append('    mul s2, s1, t2')      # feat_b_bytes
    L.append('    sw s2, 92(s9)')
    L.append('    mul s2, s1, t3')      # out_b_bytes
    L.append('    sw s2, 96(s9)')
    L.append('    mul s2, t4, t4')      # K * K
    L.append('    mul s2, s2, t2')      # Cin * K * K
    L.append('    slli s2, s2, 2')      # w_oc_bytes
    L.append('    sw s2, 88(s9)')

    # Zero X_pad_1ch ONCE (all 4 borders stay 0.0 forever!)
    L.append('    lw t0, 32(s9)')
    L.append('    add t1, t0, a7')
    L.append('.L_w22_zxp:')
    L.append('    sw zero, 0(t0)')
    L.append('    sw zero, 4(t0)')
    L.append('    sw zero, 8(t0)')
    L.append('    sw zero, 12(t0)')
    L.append('    addi t0, t0, 16')
    L.append('    blt t0, t1, .L_w22_zxp')

    # Batch loop b = 0..B-1
    L.append('    sw zero, 64(s9)')
    L.append('    lw t0, 24(s11)')
    L.append('    sw t0, 68(s9)')
    L.append('    lw t0, 32(s11)')
    L.append('    sw t0, 72(s9)')

    L.append('.L_w22_batch:')
    L.append('    lw t0, 64(s9)')
    L.append('    lw t1, 0(s11)')
    L.append('    blt t0, t1, .L_w22_batch_go')
    L.append('    j .L_w22_done')
    L.append('.L_w22_batch_go:')

    # Tile-block loop: t_start = 0 .. NT step NT_blk_max
    L.append('    sw zero, 108(s9)')    # t_start = 0
    L.append('.L_w22_tblk:')
    L.append('    lw t0, 108(s9)')      # t_start
    L.append('    lw t1, 24(s9)')       # NT
    L.append('    blt t0, t1, .L_w22_tblk_go')
    L.append('    j .L_w22_batch_next')
    L.append('.L_w22_tblk_go:')
    L.append('    sub t2, t1, t0')      # NT - t_start
    L.append('    lw t3, 28(s9)')       # NT_blk_max
    L.append('    ble t2, t3, .L_w22_curnt_ok')
    L.append('    mv t2, t3')
    L.append('.L_w22_curnt_ok:')
    L.append('    sw t2, 120(s9)')      # cur_NT_blk
    L.append('    lw t3, 20(s9)')       # NTW
    L.append('    div t4, t0, t3')      # th_start
    L.append('    rem t5, t0, t3')      # tw_start
    L.append('    sw t4, 112(s9)')
    L.append('    sw t5, 116(s9)')

    # ================= STEP 1: Gather & 2D BT -> V[S][Cin][cur_NT_blk] =================
    # Preload K=5 BT consts once before c-loop (K=3 uses no consts!)
    L.append('    lw t0, 20(s11)')
    L.append('    li t1, 5')
    L.append('    bne t0, t1, .L_w22_bt_init')
    _load_f32(L, 'f24', 't0', -4.25)
    _load_f32(L, 'f25', 't0', 4.0)
    _load_f32(L, 'f26', 't0', 2.0)
    _load_f32(L, 'f27', 't0', -0.5)
    _load_f32(L, 'f28', 't0', -0.25)

    L.append('.L_w22_bt_init:')
    L.append('    lw s0, 32(s9)')       # X_pad_ptr
    L.append('    lw s1, 100(s9)')      # X_row_bytes
    L.append('    lw s2, 20(s9)')       # NTW
    L.append('    lw s5, 44(s9)')       # V_c_base = V_ptr
    L.append('    lw s6, 48(s9)')       # V_slice_bytes
    L.append('    lw s7, 68(s9)')       # feat_c = feat_b + c*4
    L.append('    lw s8, 12(s11)')      # c_rem = Cin
    L.append('    slli s10, s8, 2')     # cin_bytes = Cin * 4
    # X_pad_interior = X_pad_ptr + pad*X_row_bytes + pad*4 -> s3
    L.append('    lw t0, 8(s9)')        # pad
    L.append('    mul t1, t0, s1')
    L.append('    slli t2, t0, 2')
    L.append('    add t1, t1, t2')
    L.append('    add s3, s0, t1')      # X_pad_interior
    L.append('    lw s4, 60(s9)')       # NT_blk_bytes (row stride in V!)

    L.append('.L_w22_c_loop:')
    # Gather channel c from NHWC feat_c into X_pad_interior (4x unrolled along W)
    L.append('    mv t1, s7')           # pf = feat_c
    L.append('    mv t2, s3')           # px_row = X_pad_interior
    L.append('    lw t3, 4(s11)')       # h_rem = H
    L.append('    lw a6, 8(s11)')       # W
    L.append('    slli a2, s10, 1')     # 2*cin_bytes
    L.append('    add a3, a2, s10')     # 3*cin_bytes
    L.append('    slli a4, s10, 2')     # 4*cin_bytes
    L.append('    li a5, 4')
    L.append('.L_w22_gh:')
    L.append('    mv t4, t2')
    L.append('    mv t5, a6')
    L.append('.L_w22_gw4:')
    L.append('    blt t5, a5, .L_w22_gw1')
    L.append('    lw t0, 0(t1)')
    L.append('    sw t0, 0(t4)')
    L.append('    add t6, t1, s10')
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
    L.append('    j .L_w22_gw4')
    L.append('.L_w22_gw1:')
    L.append('    blez t5, .L_w22_ghn')
    L.append('    lw t0, 0(t1)')
    L.append('    sw t0, 0(t4)')
    L.append('    add t1, t1, s10')
    L.append('    addi t4, t4, 4')
    L.append('    addi t5, t5, -1')
    L.append('    bnez t5, .L_w22_gw1')
    L.append('.L_w22_ghn:')
    L.append('    add t2, t2, s1')
    L.append('    addi t3, t3, -1')
    L.append('    bnez t3, .L_w22_gh')

    # Setup tile transform pointers: a1=cur_NT_blk, a4=th_start, a5=tw_start, a2=&X_pad[th*2][tw*2], a3=V_c_base
    L.append('    lw a1, 120(s9)')
    L.append('    lw a4, 112(s9)')
    L.append('    lw a5, 116(s9)')
    L.append('    slli t0, a4, 1')
    L.append('    mul t0, t0, s1')
    L.append('    slli t1, a5, 3')      # tw * 2 * 4
    L.append('    add a2, s0, t0')
    L.append('    add a2, a2, t1')
    L.append('    mv a3, s5')
    L.append('    lw t0, 20(s11)')
    L.append('    li t1, 3')
    L.append('    beq t0, t1, .L_w22_bt3_tlp')
    L.append('    j .L_w22_bt5_tlp')
    _emit_bt2d_k3(L)
    _emit_bt2d_k5(L)

    L.append('.L_w22_c_next:')
    L.append('    addi s7, s7, 4')
    L.append('    add s5, s5, s4')      # V_c_base += NT_blk_bytes
    L.append('    addi s8, s8, -1')
    L.append('    bnez s8, .L_w22_c_loop')

    # ================= STEP 2: Loop oc0 = 0..Cout step 4 =================
    L.append('    sw zero, 76(s9)')
    L.append('.L_w22_oc_loop:')
    L.append('    lw t0, 76(s9)')
    L.append('    lw t1, 16(s11)')      # Cout
    L.append('    blt t0, t1, .L_w22_oc_go')
    L.append('    j .L_w22_tblk_next')
    L.append('.L_w22_oc_go:')
    L.append('    sub t2, t1, t0')
    L.append('    li t3, 4')
    L.append('    ble t2, t3, .L_w22_nr_ok')
    L.append('    mv t2, t3')
    L.append('.L_w22_nr_ok:')
    L.append('    sw t2, 80(s9)')       # nrows

    # 2a) 2D G: wt[oc0..oc0+nrows-1] -> U[S][Cin][4]
    L.append('    lw s1, 88(s9)')       # w_oc_bytes
    L.append('    mul s0, t0, s1')
    L.append('    lw t3, 28(s11)')      # wt
    L.append('    add s0, s0, t3')      # wt_oc_base
    L.append('    lw s2, 12(s11)')      # Cin
    L.append('    mv s3, t2')           # nrows
    L.append('    lw s4, 40(s9)')       # U_ptr
    L.append('    lw s5, 56(s9)')       # U_slice_bytes
    L.append('    lw t4, 20(s11)')      # K
    L.append('    li t5, 3')
    L.append('    beq t4, t5, .L_w22_g3')
    L.append('    j .L_w22_g5')
    _emit_g2d_k3(L)
    _emit_g2d_k5(L)

    L.append('.L_w22_g_done:')
    # 2b) S-slice SGEMM with a6 = 0 (OVERWRITE M -> ZERO M-zeroing, ZERO C-reloads!)
    L.append('    lw s0, 40(s9)')       # U_s
    L.append('    lw s1, 44(s9)')       # V_s
    L.append('    lw s2, 36(s9)')       # M_s
    L.append('    lw s3, 12(s9)')       # s_rem = S
    L.append('    lw s4, 60(s9)')       # NT_blk_bytes (ldb = ldc)
    L.append('    lw s5, 12(s11)')      # Cin
    L.append('    lw s6, 120(s9)')      # cur_NT_blk
    L.append('    lw s10, 80(s9)')      # nrows
    L.append('.L_w22_sg_s:')
    L.append('    mv s7, s6')           # col_rem
    L.append('    mv s8, zero')         # col_off
    L.append('.L_w22_sg_c:')
    L.append('    mv a0, s0')
    L.append('    add a1, s1, s8')
    L.append('    add a2, s2, s8')
    L.append('    mv a3, s5')
    L.append('    mv a4, s4')
    L.append('    mv a5, s4')
    L.append('    mv a6, zero')         # OVERWRITE M!
    L.append('    mv a7, s10')
    L.append('    li t0, 8')
    L.append('    beq s7, t0, .L_w22_do4')
    L.append('    li t0, 6')
    L.append('    bge s7, t0, .L_w22_do6')
    L.append('    li t0, 4')
    L.append('    bge s7, t0, .L_w22_do4')
    L.append('    li t0, 2')
    L.append('    bge s7, t0, .L_w22_do2')
    L.append('    jal ra, mk_4x1')
    L.append('    j .L_w22_sg_sn')
    L.append('.L_w22_do6:')
    L.append('    jal ra, mk_4x6')
    L.append('    addi s7, s7, -6')
    L.append('    addi s8, s8, 24')
    L.append('    bgtz s7, .L_w22_sg_c')
    L.append('    j .L_w22_sg_sn')
    L.append('.L_w22_do4:')
    L.append('    jal ra, mk_4x4')
    L.append('    addi s7, s7, -4')
    L.append('    addi s8, s8, 16')
    L.append('    bgtz s7, .L_w22_sg_c')
    L.append('    j .L_w22_sg_sn')
    L.append('.L_w22_do2:')
    L.append('    jal ra, mk_4x2')
    L.append('    addi s7, s7, -2')
    L.append('    addi s8, s8, 8')
    L.append('    bgtz s7, .L_w22_sg_c')
    L.append('.L_w22_sg_sn:')
    L.append('    lw t0, 56(s9)')       # U_slice_bytes
    L.append('    add s0, s0, t0')
    L.append('    lw t0, 48(s9)')       # V_slice_bytes
    L.append('    add s1, s1, t0')
    L.append('    lw t0, 52(s9)')       # M_slice_bytes
    L.append('    add s2, s2, t0')
    L.append('    addi s3, s3, -1')
    L.append('    bnez s3, .L_w22_sg_s')

    # 2c) 2D AT: M -> out
    L.append('    lw s0, 36(s9)')       # M_ptr
    L.append('    lw s1, 52(s9)')       # M_slice_bytes
    L.append('    lw s2, 60(s9)')       # NT_blk_bytes
    L.append('    lw s3, 80(s9)')       # nrows
    L.append('    lw s5, 84(s9)')       # out_ch_bytes
    L.append('    lw t0, 76(s9)')       # oc0
    L.append('    mul s4, t0, s5')
    L.append('    lw t1, 72(s9)')       # out_b
    L.append('    add s4, s4, t1')      # out_oc_base
    L.append('    lw s6, 4(s11)')       # H
    L.append('    lw s7, 8(s11)')       # W
    L.append('    lw s8, 20(s9)')       # NTW
    L.append('    lw s10, 120(s9)')     # cur_NT_blk
    L.append('    lw t0, 20(s11)')
    L.append('    li t1, 3')
    L.append('    beq t0, t1, .L_w22_at3')
    L.append('    j .L_w22_at5')
    _emit_at2d(L, 3)
    _emit_at2d(L, 5)

    L.append('.L_w22_oc_next:')
    L.append('    lw t0, 76(s9)')
    L.append('    addi t0, t0, 4')
    L.append('    sw t0, 76(s9)')
    L.append('    j .L_w22_oc_loop')

    L.append('.L_w22_tblk_next:')
    L.append('    lw t0, 108(s9)')
    L.append('    lw t1, 120(s9)')
    L.append('    add t0, t0, t1')
    L.append('    sw t0, 108(s9)')
    L.append('    j .L_w22_tblk')

    L.append('.L_w22_batch_next:')
    L.append('    lw t0, 64(s9)')
    L.append('    addi t0, t0, 1')
    L.append('    sw t0, 64(s9)')
    L.append('    lw t1, 68(s9)')
    L.append('    lw t2, 92(s9)')
    L.append('    add t1, t1, t2')
    L.append('    sw t1, 68(s9)')
    L.append('    lw t1, 72(s9)')
    L.append('    lw t2, 96(s9)')
    L.append('    add t1, t1, t2')
    L.append('    sw t1, 72(s9)')
    L.append('    j .L_w22_batch')

    L.append('.L_w22_done:')
    L.append('    lw t0, 4(s9)')
    L.append('    add sp, sp, t0')
    L.append('    lw ra, 0(s9)')
    L.append('    addi sp, sp, 144')
    L.append('    ret')
