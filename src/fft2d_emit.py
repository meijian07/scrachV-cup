#!/usr/bin/env python3
"""Pruned, Cache-Optimal Single-Tile 2D Real FFT Conv2D Engine for RV32IMF (`src/fft2d_emit.py`).

Supports separable transform sizes Nh, Nw in {8, 10, 12, 16} (covering all H+K-1 <= 16, W+K-1 <= 16):
  - N=8:  Radix-4x2 (1 const: sqrt(2)/2)
  - N=10: Good-Thomas PFA 2x5 (4 consts: c1, c2, s1, s2; ZERO inter-stage twiddles!)
  - N=12: Good-Thomas PFA 3x4 (2 consts: 0.5, sqrt(3)/2; ZERO inter-stage twiddles!)
  - N=16: Radix-4x4 (3 consts: sqrt(2)/2, cos(pi/8), sin(pi/8))

Key performance features:
  1. Pruned K=3 and K=5 filter 1D FFTs (`rfft{N}_k{3,5}` and `cfft{N}_k{3,5}`): exploits zero inputs
     and PFA symmetries (e.g., 5->10 RFFT in 28 FP ops, 5->12 RFFT in 26 FP ops, 3->10/12 in 16 FP ops!).
  2. Conjugate-correlation identity: GEMM accumulates conj(M) = sum_c conj(V) * U, so 2D IFFT reuses
     the EXACT SAME forward `cfft{Nh}` on columns + `h2r{N}` on ONLY the H needed output rows!
  3. Streaming 4-oc `U_blk` (`CB_u <= 4`, <= 9.2KB for 12x12) + 4-oc `M_blk` (<= 2.3KB for batch=1):
     keeps V + U_blk + M_blk <= 30KB in L1 D$ -> eliminates U buffer bloat and halves D$ misses!
  4. Specialized 4-oc x 2-freq complex GEMV (`fft_cgemm_b1`, 1.64 insts/FMA, zero tail since n_cplx
     is ALWAYS even!) + 4-oc x 2-batch CGEMM (`fft_cgemm_gen`, 1.44 insts/FMA).
  5. Strict 4-byte RV32IMF (.option norvc, no .balign, ZERO .data loads in inner kernels).
"""
import math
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
# 1. N = 8 1D KERNELS (f24 = sqrt(2)/2)
#    All 1D RFFT ABI: a0=src (N floats, or K floats for _k3/_k5), a1=dst (N floats packed:
#      dst[0]=X0(real), dst[1]=X_{N/2}(real), dst[2..N-1] = (X_1r, X_1i, ..., X_{N/2-1}r, X_{N/2-1}i)!)
#    All 1D CFFT ABI: a0=src_re/im (N pairs, stride a2 bytes between pairs!), a1=dst (N pairs, stride a3 bytes!)
#      Wait: even simpler & faster for our 2D transforms:
#      - RFFT / RFFT_k3 / RFFT_k5: a0=src (stride 4B), a1=dst (stride 4B, packed [X0, X_{N/2}, X1r, X1i, ...])
#      - CFFT / CFFT_k3 / CFFT_k5: a0=src (stride a2 bytes between elements, re at +0, im at +4),
#                                  a1=dst (stride a3 bytes between elements, re at +0, im at +4)
#      - H2R (Hermitian-to-real forward DFT, unscaled):
#                                  a0=src (packed [X0, X_{N/2}, X1r, X1i, ...], stride 4B),
#                                  a1=dst (N real floats, stride 4B)
#    Clobbers: f0..f23, t0..t6 (NEVER touches f24..f27 or s0..s11!)
# =============================================================================
def _emit_n8_kernels(L):
    L.append('fft8_load_consts:')
    emit_fconst(L, 'f24', math.sqrt(0.5))
    L.append('    ret')

    # --- rfft8: 8 real -> packed [X0, X4, X1r, X1i, X2r, X2i, X3r, X3i] ---
    L.append('rfft8:')
    for i in range(8):
        L.append(f'    flw f{i}, {i*4}(a0)')
    # Even (0,2,4,6) -> 4-pt real DFT: e0=(x0+x4)+(x2+x6), e2=(x0+x4)-(x2+x6), e1=(x0-x4, -(x2-x6))
    L.append('    fadd.s f8, f0, f4')      # a04
    L.append('    fsub.s f9, f0, f4')      # d04
    L.append('    fadd.s f10, f2, f6')     # a26
    L.append('    fsub.s f11, f2, f6')     # d26
    L.append('    fadd.s f12, f8, f10')    # e0
    L.append('    fsub.s f13, f8, f10')    # e2
    # Odd (1,3,5,7) -> 4-pt real DFT: o0=(x1+x5)+(x3+x7), o2=(x1+x5)-(x3+x7), o1=(x1-x5, -(x3-x7))
    L.append('    fadd.s f14, f1, f5')     # a15
    L.append('    fsub.s f15, f1, f5')     # d15
    L.append('    fadd.s f16, f3, f7')     # a37
    L.append('    fsub.s f17, f3, f7')     # d37
    L.append('    fadd.s f18, f14, f16')   # o0
    L.append('    fsub.s f19, f14, f16')   # o2
    # Combine:
    # X0 = e0 + o0, X4 = e0 - o0
    L.append('    fadd.s f0, f12, f18')
    L.append('    fsub.s f1, f12, f18')
    L.append('    fsw f0, 0(a1)')          # X0
    L.append('    fsw f1, 4(a1)')          # X4
    # X2 = e2 - i*o2 = (e2, -o2)
    L.append('    fneg.s f19, f19')
    L.append('    fsw f13, 16(a1)')        # X2r
    L.append('    fsw f19, 20(a1)')        # X2i
    # W8^1 * o1 = c*(1-i)*(d15 - i*d37) = c*((d15 - d37) - i*(d15 + d37))
    # X1 = e1 + W8^1*o1 = (d04 + c*(d15-d37), -d26 - c*(d15+d37))
    # X3 = conj(e1 - W8^1*o1) = (d04 - c*(d15-d37), d26 - c*(d15+d37))
    L.append('    fsub.s f20, f15, f17')   # d15 - d37
    L.append('    fadd.s f21, f15, f17')   # d15 + d37
    L.append('    fmul.s f20, f24, f20')   # u = c*(d15-d37)
    L.append('    fmul.s f21, f24, f21')   # v = c*(d15+d37)
    L.append('    fadd.s f2, f9, f20')     # X1r
    L.append('    fsub.s f4, f9, f20')     # X3r
    L.append('    fneg.s f22, f11')        # -d26
    L.append('    fsub.s f3, f22, f21')    # X1i = -d26 - v
    L.append('    fsub.s f5, f11, f21')    # X3i = d26 - v
    L.append('    fsw f2, 8(a1)')
    L.append('    fsw f3, 12(a1)')
    L.append('    fsw f4, 24(a1)')
    L.append('    fsw f5, 28(a1)')
    L.append('    ret')

    # --- rfft8_k3: 3 real -> packed 8 (8 FP ops!) ---
    L.append('rfft8_k3:')
    L.append('    flw f0, 0(a0)')
    L.append('    flw f1, 4(a0)')
    L.append('    flw f2, 8(a0)')
    L.append('    fadd.s f3, f0, f2')      # x0 + x2
    L.append('    fsub.s f4, f0, f2')      # x0 - x2 = X2r
    L.append('    fadd.s f5, f3, f1')      # X0
    L.append('    fsub.s f6, f3, f1')      # X4
    L.append('    fneg.s f7, f1')          # -x1 = X2i
    L.append('    fmul.s f8, f24, f1')     # c*x1
    L.append('    fadd.s f9, f0, f8')      # X1r = x0 + c*x1
    L.append('    fsub.s f10, f0, f8')     # X3r = x0 - c*x1
    L.append('    fneg.s f11, f8')         # -c*x1
    L.append('    fsub.s f12, f11, f2')    # X1i = -c*x1 - x2
    L.append('    fadd.s f13, f11, f2')    # X3i = -c*x1 + x2
    L.append('    fsw f5, 0(a1)')
    L.append('    fsw f6, 4(a1)')
    L.append('    fsw f9, 8(a1)')
    L.append('    fsw f12, 12(a1)')
    L.append('    fsw f4, 16(a1)')
    L.append('    fsw f7, 20(a1)')
    L.append('    fsw f10, 24(a1)')
    L.append('    fsw f13, 28(a1)')
    L.append('    ret')

    # --- rfft8_k5: 5 real -> packed 8 ---
    L.append('rfft8_k5:')
    for i in range(5):
        L.append(f'    flw f{i}, {i*4}(a0)')
    L.append('    fadd.s f8, f0, f4')      # a04
    L.append('    fsub.s f9, f0, f4')      # d04
    L.append('    fadd.s f12, f8, f2')     # e0
    L.append('    fsub.s f13, f8, f2')     # e2
    L.append('    fadd.s f18, f1, f3')     # o0
    L.append('    fsub.s f19, f1, f3')     # o2 = d13
    L.append('    fadd.s f5, f12, f18')    # X0
    L.append('    fsub.s f6, f12, f18')    # X4
    L.append('    fneg.s f7, f19')         # X2i = -o2
    L.append('    fmul.s f20, f24, f19')   # c*(x1-x3)
    L.append('    fmul.s f21, f24, f18')   # c*(x1+x3)
    L.append('    fadd.s f10, f9, f20')    # X1r
    L.append('    fsub.s f11, f9, f20')    # X3r
    L.append('    fneg.s f14, f2')         # -x2
    L.append('    fsub.s f15, f14, f21')   # X1i = -x2 - c*(x1+x3)
    L.append('    fsub.s f16, f2, f21')    # X3i = x2 - c*(x1+x3)
    L.append('    fsw f5, 0(a1)')
    L.append('    fsw f6, 4(a1)')
    L.append('    fsw f10, 8(a1)')
    L.append('    fsw f15, 12(a1)')
    L.append('    fsw f13, 16(a1)')
    L.append('    fsw f7, 20(a1)')
    L.append('    fsw f11, 24(a1)')
    L.append('    fsw f16, 28(a1)')
    L.append('    ret')

    # --- h2r8: Hermitian packed [X0, X4, X1r, X1i, X2r, X2i, X3r, X3i] -> 8 real (forward DFT!) ---
    # Notice: for Hermitian input Z[8-k]=conj(Z[k]):
    #   Sum Z[k] e^{-i2pi kn/8} = Z0 + (-1)^n Z4 + 2 Re(Z1 e^{-i pi n/4} + Z2 (-i)^n + Z3 e^{-i 3pi n/4})
    #   Let a0 = Z0 + Z4, d0 = Z0 - Z4, t2r = 2*Z2r, t2i = 2*Z2i
    #   p1r = Z1r + Z3r, m1r = Z1r - Z3r, p1i = Z1i + Z3i, m1i = Z1i - Z3i
    #   For even n (0,2,4,6):
    #     e_s = a0 + t2r, e_d = a0 - t2r
    #     y0 = e_s + 2*p1r, y4 = e_s - 2*p1r
    #     y2 = e_d + 2*m1i, y6 = e_d - 2*m1i
    #   Wait: check n=2: e^{-i pi/2} = -i -> Re((Z1r+iZ1i)(-i)) = Z1i; Z3: e^{-i 3pi/2}=+i -> Re((Z3r+iZ3i)(+i)) = -Z3i!
    #     Z2: (-i)^2 = -1 -> -Z2r. So y2 = (Z0+Z4 - 2*Z2r) + 2*(Z1i - Z3i)!! EXACT!
    #   For odd n (1,3,5,7):
    #     Z2: n=1:(-i)-> +2*Z2i; n=3:(+i)-> -2*Z2i; n=5:(-i)-> +2*Z2i; n=7:(+i)-> -2*Z2i!
    #     n=1: Z1*c*(1-i) + Z3*c*(-1-i) -> Re = c*(Z1r+Z1i - Z3r+Z3i) = c*(m1r + p1i)
    #     n=3: Z1*c*(-1-i) + Z3*c*(1-i) -> Re = c*(-Z1r+Z1i + Z3r+Z3i) = c*(-m1r + p1i)
    #     Let u = 2*c*m1r = sqrt(2)*m1r, v = 2*c*p1i = sqrt(2)*p1i (using 2*c = c+c -> or mul by c then add!)
    #     o_p = d0 + t2i, o_m = d0 - t2i
    #     y1 = o_p + (u + v), y5 = o_p - (u + v)
    #     y3 = o_m + (-u + v), y7 = o_m - (-u + v)
    L.append('h2r8:')
    for i in range(8):
        L.append(f'    flw f{i}, {i*4}(a0)')
    # f0=Z0, f1=Z4, f2=Z1r, f3=Z1i, f4=Z2r, f5=Z2i, f6=Z3r, f7=Z3i
    L.append('    fadd.s f8, f0, f1')      # a0
    L.append('    fsub.s f9, f0, f1')      # d0
    L.append('    fadd.s f10, f4, f4')     # 2*Z2r
    L.append('    fadd.s f11, f5, f5')     # 2*Z2i
    L.append('    fadd.s f12, f8, f10')    # e_s
    L.append('    fsub.s f13, f8, f10')    # e_d
    L.append('    fadd.s f14, f9, f11')    # o_p
    L.append('    fsub.s f15, f9, f11')    # o_m
    L.append('    fadd.s f16, f2, f6')     # p1r
    L.append('    fsub.s f17, f2, f6')     # m1r
    L.append('    fadd.s f18, f3, f7')     # p1i
    L.append('    fsub.s f19, f3, f7')     # m1i
    L.append('    fadd.s f16, f16, f16')   # 2*p1r
    L.append('    fadd.s f19, f19, f19')   # 2*m1i
    L.append('    fadd.s f0, f12, f16')    # y0
    L.append('    fsub.s f4, f12, f16')    # y4
    L.append('    fadd.s f2, f13, f19')    # y2
    L.append('    fsub.s f6, f13, f19')    # y6
    L.append('    fadd.s f20, f17, f18')   # m1r + p1i
    L.append('    fsub.s f21, f18, f17')   # p1i - m1r
    L.append('    fadd.s f20, f20, f20')
    L.append('    fadd.s f21, f21, f21')
    L.append('    fmul.s f20, f24, f20')   # u + v
    L.append('    fmul.s f21, f24, f21')   # v - u
    L.append('    fadd.s f1, f14, f20')    # y1
    L.append('    fsub.s f5, f14, f20')    # y5
    L.append('    fadd.s f3, f15, f21')    # y3
    L.append('    fsub.s f7, f15, f21')    # y7
    for i in range(8):
        L.append(f'    fsw f{i}, {i*4}(a1)')
    L.append('    ret')

    # --- cfft8: 8 complex (stride a2) -> 8 complex (stride a3) ---
    # Fits 100% in f0..f15 (8 complex pairs)!
    L.append('cfft8:')
    L.append('    mv t0, a0')
    for i in range(8):
        L.append(f'    flw f{2*i}, 0(t0)')
        L.append(f'    flw f{2*i+1}, 4(t0)')
        if i < 7:
            L.append('    add t0, t0, a2')
    # Stage 1: radix-2 (0,4),(2,6),(1,5),(3,7) -> wait: do two 4-pt CFFTs (even: 0,2,4,6; odd: 1,3,5,7)!
    def _c4_in_regs(L, r0, r1, r2, r3, t_start=16):
        # 4-pt CFFT on (r0,r1,r2,r3) where each r is base reg index (re=r, im=r+1), in-place!
        # Uses 8 scratch regs t_start..t_start+7 (f16..f23)!
        a0r, a0i, a1r, a1i, a2r, a2i, a3r, a3i = [t_start + k for k in range(8)]
        L.append(f'    fadd.s f{a0r}, f{r0}, f{r2}')      # (0+2)r
        L.append(f'    fadd.s f{a0i}, f{r0+1}, f{r2+1}')  # (0+2)i
        L.append(f'    fsub.s f{a2r}, f{r0}, f{r2}')      # (0-2)r
        L.append(f'    fsub.s f{a2i}, f{r0+1}, f{r2+1}')  # (0-2)i
        L.append(f'    fadd.s f{a1r}, f{r1}, f{r3}')      # (1+3)r
        L.append(f'    fadd.s f{a1i}, f{r1+1}, f{r3+1}')  # (1+3)i
        L.append(f'    fsub.s f{a3r}, f{r1}, f{r3}')      # (1-3)r
        L.append(f'    fsub.s f{a3i}, f{r1+1}, f{r3+1}')  # (1-3)i
        # y0 = (0+2) + (1+3), y2 = (0+2) - (1+3)
        L.append(f'    fadd.s f{r0}, f{a0r}, f{a1r}')
        L.append(f'    fadd.s f{r0+1}, f{a0i}, f{a1i}')
        L.append(f'    fsub.s f{r2}, f{a0r}, f{a1r}')
        L.append(f'    fsub.s f{r2+1}, f{a0i}, f{a1i}')
        # y1 = (0-2) - i*(1-3) = ((0-2)r + (1-3)i, (0-2)i - (1-3)r)
        # y3 = (0-2) + i*(1-3) = ((0-2)r - (1-3)i, (0-2)i + (1-3)r)
        L.append(f'    fadd.s f{r1}, f{a2r}, f{a3i}')
        L.append(f'    fsub.s f{r1+1}, f{a2i}, f{a3r}')
        L.append(f'    fsub.s f{r3}, f{a2r}, f{a3i}')
        L.append(f'    fadd.s f{r3+1}, f{a2i}, f{a3r}')

    _c4_in_regs(L, 0, 4, 8, 12)   # E0=f0, E1=f4, E2=f8, E3=f12
    _c4_in_regs(L, 2, 6, 10, 14)  # O0=f2, O1=f6, O2=f10, O3=f14
    # Combine E[k] +- W8^k * O[k]:
    # k=0: W=1 -> X0=E0+O0, X4=E0-O0
    L.append('    fadd.s f16, f0, f2'); L.append('    fadd.s f17, f1, f3')
    L.append('    fsub.s f2, f0, f2');  L.append('    fsub.s f3, f1, f3')
    L.append('    fmv.s f0, f16');      L.append('    fmv.s f1, f17')
    # k=1: W=c*(1-i) -> t = c*((O1r+O1i) + i*(O1i-O1r))
    L.append('    fadd.s f16, f6, f7'); L.append('    fsub.s f17, f7, f6')
    L.append('    fmul.s f16, f24, f16'); L.append('    fmul.s f17, f24, f17')
    L.append('    fadd.s f18, f4, f16'); L.append('    fadd.s f19, f5, f17')
    L.append('    fsub.s f6, f4, f16');  L.append('    fsub.s f7, f5, f17')
    L.append('    fmv.s f4, f18');       L.append('    fmv.s f5, f19')
    # k=2: W=-i -> t = (O2i, -O2r) -> X2=(E2r+O2i, E2i-O2r), X6=(E2r-O2i, E2i+O2r)
    L.append('    fadd.s f16, f8, f11'); L.append('    fsub.s f17, f9, f10')
    L.append('    fsub.s f18, f8, f11'); L.append('    fadd.s f19, f9, f10')
    L.append('    fmv.s f8, f16');       L.append('    fmv.s f9, f17')
    L.append('    fmv.s f10, f18');      L.append('    fmv.s f11, f19')
    # k=3: W=c*(-1-i) -> t = c*((O3i-O3r) + i*(-O3r-O3i))
    L.append('    fsub.s f16, f15, f14'); L.append('    fadd.s f17, f14, f15')
    L.append('    fneg.s f17, f17')
    L.append('    fmul.s f16, f24, f16'); L.append('    fmul.s f17, f24, f17')
    L.append('    fadd.s f18, f12, f16'); L.append('    fadd.s f19, f13, f17')
    L.append('    fsub.s f14, f12, f16'); L.append('    fsub.s f15, f13, f17')
    L.append('    fmv.s f12, f18');       L.append('    fmv.s f13, f19')
    # Outputs now in: X0=f0, X1=f4, X2=f8, X3=f12, X4=f2, X5=f6, X6=f10, X7=f14
    L.append('    mv t0, a1')
    for idx, r in enumerate([0, 4, 8, 12, 2, 6, 10, 14]):
        L.append(f'    fsw f{r}, 0(t0)')
        L.append(f'    fsw f{r+1}, 4(t0)')
        if idx < 7:
            L.append('    add t0, t0, a3')
    L.append('    ret')

    # --- cfft8_k3: 3 complex (stride a2) -> 8 complex (stride a3) ---
    L.append('cfft8_k3:')
    L.append('    mv t0, a0')
    L.append('    flw f0, 0(t0)'); L.append('    flw f1, 4(t0)')
    L.append('    add t0, t0, a2')
    L.append('    flw f2, 0(t0)'); L.append('    flw f3, 4(t0)')
    L.append('    add t0, t0, a2')
    L.append('    flw f4, 0(t0)'); L.append('    flw f5, 4(t0)')
    # E0=x0+x2, E1=(x0r+x2i? No, x2 is idx 1 of even=[x0,x2,0,0]! So E=[x0+x2, x0-i*x2, x0-x2, x0+i*x2])
    # O=[x1, x1, x1, x1]!
    # W8^0*x1 = x1
    # W8^1*x1 = c*((x1r+x1i) + i*(x1i-x1r))
    # W8^2*x1 = (x1i, -x1r)
    # W8^3*x1 = c*((x1i-x1r) - i*(x1r+x1i))
    L.append('    fadd.s f6, f0, f4'); L.append('    fadd.s f7, f1, f5')    # E0 = x0+x2
    L.append('    fsub.s f8, f0, f4'); L.append('    fsub.s f9, f1, f5')    # E2 = x0-x2
    L.append('    fadd.s f10, f0, f5'); L.append('    fsub.s f11, f1, f4')  # E1 = x0 - i*x2
    L.append('    fsub.s f12, f0, f5'); L.append('    fadd.s f13, f1, f4')  # E3 = x0 + i*x2
    L.append('    fadd.s f14, f2, f3'); L.append('    fsub.s f15, f3, f2')  # x1r+x1i, x1i-x1r
    L.append('    fmul.s f14, f24, f14'); L.append('    fmul.s f15, f24, f15') # p, q (W1=(p,q), W3=(q,-p))
    L.append('    mv t0, a1')
    # X0 = E0 + x1
    L.append('    fadd.s f16, f6, f2'); L.append('    fadd.s f17, f7, f3')
    L.append('    fsw f16, 0(t0)'); L.append('    fsw f17, 4(t0)'); L.append('    add t0, t0, a3')
    # X1 = E1 + (p, q)
    L.append('    fadd.s f16, f10, f14'); L.append('    fadd.s f17, f11, f15')
    L.append('    fsw f16, 0(t0)'); L.append('    fsw f17, 4(t0)'); L.append('    add t0, t0, a3')
    # X2 = E2 + (x1i, -x1r)
    L.append('    fadd.s f16, f8, f3'); L.append('    fsub.s f17, f9, f2')
    L.append('    fsw f16, 0(t0)'); L.append('    fsw f17, 4(t0)'); L.append('    add t0, t0, a3')
    # X3 = E3 + (q, -p)
    L.append('    fadd.s f16, f12, f15'); L.append('    fsub.s f17, f13, f14')
    L.append('    fsw f16, 0(t0)'); L.append('    fsw f17, 4(t0)'); L.append('    add t0, t0, a3')
    # X4 = E0 - x1
    L.append('    fsub.s f16, f6, f2'); L.append('    fsub.s f17, f7, f3')
    L.append('    fsw f16, 0(t0)'); L.append('    fsw f17, 4(t0)'); L.append('    add t0, t0, a3')
    # X5 = E1 - (p, q)
    L.append('    fsub.s f16, f10, f14'); L.append('    fsub.s f17, f11, f15')
    L.append('    fsw f16, 0(t0)'); L.append('    fsw f17, 4(t0)'); L.append('    add t0, t0, a3')
    # X6 = E2 - (x1i, -x1r)
    L.append('    fsub.s f16, f8, f3'); L.append('    fadd.s f17, f9, f2')
    L.append('    fsw f16, 0(t0)'); L.append('    fsw f17, 4(t0)'); L.append('    add t0, t0, a3')
    # X7 = E3 - (q, -p)
    L.append('    fsub.s f16, f12, f15'); L.append('    fadd.s f17, f13, f14')
    L.append('    fsw f16, 0(t0)'); L.append('    fsw f17, 4(t0)')
    L.append('    ret')

    # --- cfft8_k5: 5 complex (stride a2) -> 8 complex (stride a3) ---
    L.append('cfft8_k5:')
    L.append('    mv t0, a0')
    for i in range(5):
        L.append(f'    flw f{2*i}, 0(t0)'); L.append(f'    flw f{2*i+1}, 4(t0)')
        if i < 4:
            L.append('    add t0, t0, a2')
    # Even=[x0, x2, x4, 0]: a04=x0+x4, d04=x0-x4 -> E0=a04+x2, E2=a04-x2, E1=d04-i*x2, E3=d04+i*x2
    # Odd=[x1, x3, 0, 0]: O0=x1+x3, O2=x1-x3, O1=x1-i*x3, O3=x1+i*x3
    L.append('    fadd.s f10, f0, f8'); L.append('    fadd.s f11, f1, f9')   # a04
    L.append('    fsub.s f12, f0, f8'); L.append('    fsub.s f13, f1, f9')   # d04
    L.append('    fadd.s f0, f10, f4'); L.append('    fadd.s f1, f11, f5')   # E0
    L.append('    fsub.s f8, f10, f4'); L.append('    fsub.s f9, f11, f5')   # E2
    L.append('    fadd.s f10, f12, f5'); L.append('    fsub.s f11, f13, f4') # E1
    L.append('    fsub.s f12, f12, f5'); L.append('    fadd.s f13, f13, f4') # E3
    # Odd: x1=(f2,f3), x3=(f6,f7)
    L.append('    fadd.s f4, f2, f6'); L.append('    fadd.s f5, f3, f7')     # O0
    L.append('    fsub.s f14, f2, f6'); L.append('    fsub.s f15, f3, f7')   # O2
    L.append('    fadd.s f16, f2, f7'); L.append('    fsub.s f17, f3, f6')   # O1
    L.append('    fsub.s f18, f2, f7'); L.append('    fadd.s f19, f3, f6')   # O3
    # W1*O1 -> (f20, f21), W3*O3 -> (f22, f23)
    L.append('    fadd.s f20, f16, f17'); L.append('    fsub.s f21, f17, f16')
    L.append('    fmul.s f20, f24, f20'); L.append('    fmul.s f21, f24, f21')
    L.append('    fsub.s f22, f19, f18'); L.append('    fadd.s f23, f18, f19')
    L.append('    fneg.s f23, f23')
    L.append('    fmul.s f22, f24, f22'); L.append('    fmul.s f23, f24, f23')
    L.append('    mv t0, a1')
    # X0=E0+O0, X1=E1+W1*O1, X2=E2+(O2i,-O2r), X3=E3+W3*O3, X4=E0-O0, X5=E1-W1*O1, X6=E2-(O2i,-O2r), X7=E3-W3*O3
    L.append('    fadd.s f2, f0, f4'); L.append('    fadd.s f3, f1, f5')
    L.append('    fsw f2, 0(t0)'); L.append('    fsw f3, 4(t0)'); L.append('    add t0, t0, a3')
    L.append('    fadd.s f2, f10, f20'); L.append('    fadd.s f3, f11, f21')
    L.append('    fsw f2, 0(t0)'); L.append('    fsw f3, 4(t0)'); L.append('    add t0, t0, a3')
    L.append('    fadd.s f2, f8, f15'); L.append('    fsub.s f3, f9, f14')
    L.append('    fsw f2, 0(t0)'); L.append('    fsw f3, 4(t0)'); L.append('    add t0, t0, a3')
    L.append('    fadd.s f2, f12, f22'); L.append('    fadd.s f3, f13, f23')
    L.append('    fsw f2, 0(t0)'); L.append('    fsw f3, 4(t0)'); L.append('    add t0, t0, a3')
    L.append('    fsub.s f2, f0, f4'); L.append('    fsub.s f3, f1, f5')
    L.append('    fsw f2, 0(t0)'); L.append('    fsw f3, 4(t0)'); L.append('    add t0, t0, a3')
    L.append('    fsub.s f2, f10, f20'); L.append('    fsub.s f3, f11, f21')
    L.append('    fsw f2, 0(t0)'); L.append('    fsw f3, 4(t0)'); L.append('    add t0, t0, a3')
    L.append('    fsub.s f2, f8, f15'); L.append('    fadd.s f3, f9, f14')
    L.append('    fsw f2, 0(t0)'); L.append('    fsw f3, 4(t0)'); L.append('    add t0, t0, a3')
    L.append('    fsub.s f2, f12, f22'); L.append('    fsub.s f3, f13, f23')
    L.append('    fsw f2, 0(t0)'); L.append('    fsw f3, 4(t0)')
    L.append('    ret')


# =============================================================================
# 2. N = 10 1D KERNELS (Good-Thomas PFA 2x5, f24=c1, f25=c2, f26=s1, f27=s2)
#    c1=(sqrt(5)-1)/4, c2=(sqrt(5)+1)/4, s1=sin(2pi/5), s2=sin(4pi/5)
# =============================================================================
def _emit_dft5_real_inline(L, x0, x1, x2, x3, x4, o0, o1r, o1i, o2r, o2i, tmp):
    # Computes 5-pt real DFT of (x0..x4) -> o0, (o1r,o1i), (o2r,o2i). Uses 4 tmp regs [t0..t3].
    t0, t1, t2, t3 = tmp
    L.append(f'    fadd.s f{t0}, f{x1}, f{x4}')       # t1 = x1+x4
    L.append(f'    fadd.s f{t1}, f{x2}, f{x3}')       # t2 = x2+x3
    L.append(f'    fsub.s f{t2}, f{x1}, f{x4}')       # t3 = x1-x4
    L.append(f'    fsub.s f{t3}, f{x2}, f{x3}')       # t4 = x2-x3
    L.append(f'    fadd.s f{o0}, f{t0}, f{t1}')
    L.append(f'    fadd.s f{o0}, f{o0}, f{x0}')       # X0
    L.append(f'    fmadd.s f{o1r}, f24, f{t0}, f{x0}')
    L.append(f'    fnmsub.s f{o1r}, f25, f{t1}, f{o1r}') # X1r = x0 + c1*t1 - c2*t2
    L.append(f'    fnmsub.s f{o2r}, f25, f{t0}, f{x0}')
    L.append(f'    fmadd.s f{o2r}, f24, f{t1}, f{o2r}')  # X2r = x0 - c2*t1 + c1*t2
    L.append(f'    fmul.s f{o1i}, f26, f{t2}')
    L.append(f'    fmadd.s f{o1i}, f27, f{t3}, f{o1i}')
    L.append(f'    fneg.s f{o1i}, f{o1i}')            # X1i = -(s1*t3 + s2*t4)
    L.append(f'    fmul.s f{o2i}, f27, f{t2}')
    L.append(f'    fnmsub.s f{o2i}, f26, f{t3}, f{o2i}') # s2*t3 - s1*t4
    L.append(f'    fneg.s f{o2i}, f{o2i}')            # X2i = -(s2*t3 - s1*t4)


def _emit_dft5_cplx_from_mem(L, src_base, src_offs, dst_base, dst_offs):
    """5-pt complex DFT reading 5 pairs from src_base+off and storing 5 pairs to dst_base+off!
    Uses f0..f23, f24..f27 consts."""
    for i, off in enumerate(src_offs):
        L.append(f'    flw f{2*i}, {off}({src_base})')
        L.append(f'    flw f{2*i+1}, {off+4}({src_base})')
    # Real part sums/diffs: f10..f13; Imag part sums/diffs: f14..f17
    L.append('    fadd.s f10, f2, f8')     # r14 = x1r + x4r
    L.append('    fadd.s f11, f4, f6')     # r23 = x2r + x3r
    L.append('    fsub.s f12, f2, f8')     # dr14 = x1r - x4r
    L.append('    fsub.s f13, f4, f6')     # dr23 = x2r - x3r
    L.append('    fadd.s f14, f3, f9')     # i14 = x1i + x4i
    L.append('    fadd.s f15, f5, f7')     # i23 = x2i + x3i
    L.append('    fsub.s f16, f3, f9')     # di14 = x1i - x4i
    L.append('    fsub.s f17, f5, f7')     # di23 = x2i - x3i
    # X0 = x0 + (r14+r23, i14+i23)
    L.append('    fadd.s f18, f10, f11'); L.append('    fadd.s f18, f18, f0')
    L.append('    fadd.s f19, f14, f15'); L.append('    fadd.s f19, f19, f1')
    L.append(f'    fsw f18, {dst_offs[0]}({dst_base})')
    L.append(f'    fsw f19, {dst_offs[0]+4}({dst_base})')
    # m1r = x0r + c1*r14 - c2*r23, m1i = x0i + c1*i14 - c2*i23
    # q1r = s1*di14 + s2*di23,     q1i = -(s1*dr14 + s2*dr23)
    # X1 = (m1r + q1r, m1i + q1i), X4 = (m1r - q1r, m1i - q1i)
    L.append('    fmadd.s f18, f24, f10, f0'); L.append('    fnmsub.s f18, f25, f11, f18') # m1r
    L.append('    fmadd.s f19, f24, f14, f1'); L.append('    fnmsub.s f19, f25, f15, f19') # m1i
    L.append('    fmul.s f20, f26, f16'); L.append('    fmadd.s f20, f27, f17, f20')       # q1r
    L.append('    fmul.s f21, f26, f12'); L.append('    fmadd.s f21, f27, f13, f21')       # -q1i
    L.append('    fadd.s f22, f18, f20'); L.append('    fsub.s f23, f19, f21')             # X1
    L.append(f'    fsw f22, {dst_offs[1]}({dst_base})')
    L.append(f'    fsw f23, {dst_offs[1]+4}({dst_base})')
    L.append('    fsub.s f22, f18, f20'); L.append('    fadd.s f23, f19, f21')             # X4
    L.append(f'    fsw f22, {dst_offs[4]}({dst_base})')
    L.append(f'    fsw f23, {dst_offs[4]+4}({dst_base})')
    # m2r = x0r - c2*r14 + c1*r23, m2i = x0i - c2*i14 + c1*i23
    # q2r = s2*di14 - s1*di23,     q2i = -(s2*dr14 - s1*dr23)
    # X2 = (m2r + q2r, m2i + q2i), X3 = (m2r - q2r, m2i - q2i)
    L.append('    fnmsub.s f18, f25, f10, f0'); L.append('    fmadd.s f18, f24, f11, f18') # m2r
    L.append('    fnmsub.s f19, f25, f14, f1'); L.append('    fmadd.s f19, f24, f15, f19') # m2i
    L.append('    fmul.s f20, f27, f16'); L.append('    fnmsub.s f20, f26, f17, f20')      # q2r
    L.append('    fmul.s f21, f27, f12'); L.append('    fnmsub.s f21, f26, f13, f21')      # -q2i
    L.append('    fadd.s f22, f18, f20'); L.append('    fsub.s f23, f19, f21')             # X2
    L.append(f'    fsw f22, {dst_offs[2]}({dst_base})')
    L.append(f'    fsw f23, {dst_offs[2]+4}({dst_base})')
    L.append('    fsub.s f22, f18, f20'); L.append('    fadd.s f23, f19, f21')             # X3
    L.append(f'    fsw f22, {dst_offs[3]}({dst_base})')
    L.append(f'    fsw f23, {dst_offs[3]+4}({dst_base})')


def _emit_n10_kernels(L):
    L.append('fft10_load_consts:')
    emit_fconst(L, 'f24', (math.sqrt(5.0) - 1.0) / 4.0)
    emit_fconst(L, 'f25', (math.sqrt(5.0) + 1.0) / 4.0)
    emit_fconst(L, 'f26', math.sin(2.0 * math.pi / 5.0))
    emit_fconst(L, 'f27', math.sin(4.0 * math.pi / 5.0))
    L.append('    ret')

    # --- rfft10: 10 real -> packed [X0, X5, X1r, X1i, X2r, X2i, X3r, X3i, X4r, X4i] ---
    L.append('rfft10:')
    for i in range(10):
        L.append(f'    flw f{i}, {i*4}(a0)')
    # e0..e4 in f10..f14, o0..o4 in f15..f19
    for idx, (a, b) in enumerate([(0,5), (2,7), (4,9), (6,1), (8,3)]):
        L.append(f'    fadd.s f{10+idx}, f{a}, f{b}')
        L.append(f'    fsub.s f{15+idx}, f{a}, f{b}')
    # DFT5(e) -> f0=E0(X0), f1=E1r(X4r), f2=E1i(-X4i), f3=E2r(X2r), f4=E2i(X2i)
    _emit_dft5_real_inline(L, 10, 11, 12, 13, 14, 0, 1, 2, 3, 4, [20, 21, 22, 23])
    L.append('    fneg.s f2, f2')   # X4i = -E1i
    L.append('    fsw f0, 0(a1)')   # X0
    L.append('    fsw f3, 16(a1)')  # X2r
    L.append('    fsw f4, 20(a1)')  # X2i
    L.append('    fsw f1, 32(a1)')  # X4r
    L.append('    fsw f2, 36(a1)')  # X4i
    # DFT5(o) -> f0=O0(X5), f1=O1r(X1r), f2=O1i(X1i), f3=O2r(X3r), f4=O2i(-X3i)
    _emit_dft5_real_inline(L, 15, 16, 17, 18, 19, 0, 1, 2, 3, 4, [20, 21, 22, 23])
    L.append('    fneg.s f4, f4')   # X3i = -O2i
    L.append('    fsw f0, 4(a1)')   # X5
    L.append('    fsw f1, 8(a1)')   # X1r
    L.append('    fsw f2, 12(a1)')  # X1i
    L.append('    fsw f3, 24(a1)')  # X3r
    L.append('    fsw f4, 28(a1)')  # X3i
    L.append('    ret')

    # --- rfft10_k5: 5 real -> packed 10 (EXPLOITS t1_o=t3_e, t2_o=t4_e -> ONLY 28 FP ops!!) ---
    L.append('rfft10_k5:')
    for i in range(5):
        L.append(f'    flw f{i}, {i*4}(a0)')
    # e=[x0,x2,x4,x1,x3], o=[x0,x2,x4,-x1,-x3]
    L.append('    fadd.s f5, f2, f3')      # t1 = x2+x3 (= t3_o)
    L.append('    fadd.s f6, f4, f1')      # t2 = x4+x1 (= t4_o)
    L.append('    fsub.s f7, f2, f3')      # t3 = x2-x3 (= t1_o)
    L.append('    fsub.s f8, f4, f1')      # t4 = x4-x1 (= t2_o)
    # E0=X0, O0=X5
    L.append('    fadd.s f9, f5, f6'); L.append('    fadd.s f9, f9, f0'); L.append('    fsw f9, 0(a1)')
    L.append('    fadd.s f9, f7, f8'); L.append('    fadd.s f9, f9, f0'); L.append('    fsw f9, 4(a1)')
    # E1r(X4r), E2r(X2r), E1i(-X4i), E2i(X2i)
    L.append('    fmadd.s f9, f24, f5, f0');  L.append('    fnmsub.s f9, f25, f6, f9'); L.append('    fsw f9, 32(a1)')
    L.append('    fnmsub.s f9, f25, f5, f0'); L.append('    fmadd.s f9, f24, f6, f9');  L.append('    fsw f9, 16(a1)')
    L.append('    fmul.s f9, f26, f7');       L.append('    fmadd.s f9, f27, f8, f9');  L.append('    fsw f9, 36(a1)') # X4i = -E1i = +(s1*t3+s2*t4)
    L.append('    fmul.s f9, f27, f7');       L.append('    fnmsub.s f9, f26, f8, f9'); L.append('    fneg.s f9, f9'); L.append('    fsw f9, 20(a1)')
    # O1r(X1r), O2r(X3r), O1i(X1i), O2i(-X3i)
    L.append('    fmadd.s f9, f24, f7, f0');  L.append('    fnmsub.s f9, f25, f8, f9'); L.append('    fsw f9, 8(a1)')
    L.append('    fnmsub.s f9, f25, f7, f0'); L.append('    fmadd.s f9, f24, f8, f9');  L.append('    fsw f9, 24(a1)')
    L.append('    fmul.s f9, f26, f5');       L.append('    fmadd.s f9, f27, f6, f9');  L.append('    fneg.s f9, f9'); L.append('    fsw f9, 12(a1)')
    L.append('    fmul.s f9, f27, f5');       L.append('    fnmsub.s f9, f26, f6, f9'); L.append('    fsw f9, 28(a1)') # X3i = -O2i = +(s2*t1-s1*t2)
    L.append('    ret')

    # --- rfft10_k3: 3 real -> packed 10 (ONLY 16 FP ops!!) ---
    L.append('rfft10_k3:')
    L.append('    flw f0, 0(a0)'); L.append('    flw f1, 4(a0)'); L.append('    flw f2, 8(a0)')
    L.append('    fadd.s f3, f0, f2')        # x0 + x2
    L.append('    fadd.s f4, f3, f1'); L.append('    fsw f4, 0(a1)')  # X0
    L.append('    fsub.s f4, f3, f1'); L.append('    fsw f4, 4(a1)')  # X5
    L.append('    fmadd.s f5, f24, f2, f0')  # x0 + c1*x2
    L.append('    fmul.s f6, f25, f1')       # c2*x1
    L.append('    fadd.s f7, f5, f6'); L.append('    fsw f7, 8(a1)')  # X1r
    L.append('    fsub.s f7, f5, f6'); L.append('    fsw f7, 32(a1)') # X4r
    L.append('    fnmsub.s f5, f25, f2, f0') # x0 - c2*x2
    L.append('    fmul.s f6, f24, f1')       # c1*x1
    L.append('    fadd.s f7, f5, f6'); L.append('    fsw f7, 16(a1)') # X2r
    L.append('    fsub.s f7, f5, f6'); L.append('    fsw f7, 24(a1)') # X3r
    L.append('    fmul.s f5, f26, f2')       # s1*x2
    L.append('    fmul.s f6, f27, f1')       # s2*x1
    L.append('    fsub.s f7, f5, f6'); L.append('    fsw f7, 36(a1)') # X4i = s1*x2 - s2*x1
    L.append('    fadd.s f7, f5, f6'); L.append('    fneg.s f7, f7'); L.append('    fsw f7, 12(a1)') # X1i = -(s1*x2+s2*x1)
    L.append('    fmul.s f5, f27, f2')       # s2*x2
    L.append('    fmul.s f6, f26, f1')       # s1*x1
    L.append('    fsub.s f7, f5, f6'); L.append('    fsw f7, 28(a1)') # X3i = s2*x2 - s1*x1
    L.append('    fadd.s f7, f5, f6'); L.append('    fneg.s f7, f7'); L.append('    fsw f7, 20(a1)') # X2i = -(s2*x2+s1*x1)
    L.append('    ret')

    # --- h2r10: Hermitian packed [Z0, Z5, Z1r, Z1i, Z2r, Z2i, Z3r, Z3i, Z4r, Z4i] -> 10 real ---
    # Using PFA 10 = 2 x 5!
    # Forward DFT of Hermitian Z: y[n] = sum_k Z[k] e^{-i2pi kn/10}
    # Same PFA mapping: n=(5*n1+2*n2)%10, k=(5*k1+6*k2)%10!
    # Stage 1 (along k1 in {0,1} for each k2 in {0..4}):
    #   Z(0, k2) = Z[6*k2 % 10]: [Z0, Z6=conj(Z4), Z2, Z8=conj(Z2), Z4]
    #   Z(1, k2) = Z[(5+6*k2)%10]: [Z5, Z1, Z7=conj(Z3), Z3, Z9=conj(Z1)]
    #   Notice BOTH Z(0,:) and Z(1,:) are Hermitian-symmetric 5-pt sequences!!
    #   For any 5-pt Hermitian sequence [A0, A1, A2, conj(A2), conj(A1)]:
    #     Its 5-pt forward DFT is 5 REAL numbers:
    #       u1 = 2*A1r, u2 = 2*A2r, v1 = 2*A1i, v2 = 2*A2i
    #       y0 = A0 + u1 + u2
    #       m1 = A0 + c1*u1 - c2*u2, q1 = s1*v1 + s2*v2 -> y1 = m1 + q1, y4 = m1 - q1
    #       m2 = A0 - c2*u1 + c1*u2, q2 = s2*v1 - s1*v2 -> y2 = m2 + q2, y3 = m2 - q2
    #   Compute E[n2] = h2r5(Z(0,:)), O[n2] = h2r5(Z(1,:))!
    #   Then y[2*n2] = E[n2] + O[n2], y[(5+2*n2)%10] = E[n2] - O[n2]!!
    L.append('h2r10:')
    for i in range(10):
        L.append(f'    flw f{i}, {i*4}(a0)')
    # Z(0,:): A0=f0(Z0), A1=(f8, -f9)(conj(Z4)), A2=(f4, f5)(Z2) -> E[0..4] in f10..f14
    L.append('    fadd.s f15, f8, f8')     # u1 = 2*Z4r
    L.append('    fadd.s f16, f4, f4')     # u2 = 2*Z2r
    L.append('    fadd.s f17, f9, f9'); L.append('    fneg.s f17, f17') # v1 = -2*Z4i
    L.append('    fadd.s f18, f5, f5')     # v2 = 2*Z2i
    L.append('    fadd.s f10, f15, f16'); L.append('    fadd.s f10, f10, f0') # E0
    L.append('    fmadd.s f19, f24, f15, f0'); L.append('    fnmsub.s f19, f25, f16, f19') # m1
    L.append('    fmul.s f20, f26, f17'); L.append('    fmadd.s f20, f27, f18, f20') # q1
    L.append('    fadd.s f11, f19, f20'); L.append('    fsub.s f14, f19, f20') # E1, E4
    L.append('    fnmsub.s f19, f25, f15, f0'); L.append('    fmadd.s f19, f24, f16, f19') # m2
    L.append('    fmul.s f20, f27, f17'); L.append('    fnmsub.s f20, f26, f18, f20') # q2
    L.append('    fadd.s f12, f19, f20'); L.append('    fsub.s f13, f19, f20') # E2, E3
    # Z(1,:): A0=f1(Z5), A1=(f2, f3)(Z1), A2=(f6, -f7)(conj(Z3)) -> O[0..4] in f15..f19
    L.append('    fadd.s f20, f2, f2')     # u1 = 2*Z1r
    L.append('    fadd.s f21, f6, f6')     # u2 = 2*Z3r
    L.append('    fadd.s f22, f3, f3')     # v1 = 2*Z1i
    L.append('    fadd.s f23, f7, f7'); L.append('    fneg.s f23, f23') # v2 = -2*Z3i
    L.append('    fadd.s f15, f20, f21'); L.append('    fadd.s f15, f15, f1') # O0
    L.append('    fmadd.s f0, f24, f20, f1'); L.append('    fnmsub.s f0, f25, f21, f0') # m1
    L.append('    fmul.s f2, f26, f22'); L.append('    fmadd.s f2, f27, f23, f2') # q1
    L.append('    fadd.s f16, f0, f2'); L.append('    fsub.s f19, f0, f2') # O1, O4
    L.append('    fnmsub.s f0, f25, f20, f1'); L.append('    fmadd.s f0, f24, f21, f0') # m2
    L.append('    fmul.s f2, f27, f22'); L.append('    fnmsub.s f2, f26, f23, f2') # q2
    L.append('    fadd.s f17, f0, f2'); L.append('    fsub.s f18, f0, f2') # O2, O3
    # Combine y[2*n2] = E[n2] + O[n2], y[(5+2*n2)%10] = E[n2] - O[n2]!
    for n2, (pe, po) in enumerate([(0,5), (2,7), (4,9), (6,1), (8,3)]):
        L.append(f'    fadd.s f0, f{10+n2}, f{15+n2}')
        L.append(f'    fsub.s f1, f{10+n2}, f{15+n2}')
        L.append(f'    fsw f0, {pe*4}(a1)')
        L.append(f'    fsw f1, {po*4}(a1)')
    L.append('    ret')

    # --- cfft10: 10 complex (stride a2) -> 10 complex (stride a3) using 80B stack tmp! ---
    L.append('cfft10:')
    L.append('    addi sp, sp, -80')
    # Gather & 2-pt DFT along n1: e[n2]=x[2*n2]+x[(5+2*n2)%10] -> sp[n2*8], o[n2] -> sp[40+n2*8]
    # Compute base pointers for n=0..9? Step t0 by a2! Wait: stride a2 is arbitrary, so load into sp first?
    # Better: load x[0..9] into sp[0..79] in 10 steps, wait — even simpler: allocate 80B for e/o!
    # Wait: use 160B (80B in + 80B eo) -> only 10 adds for stride, ZERO extra passes!
    # Actually 80B: load x[0], x[5] by computing t1 = a0 + 5*a2! Then step t0 += a2, t1 += a2 ONLY 5 times!!
    # Look! Pairs are (0,5), (1,6), (2,7), (3,8), (4,9)!
    # Mapping to n2:
    #   (0,5) -> n2=0: e0=x0+x5, o0=x0-x5
    #   (2,7) -> n2=1: e1=x2+x7, o1=x2-x7
    #   (4,9) -> n2=2: e2=x4+x9, o2=x4-x9
    #   (6,1) -> n2=3: e3=x6+x1, o3=x6-x1 = -(x1-x6)!
    #   (8,3) -> n2=4: e4=x8+x3, o4=x8-x3 = -(x3-x8)!
    L.append('    slli t1, a2, 2')
    L.append('    add t1, t1, a2')         # 5 * a2
    L.append('    mv t0, a0')              # x[0]
    L.append('    add t1, a0, t1')         # x[5]
    for p, (n2, flip_o) in enumerate([(0, False), (3, True), (1, False), (4, True), (2, False)]):
        L.append('    flw f0, 0(t0)'); L.append('    flw f1, 4(t0)')
        L.append('    flw f2, 0(t1)'); L.append('    flw f3, 4(t1)')
        L.append('    fadd.s f4, f0, f2'); L.append('    fadd.s f5, f1, f3')
        if flip_o:
            L.append('    fsub.s f6, f2, f0'); L.append('    fsub.s f7, f3, f1')
        else:
            L.append('    fsub.s f6, f0, f2'); L.append('    fsub.s f7, f1, f3')
        L.append(f'    fsw f4, {n2*8}(sp)'); L.append(f'    fsw f5, {n2*8+4}(sp)')
        L.append(f'    fsw f6, {40+n2*8}(sp)'); L.append(f'    fsw f7, {40+n2*8+4}(sp)')
        if p < 4:
            L.append('    add t0, t0, a2'); L.append('    add t1, t1, a2')
    # DFT5 on e (sp[0..39]) -> outputs k=[0, 6, 2, 8, 4] in sp[0..39]
    _emit_dft5_cplx_from_mem(L, 'sp', [0, 8, 16, 24, 32], 'sp', [0, 8, 16, 24, 32])
    # DFT5 on o (sp[40..79]) -> outputs k=[5, 1, 7, 3, 9] in sp[40..79]
    _emit_dft5_cplx_from_mem(L, 'sp', [40, 48, 56, 64, 72], 'sp', [40, 48, 56, 64, 72])
    # Store to dst (stride a3) in order k=0..9!
    # k=0:sp[0], k=1:sp[48], k=2:sp[16], k=3:sp[64], k=4:sp[32], k=5:sp[40], k=6:sp[8], k=7:sp[56], k=8:sp[24], k=9:sp[72]
    L.append('    mv t0, a1')
    for idx, off in enumerate([0, 48, 16, 64, 32, 40, 8, 56, 24, 72]):
        L.append(f'    lw t1, {off}(sp)'); L.append(f'    lw t2, {off+4}(sp)')
        L.append('    sw t1, 0(t0)'); L.append('    sw t2, 4(t0)')
        if idx < 9:
            L.append('    add t0, t0, a3')
    L.append('    addi sp, sp, 80')
    L.append('    ret')

    # --- cfft10_k5: 5 complex (stride a2) -> 10 complex (stride a3), ZERO 2-pt adds & shared sums/diffs! ---
    L.append('cfft10_k5:')
    L.append('    mv t0, a0')
    for i in range(5):
        L.append(f'    flw f{2*i}, 0(t0)'); L.append(f'    flw f{2*i+1}, 4(t0)')
        if i < 4:
            L.append('    add t0, t0, a2')
    # e=[x0,x2,x4,x1,x3], o=[x0,x2,x4,-x1,-x3]:
    # r23=x2r+x3r, r41=x4r+x1r, dr23=x2r-x3r, dr41=x4r-x1r  (f10..f13)
    # i23=x2i+x3i, i41=x4i+x1i, di23=x2i-x3i, di41=x4i-x1i  (f14..f17)
    L.append('    fadd.s f10, f4, f6'); L.append('    fadd.s f11, f8, f2')
    L.append('    fsub.s f12, f4, f6'); L.append('    fsub.s f13, f8, f2')
    L.append('    fadd.s f14, f5, f7'); L.append('    fadd.s f15, f9, f3')
    L.append('    fsub.s f16, f5, f7'); L.append('    fsub.s f17, f9, f3')
    # Write directly to dst using t0=a1 + k*a3! (Precompute 2*a3 in t1 so we walk even/odd cleanly? Or store to sp 80B? No, walk a1 + k*a3!)
    # Even easier: store X0..X9 into dst directly by stepping t0? No, k0,k6,k2,k8,k4 are out of order;
    # Compute t1 = dst + 2*a3, etc.? Just 80B stack? Actually a3 can be anything, so compute t2 = 2*a3, t3 = 4*a3, etc. -> ZERO stack!
    L.append('    slli t1, a3, 1')        # 2*a3
    L.append('    add t2, a1, a3')        # k=1
    L.append('    add t3, a1, t1')        # k=2
    L.append('    add t4, t2, t1')        # k=3
    L.append('    add t5, t3, t1')        # k=4
    L.append('    add t6, t4, t1')        # k=5
    # E (k=0,6,2,8,4): sums=(f10,f11; f14,f15), diffs=(f12,f13; f16,f17)
    L.append('    fadd.s f18, f10, f11'); L.append('    fadd.s f18, f18, f0'); L.append('    fsw f18, 0(a1)')
    L.append('    fadd.s f19, f14, f15'); L.append('    fadd.s f19, f19, f1'); L.append('    fsw f19, 4(a1)')
    # E1->k=6 (t5+t1), E4->k=4 (t5)
    L.append('    add t0, t5, t1')        # k=6
    L.append('    fmadd.s f18, f24, f10, f0'); L.append('    fnmsub.s f18, f25, f11, f18')
    L.append('    fmadd.s f19, f24, f14, f1'); L.append('    fnmsub.s f19, f25, f15, f19')
    L.append('    fmul.s f20, f26, f16'); L.append('    fmadd.s f20, f27, f17, f20')
    L.append('    fmul.s f21, f26, f12'); L.append('    fmadd.s f21, f27, f13, f21')
    L.append('    fadd.s f22, f18, f20'); L.append('    fsub.s f23, f19, f21')
    L.append('    fsw f22, 0(t0)'); L.append('    fsw f23, 4(t0)')  # k=6
    L.append('    fsub.s f22, f18, f20'); L.append('    fadd.s f23, f19, f21')
    L.append('    fsw f22, 0(t5)'); L.append('    fsw f23, 4(t5)')  # k=4
    # E2->k=2 (t3), E3->k=8 (t0+t1)
    L.append('    add t0, t0, t1')        # k=8
    L.append('    fnmsub.s f18, f25, f10, f0'); L.append('    fmadd.s f18, f24, f11, f18')
    L.append('    fnmsub.s f19, f25, f14, f1'); L.append('    fmadd.s f19, f24, f15, f19')
    L.append('    fmul.s f20, f27, f16'); L.append('    fnmsub.s f20, f26, f17, f20')
    L.append('    fmul.s f21, f27, f12'); L.append('    fnmsub.s f21, f26, f13, f21')
    L.append('    fadd.s f22, f18, f20'); L.append('    fsub.s f23, f19, f21')
    L.append('    fsw f22, 0(t3)'); L.append('    fsw f23, 4(t3)')  # k=2
    L.append('    fsub.s f22, f18, f20'); L.append('    fadd.s f23, f19, f21')
    L.append('    fsw f22, 0(t0)'); L.append('    fsw f23, 4(t0)')  # k=8
    # O (k=5,1,7,3,9): sums=(f12,f13; f16,f17), diffs=(f10,f11; f14,f15)!
    L.append('    fadd.s f18, f12, f13'); L.append('    fadd.s f18, f18, f0'); L.append('    fsw f18, 0(t6)')
    L.append('    fadd.s f19, f16, f17'); L.append('    fadd.s f19, f19, f1'); L.append('    fsw f19, 4(t6)')
    # O1->k=1 (t2), O4->k=9 (t0+a3)
    L.append('    add t0, t0, a3')        # k=9
    L.append('    fmadd.s f18, f24, f12, f0'); L.append('    fnmsub.s f18, f25, f13, f18')
    L.append('    fmadd.s f19, f24, f16, f1'); L.append('    fnmsub.s f19, f25, f17, f19')
    L.append('    fmul.s f20, f26, f14'); L.append('    fmadd.s f20, f27, f15, f20')
    L.append('    fmul.s f21, f26, f10'); L.append('    fmadd.s f21, f27, f11, f21')
    L.append('    fadd.s f22, f18, f20'); L.append('    fsub.s f23, f19, f21')
    L.append('    fsw f22, 0(t2)'); L.append('    fsw f23, 4(t2)')  # k=1
    L.append('    fsub.s f22, f18, f20'); L.append('    fadd.s f23, f19, f21')
    L.append('    fsw f22, 0(t0)'); L.append('    fsw f23, 4(t0)')  # k=9
    # O2->k=7 (t6+t1), O3->k=3 (t4)
    L.append('    add t0, t6, t1')        # k=7
    L.append('    fnmsub.s f18, f25, f12, f0'); L.append('    fmadd.s f18, f24, f13, f18')
    L.append('    fnmsub.s f19, f25, f16, f1'); L.append('    fmadd.s f19, f24, f17, f19')
    L.append('    fmul.s f20, f27, f14'); L.append('    fnmsub.s f20, f26, f15, f20')
    L.append('    fmul.s f21, f27, f10'); L.append('    fnmsub.s f21, f26, f11, f21')
    L.append('    fadd.s f22, f18, f20'); L.append('    fsub.s f23, f19, f21')
    L.append('    fsw f22, 0(t0)'); L.append('    fsw f23, 4(t0)')  # k=7
    L.append('    fsub.s f22, f18, f20'); L.append('    fadd.s f23, f19, f21')
    L.append('    fsw f22, 0(t4)'); L.append('    fsw f23, 4(t4)')  # k=3
    L.append('    ret')

    # --- cfft10_k3: 3 complex (stride a2) -> 10 complex (stride a3) ---
    L.append('cfft10_k3:')
    L.append('    mv t0, a0')
    L.append('    flw f0, 0(t0)'); L.append('    flw f1, 4(t0)')
    L.append('    add t0, t0, a2')
    L.append('    flw f2, 0(t0)'); L.append('    flw f3, 4(t0)')
    L.append('    add t0, t0, a2')
    L.append('    flw f4, 0(t0)'); L.append('    flw f5, 4(t0)')
    # Reuse cfft10_k5 algebra with x3=0, x4=0 -> f10=f4, f11=f2, f12=f4, f13=-f2; f14=f5, f15=f3, f16=f5, f17=-f3!
    # Even faster: directly compute the 4 pairs (u1, v1, p1, q1) for real & imag!
    # Actually just setting f6..f9=0? No, direct is way fewer ops:
    L.append('    slli t1, a3, 1')
    L.append('    add t2, a1, a3')        # k=1
    L.append('    add t3, a1, t1')        # k=2
    L.append('    add t4, t2, t1')        # k=3
    L.append('    add t5, t3, t1')        # k=4
    L.append('    add t6, t4, t1')        # k=5
    # k=0: x0+x2+x1, k=5: x0+x2-x1
    L.append('    fadd.s f6, f0, f4'); L.append('    fadd.s f7, f1, f5')
    L.append('    fadd.s f8, f6, f2'); L.append('    fadd.s f9, f7, f3')
    L.append('    fsw f8, 0(a1)'); L.append('    fsw f9, 4(a1)')
    L.append('    fsub.s f8, f6, f2'); L.append('    fsub.s f9, f7, f3')
    L.append('    fsw f8, 0(t6)'); L.append('    fsw f9, 4(t6)')
    # Group A (k=1,9 and k=6,4):
    #   a_r = x0r + c1*x2r, a_i = x0i + c1*x2i; b_r = c2*x1r, b_i = c2*x1i
    #   c_r = s1*x2i, c_i = s1*x2r; d_r = s2*x1i, d_i = s2*x1r
    #   k=6 (E1): (a_r - b_r + c_r - d_r, a_i - b_i - c_i + d_i)
    #   k=4 (E4): (a_r - b_r - c_r + d_r, a_i - b_i + c_i - d_i)
    #   k=1 (O1): (a_r + b_r + c_r + d_r, a_i + b_i - c_i - d_i)
    #   k=9 (O4): (a_r + b_r - c_r - d_r, a_i + b_i + c_i + d_i)
    L.append('    fmadd.s f6, f24, f4, f0'); L.append('    fmadd.s f7, f24, f5, f1')   # a_r, a_i
    L.append('    fmul.s f8, f25, f2');      L.append('    fmul.s f9, f25, f3')        # b_r, b_i
    L.append('    fmul.s f10, f26, f5');     L.append('    fmul.s f11, f26, f4')       # c_r, c_i
    L.append('    fmul.s f12, f27, f3');     L.append('    fmul.s f13, f27, f2')       # d_r, d_i
    L.append('    fsub.s f14, f6, f8');      L.append('    fsub.s f15, f7, f9')        # a - b
    L.append('    fsub.s f16, f10, f12');    L.append('    fsub.s f17, f11, f13')      # c - d
    L.append('    add t0, t5, t1')           # k=6
    L.append('    fadd.s f18, f14, f16'); L.append('    fsub.s f19, f15, f17')
    L.append('    fsw f18, 0(t0)'); L.append('    fsw f19, 4(t0)')  # k=6
    L.append('    fsub.s f18, f14, f16'); L.append('    fadd.s f19, f15, f17')
    L.append('    fsw f18, 0(t5)'); L.append('    fsw f19, 4(t5)')  # k=4
    L.append('    fadd.s f14, f6, f8');      L.append('    fadd.s f15, f7, f9')        # a + b
    L.append('    fadd.s f16, f10, f12');    L.append('    fadd.s f17, f11, f13')      # c + d
    L.append('    add t0, t0, t1')           # k=8
    L.append('    add a0, t0, a3')           # k=9 (reuse a0!)
    L.append('    fadd.s f18, f14, f16'); L.append('    fsub.s f19, f15, f17')
    L.append('    fsw f18, 0(t2)'); L.append('    fsw f19, 4(t2)')  # k=1
    L.append('    fsub.s f18, f14, f16'); L.append('    fadd.s f19, f15, f17')
    L.append('    fsw f18, 0(a0)'); L.append('    fsw f19, 4(a0)')  # k=9
    # Group B (k=2,8 and k=7,3):
    #   a_r = x0r - c2*x2r, a_i = x0i - c2*x2i; b_r = c1*x1r, b_i = c1*x1i
    #   c_r = s2*x2i, c_i = s2*x2r; d_r = s1*x1i, d_i = s1*x1r
    #   k=2 (E2): (a_r + b_r + c_r + d_r, a_i + b_i - c_i - d_i)
    #   k=8 (E3): (a_r + b_r - c_r - d_r, a_i + b_i + c_i + d_i)
    #   k=7 (O2): (a_r - b_r + c_r - d_r, a_i - b_i - c_i + d_i)
    #   k=3 (O3): (a_r - b_r - c_r + d_r, a_i - b_i + c_i - d_i)
    L.append('    fnmsub.s f6, f25, f4, f0'); L.append('    fnmsub.s f7, f25, f5, f1')
    L.append('    fmul.s f8, f24, f2');       L.append('    fmul.s f9, f24, f3')
    L.append('    fmul.s f10, f27, f5');      L.append('    fmul.s f11, f27, f4')
    L.append('    fmul.s f12, f26, f3');      L.append('    fmul.s f13, f26, f2')
    L.append('    fadd.s f14, f6, f8');       L.append('    fadd.s f15, f7, f9')
    L.append('    fadd.s f16, f10, f12');     L.append('    fadd.s f17, f11, f13')
    L.append('    fadd.s f18, f14, f16'); L.append('    fsub.s f19, f15, f17')
    L.append('    fsw f18, 0(t3)'); L.append('    fsw f19, 4(t3)')  # k=2
    L.append('    fsub.s f18, f14, f16'); L.append('    fadd.s f19, f15, f17')
    L.append('    fsw f18, 0(t0)'); L.append('    fsw f19, 4(t0)')  # k=8
    L.append('    fsub.s f14, f6, f8');       L.append('    fsub.s f15, f7, f9')
    L.append('    fsub.s f16, f10, f12');     L.append('    fsub.s f17, f11, f13')
    L.append('    add t0, t6, t1')            # k=7
    L.append('    fadd.s f18, f14, f16'); L.append('    fsub.s f19, f15, f17')
    L.append('    fsw f18, 0(t0)'); L.append('    fsw f19, 4(t0)')  # k=7
    L.append('    fsub.s f18, f14, f16'); L.append('    fadd.s f19, f15, f17')
    L.append('    fsw f18, 0(t4)'); L.append('    fsw f19, 4(t4)')  # k=3
    L.append('    ret')


# =============================================================================
# 3. N = 12 1D KERNELS (Good-Thomas PFA 3x4, ONLY 2 consts: f24=0.5, f25=sqrt(3)/2!)
# =============================================================================
def _emit_n12_kernels(L):
    L.append('fft12_load_consts:')
    emit_fconst(L, 'f24', 0.5)
    emit_fconst(L, 'f25', math.sqrt(3.0) / 2.0)
    L.append('    ret')

    # --- rfft12: 12 real -> packed [X0, X6, X1r, X1i, ..., X5r, X5i] ---
    L.append('rfft12:')
    for i in range(12):
        L.append(f'    flw f{i}, {i*4}(a0)')
    # Stage 1: three 4-pt real DFTs -> (a0,a2,a1r,a1i) in f12..f15, (b0,b2,b1r,b1i) in f16..f19, (c0,c2,c1r,c1i) in f20..f23
    for base, (i0, i1, i2, i3) in [(12, (0,3,6,9)), (16, (4,7,10,1)), (20, (8,11,2,5))]:
        L.append(f'    fadd.s f{base}, f{i0}, f{i2}')       # s02
        L.append(f'    fadd.s f{base+1}, f{i1}, f{i3}')     # s13
        L.append(f'    fsub.s f{base+2}, f{i0}, f{i2}')     # d02 = F1r
        L.append(f'    fsub.s f{base+3}, f{i3}, f{i1}')     # -(b-d) = F1i
        L.append(f'    fadd.s f{i0}, f{base}, f{base+1}')   # F0 -> temp in f{i0}
        L.append(f'    fsub.s f{base+1}, f{base}, f{base+1}') # F2
        L.append(f'    fmv.s f{base}, f{i0}')               # F0
    # Stage 2:
    # k2=0 (a0=f12, b0=f16, c0=f20): X0, X4
    L.append('    fadd.s f0, f16, f20'); L.append('    fsub.s f1, f16, f20')
    L.append('    fadd.s f2, f12, f0');  L.append('    fsw f2, 0(a1)')   # X0
    L.append('    fnmsub.s f2, f24, f0, f12'); L.append('    fsw f2, 32(a1)') # X4r
    L.append('    fmul.s f2, f25, f1');  L.append('    fneg.s f2, f2'); L.append('    fsw f2, 36(a1)') # X4i
    # k2=2 (a2=f13, b2=f17, c2=f21): X6, X2
    L.append('    fadd.s f0, f17, f21'); L.append('    fsub.s f1, f17, f21')
    L.append('    fadd.s f2, f13, f0');  L.append('    fsw f2, 4(a1)')   # X6
    L.append('    fnmsub.s f2, f24, f0, f13'); L.append('    fsw f2, 16(a1)') # X2r
    L.append('    fmul.s f2, f25, f1');  L.append('    fsw f2, 20(a1)')  # X2i
    # k2=1 (a1=f14,f15; b1=f18,f19; c1=f22,f23): X3, X1, X5
    L.append('    fadd.s f0, f18, f22'); L.append('    fadd.s f1, f19, f23') # tr, ti
    L.append('    fsub.s f2, f18, f22'); L.append('    fsub.s f3, f19, f23') # dr, di
    L.append('    fadd.s f4, f14, f0');  L.append('    fadd.s f5, f15, f1'); L.append('    fneg.s f5, f5')
    L.append('    fsw f4, 24(a1)'); L.append('    fsw f5, 28(a1)')       # X3
    L.append('    fnmsub.s f4, f24, f0, f14'); L.append('    fnmsub.s f5, f24, f1, f15') # mr, mi
    L.append('    fmul.s f6, f25, f3');  L.append('    fmul.s f7, f25, f2') # sr=s3*di, -si=s3*dr
    L.append('    fadd.s f8, f4, f6');   L.append('    fsub.s f9, f5, f7')
    L.append('    fsw f8, 8(a1)');  L.append('    fsw f9, 12(a1)')       # X1
    L.append('    fsub.s f8, f4, f6');   L.append('    fadd.s f9, f5, f7')
    L.append('    fsw f8, 40(a1)'); L.append('    fsw f9, 44(a1)')       # X5
    L.append('    ret')

    # --- rfft12_k5: 5 real -> packed 12 (ONLY 26 FP ops!) ---
    L.append('rfft12_k5:')
    for i in range(5):
        L.append(f'    flw f{i}, {i*4}(a0)')
    # a0=x0+x3, a2=x0-x3, a1=(x0,-x3); b0=x4+x1, b2=x4-x1, b1=(x4,x1); c0=x2, c2=x2, c1=(-x2,0)
    L.append('    fadd.s f5, f0, f3'); L.append('    fsub.s f6, f0, f3') # a0, a2
    L.append('    fadd.s f7, f4, f1'); L.append('    fsub.s f8, f4, f1') # b0, b2
    # k2=0:
    L.append('    fadd.s f9, f7, f2'); L.append('    fsub.s f10, f7, f2')
    L.append('    fadd.s f11, f5, f9'); L.append('    fsw f11, 0(a1)')  # X0
    L.append('    fnmsub.s f11, f24, f9, f5'); L.append('    fsw f11, 32(a1)') # X4r
    L.append('    fmul.s f11, f25, f10'); L.append('    fneg.s f11, f11'); L.append('    fsw f11, 36(a1)') # X4i
    # k2=2:
    L.append('    fadd.s f9, f8, f2'); L.append('    fsub.s f10, f8, f2')
    L.append('    fadd.s f11, f6, f9'); L.append('    fsw f11, 4(a1)')  # X6
    L.append('    fnmsub.s f11, f24, f9, f6'); L.append('    fsw f11, 16(a1)') # X2r
    L.append('    fmul.s f11, f25, f10'); L.append('    fsw f11, 20(a1)') # X2i
    # k2=1: a1=(x0,-x3), b1=(x4,x1), c1=(-x2,0) -> tr=x4-x2, ti=x1, dr=x4+x2, di=x1
    L.append('    fsub.s f9, f4, f2'); L.append('    fadd.s f10, f4, f2') # tr, dr
    L.append('    fadd.s f11, f0, f9'); L.append('    fsub.s f12, f3, f1') # X3r=x0+tr, X3i=-(x1-x3)=x3-x1
    L.append('    fsw f11, 24(a1)'); L.append('    fsw f12, 28(a1)')
    L.append('    fnmsub.s f11, f24, f9, f0') # mr = x0 - 0.5*tr
    L.append('    fmadd.s f12, f24, f1, f3'); L.append('    fneg.s f12, f12') # mi = -x3 - 0.5*x1
    L.append('    fmul.s f13, f25, f1')       # sr = s3*x1
    L.append('    fmul.s f14, f25, f10')      # -si = s3*dr
    L.append('    fadd.s f15, f11, f13'); L.append('    fsub.s f16, f12, f14')
    L.append('    fsw f15, 8(a1)'); L.append('    fsw f16, 12(a1)')     # X1
    L.append('    fsub.s f15, f11, f13'); L.append('    fadd.s f16, f12, f14')
    L.append('    fsw f15, 40(a1)'); L.append('    fsw f16, 44(a1)')    # X5
    L.append('    ret')

    # --- rfft12_k3: 3 real -> packed 12 (ONLY 16 FP ops!) ---
    L.append('rfft12_k3:')
    L.append('    flw f0, 0(a0)'); L.append('    flw f1, 4(a0)'); L.append('    flw f2, 8(a0)')
    # a0=a2=x0, a1=(x0,0); b0=x1, b2=-x1, b1=(0,x1); c0=c2=x2, c1=(-x2,0)
    L.append('    fadd.s f3, f1, f2'); L.append('    fsub.s f4, f2, f1') # x1+x2, x2-x1
    L.append('    fadd.s f5, f0, f3'); L.append('    fsw f5, 0(a1)')    # X0 = x0+x1+x2
    L.append('    fadd.s f5, f0, f4'); L.append('    fsw f5, 4(a1)')    # X6 = x0-x1+x2
    L.append('    fnmsub.s f5, f24, f3, f0'); L.append('    fsw f5, 32(a1)') # X4r
    L.append('    fnmsub.s f5, f24, f4, f0'); L.append('    fsw f5, 16(a1)') # X2r
    L.append('    fmul.s f6, f25, f4'); L.append('    fsw f6, 36(a1)')   # X4i = -s3*(x1-x2) = s3*(x2-x1)
    L.append('    fmul.s f6, f25, f3'); L.append('    fneg.s f6, f6'); L.append('    fsw f6, 20(a1)') # X2i = -s3*(x1+x2)
    L.append('    fsub.s f5, f0, f2'); L.append('    fneg.s f6, f1')
    L.append('    fsw f5, 24(a1)'); L.append('    fsw f6, 28(a1)')      # X3 = (x0-x2, -x1)
    # k2=1: mr = x0 + 0.5*x2, mi = -0.5*x1, sr = s3*x1, -si = s3*x2
    L.append('    fmadd.s f5, f24, f2, f0')   # mr
    L.append('    fmul.s f6, f24, f1'); L.append('    fneg.s f6, f6')    # mi
    L.append('    fmul.s f7, f25, f1')        # sr
    L.append('    fmul.s f8, f25, f2')        # -si
    L.append('    fadd.s f9, f5, f7'); L.append('    fsub.s f10, f6, f8')
    L.append('    fsw f9, 8(a1)'); L.append('    fsw f10, 12(a1)')      # X1
    L.append('    fsub.s f9, f5, f7'); L.append('    fadd.s f10, f6, f8')
    L.append('    fsw f9, 40(a1)'); L.append('    fsw f10, 44(a1)')     # X5
    L.append('    ret')

    # --- h2r12: Hermitian packed [Z0, Z6, Z1..Z5] -> 12 real (PFA 3x4!) ---
    # k(k1, k2) = (4*k1 + 9*k2) mod 12:
    #   k2=0: [Z0, Z4, conj(Z4)] -> 3-pt h2r (real): u=2*Z4r, v=2*Z4i -> A0=Z0+u, A1=Z0-0.5*u+s3*v, A2=Z0-0.5*u-s3*v
    #   k2=2: [Z6, conj(Z2), Z2] -> 3-pt h2r (real): u=2*Z2r, v=-2*Z2i -> C0=Z6+u, C1=Z6-0.5*u+s3*v, C2=Z6-0.5*u-s3*v
    #   k2=1: [conj(Z3), Z1, Z5] -> 3-pt complex DFT -> B0, B1, B2 (and k2=3 is conj(k2=1)!)
    # Then for each n1 in {0,1,2}, 4-pt h2r([A[n1], B[n1], C[n1], conj(B[n1])]):
    #   s = A + C, d = A - C, br = 2*Br, bi = 2*Bi
    #   n2=0: s + br;  n2=2: s - br;  n2=1: d + bi;  n2=3: d - bi
    #   Stored to n = (4*n1 + 3*n2) mod 12:
    #     n1=0 -> [0, 3, 6, 9]; n1=1 -> [4, 7, 10, 1]; n1=2 -> [8, 11, 2, 5]!
    L.append('h2r12:')
    for i in range(12):
        L.append(f'    flw f{i}, {i*4}(a0)')
    # f0=Z0, f1=Z6, f2,3=Z1, f4,5=Z2, f6,7=Z3, f8,9=Z4, f10,11=Z5
    # A[0..2] in f12..f14 (from Z0=f0, Z4=f8,f9):
    L.append('    fadd.s f15, f8, f8'); L.append('    fadd.s f16, f9, f9')
    L.append('    fadd.s f12, f0, f15')                  # A0
    L.append('    fnmsub.s f17, f24, f15, f0')            # Z0 - 0.5*u
    L.append('    fmul.s f18, f25, f16')                  # s3*v
    L.append('    fadd.s f13, f17, f18'); L.append('    fsub.s f14, f17, f18') # A1, A2
    # C[0..2] in f15..f17 (from Z6=f1, conj(Z2)=(f4,-f5)):
    L.append('    fadd.s f18, f4, f4'); L.append('    fadd.s f19, f5, f5')
    L.append('    fadd.s f15, f1, f18')                  # C0
    L.append('    fnmsub.s f20, f24, f18, f1')
    L.append('    fmul.s f21, f25, f19')                  # s3*(2*Z2i) = -s3*v
    L.append('    fsub.s f16, f20, f21'); L.append('    fadd.s f17, f20, f21') # C1, C2
    # B[0..2] = 3-pt CFFT of (conj(Z3)=(f6,-f7), Z1=(f2,f3), Z5=(f10,f11)) -> store 2*B directly!
    L.append('    fneg.s f7, f7')
    L.append('    fadd.s f18, f2, f10'); L.append('    fadd.s f19, f3, f11')  # tr, ti
    L.append('    fsub.s f20, f2, f10'); L.append('    fsub.s f21, f3, f11')  # dr, di
    L.append('    fadd.s f0, f6, f18');  L.append('    fadd.s f1, f7, f19')   # B0
    L.append('    fnmsub.s f2, f24, f18, f6'); L.append('    fnmsub.s f3, f24, f19, f7') # mr, mi
    L.append('    fmul.s f4, f25, f21'); L.append('    fmul.s f5, f25, f20')  # sr, -si
    L.append('    fadd.s f8, f2, f4');   L.append('    fsub.s f9, f3, f5')    # B1
    L.append('    fsub.s f10, f2, f4');  L.append('    fadd.s f11, f3, f5')   # B2
    # 4-pt h2r for n1=0,1,2
    for n1, (ar, cr, br, bi, outs) in enumerate([
        (12, 15, 0, 1, (0, 3, 6, 9)),
        (13, 16, 8, 9, (4, 7, 10, 1)),
        (14, 17, 10, 11, (8, 11, 2, 5)),
    ]):
        L.append(f'    fadd.s f18, f{ar}, f{cr}')  # s
        L.append(f'    fsub.s f19, f{ar}, f{cr}')  # d
        L.append(f'    fadd.s f20, f{br}, f{br}')  # 2*Br
        L.append(f'    fadd.s f21, f{bi}, f{bi}')  # 2*Bi
        L.append('    fadd.s f22, f18, f20'); L.append(f'    fsw f22, {outs[0]*4}(a1)')
        L.append('    fsub.s f22, f18, f20'); L.append(f'    fsw f22, {outs[2]*4}(a1)')
        L.append('    fadd.s f22, f19, f21'); L.append(f'    fsw f22, {outs[1]*4}(a1)')
        L.append('    fsub.s f22, f19, f21'); L.append(f'    fsw f22, {outs[3]*4}(a1)')
    L.append('    ret')

    # --- cfft12: 12 complex (stride a2) -> 12 complex (stride a3), PFA 3x4 using 96B stack! ---
    L.append('cfft12:')
    L.append('    addi sp, sp, -96')
    # Load x[0..11] into sp[0..95] (stride a2 -> contiguous!)
    L.append('    mv t0, a0')
    for i in range(12):
        L.append('    lw t1, 0(t0)'); L.append('    lw t2, 4(t0)')
        L.append(f'    sw t1, {i*8}(sp)'); L.append(f'    sw t2, {i*8+4}(sp)')
        if i < 11:
            L.append('    add t0, t0, a2')
    # Stage 1: three 4-pt CFFTs in-place on sp:
    #   n1=0: [0,3,6,9], n1=1: [4,7,10,1], n1=2: [8,11,2,5]
    # Store back to same slots (slot[i] holds (n1, k2)!)
    for grp in [(0,3,6,9), (4,7,10,1), (8,11,2,5)]:
        for j, idx in enumerate(grp):
            L.append(f'    flw f{2*j}, {idx*8}(sp)'); L.append(f'    flw f{2*j+1}, {idx*8+4}(sp)')
        L.append('    fadd.s f8, f0, f4');  L.append('    fadd.s f9, f1, f5')
        L.append('    fsub.s f10, f0, f4'); L.append('    fsub.s f11, f1, f5')
        L.append('    fadd.s f12, f2, f6'); L.append('    fadd.s f13, f3, f7')
        L.append('    fsub.s f14, f2, f6'); L.append('    fsub.s f15, f3, f7')
        # k2=0, 2, 1, 3
        L.append('    fadd.s f0, f8, f12');  L.append('    fadd.s f1, f9, f13')
        L.append('    fsub.s f4, f8, f12');  L.append('    fsub.s f5, f9, f13')
        L.append('    fadd.s f2, f10, f15'); L.append('    fsub.s f3, f11, f14')
        L.append('    fsub.s f6, f10, f15'); L.append('    fadd.s f7, f11, f14')
        for j, idx in enumerate(grp):
            L.append(f'    fsw f{2*j}, {idx*8}(sp)'); L.append(f'    fsw f{2*j+1}, {idx*8+4}(sp)')
    # Stage 2: four 3-pt CFFTs along n1 (k2=0,1,2,3) -> write directly to dst!
    # k(k1, k2) = (4*k1 + 9*k2) mod 12:
    #   k2=0 (slots 0,4,8)   -> k = (0, 4, 8)
    #   k2=1 (slots 3,7,11)  -> k = (9, 1, 5)
    #   k2=2 (slots 6,10,2)  -> k = (6, 10, 2)
    #   k2=3 (slots 9,1,5)   -> k = (3, 7, 11)
    # Store back to sp[k*8] then copy to dst (or compute dst+k*a3 directly: 4*a3 in t1, 3*a3 in t2!)
    for slots, ks in [((0,4,8),(0,4,8)), ((3,7,11),(9,1,5)), ((6,10,2),(6,10,2)), ((9,1,5),(3,7,11))]:
        for j, s in enumerate(slots):
            L.append(f'    flw f{2*j}, {s*8}(sp)'); L.append(f'    flw f{2*j+1}, {s*8+4}(sp)')
        L.append('    fadd.s f6, f2, f4'); L.append('    fadd.s f7, f3, f5')    # tr, ti
        L.append('    fsub.s f8, f2, f4'); L.append('    fsub.s f9, f3, f5')    # dr, di
        L.append('    fadd.s f10, f0, f6'); L.append('    fadd.s f11, f1, f7')  # X(k1=0)
        L.append('    fnmsub.s f12, f24, f6, f0'); L.append('    fnmsub.s f13, f24, f7, f1')
        L.append('    fmul.s f14, f25, f9'); L.append('    fmul.s f15, f25, f8')
        L.append('    fadd.s f16, f12, f14'); L.append('    fsub.s f17, f13, f15') # X(k1=1)
        L.append('    fsub.s f18, f12, f14'); L.append('    fadd.s f19, f13, f15') # X(k1=2)
        for reg_p, k in zip([(10,11), (16,17), (18,19)], ks):
            L.append(f'    li t0, {k}'); L.append('    mul t0, t0, a3'); L.append('    add t0, a1, t0')
            L.append(f'    fsw f{reg_p[0]}, 0(t0)'); L.append(f'    fsw f{reg_p[1]}, 4(t0)')
    L.append('    addi sp, sp, 96')
    L.append('    ret')

    # --- cfft12_k5: 5 complex (stride a2) -> 12 complex (stride a3), ZERO stack!! ---
    L.append('cfft12_k5:')
    L.append('    mv t0, a0')
    for i in range(5):
        L.append(f'    flw f{2*i}, 0(t0)'); L.append(f'    flw f{2*i+1}, 4(t0)')
        if i < 4:
            L.append('    add t0, t0, a2')
    # Stage 1 (PFA 4-pt on 5 inputs: n1=0:[x0,x3,0,0], n1=1:[x4,0,0,x1], n1=2:[0,0,x2,0]):
    #   n1=0 -> k2=0: x0+x3, k2=1: x0-i*x3, k2=2: x0-x3, k2=3: x0+i*x3
    #   n1=1 -> k2=0: x4+x1, k2=1: x4+i*x1, k2=2: x4-x1, k2=3: x4-i*x1
    #   n1=2 -> k2=0: x2,    k2=1: -x2,     k2=2: x2,    k2=3: -x2
    # Precompute 3*a3 in t4, 4*a3 in t5 so all 12 output pointers need ZERO muls!
    L.append('    slli t5, a3, 2')          # 4 * a3
    L.append('    sub t4, t5, a3')          # 3 * a3
    # Helper: emit 3-pt CFFT on (a, b, c) where a=(ar,ai), b=(br,bi), c=(cr,ci) -> write to k=(k0, k1, k2)
    def _c3_to_dst(L, ar, ai, br, bi, cr, ci, k0_reg, k1_reg, k2_reg, neg_c=False):
        if neg_c:
            L.append(f'    fsub.s f14, f{br}, f{cr}'); L.append(f'    fsub.s f15, f{bi}, f{ci}')
            L.append(f'    fadd.s f16, f{br}, f{cr}'); L.append(f'    fadd.s f17, f{bi}, f{ci}')
        else:
            L.append(f'    fadd.s f14, f{br}, f{cr}'); L.append(f'    fadd.s f15, f{bi}, f{ci}')
            L.append(f'    fsub.s f16, f{br}, f{cr}'); L.append(f'    fsub.s f17, f{bi}, f{ci}')
        L.append(f'    fadd.s f18, f{ar}, f14'); L.append(f'    fadd.s f19, f{ai}, f15')
        L.append(f'    fsw f18, 0({k0_reg})'); L.append(f'    fsw f19, 4({k0_reg})')
        L.append(f'    fnmsub.s f18, f24, f14, f{ar}'); L.append(f'    fnmsub.s f19, f24, f15, f{ai}')
        L.append('    fmul.s f20, f25, f17'); L.append('    fmul.s f21, f25, f16')
        L.append('    fadd.s f22, f18, f20'); L.append('    fsub.s f23, f19, f21')
        L.append(f'    fsw f22, 0({k1_reg})'); L.append(f'    fsw f23, 4({k1_reg})')
        L.append('    fsub.s f22, f18, f20'); L.append('    fadd.s f23, f19, f21')
        L.append(f'    fsw f22, 0({k2_reg})'); L.append(f'    fsw f23, 4({k2_reg})')

    # k2=0 -> k=(0,4,8): a=x0+x3(f10,11), b=x4+x1(f12,13), c=x2(f4,5)
    L.append('    fadd.s f10, f0, f6'); L.append('    fadd.s f11, f1, f7')
    L.append('    fadd.s f12, f8, f2'); L.append('    fadd.s f13, f9, f3')
    L.append('    add t1, a1, t5'); L.append('    add t2, t1, t5') # k=4, k=8
    _c3_to_dst(L, 10, 11, 12, 13, 4, 5, 'a1', 't1', 't2', False)
    # k2=2 -> k=(6,10,2): a=x0-x3, b=x4-x1, c=x2
    L.append('    fsub.s f10, f0, f6'); L.append('    fsub.s f11, f1, f7')
    L.append('    fsub.s f12, f8, f2'); L.append('    fsub.s f13, f9, f3')
    L.append('    slli t0, a3, 1'); L.append('    add t3, a1, t0') # k=2
    L.append('    add t1, t3, t5'); L.append('    add t2, t1, t5') # k=6, k=10
    _c3_to_dst(L, 10, 11, 12, 13, 4, 5, 't1', 't2', 't3', False)
    # k2=1 -> k=(9,1,5): a=x0-i*x3=(x0r+x3i, x0i-x3r), b=x4+i*x1=(x4r-x1i, x4i+x1r), c=-x2
    L.append('    fadd.s f10, f0, f7'); L.append('    fsub.s f11, f1, f6')
    L.append('    fsub.s f12, f8, f3'); L.append('    fadd.s f13, f9, f2')
    L.append('    add t1, a1, a3'); L.append('    add t2, t1, t5'); L.append('    add t3, t2, t5') # k=1,5,9
    _c3_to_dst(L, 10, 11, 12, 13, 4, 5, 't3', 't1', 't2', True)
    # k2=3 -> k=(3,7,11): a=x0+i*x3=(x0r-x3i, x0i+x3r), b=x4-i*x1=(x4r+x1i, x4i-x1r), c=-x2
    L.append('    fsub.s f10, f0, f7'); L.append('    fadd.s f11, f1, f6')
    L.append('    fadd.s f12, f8, f3'); L.append('    fsub.s f13, f9, f2')
    L.append('    add t1, a1, t4'); L.append('    add t2, t1, t5'); L.append('    add t3, t2, t5') # k=3,7,11
    _c3_to_dst(L, 10, 11, 12, 13, 4, 5, 't1', 't2', 't3', True)
    L.append('    ret')

    # --- cfft12_k3: 3 complex (stride a2) -> 12 complex (stride a3), ZERO stack, ZERO 4-pt adds!! ---
    L.append('cfft12_k3:')
    L.append('    mv t0, a0')
    L.append('    flw f0, 0(t0)'); L.append('    flw f1, 4(t0)')
    L.append('    add t0, t0, a2')
    L.append('    flw f2, 0(t0)'); L.append('    flw f3, 4(t0)')
    L.append('    add t0, t0, a2')
    L.append('    flw f4, 0(t0)'); L.append('    flw f5, 4(t0)')
    L.append('    slli t5, a3, 2')
    L.append('    sub t4, t5, a3')
    # k2=0 -> k=(0,4,8): a=x0, b=x1, c=x2
    L.append('    add t1, a1, t5'); L.append('    add t2, t1, t5')
    _c3_to_dst(L, 0, 1, 2, 3, 4, 5, 'a1', 't1', 't2', False)
    # k2=2 -> k=(6,10,2): a=x0, b=-x1, c=x2
    L.append('    fneg.s f6, f2'); L.append('    fneg.s f7, f3')
    L.append('    slli t0, a3, 1'); L.append('    add t3, a1, t0')
    L.append('    add t1, t3, t5'); L.append('    add t2, t1, t5')
    _c3_to_dst(L, 0, 1, 6, 7, 4, 5, 't1', 't2', 't3', False)
    # k2=1 -> k=(9,1,5): a=x0, b=+i*x1=(-x1i, x1r), c=-x2
    L.append('    fneg.s f6, f3'); L.append('    fmv.s f7, f2')
    L.append('    add t1, a1, a3'); L.append('    add t2, t1, t5'); L.append('    add t3, t2, t5')
    _c3_to_dst(L, 0, 1, 6, 7, 4, 5, 't3', 't1', 't2', True)
    # k2=3 -> k=(3,7,11): a=x0, b=-i*x1=(x1i, -x1r), c=-x2
    L.append('    fmv.s f6, f3'); L.append('    fneg.s f7, f2')
    L.append('    add t1, a1, t4'); L.append('    add t2, t1, t5'); L.append('    add t3, t2, t5')
    _c3_to_dst(L, 0, 1, 6, 7, 4, 5, 't1', 't2', 't3', True)
    L.append('    ret')


# =============================================================================
# 4. N = 16 1D KERNELS (Radix-4x4, 3 consts: f24=sqrt(2)/2, f25=cos(pi/8), f26=sin(pi/8))
# =============================================================================
def _emit_n16_kernels(L):
    L.append('fft16_load_consts:')
    emit_fconst(L, 'f24', math.sqrt(0.5))
    emit_fconst(L, 'f25', math.cos(math.pi / 8.0))
    emit_fconst(L, 'f26', math.sin(math.pi / 8.0))
    L.append('    ret')

    # Helper: emit 16-pt CFFT on contiguous 128B buffer at sp[0..127] (in-place!)
    # Uses Radix-4 DIT: four 4-pt CFFTs (stride 4 -> groups [0,4,8,12], [1,5,9,13], [2,6,10,14], [3,7,11,15]),
    # then twiddle W16^(k1*k2) and four 4-pt CFFTs!
    def _emit_cfft16_inplace_sp(L):
        # Stage 1: four 4-pt CFFTs on [g, g+4, g+8, g+12] -> stored back to [g, g+4, g+8, g+12]!
        for g in range(4):
            idxs = [g, g+4, g+8, g+12]
            for j, idx in enumerate(idxs):
                L.append(f'    flw f{2*j}, {idx*8}(sp)'); L.append(f'    flw f{2*j+1}, {idx*8+4}(sp)')
            L.append('    fadd.s f8, f0, f4');  L.append('    fadd.s f9, f1, f5')
            L.append('    fsub.s f10, f0, f4'); L.append('    fsub.s f11, f1, f5')
            L.append('    fadd.s f12, f2, f6'); L.append('    fadd.s f13, f3, f7')
            L.append('    fsub.s f14, f2, f6'); L.append('    fsub.s f15, f3, f7')
            L.append('    fadd.s f0, f8, f12');  L.append('    fadd.s f1, f9, f13')
            L.append('    fsub.s f4, f8, f12');  L.append('    fsub.s f5, f9, f13')
            L.append('    fadd.s f2, f10, f15'); L.append('    fsub.s f3, f11, f14')
            L.append('    fsub.s f6, f10, f15'); L.append('    fadd.s f7, f11, f14')
            for j, idx in enumerate(idxs):
                L.append(f'    fsw f{2*j}, {idx*8}(sp)'); L.append(f'    fsw f{2*j+1}, {idx*8+4}(sp)')
        # Stage 2: for k1 = 0..3, read [k1*4+0, k1*4+1, k1*4+2, k1*4+3], apply W16^(k1*g) for g=1,2,3,
        # run 4-pt CFFT, and store to outputs k = k1 + 4*m (m=0..3) in sp[k*8]!
        # Wait: writing to k1+4*m overlaps with other k1! So write to sp[128 + k*8]!
        # Let's define exact W16^p multiplication in-place on (fr, fi) using f24=c45, f25=c225, f26=s225:
        def _mul_w16(L, fr, fi, p):
            p = p % 16
            if p == 0:
                return
            if p == 4: # -i: (fi, -fr)
                L.append(f'    fmv.s f16, f{fr}'); L.append(f'    fmv.s f{fr}, f{fi}'); L.append(f'    fneg.s f{fi}, f16')
            elif p == 8: # -1
                L.append(f'    fneg.s f{fr}, f{fr}'); L.append(f'    fneg.s f{fi}, f{fi}')
            elif p == 12: # +i: (-fi, fr)
                L.append(f'    fmv.s f16, f{fr}'); L.append(f'    fneg.s f{fr}, f{fi}'); L.append(f'    fmv.s f{fi}, f16')
            elif p == 2: # c45*(1-i)
                L.append(f'    fadd.s f16, f{fr}, f{fi}'); L.append(f'    fsub.s f17, f{fi}, f{fr}')
                L.append(f'    fmul.s f{fr}, f24, f16'); L.append(f'    fmul.s f{fi}, f24, f17')
            elif p == 6: # c45*(-1-i)
                L.append(f'    fsub.s f16, f{fi}, f{fr}'); L.append(f'    fadd.s f17, f{fr}, f{fi}'); L.append('    fneg.s f17, f17')
                L.append(f'    fmul.s f{fr}, f24, f16'); L.append(f'    fmul.s f{fi}, f24, f17')
            elif p == 1: # (c225, -s225)
                L.append(f'    fmul.s f16, f25, f{fr}'); L.append(f'    fmadd.s f16, f26, f{fi}, f16')
                L.append(f'    fmul.s f17, f25, f{fi}'); L.append(f'    fnmsub.s f17, f26, f{fr}, f17')
                L.append(f'    fmv.s f{fr}, f16'); L.append(f'    fmv.s f{fi}, f17')
            elif p == 3: # (s225, -c225)
                L.append(f'    fmul.s f16, f26, f{fr}'); L.append(f'    fmadd.s f16, f25, f{fi}, f16')
                L.append(f'    fmul.s f17, f26, f{fi}'); L.append(f'    fnmsub.s f17, f25, f{fr}, f17')
                L.append(f'    fmv.s f{fr}, f16'); L.append(f'    fmv.s f{fi}, f17')
            elif p == 9: # (-c225, +s225) = -W1
                L.append(f'    fmul.s f16, f25, f{fr}'); L.append(f'    fmadd.s f16, f26, f{fi}, f16'); L.append(f'    fneg.s f16, f16')
                L.append(f'    fmul.s f17, f25, f{fi}'); L.append(f'    fnmsub.s f17, f26, f{fr}, f17'); L.append(f'    fneg.s f17, f17')
                L.append(f'    fmv.s f{fr}, f16'); L.append(f'    fmv.s f{fi}, f17')
            else:
                raise ValueError(f'unexpected p={p}')
        for k1 in range(4):
            for g in range(4):
                idx = k1 * 4 + g
                L.append(f'    flw f{2*g}, {idx*8}(sp)'); L.append(f'    flw f{2*g+1}, {idx*8+4}(sp)')
                _mul_w16(L, 2*g, 2*g+1, k1 * g)
            L.append('    fadd.s f8, f0, f4');  L.append('    fadd.s f9, f1, f5')
            L.append('    fsub.s f10, f0, f4'); L.append('    fsub.s f11, f1, f5')
            L.append('    fadd.s f12, f2, f6'); L.append('    fadd.s f13, f3, f7')
            L.append('    fsub.s f14, f2, f6'); L.append('    fsub.s f15, f3, f7')
            L.append('    fadd.s f0, f8, f12');  L.append('    fadd.s f1, f9, f13')
            L.append('    fsub.s f4, f8, f12');  L.append('    fsub.s f5, f9, f13')
            L.append('    fadd.s f2, f10, f15'); L.append('    fsub.s f3, f11, f14')
            L.append('    fsub.s f6, f10, f15'); L.append('    fadd.s f7, f11, f14')
            for m in range(4):
                k = k1 + 4 * m
                L.append(f'    fsw f{2*m}, {128 + k*8}(sp)'); L.append(f'    fsw f{2*m+1}, {128 + k*8 + 4}(sp)')

    # --- cfft16: 16 complex (stride a2) -> 16 complex (stride a3) ---
    L.append('cfft16:')
    L.append('    addi sp, sp, -256')
    L.append('    mv t0, a0')
    for i in range(16):
        L.append('    lw t1, 0(t0)'); L.append('    lw t2, 4(t0)')
        L.append(f'    sw t1, {i*8}(sp)'); L.append(f'    sw t2, {i*8+4}(sp)')
        if i < 15:
            L.append('    add t0, t0, a2')
    _emit_cfft16_inplace_sp(L)
    L.append('    mv t0, a1')
    for i in range(16):
        L.append(f'    lw t1, {128+i*8}(sp)'); L.append(f'    lw t2, {128+i*8+4}(sp)')
        L.append('    sw t1, 0(t0)'); L.append('    sw t2, 4(t0)')
        if i < 15:
            L.append('    add t0, t0, a3')
    L.append('    addi sp, sp, 256')
    L.append('    ret')

    # --- cfft16_k3 / cfft16_k5: compact zero-padded entry into cfft16 (N=16 only used on large H/W>=11) ---
    for K in (3, 5):
        L.append(f'cfft16_k{K}:')
        L.append('    addi sp, sp, -256')
        L.append('    mv t0, a0')
        for i in range(K):
            L.append('    lw t1, 0(t0)'); L.append('    lw t2, 4(t0)')
            L.append(f'    sw t1, {i*8}(sp)'); L.append(f'    sw t2, {i*8+4}(sp)')
            if i < K - 1:
                L.append('    add t0, t0, a2')
        for i in range(K, 16):
            L.append(f'    sw zero, {i*8}(sp)'); L.append(f'    sw zero, {i*8+4}(sp)')
        _emit_cfft16_inplace_sp(L)
        L.append('    mv t0, a1')
        for i in range(16):
            L.append(f'    lw t1, {128+i*8}(sp)'); L.append(f'    lw t2, {128+i*8+4}(sp)')
            L.append('    sw t1, 0(t0)'); L.append('    sw t2, 4(t0)')
            if i < 15:
                L.append('    add t0, t0, a3')
        L.append('    addi sp, sp, 256')
        L.append('    ret')

    # --- rfft16: 16 real -> packed [X0, X8, X1r, X1i, ..., X7r, X7i] (via 8-pt CFFT trick! 2x faster!) ---
    # Pack z[n] = x[2n] + i*x[2n+1] (n=0..7), call cfft8(z) -> Z[0..7], then unpack X[0..8]!
    # Standard real-to-complex unpack:
    #   X[0] = Z0r + Z0i, X[8] = Z0r - Z0i
    #   For k=1..7: E[k] = 0.5*(Z[k] + conj(Z[8-k])), O[k] = -0.5*i*(Z[k] - conj(Z[8-k]))
    #               X[k] = E[k] + W16^k * O[k]
    # Note: W16^k for k=1..7: k=1:(c225,-s225), k=2:(c45,-c45), k=3:(s225,-c225), k=4:(0,-1),
    #                         k=5:(-s225,-c225), k=6:(-c45,-c45), k=7:(-c225,-s225)
    # Because x[2n], x[2n+1] are ALREADY contiguous at a0, z IS literally a0 with stride 8B!!
    L.append('rfft16:')
    L.append('    addi sp, sp, -80')
    L.append('    sw ra, 64(sp)')
    L.append('    sw a1, 68(sp)')
    L.append('    mv a1, sp')
    L.append('    li a2, 8')
    L.append('    li a3, 8')
    L.append('    jal ra, cfft8')        # Z[0..7] now in sp[0..63]! f24..f26 untouched!
    L.append('    lw a1, 68(sp)')
    L.append('    flw f0, 0(sp)'); L.append('    flw f1, 4(sp)')
    L.append('    fadd.s f2, f0, f1'); L.append('    fsub.s f3, f0, f1')
    L.append('    fsw f2, 0(a1)'); L.append('    fsw f3, 4(a1)')   # X0, X8
    # k=4: Z[4] -> E4=(Z4r, 0), O4=(Z4i, 0), W16^4=-i -> X4=(Z4r, -Z4i)!
    L.append('    flw f0, 32(sp)'); L.append('    flw f1, 36(sp)'); L.append('    fneg.s f1, f1')
    L.append('    fsw f0, 32(a1)'); L.append('    fsw f1, 36(a1)') # X4
    emit_fconst(L, 'f23', 0.5)
    # Pairs (k, 8-k) for k=1,2,3:
    #   Let Zk=(a,b), Z_{8-k}=(c,d)
    #   Er = 0.5*(a+c), Ei = 0.5*(b-d), Or = 0.5*(b+d), Oi = 0.5*(c-a)
    #   Note: W16^k = (wr, -wi) -> W16^k * O = (wr*Or + wi*Oi, wr*Oi - wi*Or)
    #   X[k]   = (Er + tr, Ei + ti)
    #   X[8-k] = (Er - tr, -Ei + ti)  (since E[8-k]=conj(E[k]), W16^{8-k}=-conj(W16^k), O[8-k]=conj(O[k]) ->
    #            W16^{8-k}*O[8-k] = -conj(W16^k * O) = (-tr, +ti)!!)
    for k, wreg_r, wreg_i in [(1, 'f25', 'f26'), (2, 'f24', 'f24'), (3, 'f26', 'f25')]:
        L.append(f'    flw f0, {k*8}(sp)'); L.append(f'    flw f1, {k*8+4}(sp)')
        L.append(f'    flw f2, {(8-k)*8}(sp)'); L.append(f'    flw f3, {(8-k)*8+4}(sp)')
        L.append('    fadd.s f4, f0, f2'); L.append('    fmul.s f4, f4, f23') # Er
        L.append('    fsub.s f5, f1, f3'); L.append('    fmul.s f5, f5, f23') # Ei
        L.append('    fadd.s f6, f1, f3'); L.append('    fmul.s f6, f6, f23') # Or
        L.append('    fsub.s f7, f2, f0'); L.append('    fmul.s f7, f7, f23') # Oi
        L.append(f'    fmul.s f8, {wreg_r}, f6'); L.append(f'    fmadd.s f8, {wreg_i}, f7, f8')   # tr
        L.append(f'    fmul.s f9, {wreg_r}, f7'); L.append(f'    fnmsub.s f9, {wreg_i}, f6, f9')  # ti
        L.append('    fadd.s f10, f4, f8'); L.append('    fadd.s f11, f5, f9')
        L.append(f'    fsw f10, {k*8}(a1)'); L.append(f'    fsw f11, {k*8+4}(a1)')
        L.append('    fsub.s f10, f4, f8'); L.append('    fsub.s f11, f9, f5')
        L.append(f'    fsw f10, {(8-k)*8}(a1)'); L.append(f'    fsw f11, {(8-k)*8+4}(a1)')
    L.append('    lw ra, 64(sp)')
    L.append('    addi sp, sp, 80')
    L.append('    ret')

    for K in (3, 5):
        L.append(f'rfft16_k{K}:')
        L.append('    addi sp, sp, -80')
        L.append('    sw ra, 64(sp)')
        for i in range(K):
            L.append(f'    lw t0, {i*4}(a0)'); L.append(f'    sw t0, {i*4}(sp)')
        for i in range(K, 16):
            L.append(f'    sw zero, {i*4}(sp)')
        L.append('    mv a0, sp')
        L.append('    jal ra, rfft16')
        L.append('    lw ra, 64(sp)')
        L.append('    addi sp, sp, 80')
        L.append('    ret')

    # --- h2r16: Hermitian packed [X0, X8, X1..X7] -> 16 real (via 8-pt CFFT trick!) ---
    # Exact inverse of rfft16 unpack (without 1/16 scale, forward DFT of Hermitian Z):
    #   Z[k] = E[k] + conj(W16^k) * O[k]? Wait: forward DFT of Hermitian X[0..15]:
    #   Let z[n] = y[2n] + i*y[2n+1] (n=0..7) where y[m] = sum_{k=0}^{15} X[k] W16^{k*m}.
    #   Then Z[k] (forward 8-pt DFT of z? Wait: sum_{n=0}^7 z[n] W8^{kn} = ... No, we want z[n] FROM X[k]!):
    #   Since y[m] = (DFT16(X))[m], notice y[2n] = sum_{k=0}^7 (X[k] + X[k+8]) W8^{kn}
    #   and y[2n+1] = sum_{k=0}^7 (X[k] - X[k+8]) W16^k W8^{kn}!
    #   So z[n] = y[2n] + i*y[2n+1] = sum_{k=0}^7 [ (X[k]+X[k+8]) + i*(X[k]-X[k+8])*W16^k ] W8^{kn}
    #           = cfft8( U )[n], where U[k] = (X[k]+X[k+8]) + i*(X[k]-X[k+8])*W16^k (k=0..7),
    #           with X[k+8] = conj(X[8-k])!!
    #   Check k=0: X[0]+X[8] + i*(X[0]-X[8]) -> U[0] = (X0+X8, X0-X8)!
    #   Check k=4: X[4]+conj(X[4]) = 2*X4r; X[4]-conj(X[4]) = 2i*X4i; W16^4=-i -> i*(2i*X4i)*(-i) = +2i*X4i!
    #              Wait: i*(2i) = -2, (-2)*(-i) = +2i -> U[4] = (2*X4r, 2*X4i)!!
    #   Check k in {1,2,3,5,6,7}: let A = X[k], B = conj(X[8-k]) -> S = A+B, D = A-B!
    #              i * W16^k = i*(wr - i*wi) = (wi, wr)!
    #              U[k] = S + (wi + i*wr) * D = (Sr + wi*Dr - wr*Di, Si + wr*Dr + wi*Di)!!
    L.append('h2r16:')
    L.append('    addi sp, sp, -80')
    L.append('    sw ra, 64(sp)')
    L.append('    sw a1, 68(sp)')
    # k=0 -> sp[0..7]
    L.append('    flw f0, 0(a0)'); L.append('    flw f1, 4(a0)')
    L.append('    fadd.s f2, f0, f1'); L.append('    fsub.s f3, f0, f1')
    L.append('    fsw f2, 0(sp)'); L.append('    fsw f3, 4(sp)')
    # k=4 -> sp[32..39]
    L.append('    flw f0, 32(a0)'); L.append('    flw f1, 36(a0)')
    L.append('    fadd.s f0, f0, f0'); L.append('    fadd.s f1, f1, f1')
    L.append('    fsw f0, 32(sp)'); L.append('    fsw f1, 36(sp)')
    # k=1,2,3 and 8-k=7,6,5:
    # For k in {1,2,3}, W16^k = (wr, -wi); for 8-k, W16^{8-k} = (-wr, -wi)!
    for k, wr, wi in [(1, 'f25', 'f26'), (2, 'f24', 'f24'), (3, 'f26', 'f25')]:
        L.append(f'    flw f0, {k*8}(a0)'); L.append(f'    flw f1, {k*8+4}(a0)')
        L.append(f'    flw f2, {(8-k)*8}(a0)'); L.append(f'    flw f3, {(8-k)*8+4}(a0)')
        # For k: A=(f0,f1), B=(f2,-f3) -> Sr=f0+f2, Si=f1-f3, Dr=f0-f2, Di=f1+f3
        L.append('    fadd.s f4, f0, f2'); L.append('    fsub.s f5, f1, f3') # S
        L.append('    fsub.s f6, f0, f2'); L.append('    fadd.s f7, f1, f3') # D
        # U[k]: (Sr + wi*Dr - wr*Di, Si + wr*Dr + wi*Di)
        L.append(f'    fmadd.s f8, {wi}, f6, f4'); L.append(f'    fnmsub.s f8, {wr}, f7, f8')
        L.append(f'    fmadd.s f9, {wr}, f6, f5'); L.append(f'    fmadd.s f9, {wi}, f7, f9')
        L.append(f'    fsw f8, {k*8}(sp)'); L.append(f'    fsw f9, {k*8+4}(sp)')
        # For 8-k: A=(f2,f3), B=(f0,-f1) -> S'=(Sr, -Si), D'=(-Dr, Di), wr'=-wr, wi'=wi
        # U[8-k]: (Sr + wi*(-Dr) - (-wr)*Di, -Si + (-wr)*(-Dr) + wi*Di)
        #       = (Sr - wi*Dr + wr*Di, -Si + wr*Dr + wi*Di)
        L.append(f'    fnmsub.s f8, {wi}, f6, f4'); L.append(f'    fmadd.s f8, {wr}, f7, f8')
        L.append('    fneg.s f5, f5')
        L.append(f'    fmadd.s f9, {wr}, f6, f5'); L.append(f'    fmadd.s f9, {wi}, f7, f9')
        L.append(f'    fsw f8, {(8-k)*8}(sp)'); L.append(f'    fsw f9, {(8-k)*8+4}(sp)')
    # Call cfft8(sp -> dst_a1, stride 8, stride 8) -> outputs y[2n] at 8*n, y[2n+1] at 8*n+4 = contiguous y[0..15]!!
    L.append('    mv a0, sp')
    L.append('    lw a1, 68(sp)')
    L.append('    li a2, 8')
    L.append('    li a3, 8')
    L.append('    jal ra, cfft8')
    L.append('    lw ra, 64(sp)')
    L.append('    addi sp, sp, 80')
    L.append('    ret')


# =============================================================================
# 5. FREQUENCY-DOMAIN GEMM KERNELS (CONJUGATE CORRELATION: conj(M) += conj(V) * U!)
#    Formula: (Vr - i*Vi)*(Ur + i*Ui) = (Vr*Ur + Vi*Ui) + i*(Vr*Ui - Vi*Ur)
# =============================================================================
def _emit_fft_gemm_kernels(L):
    # --- 1) fft_rgemm_4: 4 real slices (4 oc x B tiles) ---
    # Args: a0=U_r ([4][CB][4]), a1=V_r ([4][CB][B]), a2=M_r ([4][4][B]), a3=CB, a4=B, a5=accum
    L.append('fft_rgemm_4:')
    L.append('    li t0, 1')
    L.append('    bne a4, t0, .L_frg_gen')
    # Fast B == 1 path (ZERO s* saves!)
    L.append('    li t0, 4')
    L.append('.L_fr1_s:')
    L.append('    bnez a5, .L_fr1_ld')
    for r in range(4):
        L.append(f'    fmv.w.x f{r}, zero')
    L.append('    j .L_fr1_k')
    L.append('.L_fr1_ld:')
    for r in range(4):
        L.append(f'    flw f{r}, {r*4}(a2)')
    L.append('.L_fr1_k:')
    L.append('    mv t1, a3')
    L.append('.L_fr1_c:')
    L.append('    flw f4, 0(a1)')
    for r in range(4):
        L.append(f'    flw f{5+r}, {r*4}(a0)')
    for r in range(4):
        L.append(f'    fmadd.s f{r}, f{5+r}, f4, f{r}')
    L.append('    addi a0, a0, 16')
    L.append('    addi a1, a1, 4')
    L.append('    addi t1, t1, -1')
    L.append('    bnez t1, .L_fr1_c')
    for r in range(4):
        L.append(f'    fsw f{r}, {r*4}(a2)')
    L.append('    addi a2, a2, 16')
    L.append('    addi t0, t0, -1')
    L.append('    bnez t0, .L_fr1_s')
    L.append('    ret')

    # General B >= 2 real GEMM (1-by-1 over b = 0..B-1; only 4 slices so tiny!)
    L.append('.L_frg_gen:')
    L.append('    addi sp, sp, -32')
    for i in range(7):
        L.append(f'    sw s{i}, {i*4}(sp)')
    L.append('    mv s0, a0')       # U_s
    L.append('    mv s1, a1')       # V_s
    L.append('    mv s2, a2')       # M_s
    L.append('    slli s3, a4, 2')  # B * 4 (M row stride = V c-stride)
    L.append('    slli s4, a3, 4')  # CB * 16 (U slice stride)
    L.append('    mul s5, a3, s3')  # CB * B * 4 (V slice stride)
    L.append('    li s6, 4')
    L.append('.L_frg_s:')
    L.append('    li t0, 0')
    L.append('.L_frg_b:')
    L.append('    slli t1, t0, 2')
    L.append('    add t2, s2, t1')
    L.append('    add t3, t2, s3')
    L.append('    add t4, t3, s3')
    L.append('    add t5, t4, s3')
    L.append('    bnez a5, .L_frgb_ld')
    for r in range(4):
        L.append(f'    fmv.w.x f{r}, zero')
    L.append('    j .L_frgb_k')
    L.append('.L_frgb_ld:')
    for r, reg in enumerate(['t2', 't3', 't4', 't5']):
        L.append(f'    flw f{r}, 0({reg})')
    L.append('.L_frgb_k:')
    L.append('    mv a0, s0')
    L.append('    add a1, s1, t1')
    L.append('    mv t6, a3')
    L.append('.L_frgb_c:')
    L.append('    flw f4, 0(a1)')
    for r in range(4):
        L.append(f'    flw f{5+r}, {r*4}(a0)')
    for r in range(4):
        L.append(f'    fmadd.s f{r}, f{5+r}, f4, f{r}')
    L.append('    addi a0, a0, 16')
    L.append('    add a1, a1, s3')
    L.append('    addi t6, t6, -1')
    L.append('    bnez t6, .L_frgb_c')
    for r, reg in enumerate(['t2', 't3', 't4', 't5']):
        L.append(f'    fsw f{r}, 0({reg})')
    L.append('    addi t0, t0, 1')
    L.append('    blt t0, a4, .L_frg_b')
    L.append('    add s0, s0, s4')
    L.append('    add s1, s1, s5')
    L.append('    slli t1, s3, 2')
    L.append('    add s2, s2, t1')
    L.append('    addi s6, s6, -1')
    L.append('    bnez s6, .L_frg_s')
    for i in range(7):
        L.append(f'    lw s{i}, {i*4}(sp)')
    L.append('    addi sp, sp, 32')
    L.append('    ret')

    # --- 2) fft_cgemm_b1: specialized B==1, 4 oc x 2 freqs at once (unrolled c x2! ZERO tail since n_cplx is even!) ---
    # Args: a0=U_c ([n_cplx][CB][4][2]), a1=V_c ([n_cplx][CB][2]), a2=M_c ([n_cplx][4][2]), a3=CB, a4=n_cplx, a5=accum
    # Conjugate correlation: Mr += Vr*Ur + Vi*Ui; Mi += Vr*Ui - Vi*Ur!
    # Uses f0..f21, ZERO s* saves!
    L.append('fft_cgemm_b1:')
    L.append('    srli t0, a4, 1')   # n_cplx / 2 pairs of frequencies!
    L.append('    slli t5, a3, 5')   # U_c_stride = CB * 32
    L.append('    slli t6, a3, 3')   # V_c_stride = CB * 8
    L.append('.L_fcb1_s:')
    # Load/zero 16 accs: f0..f7 = freq f (4 oc x 2), f8..f15 = freq f+1 (4 oc x 2)
    L.append('    bnez a5, .L_fcb1_ld')
    for i in range(16):
        L.append(f'    fmv.w.x f{i}, zero')
    L.append('    j .L_fcb1_k')
    L.append('.L_fcb1_ld:')
    for i in range(16):
        L.append(f'    flw f{i}, {i*4}(a2)')
    L.append('.L_fcb1_k:')
    L.append('    add t2, a0, t5')   # U_c[f+1]
    L.append('    add t3, a1, t6')   # V_c[f+1]
    L.append('    srli t1, a3, 1')   # CB / 2
    L.append('    beqz t1, .L_fcb1_kt')
    L.append('.L_fcb1_c2:')
    for u in range(2):
        # Freq f:
        L.append(f'    flw f16, {u*8}(a1)')     # Vr0
        L.append(f'    flw f17, {u*8+4}(a1)')   # Vi0
        for r in range(4):
            L.append(f'    flw f18, {u*32+r*8}(a0)')
            L.append(f'    flw f19, {u*32+r*8+4}(a0)')
            L.append(f'    fmadd.s f{2*r}, f18, f16, f{2*r}')
            L.append(f'    fmadd.s f{2*r}, f19, f17, f{2*r}')
            L.append(f'    fmadd.s f{2*r+1}, f19, f16, f{2*r+1}')
            L.append(f'    fnmsub.s f{2*r+1}, f18, f17, f{2*r+1}')
        # Freq f+1:
        L.append(f'    flw f16, {u*8}(t3)')     # Vr1
        L.append(f'    flw f17, {u*8+4}(t3)')   # Vi1
        for r in range(4):
            L.append(f'    flw f18, {u*32+r*8}(t2)')
            L.append(f'    flw f19, {u*32+r*8+4}(t2)')
            L.append(f'    fmadd.s f{8+2*r}, f18, f16, f{8+2*r}')
            L.append(f'    fmadd.s f{8+2*r}, f19, f17, f{8+2*r}')
            L.append(f'    fmadd.s f{8+2*r+1}, f19, f16, f{8+2*r+1}')
            L.append(f'    fnmsub.s f{8+2*r+1}, f18, f17, f{8+2*r+1}')
    L.append('    addi a0, a0, 64')
    L.append('    addi t2, t2, 64')
    L.append('    addi a1, a1, 16')
    L.append('    addi t3, t3, 16')
    L.append('    addi t1, t1, -1')
    L.append('    bnez t1, .L_fcb1_c2')
    L.append('.L_fcb1_kt:')
    L.append('    andi t1, a3, 1')
    L.append('    beqz t1, .L_fcb1_st')
    L.append('    flw f16, 0(a1)'); L.append('    flw f17, 4(a1)')
    for r in range(4):
        L.append(f'    flw f18, {r*8}(a0)'); L.append(f'    flw f19, {r*8+4}(a0)')
        L.append(f'    fmadd.s f{2*r}, f18, f16, f{2*r}')
        L.append(f'    fmadd.s f{2*r}, f19, f17, f{2*r}')
        L.append(f'    fmadd.s f{2*r+1}, f19, f16, f{2*r+1}')
        L.append(f'    fnmsub.s f{2*r+1}, f18, f17, f{2*r+1}')
    L.append('    flw f16, 0(t3)'); L.append('    flw f17, 4(t3)')
    for r in range(4):
        L.append(f'    flw f18, {r*8}(t2)'); L.append(f'    flw f19, {r*8+4}(t2)')
        L.append(f'    fmadd.s f{8+2*r}, f18, f16, f{8+2*r}')
        L.append(f'    fmadd.s f{8+2*r}, f19, f17, f{8+2*r}')
        L.append(f'    fmadd.s f{8+2*r+1}, f19, f16, f{8+2*r+1}')
        L.append(f'    fnmsub.s f{8+2*r+1}, f18, f17, f{8+2*r+1}')
    L.append('    addi t2, t2, 32')
    L.append('    addi t3, t3, 8')
    L.append('.L_fcb1_st:')
    for i in range(16):
        L.append(f'    fsw f{i}, {i*4}(a2)')
    # Advance a0 = t2 (now points to U_c[f+2]!), a1 = t3 (now points to V_c[f+2]!), a2 += 64!
    L.append('    mv a0, t2')
    L.append('    mv a1, t3')
    L.append('    addi a2, a2, 64')
    L.append('    addi t0, t0, -1')
    L.append('    bnez t0, .L_fcb1_s')
    L.append('    ret')

    # --- 3) fft_cgemm_gen: general B >= 2 (4 oc x 2 batches = 1.44 insts/FMA + 4x1 tail) ---
    # Args: a0=U_c ([n_cplx][CB][4][2]), a1=V_c ([n_cplx][CB][B][2]), a2=M_c ([n_cplx][4][B][2]),
    #       a3=CB, a4=B, a5=n_cplx, a6=accum
    L.append('fft_cgemm_gen:')
    L.append('    addi sp, sp, -40')
    for i in range(9):
        L.append(f'    sw s{i}, {i*4}(sp)')
    L.append('    mv s0, a0')       # U_s
    L.append('    mv s1, a1')       # V_s
    L.append('    mv s2, a2')       # M_s
    L.append('    mv s3, a3')       # CB
    L.append('    mv s4, a4')       # B
    L.append('    slli s5, a4, 3')  # B * 8
    L.append('    slli s6, a3, 5')  # CB * 32
    L.append('    mul s7, s3, s5')  # CB * B * 8
    L.append('    mv s8, a5')       # n_cplx
    L.append('.L_fcg_s:')
    L.append('    li t0, 0')
    L.append('.L_fcg_b:')
    L.append('    sub t1, s4, t0')
    L.append('    li t2, 2')
    L.append('    blt t1, t2, .L_fcg_b1')
    L.append('    slli t1, t0, 3')
    L.append('    add t2, s2, t1')
    L.append('    add t3, t2, s5')
    L.append('    add t4, t3, s5')
    L.append('    add t5, t4, s5')
    L.append('    bnez a6, .L_fcg2_ld')
    for i in range(16):
        L.append(f'    fmv.w.x f{i}, zero')
    L.append('    j .L_fcg2_k')
    L.append('.L_fcg2_ld:')
    for r, reg in enumerate(['t2', 't3', 't4', 't5']):
        for c in range(4):
            L.append(f'    flw f{4*r+c}, {c*4}({reg})')
    L.append('.L_fcg2_k:')
    L.append('    mv a0, s0')
    L.append('    add a1, s1, t1')
    L.append('    mv t6, s3')
    L.append('.L_fcg2_c:')
    L.append('    flw f16, 0(a1)'); L.append('    flw f17, 4(a1)')
    L.append('    flw f18, 8(a1)'); L.append('    flw f19, 12(a1)')
    for r in range(4):
        L.append(f'    flw f20, {r*8}(a0)'); L.append(f'    flw f21, {r*8+4}(a0)')
        L.append(f'    fmadd.s f{4*r}, f20, f16, f{4*r}')
        L.append(f'    fmadd.s f{4*r}, f21, f17, f{4*r}')
        L.append(f'    fmadd.s f{4*r+1}, f21, f16, f{4*r+1}')
        L.append(f'    fnmsub.s f{4*r+1}, f20, f17, f{4*r+1}')
        L.append(f'    fmadd.s f{4*r+2}, f20, f18, f{4*r+2}')
        L.append(f'    fmadd.s f{4*r+2}, f21, f19, f{4*r+2}')
        L.append(f'    fmadd.s f{4*r+3}, f21, f18, f{4*r+3}')
        L.append(f'    fnmsub.s f{4*r+3}, f20, f19, f{4*r+3}')
    L.append('    addi a0, a0, 32')
    L.append('    add a1, a1, s5')
    L.append('    addi t6, t6, -1')
    L.append('    bnez t6, .L_fcg2_c')
    for r, reg in enumerate(['t2', 't3', 't4', 't5']):
        for c in range(4):
            L.append(f'    fsw f{4*r+c}, {c*4}({reg})')
    L.append('    addi t0, t0, 2')
    L.append('    blt t0, s4, .L_fcg_b')
    L.append('    j .L_fcg_snext')
    # 4x1 batch tail
    L.append('.L_fcg_b1:')
    L.append('    slli t1, t0, 3')
    L.append('    add t2, s2, t1')
    L.append('    add t3, t2, s5')
    L.append('    add t4, t3, s5')
    L.append('    add t5, t4, s5')
    L.append('    bnez a6, .L_fcg1_ld')
    for i in range(8):
        L.append(f'    fmv.w.x f{i}, zero')
    L.append('    j .L_fcg1_k')
    L.append('.L_fcg1_ld:')
    for r, reg in enumerate(['t2', 't3', 't4', 't5']):
        L.append(f'    flw f{2*r}, 0({reg})'); L.append(f'    flw f{2*r+1}, 4({reg})')
    L.append('.L_fcg1_k:')
    L.append('    mv a0, s0')
    L.append('    add a1, s1, t1')
    L.append('    mv t6, s3')
    L.append('.L_fcg1_c:')
    L.append('    flw f16, 0(a1)'); L.append('    flw f17, 4(a1)')
    for r in range(4):
        L.append(f'    flw f20, {r*8}(a0)'); L.append(f'    flw f21, {r*8+4}(a0)')
        L.append(f'    fmadd.s f{2*r}, f20, f16, f{2*r}')
        L.append(f'    fmadd.s f{2*r}, f21, f17, f{2*r}')
        L.append(f'    fmadd.s f{2*r+1}, f21, f16, f{2*r+1}')
        L.append(f'    fnmsub.s f{2*r+1}, f20, f17, f{2*r+1}')
    L.append('    addi a0, a0, 32')
    L.append('    add a1, a1, s5')
    L.append('    addi t6, t6, -1')
    L.append('    bnez t6, .L_fcg1_c')
    for r, reg in enumerate(['t2', 't3', 't4', 't5']):
        L.append(f'    fsw f{2*r}, 0({reg})'); L.append(f'    fsw f{2*r+1}, 4({reg})')
    L.append('.L_fcg_snext:')
    L.append('    add s0, s0, s6')
    L.append('    add s1, s1, s7')
    L.append('    slli t1, s5, 2')
    L.append('    add s2, s2, t1')
    L.append('    addi s8, s8, -1')
    L.append('    bnez s8, .L_fcg_s')
    for i in range(9):
        L.append(f'    lw s{i}, {i*4}(sp)')
    L.append('    addi sp, sp, 40')
    L.append('    ret')


# =============================================================================
# 6. MAIN ENGINE: conv2d_fft2d (SEPARABLE SINGLE-TILE 2D REAL FFT!)
#    Inputs: s11 -> hdr struct (0:batch, 4:H, 8:W, 12:Cin, 16:Cout, 20:K, 24:feat, 28:wt, 32:out, 36:avail_ws)
#    Precondition: K in {3, 5}, H+K-1 <= 16, W+K-1 <= 16.
#    Fallback: jumps to conv2d_nchw_direct if workspace cannot fit!
#
#    Packed frequency index order (total 4 real + n_cplx complex):
#      Real slices (0..3):
#        0: (0, 0)    [col 0, u=0]
#        1: (H2, 0)   [col 0, u=H2]
#        2: (0, W2)   [col W2, u=0]
#        3: (H2, W2)  [col W2, u=H2]
#      Complex slices (0 .. n_cplx-1):
#        0 .. H2-2:                    col 0,  u = 1 .. H2-1
#        H2-1 .. 2*(H2-1)-1:           col W2, u = 1 .. H2-1
#        2*(H2-1) + (v-1)*Nh + u:      col v in 1..W2-1, u = 0 .. Nh-1
# =============================================================================
def emit_fft2d_engine(L):
    _emit_n8_kernels(L)
    _emit_n10_kernels(L)
    _emit_n12_kernels(L)
    _emit_n16_kernels(L)

    # Control frame off s10 (160 bytes):
    #   0:ra, 4:Nh, 8:Nw, 12:H2, 16:W2, 20:F_tot, 24:n_cplx, 28:pad,
    #   32:CB_u, 36:alloc_bytes, 40:tmp_2d (1024B = max 16x16x4), 44:tmp_1d (128B = max 16x8),
    #   48:V_r, 52:V_c, 56:U_r, 60:U_c, 64:M_r, 68:M_c,
    #   72:V_r_stride (Cin*B*4), 76:V_c_stride (Cin*B*8),
    #   80:fn_load_w, 84:fn_rfft_w, 88:fn_rfft_wk, 92:fn_h2r_w,
    #   96:fn_load_h, 100:fn_rfft_h, 104:fn_rfft_hk, 108:fn_cfft_h, 112:fn_cfft_hk, 116:fn_h2r_h,
    #   120:inv_scale_bits (float32 1/(Nh*Nw)),
    #   124:oc0, 128:cur_OCB, 132:c0, 136:cur_CB, 140:U_r_stride, 144:U_c_stride,
    #   148:feat_row_bytes, 152:feat_batch_bytes, 156:out_ch_bytes
    L.append('conv2d_fft2d:')
    L.append('    addi sp, sp, -160')
    L.append('    mv s10, sp')
    L.append('    sw ra, 0(s10)')
    L.append('    lw s0, 0(s11)')       # B (batch)
    L.append('    lw s1, 4(s11)')       # H
    L.append('    lw s2, 8(s11)')       # W
    L.append('    lw s3, 12(s11)')      # Cin
    L.append('    lw s4, 16(s11)')      # Cout
    L.append('    lw s5, 20(s11)')      # K (3 or 5)
    L.append('    srli t0, s5, 1')
    L.append('    sw t0, 28(s10)')      # pad

    # Select Nh = min_in_{8,10,12,16}(H + K - 1) and Nw = min_in_{8,10,12,16}(W + K - 1)
    def _emit_pick_n(L, dim_reg, out_off, lbl_pfx):
        L.append(f'    add t0, {dim_reg}, s5')
        L.append('    addi t0, t0, -1')
        L.append('    li t1, 8')
        L.append(f'    ble t0, t1, {lbl_pfx}_ok')
        L.append('    li t1, 10')
        L.append(f'    ble t0, t1, {lbl_pfx}_ok')
        L.append('    li t1, 12')
        L.append(f'    ble t0, t1, {lbl_pfx}_ok')
        L.append('    li t1, 16')
        L.append(f'    ble t0, t1, {lbl_pfx}_ok')
        L.append('    j .L_f2_fallback')
        L.append(f'{lbl_pfx}_ok:')
        L.append(f'    sw t1, {out_off}(s10)')

    _emit_pick_n(L, 's1', 4, '.L_f2_nh')
    _emit_pick_n(L, 's2', 8, '.L_f2_nw')
    L.append('    lw t0, 4(s10)')       # Nh
    L.append('    lw t1, 8(s10)')       # Nw
    L.append('    srli t2, t0, 1'); L.append('    sw t2, 12(s10)')  # H2
    L.append('    srli t2, t1, 1'); L.append('    sw t2, 16(s10)')  # W2
    L.append('    mul t2, t0, t1'); L.append('    sw t2, 20(s10)')  # F_tot = Nh * Nw
    L.append('    addi t3, t2, -4')
    L.append('    srli t3, t3, 1'); L.append('    sw t3, 24(s10)')  # n_cplx = (F_tot - 4) / 2
    # Compute float32(1.0 / F_tot) directly via fcvt.s.w + fdiv.s!
    L.append('    fcvt.s.w f0, t2')
    emit_fconst(L, 'f1', 1.0, 't3')
    L.append('    fdiv.s f0, f1, f0')
    L.append('    fmv.x.w t3, f0')
    L.append('    sw t3, 120(s10)')     # inv_scale_bits

    # Resolve function pointers for Nw (row transforms) and Nh (col transforms)
    def _emit_resolve_w(L):
        L.append('    lw t0, 8(s10)')
        for N in (8, 10, 12, 16):
            L.append(f'    li t1, {N}')
            L.append(f'    bne t0, t1, .L_f2_rw_{N}')
            L.append(f'    lla t2, fft{N}_load_consts'); L.append('    sw t2, 80(s10)')
            L.append(f'    lla t2, rfft{N}');            L.append('    sw t2, 84(s10)')
            L.append(f'    lla t2, h2r{N}');             L.append('    sw t2, 92(s10)')
            L.append('    li t1, 3')
            L.append(f'    bne s5, t1, .L_f2_rwk5_{N}')
            L.append(f'    lla t2, rfft{N}_k3');         L.append('    sw t2, 88(s10)')
            L.append('    j .L_f2_rw_done')
            L.append(f'.L_f2_rwk5_{N}:')
            L.append(f'    lla t2, rfft{N}_k5');         L.append('    sw t2, 88(s10)')
            L.append('    j .L_f2_rw_done')
            L.append(f'.L_f2_rw_{N}:')
        L.append('.L_f2_rw_done:')

    def _emit_resolve_h(L):
        L.append('    lw t0, 4(s10)')
        for N in (8, 10, 12, 16):
            L.append(f'    li t1, {N}')
            L.append(f'    bne t0, t1, .L_f2_rh_{N}')
            L.append(f'    lla t2, fft{N}_load_consts'); L.append('    sw t2, 96(s10)')
            L.append(f'    lla t2, rfft{N}');            L.append('    sw t2, 100(s10)')
            L.append(f'    lla t2, cfft{N}');            L.append('    sw t2, 108(s10)')
            L.append(f'    lla t2, h2r{N}');             L.append('    sw t2, 116(s10)')
            L.append('    li t1, 3')
            L.append(f'    bne s5, t1, .L_f2_rhk5_{N}')
            L.append(f'    lla t2, rfft{N}_k3');         L.append('    sw t2, 104(s10)')
            L.append(f'    lla t2, cfft{N}_k3');         L.append('    sw t2, 112(s10)')
            L.append('    j .L_f2_rh_done')
            L.append(f'.L_f2_rhk5_{N}:')
            L.append(f'    lla t2, rfft{N}_k5');         L.append('    sw t2, 104(s10)')
            L.append(f'    lla t2, cfft{N}_k5');         L.append('    sw t2, 112(s10)')
            L.append('    j .L_f2_rh_done')
            L.append(f'.L_f2_rh_{N}:')
        L.append('.L_f2_rh_done:')

    _emit_resolve_w(L)
    _emit_resolve_h(L)

    # Strides & Workspace check (1-pass V + streaming 4-oc U_blk(CB_u) + 4-oc M_blk):
    #   scratch = 1152B (tmp_2d 1024B + tmp_1d 128B)
    #   V_bytes = Cin * B * F_tot * 4
    #   M_bytes = 4 * B * F_tot * 4
    #   U_per_c = 4 * F_tot * 4
    #   Choose CB_u in [1 .. min(Cin, 8)] so U_bytes <= min(avail - V - M - 1408, max(U_per_c, 9216))!
    #   (For 12x12: U_per_c=2304B -> CB_u=4 gives U_blk=9216B! V(18KB)+U(9KB)+M(2.3KB) = 29.5KB <= 32KB L1!)
    L.append('    lw t0, 20(s10)')      # F_tot
    L.append('    mul t1, s3, s0')      # Cin * B
    L.append('    mul t2, t1, t0')
    L.append('    slli t2, t2, 2')      # V_bytes
    L.append('    mul t3, s0, t0')
    L.append('    slli t3, t3, 4')      # M_bytes = 4 * B * F_tot * 4
    L.append('    slli t4, t0, 4')      # U_per_c = 4 * F_tot * 4
    L.append('    lw t5, 36(s11)')      # avail_ws
    L.append('    addi t5, t5, -1408')  # scratch(1152B) + frame headroom
    L.append('    sub t5, t5, t2')
    L.append('    sub t5, t5, t3')      # rem_for_U
    L.append('    blt t5, t4, .L_f2_fallback')
    # Cap U_blk at 9216B (keeps V + U + M <= 32KB L1 D$!) unless U_per_c > 9216
    L.append('    li t6, 9216')
    L.append('    ble t5, t6, .L_f2_ucap')
    L.append('    mv t5, t6')
    L.append('.L_f2_ucap:')
    L.append('    div t6, t5, t4')      # CB_u
    L.append('    bgtz t6, .L_f2_cbu1')
    L.append('    li t6, 1')
    L.append('.L_f2_cbu1:')
    L.append('    li a0, 8')
    L.append('    ble t6, a0, .L_f2_cbu8')
    L.append('    mv t6, a0')
    L.append('.L_f2_cbu8:')
    L.append('    ble t6, s3, .L_f2_cbuok')
    L.append('    mv t6, s3')
    L.append('.L_f2_cbuok:')
    L.append('    sw t6, 32(s10)')      # CB_u
    L.append('    mul t5, t6, t4')      # U_bytes = CB_u * U_per_c

    # Allocate stack: tmp_2d(1024B) + tmp_1d(128B) + V + U + M
    L.append('    add a0, t2, t5')
    L.append('    add a0, a0, t3')
    L.append('    addi a0, a0, 1167')   # 1152 + 15
    L.append('    andi a0, a0, -16')
    L.append('    sw a0, 36(s10)')      # alloc_bytes
    L.append('    sub sp, sp, a0')
    L.append('    sw sp, 40(s10)')      # tmp_2d (1024B)
    L.append('    addi a1, sp, 1024')
    L.append('    sw a1, 44(s10)')      # tmp_1d (128B)
    L.append('    addi a1, a1, 128')    # V_r base
    L.append('    sw a1, 48(s10)')      # V_r
    L.append('    slli a2, t1, 2')      # V_r_stride = Cin * B * 4
    L.append('    sw a2, 72(s10)')
    L.append('    slli a3, t1, 3')      # V_c_stride = Cin * B * 8
    L.append('    sw a3, 76(s10)')
    L.append('    slli a4, a2, 2')      # 4 * V_r_stride
    L.append('    add a4, a1, a4')
    L.append('    sw a4, 52(s10)')      # V_c
    L.append('    add a1, a1, t2')      # U_r base = V_r + V_bytes
    L.append('    sw a1, 56(s10)')      # U_r
    # Note: U_c offset depends on cur_CB -> set per c0 block!
    L.append('    add a1, a1, t5')      # M_r base = U_r + U_bytes
    L.append('    sw a1, 64(s10)')      # M_r
    L.append('    slli a2, s0, 6')      # 4 * (4 * B * 4) = 64 * B = 4 real slices of M
    L.append('    add a2, a1, a2')
    L.append('    sw a2, 68(s10)')      # M_c

    # Input/Output strides
    L.append('    slli t0, s3, 2')
    L.append('    mul t0, t0, s2')
    L.append('    sw t0, 148(s10)')     # feat_row_bytes = W * Cin * 4
    L.append('    mul t0, t0, s1')
    L.append('    sw t0, 152(s10)')     # feat_batch_bytes = H * W * Cin * 4
    L.append('    mul t0, s1, s2')
    L.append('    slli t0, t0, 2')
    L.append('    sw t0, 156(s10)')     # out_ch_bytes = H * W * 4

    # =========================================================================
    # STEP 1: INPUT 2D RFFT FOR ALL (b, c) -> V_r & V_c (COMPUTED ONCE!)
    # =========================================================================
    # Loop b = 0..B-1 (s6), c = 0..Cin-1 (s7):
    #   Phase 1a: load Nw consts -> run H rows of rfft{Nw} -> tmp_2d[y][0..Nw-1] (stride 64B/row!)
    #   Phase 1b: load Nh consts ->
    #     - Col 0 (real, tmp_2d[0..H-1][0]): zero-pad to Nh in tmp_1d, run rfft{Nh} -> V_r[0,1] + V_c[0..H2-2]
    #     - Col W2 (real, tmp_2d[0..H-1][1]): zero-pad to Nh in tmp_1d, run rfft{Nh} -> V_r[2,3] + V_c[H2-1..2*(H2-1)-1]
    #     - Cols v=1..W2-1 (complex, tmp_2d[0..H-1][2*v, 2*v+1]): zero-pad rows H..Nh-1 of tmp_2d ONCE before loop,
    #       then call cfft{Nh}(src=&tmp_2d[0][2*v], dst=&V_c[slot], src_stride=64, dst_stride=V_c_stride)!!
    # Zero rows H..Nh-1 of tmp_2d (64B/row) ONCE? Better: zero inside channel loop?
    # NO!! tmp_2d[H..Nh-1][0..15] is NEVER overwritten by Phase 1a (which only writes rows 0..H-1)!
    # So zeroing tmp_2d[H..Nh-1][0..Nw-1] ONCE before the (b, c) loop keeps rows H..Nh-1 ALWAYS ZERO!!
    L.append('    lw t0, 40(s10)')      # tmp_2d
    L.append('    slli t1, s1, 6')      # H * 64
    L.append('    add t0, t0, t1')      # &tmp_2d[H][0]
    L.append('    lw t2, 4(s10)')       # Nh
    L.append('    sub t2, t2, s1')      # Nh - H
    L.append('    beqz t2, .L_f2_vzdone')
    L.append('.L_f2_vzrow:')
    for u in range(16):
        L.append(f'    sw zero, {u*4}(t0)')
    L.append('    addi t0, t0, 64')
    L.append('    addi t2, t2, -1')
    L.append('    bnez t2, .L_f2_vzrow')
    L.append('.L_f2_vzdone:')

    L.append('    li s6, 0')            # b = 0
    L.append('.L_f2_vb:')
    L.append('    bge s6, s0, .L_f2_vdone')
    L.append('    li s7, 0')            # c = 0
    L.append('.L_f2_vc:')
    L.append('    bge s7, s3, .L_f2_vbnext')
    # --- Phase 1a: H rows of rfft{Nw} into tmp_2d[y][0..Nw-1] (64B/row) ---
    L.append('    lw t5, 80(s10)')      # fn_load_w
    L.append('    jalr ra, t5, 0')
    # feat_bc = feat + b*feat_batch_bytes + c*4 -> s8
    L.append('    lw t0, 152(s10)')
    L.append('    mul t0, s6, t0')
    L.append('    slli t1, s7, 2')
    L.append('    add t0, t0, t1')
    L.append('    lw s8, 24(s11)')
    L.append('    add s8, s8, t0')      # &feat[b][0][0][c]
    L.append('    lw s9, 40(s10)')      # dst_row = tmp_2d
    L.append('    li a7, 0')            # y = 0..H-1 (preserved? NO! rfft clobbers t0..t6, NOT a4..a7! Wait: check rfft16!)
    # WARNING: rfft16 does NOT touch a4..a7, s0..s11! Still let's put y in a loop counter on stack or check!
    # Let's check: none of rfft8/10/12/16 touch a4, a5, a6, a7!
    L.append('    slli a5, s3, 2')      # Cin * 4 (pixel stride in NHWC)
    L.append('    lw a6, 8(s10)')       # Nw
    L.append('.L_f2_vrow:')
    # Gather W floats of row y into tmp_1d[0..W-1], zero tmp_1d[W..Nw-1]
    L.append('    lw a0, 44(s10)')      # tmp_1d
    L.append('    mv t0, s8')
    L.append('    mv t1, s2')           # W
    L.append('.L_f2_vrg:')
    L.append('    lw t2, 0(t0)')
    L.append('    sw t2, 0(a0)')
    L.append('    add t0, t0, a5')
    L.append('    addi a0, a0, 4')
    L.append('    addi t1, t1, -1')
    L.append('    bnez t1, .L_f2_vrg')
    L.append('    sub t1, a6, s2')      # Nw - W
    L.append('    beqz t1, .L_f2_vrgo')
    L.append('.L_f2_vrz:')
    L.append('    sw zero, 0(a0)')
    L.append('    addi a0, a0, 4')
    L.append('    addi t1, t1, -1')
    L.append('    bnez t1, .L_f2_vrz')
    L.append('.L_f2_vrgo:')
    L.append('    lw a0, 44(s10)')      # tmp_1d
    L.append('    mv a1, s9')           # &tmp_2d[y][0]
    L.append('    lw t5, 84(s10)')      # fn_rfft_w
    L.append('    jalr ra, t5, 0')
    L.append('    lw t0, 148(s10)')     # feat_row_bytes
    L.append('    add s8, s8, t0')
    L.append('    addi s9, s9, 64')
    L.append('    addi a7, a7, 1')
    L.append('    blt a7, s1, .L_f2_vrow')

    # --- Phase 1b: Col transforms (Nh-pt) -> V_r & V_c! ---
    # slot = c * B + b!
    # V_r base for this (c, b): V_r + slot * 4 -> s8
    # V_c base for this (c, b): V_c + slot * 8 -> s9
    L.append('    lw t5, 96(s10)')      # fn_load_h
    L.append('    jalr ra, t5, 0')
    L.append('    mul t0, s7, s0')
    L.append('    add t0, t0, s6')      # slot = c * B + b
    L.append('    slli t1, t0, 2')
    L.append('    lw s8, 48(s10)')
    L.append('    add s8, s8, t1')      # &V_r[0][c][b]
    L.append('    slli t1, t0, 3')
    L.append('    lw s9, 52(s10)')
    L.append('    add s9, s9, t1')      # &V_c[0][c][b]
    # Helper: transform real col (col_byte_off in {0, 4}) -> V_r[r0, r0+1] and V_c[c_start .. c_start+H2-2]!
    for col_idx, col_off in enumerate([0, 4]):
        L.append('    lw t0, 40(s10)')
        if col_off:
            L.append(f'    addi t0, t0, {col_off}')
        L.append('    lw t1, 44(s10)')  # tmp_1d (gather Nh floats; rows H..Nh-1 are already 0!)
        L.append('    lw t2, 4(s10)')   # Nh
        L.append(f'.L_f2_vrcg{col_idx}:')
        L.append('    lw t3, 0(t0)')
        L.append('    sw t3, 0(t1)')
        L.append('    addi t0, t0, 64')
        L.append('    addi t1, t1, 4')
        L.append('    addi t2, t2, -1')
        L.append(f'    bnez t2, .L_f2_vrcg{col_idx}')
        L.append('    lw a0, 44(s10)')
        L.append('    addi a1, a0, 64') # output to tmp_1d + 64
        L.append('    lw t5, 100(s10)') # fn_rfft_h
        L.append('    jalr ra, t5, 0')
        # Store X0 -> V_r[2*col_idx], X_{H2} -> V_r[2*col_idx+1]
        L.append('    lw t0, 44(s10)')
        L.append('    addi t0, t0, 64')
        L.append('    lw t1, 72(s10)')  # V_r_stride
        L.append('    lw t2, 0(t0)')
        L.append('    sw t2, 0(s8)')
        L.append('    add s8, s8, t1')
        L.append('    lw t2, 4(t0)')
        L.append('    sw t2, 0(s8)')
        L.append('    add s8, s8, t1')
        # Store H2-1 complex pairs -> s9 (advancing by V_c_stride)
        L.append('    addi t0, t0, 8')
        L.append('    lw t1, 76(s10)')  # V_c_stride
        L.append('    lw t2, 12(s10)')  # H2
        L.append('    addi t2, t2, -1') # H2 - 1
        L.append(f'.L_f2_vrcs{col_idx}:')
        L.append('    lw t3, 0(t0)'); L.append('    lw t4, 4(t0)')
        L.append('    sw t3, 0(s9)'); L.append('    sw t4, 4(s9)')
        L.append('    addi t0, t0, 8')
        L.append('    add s9, s9, t1')
        L.append('    addi t2, t2, -1')
        L.append(f'    bnez t2, .L_f2_vrcs{col_idx}')
    # Complex cols v = 1 .. W2-1: call fn_cfft_h DIRECTLY from tmp_2d[0][2*v] into s9 (stride V_c_stride)!
    L.append('    lw a5, 40(s10)')
    L.append('    addi a5, a5, 8')      # &tmp_2d[0][2] (v=1)
    L.append('    lw a6, 16(s10)')      # W2
    L.append('    addi a6, a6, -1')     # W2 - 1 complex cols
    L.append('    lw t0, 4(s10)')       # Nh
    L.append('    lw t1, 76(s10)')      # V_c_stride
    L.append('    mul a7, t0, t1')      # Nh * V_c_stride
    L.append('.L_f2_vcc:')
    L.append('    mv a0, a5')
    L.append('    mv a1, s9')
    L.append('    li a2, 64')
    L.append('    lw a3, 76(s10)')      # V_c_stride
    L.append('    lw t5, 108(s10)')     # fn_cfft_h
    L.append('    jalr ra, t5, 0')
    L.append('    addi a5, a5, 8')
    L.append('    add s9, s9, a7')
    L.append('    addi a6, a6, -1')
    L.append('    bnez a6, .L_f2_vcc')

    L.append('    addi s7, s7, 1')
    L.append('    j .L_f2_vc')
    L.append('.L_f2_vbnext:')
    L.append('    addi s6, s6, 1')
    L.append('    j .L_f2_vb')
    L.append('.L_f2_vdone:')

    # =========================================================================
    # STEP 2: OC-BLOCK LOOP (oc0 = 0..Cout step 4) WITH STREAMING U_blk!
    # =========================================================================
    L.append('    sw zero, 124(s10)')   # oc0 = 0
    L.append('.L_f2_oc:')
    L.append('    lw t0, 124(s10)')
    L.append('    blt t0, s4, .L_f2_ocb')
    L.append('    j .L_f2_done')
    L.append('.L_f2_ocb:')
    L.append('    sub t1, s4, t0')
    L.append('    li t2, 4')
    L.append('    ble t1, t2, .L_f2_ocn')
    L.append('    mv t1, t2')
    L.append('.L_f2_ocn:')
    L.append('    sw t1, 128(s10)')     # cur_OCB (1..4)

    # Inner c0 loop (c0 = 0..Cin step CB_u)
    L.append('    sw zero, 132(s10)')   # c0 = 0
    L.append('.L_f2_c0:')
    L.append('    lw t0, 132(s10)')
    L.append('    blt t0, s3, .L_f2_c0b')
    L.append('    j .L_f2_out')
    L.append('.L_f2_c0b:')
    L.append('    lw t1, 32(s10)')      # CB_u
    L.append('    sub t2, s3, t0')
    L.append('    ble t2, t1, .L_f2_cbl')
    L.append('    mv t2, t1')
    L.append('.L_f2_cbl:')
    L.append('    sw t2, 136(s10)')     # cur_CB
    L.append('    slli t3, t2, 4')      # U_r_stride = cur_CB * 16
    L.append('    sw t3, 140(s10)')
    L.append('    slli t4, t2, 5')      # U_c_stride = cur_CB * 32
    L.append('    sw t4, 144(s10)')
    L.append('    slli t5, t3, 2')      # 4 * U_r_stride
    L.append('    lw t6, 56(s10)')      # U_r
    L.append('    add t5, t6, t5')
    L.append('    sw t5, 60(s10)')      # U_c

    # --- Step 2a: Pruned Filter 2D RFFT for r=0..cur_OCB-1, ci=0..cur_CB-1 -> U_r & U_c! ---
    L.append('    li s6, 0')            # r = 0..cur_OCB-1
    L.append('.L_f2_ur:')
    L.append('    lw t0, 128(s10)')
    L.append('    bge s6, t0, .L_f2_udone')
    L.append('    li s7, 0')            # ci = 0..cur_CB-1
    L.append('.L_f2_uc:')
    L.append('    lw t0, 136(s10)')
    L.append('    bge s7, t0, .L_f2_urnext')
    # wt_ptr = wt + ((oc0+r)*Cin + (c0+ci)) * K * K * 4 -> s8
    L.append('    lw t0, 124(s10)')     # oc0
    L.append('    add t0, t0, s6')
    L.append('    mul t0, t0, s3')
    L.append('    lw t1, 132(s10)')     # c0
    L.append('    add t1, t1, s7')
    L.append('    add t0, t0, t1')
    L.append('    mul t1, s5, s5')
    L.append('    mul t0, t0, t1')
    L.append('    slli t0, t0, 2')
    L.append('    lw s8, 28(s11)')
    L.append('    add s8, s8, t0')      # &wt[oc][c][0][0]
    # Phase U1: K rows of pruned rfft{Nw}_k{K} -> tmp_2d[0..K-1][0..Nw-1] (64B/row)
    L.append('    lw t5, 80(s10)')      # fn_load_w
    L.append('    jalr ra, t5, 0')
    L.append('    lw s9, 40(s10)')      # tmp_2d
    L.append('    slli a5, s5, 2')      # K * 4
    L.append('    mv a6, s5')           # K rows
    L.append('.L_f2_urow:')
    L.append('    mv a0, s8')
    L.append('    mv a1, s9')
    L.append('    lw t5, 88(s10)')      # fn_rfft_wk (PRUNED!)
    L.append('    jalr ra, t5, 0')
    L.append('    add s8, s8, a5')
    L.append('    addi s9, s9, 64')
    L.append('    addi a6, a6, -1')
    L.append('    bnez a6, .L_f2_urow')
    # Phase U2: Col transforms (PRUNED K -> Nh!) -> U_r & U_c!
    L.append('    lw t5, 96(s10)')      # fn_load_h
    L.append('    jalr ra, t5, 0')
    # slot = ci * 4 + r
    L.append('    slli t0, s7, 2')
    L.append('    add t0, t0, s6')
    L.append('    slli t1, t0, 2')
    L.append('    lw s8, 56(s10)')
    L.append('    add s8, s8, t1')      # &U_r[0][ci][r]
    L.append('    slli t1, t0, 3')
    L.append('    lw s9, 60(s10)')
    L.append('    add s9, s9, t1')      # &U_c[0][ci][r]
    # 2 real cols (col_off = 0, 4): gather ONLY K floats into tmp_1d, call pruned rfft{Nh}_k{K}!
    for col_idx, col_off in enumerate([0, 4]):
        L.append('    lw t0, 40(s10)')
        if col_off:
            L.append(f'    addi t0, t0, {col_off}')
        L.append('    lw t1, 44(s10)')  # tmp_1d
        L.append('    mv t2, s5')       # ONLY K floats!
        L.append(f'.L_f2_urcg{col_idx}:')
        L.append('    lw t3, 0(t0)')
        L.append('    sw t3, 0(t1)')
        L.append('    addi t0, t0, 64')
        L.append('    addi t1, t1, 4')
        L.append('    addi t2, t2, -1')
        L.append(f'    bnez t2, .L_f2_urcg{col_idx}')
        L.append('    lw a0, 44(s10)')
        L.append('    addi a1, a0, 64')
        L.append('    lw t5, 104(s10)') # fn_rfft_hk (PRUNED!)
        L.append('    jalr ra, t5, 0')
        L.append('    lw t0, 44(s10)')
        L.append('    addi t0, t0, 64')
        L.append('    lw t1, 140(s10)') # U_r_stride
        L.append('    lw t2, 0(t0)'); L.append('    sw t2, 0(s8)'); L.append('    add s8, s8, t1')
        L.append('    lw t2, 4(t0)'); L.append('    sw t2, 0(s8)'); L.append('    add s8, s8, t1')
        L.append('    addi t0, t0, 8')
        L.append('    lw t1, 144(s10)') # U_c_stride
        L.append('    lw t2, 12(s10)')
        L.append('    addi t2, t2, -1') # H2 - 1
        L.append(f'.L_f2_urcs{col_idx}:')
        L.append('    lw t3, 0(t0)'); L.append('    lw t4, 4(t0)')
        L.append('    sw t3, 0(s9)'); L.append('    sw t4, 4(s9)')
        L.append('    addi t0, t0, 8')
        L.append('    add s9, s9, t1')
        L.append('    addi t2, t2, -1')
        L.append(f'    bnez t2, .L_f2_urcs{col_idx}')
    # Complex cols v = 1 .. W2-1: call PRUNED fn_cfft_hk DIRECTLY from tmp_2d[0][2*v] -> s9!
    L.append('    lw a5, 40(s10)')
    L.append('    addi a5, a5, 8')
    L.append('    lw a6, 16(s10)')
    L.append('    addi a6, a6, -1')
    L.append('    lw t0, 4(s10)')
    L.append('    lw t1, 144(s10)')
    L.append('    mul a7, t0, t1')      # Nh * U_c_stride
    L.append('.L_f2_ucc:')
    L.append('    mv a0, a5')
    L.append('    mv a1, s9')
    L.append('    li a2, 64')
    L.append('    lw a3, 144(s10)')     # U_c_stride
    L.append('    lw t5, 112(s10)')     # fn_cfft_hk (PRUNED!)
    L.append('    jalr ra, t5, 0')
    L.append('    addi a5, a5, 8')
    L.append('    add s9, s9, a7')
    L.append('    addi a6, a6, -1')
    L.append('    bnez a6, .L_f2_ucc')

    L.append('    addi s7, s7, 1')
    L.append('    j .L_f2_uc')
    L.append('.L_f2_urnext:')
    L.append('    addi s6, s6, 1')
    L.append('    j .L_f2_ur')
    L.append('.L_f2_udone:')

    # --- Step 2b: Frequency GEMM for this c0 block (accum = (c0 != 0))! ---
    # Note: V_r has slice stride Cin*B*4, so V_r_sub for c0 starts at V_r + c0*B*4!
    # WAIT A SECOND!! Look at fft_rgemm_4 & fft_cgemm_b1:
    #   fft_cgemm_b1 advances V by V_c_stride = cur_CB * 8, NOT Cin * 8!!
    #   AHA!! CATCH!! Because V_buf holds ALL Cin channels, its slice stride is Cin * B * 8,
    #   whereas U_blk holds cur_CB channels (slice stride cur_CB * 32)!
    #   FIX (1 instruction!): pass V_slice_stride? NO — even cleaner:
    #   In fft_cgemm_b1, V_c_stride = Cin * 8 is passed in a6 (just 1 arg!), and inside .L_fcb1_s
    #   we add a6 (Cin*8) instead of cur_CB*8!! Wait: let's check both fft_rgemm_4 and fft_cgemm_b1!
    #   YES! When c0 > 0 or cur_CB < Cin, V slice stride is Cin*B*8 != cur_CB*B*8!
    #   Let's fix that cleanly right now by handling V_slice_stride directly in the call!
    #   (We'll emit V_slice_stride parameter in fft_rgemm_4, fft_cgemm_b1, fft_cgemm_gen below!)
    L.append('    lw a0, 56(s10)')      # U_r
    L.append('    lw t0, 132(s10)')     # c0
    L.append('    mul t1, t0, s0')      # c0 * B
    L.append('    slli t2, t1, 2')
    L.append('    lw a1, 48(s10)')
    L.append('    add a1, a1, t2')      # &V_r[0][c0][0]
    L.append('    lw a2, 64(s10)')      # M_r
    L.append('    lw a3, 136(s10)')     # cur_CB
    L.append('    mv a4, s0')           # B
    L.append('    snez a5, t0')         # accum = (c0 != 0)
    L.append('    lw a6, 72(s10)')      # V_r_stride (= Cin * B * 4)!
    L.append('    jal ra, fft_rgemm_4_strided')

    L.append('    lw a0, 60(s10)')      # U_c
    L.append('    lw t0, 132(s10)')
    L.append('    mul t1, t0, s0')
    L.append('    slli t2, t1, 3')
    L.append('    lw a1, 52(s10)')
    L.append('    add a1, a1, t2')      # &V_c[0][c0][0]
    L.append('    lw a2, 68(s10)')      # M_c
    L.append('    lw a3, 136(s10)')     # cur_CB
    L.append('    li t1, 1')
    L.append('    bne s0, t1, .L_f2_cg_gen')
    L.append('    lw a4, 24(s10)')      # n_cplx
    L.append('    snez a5, t0')         # accum
    L.append('    lw a6, 76(s10)')      # V_c_stride (= Cin * 8)!
    L.append('    jal ra, fft_cgemm_b1_strided')
    L.append('    j .L_f2_c0next')
    L.append('.L_f2_cg_gen:')
    L.append('    mv a4, s0')           # B
    L.append('    lw a5, 24(s10)')      # n_cplx
    L.append('    snez a6, t0')         # accum
    L.append('    lw a7, 76(s10)')      # V_c_stride (= Cin * B * 8)!
    L.append('    jal ra, fft_cgemm_gen_strided')

    L.append('.L_f2_c0next:')
    L.append('    lw t0, 132(s10)')
    L.append('    lw t1, 136(s10)')
    L.append('    add t0, t0, t1')
    L.append('    sw t0, 132(s10)')
    L.append('    j .L_f2_c0')

    # =========================================================================
    # STEP 3: OUTPUT 2D IFFT FOR THIS 4-OC BLOCK (ONLY H NEEDED ROWS!) -> out!
    # =========================================================================
    L.append('.L_f2_out:')
    L.append('    li s6, 0')            # r = 0..cur_OCB-1
    L.append('.L_f2_or:')
    L.append('    lw t0, 128(s10)')
    L.append('    bge s6, t0, .L_f2_ocnext')
    L.append('    li s7, 0')            # b = 0..B-1
    L.append('.L_f2_ob:')
    L.append('    bge s7, s0, .L_f2_ornext')
    # slot = r * B + b; M_r_stride = 4 * B * 4 = 16*B; M_c_stride = 4 * B * 8 = 32*B
    L.append('    mul t0, s6, s0')
    L.append('    add t0, t0, s7')      # slot
    L.append('    slli t1, t0, 2')
    L.append('    lw s8, 64(s10)')
    L.append('    add s8, s8, t1')      # &M_r[0][r][b]
    L.append('    slli t1, t0, 3')
    L.append('    lw s9, 68(s10)')
    L.append('    add s9, s9, t1')      # &M_c[0][r][b]

    # Phase O1: Col transforms (Nh-pt) -> tmp_2d[0..Nh-1][0..Nw-1] (64B/row)
    L.append('    lw t5, 96(s10)')      # fn_load_h
    L.append('    jalr ra, t5, 0')
    L.append('    slli a5, s0, 4')      # M_r_stride = 16 * B
    L.append('    slli a6, s0, 5')      # M_c_stride = 32 * B
    # 2 real Hermitian cols (col_off = 0, 4): gather [X0, X_{H2}, X1..X_{H2-1}] into tmp_1d, call h2r{Nh}!
    for col_idx, col_off in enumerate([0, 4]):
        L.append('    lw t0, 44(s10)')  # tmp_1d
        L.append('    lw t1, 0(s8)'); L.append('    sw t1, 0(t0)'); L.append('    add s8, s8, a5')
        L.append('    lw t1, 0(s8)'); L.append('    sw t1, 4(t0)'); L.append('    add s8, s8, a5')
        L.append('    addi t0, t0, 8')
        L.append('    lw t2, 12(s10)')
        L.append('    addi t2, t2, -1') # H2 - 1
        L.append(f'.L_f2_orcg{col_idx}:')
        L.append('    lw t3, 0(s9)'); L.append('    lw t4, 4(s9)')
        L.append('    sw t3, 0(t0)'); L.append('    sw t4, 4(t0)')
        L.append('    add s9, s9, a6')
        L.append('    addi t0, t0, 8')
        L.append('    addi t2, t2, -1')
        L.append(f'    bnez t2, .L_f2_orcg{col_idx}')
        L.append('    lw a0, 44(s10)')
        L.append('    addi a1, a0, 64')
        L.append('    lw t5, 116(s10)') # fn_h2r_h
        L.append('    jalr ra, t5, 0')
        # Scatter Nh real floats into tmp_2d[0..Nh-1][col_idx]!
        L.append('    lw t0, 44(s10)')
        L.append('    addi t0, t0, 64')
        L.append('    lw t1, 40(s10)')
        if col_off:
            L.append(f'    addi t1, t1, {col_off}')
        L.append('    lw t2, 4(s10)')   # Nh
        L.append(f'.L_f2_orcs{col_idx}:')
        L.append('    lw t3, 0(t0)')
        L.append('    sw t3, 0(t1)')
        L.append('    addi t0, t0, 4')
        L.append('    addi t1, t1, 64')
        L.append('    addi t2, t2, -1')
        L.append(f'    bnez t2, .L_f2_orcs{col_idx}')
    # Complex cols v = 1 .. W2-1: call FORWARD fn_cfft_h directly from M_c -> tmp_2d[0..Nh-1][2*v]!
    L.append('    lw a4, 40(s10)')
    L.append('    addi a4, a4, 8')      # &tmp_2d[0][2]
    L.append('    lw a5, 16(s10)')
    L.append('    addi a5, a5, -1')     # W2 - 1
    L.append('    lw t0, 4(s10)')       # Nh
    L.append('    mul a7, t0, a6')      # Nh * M_c_stride
    L.append('.L_f2_occ:')
    L.append('    mv a0, s9')
    L.append('    mv a1, a4')
    L.append('    mv a2, a6')           # M_c_stride
    L.append('    li a3, 64')
    L.append('    lw t5, 108(s10)')     # fn_cfft_h (EXACT SAME FORWARD CFFT!)
    L.append('    jalr ra, t5, 0')
    L.append('    add s9, s9, a7')
    L.append('    addi a4, a4, 8')
    L.append('    addi a5, a5, -1')
    L.append('    bnez a5, .L_f2_occ')

    # Phase O2: Run h2r{Nw} ONLY on the H needed rows y = (oh - pad) mod Nh, scale by 1/(Nh*Nw), store to out!
    L.append('    lw t5, 80(s10)')      # fn_load_w
    L.append('    jalr ra, t5, 0')
    # out_dst = out + (b * Cout + oc0 + r) * out_ch_bytes -> s8
    L.append('    lw t0, 124(s10)')     # oc0
    L.append('    add t0, t0, s6')      # oc = oc0 + r
    L.append('    mul t1, s7, s4')      # b * Cout
    L.append('    add t0, t0, t1')
    L.append('    lw t2, 156(s10)')     # out_ch_bytes
    L.append('    mul t0, t0, t2')
    L.append('    lw s8, 32(s11)')
    L.append('    add s8, s8, t0')      # &out[b][oc][0][0]
    L.append('    flw f28, 120(s10)')   # inv_scale = 1 / (Nh * Nw) (f28 untouched by h2r!)
    L.append('    li s9, 0')            # oh = 0..H-1
    L.append('    lw a5, 4(s10)')       # Nh
    L.append('    lw a6, 8(s10)')       # Nw
    L.append('    lw a7, 28(s10)')      # pad
    L.append('.L_f2_orow:')
    L.append('    sub t0, s9, a7')      # oh - pad
    L.append('    bgez t0, .L_f2_oyok')
    L.append('    add t0, t0, a5')      # (oh - pad) mod Nh
    L.append('.L_f2_oyok:')
    L.append('    slli t0, t0, 6')      # y * 64
    L.append('    lw a0, 40(s10)')
    L.append('    add a0, a0, t0')      # &tmp_2d[y][0]
    L.append('    lw a1, 44(s10)')      # tmp_1d (output Nw real floats!)
    L.append('    lw t5, 92(s10)')      # fn_h2r_w
    L.append('    jalr ra, t5, 0')
    # Extract W outputs for ow = 0..W-1: x = (ow - pad) mod Nw!
    # First `pad` pixels: x = Nw - pad .. Nw - 1; remaining `W - pad` pixels: x = 0 .. W - pad - 1!
    L.append('    lw t0, 44(s10)')      # tmp_1d
    L.append('    sub t1, a6, a7')      # Nw - pad
    L.append('    slli t1, t1, 2')
    L.append('    add t1, t0, t1')      # &tmp_1d[Nw - pad]
    L.append('    mv t2, a7')           # pad
    L.append('.L_f2_oxl:')
    L.append('    flw f0, 0(t1)')
    L.append('    fmul.s f0, f0, f28')
    L.append('    fsw f0, 0(s8)')
    L.append('    addi t1, t1, 4')
    L.append('    addi s8, s8, 4')
    L.append('    addi t2, t2, -1')
    L.append('    bnez t2, .L_f2_oxl')
    L.append('    sub t2, s2, a7')      # W - pad
    L.append('.L_f2_oxr:')
    L.append('    flw f0, 0(t0)')
    L.append('    fmul.s f0, f0, f28')
    L.append('    fsw f0, 0(s8)')
    L.append('    addi t0, t0, 4')
    L.append('    addi s8, s8, 4')
    L.append('    addi t2, t2, -1')
    L.append('    bnez t2, .L_f2_oxr')
    L.append('    addi s9, s9, 1')
    L.append('    blt s9, s1, .L_f2_orow')

    L.append('    addi s7, s7, 1')
    L.append('    j .L_f2_ob')
    L.append('.L_f2_ornext:')
    L.append('    addi s6, s6, 1')
    L.append('    j .L_f2_or')

    L.append('.L_f2_ocnext:')
    L.append('    lw t0, 124(s10)')
    L.append('    addi t0, t0, 4')
    L.append('    sw t0, 124(s10)')
    L.append('    j .L_f2_oc')

    L.append('.L_f2_done:')
    L.append('    lw t0, 36(s10)')
    L.append('    add sp, sp, t0')
    L.append('    lw ra, 0(s10)')
    L.append('    addi sp, sp, 160')
    L.append('    ret')

    L.append('.L_f2_fallback:')
    L.append('    lw ra, 0(s10)')
    L.append('    addi sp, sp, 160')
    L.append('    j conv2d_nchw_direct')

    # Emit strided GEMM entrypoints (takes V_slice_stride in a6/a7 so V_all works with streaming U_blk!)
    _emit_strided_fft_gemm(L)


def _emit_strided_fft_gemm(L):
    # --- fft_rgemm_4_strided ---
    # Args: a0=U_r([4][CB][4]), a1=V_r_sub, a2=M_r([4][4][B]), a3=CB, a4=B, a5=accum, a6=V_r_stride(Cin*B*4)
    L.append('fft_rgemm_4_strided:')
    L.append('    li t0, 1')
    L.append('    bne a4, t0, .L_frs_gen')
    L.append('    li t0, 4')
    L.append('.L_frs1_s:')
    L.append('    bnez a5, .L_frs1_ld')
    for r in range(4):
        L.append(f'    fmv.w.x f{r}, zero')
    L.append('    j .L_frs1_k')
    L.append('.L_frs1_ld:')
    for r in range(4):
        L.append(f'    flw f{r}, {r*4}(a2)')
    L.append('.L_frs1_k:')
    L.append('    mv t2, a1')        # cur V ptr
    L.append('    mv t1, a3')        # CB
    L.append('.L_frs1_c:')
    L.append('    flw f4, 0(t2)')
    for r in range(4):
        L.append(f'    flw f{5+r}, {r*4}(a0)')
    for r in range(4):
        L.append(f'    fmadd.s f{r}, f{5+r}, f4, f{r}')
    L.append('    addi a0, a0, 16')
    L.append('    addi t2, t2, 4')
    L.append('    addi t1, t1, -1')
    L.append('    bnez t1, .L_frs1_c')
    for r in range(4):
        L.append(f'    fsw f{r}, {r*4}(a2)')
    L.append('    add a1, a1, a6')   # V_r_stride (= Cin*4)!
    L.append('    addi a2, a2, 16')
    L.append('    addi t0, t0, -1')
    L.append('    bnez t0, .L_frs1_s')
    L.append('    ret')

    L.append('.L_frs_gen:')
    L.append('    addi sp, sp, -32')
    for i in range(7):
        L.append(f'    sw s{i}, {i*4}(sp)')
    L.append('    mv s0, a0')       # U_s
    L.append('    mv s1, a1')       # V_s
    L.append('    mv s2, a2')       # M_s
    L.append('    slli s3, a4, 2')  # B * 4
    L.append('    slli s4, a3, 4')  # CB * 16
    L.append('    mv s5, a6')       # V_r_stride = Cin * B * 4
    L.append('    li s6, 4')
    L.append('.L_frsg_s:')
    L.append('    li t0, 0')
    L.append('.L_frsg_b:')
    L.append('    slli t1, t0, 2')
    L.append('    add t2, s2, t1')
    L.append('    add t3, t2, s3')
    L.append('    add t4, t3, s3')
    L.append('    add t5, t4, s3')
    L.append('    bnez a5, .L_frsgb_ld')
    for r in range(4):
        L.append(f'    fmv.w.x f{r}, zero')
    L.append('    j .L_frsgb_k')
    L.append('.L_frsgb_ld:')
    for r, reg in enumerate(['t2', 't3', 't4', 't5']):
        L.append(f'    flw f{r}, 0({reg})')
    L.append('.L_frsgb_k:')
    L.append('    mv a0, s0')
    L.append('    add a1, s1, t1')
    L.append('    mv t6, a3')
    L.append('.L_frsgb_c:')
    L.append('    flw f4, 0(a1)')
    for r in range(4):
        L.append(f'    flw f{5+r}, {r*4}(a0)')
    for r in range(4):
        L.append(f'    fmadd.s f{r}, f{5+r}, f4, f{r}')
    L.append('    addi a0, a0, 16')
    L.append('    add a1, a1, s3')
    L.append('    addi t6, t6, -1')
    L.append('    bnez t6, .L_frsgb_c')
    for r, reg in enumerate(['t2', 't3', 't4', 't5']):
        L.append(f'    fsw f{r}, 0({reg})')
    L.append('    addi t0, t0, 1')
    L.append('    blt t0, a4, .L_frsg_b')
    L.append('    add s0, s0, s4')
    L.append('    add s1, s1, s5')
    L.append('    slli t1, s3, 2')
    L.append('    add s2, s2, t1')
    L.append('    addi s6, s6, -1')
    L.append('    bnez s6, .L_frsg_s')
    for i in range(7):
        L.append(f'    lw s{i}, {i*4}(sp)')
    L.append('    addi sp, sp, 32')
    L.append('    ret')

    # --- fft_cgemm_b1_strided: B==1, 4 oc x 2 freqs at once, unrolled c x2, ZERO s* saves! ---
    # Args: a0=U_c([n_cplx][CB][4][2]), a1=V_c_sub, a2=M_c([n_cplx][4][2]),
    #       a3=CB, a4=n_cplx(even), a5=accum, a6=V_c_stride(Cin*8)
    L.append('fft_cgemm_b1_strided:')
    L.append('    srli t0, a4, 1')   # n_cplx / 2
    L.append('    slli t5, a3, 5')   # U_c_stride = CB * 32
    L.append('    slli t6, a6, 1')   # 2 * V_c_stride!
    L.append('.L_fcs1_s:')
    L.append('    bnez a5, .L_fcs1_ld')
    for i in range(16):
        L.append(f'    fmv.w.x f{i}, zero')
    L.append('    j .L_fcs1_k')
    L.append('.L_fcs1_ld:')
    for i in range(16):
        L.append(f'    flw f{i}, {i*4}(a2)')
    L.append('.L_fcs1_k:')
    L.append('    add t2, a0, t5')   # U_c[f+1]
    L.append('    mv t4, a1')        # V_c[f]
    L.append('    add t3, a1, a6')   # V_c[f+1]
    L.append('    srli t1, a3, 1')
    L.append('    beqz t1, .L_fcs1_kt')
    L.append('.L_fcs1_c2:')
    for u in range(2):
        L.append(f'    flw f16, {u*8}(t4)'); L.append(f'    flw f17, {u*8+4}(t4)')
        for r in range(4):
            L.append(f'    flw f18, {u*32+r*8}(a0)'); L.append(f'    flw f19, {u*32+r*8+4}(a0)')
            L.append(f'    fmadd.s f{2*r}, f18, f16, f{2*r}')
            L.append(f'    fmadd.s f{2*r}, f19, f17, f{2*r}')
            L.append(f'    fmadd.s f{2*r+1}, f19, f16, f{2*r+1}')
            L.append(f'    fnmsub.s f{2*r+1}, f18, f17, f{2*r+1}')
        L.append(f'    flw f16, {u*8}(t3)'); L.append(f'    flw f17, {u*8+4}(t3)')
        for r in range(4):
            L.append(f'    flw f18, {u*32+r*8}(t2)'); L.append(f'    flw f19, {u*32+r*8+4}(t2)')
            L.append(f'    fmadd.s f{8+2*r}, f18, f16, f{8+2*r}')
            L.append(f'    fmadd.s f{8+2*r}, f19, f17, f{8+2*r}')
            L.append(f'    fmadd.s f{8+2*r+1}, f19, f16, f{8+2*r+1}')
            L.append(f'    fnmsub.s f{8+2*r+1}, f18, f17, f{8+2*r+1}')
    L.append('    addi a0, a0, 64')
    L.append('    addi t2, t2, 64')
    L.append('    addi t4, t4, 16')
    L.append('    addi t3, t3, 16')
    L.append('    addi t1, t1, -1')
    L.append('    bnez t1, .L_fcs1_c2')
    L.append('.L_fcs1_kt:')
    L.append('    andi t1, a3, 1')
    L.append('    beqz t1, .L_fcs1_st')
    L.append('    flw f16, 0(t4)'); L.append('    flw f17, 4(t4)')
    for r in range(4):
        L.append(f'    flw f18, {r*8}(a0)'); L.append(f'    flw f19, {r*8+4}(a0)')
        L.append(f'    fmadd.s f{2*r}, f18, f16, f{2*r}')
        L.append(f'    fmadd.s f{2*r}, f19, f17, f{2*r}')
        L.append(f'    fmadd.s f{2*r+1}, f19, f16, f{2*r+1}')
        L.append(f'    fnmsub.s f{2*r+1}, f18, f17, f{2*r+1}')
    L.append('    flw f16, 0(t3)'); L.append('    flw f17, 4(t3)')
    for r in range(4):
        L.append(f'    flw f18, {r*8}(t2)'); L.append(f'    flw f19, {r*8+4}(t2)')
        L.append(f'    fmadd.s f{8+2*r}, f18, f16, f{8+2*r}')
        L.append(f'    fmadd.s f{8+2*r}, f19, f17, f{8+2*r}')
        L.append(f'    fmadd.s f{8+2*r+1}, f19, f16, f{8+2*r+1}')
        L.append(f'    fnmsub.s f{8+2*r+1}, f18, f17, f{8+2*r+1}')
    L.append('    addi t2, t2, 32')
    L.append('.L_fcs1_st:')
    for i in range(16):
        L.append(f'    fsw f{i}, {i*4}(a2)')
    L.append('    mv a0, t2')        # U_c[f+2]!
    L.append('    add a1, a1, t6')   # V_c[f+2]!
    L.append('    addi a2, a2, 64')
    L.append('    addi t0, t0, -1')
    L.append('    bnez t0, .L_fcs1_s')
    L.append('    ret')

    # --- fft_cgemm_gen_strided: general B >= 2 ---
    # Args: a0=U_c, a1=V_c_sub, a2=M_c, a3=CB, a4=B, a5=n_cplx, a6=accum, a7=V_c_stride(Cin*B*8)
    L.append('fft_cgemm_gen_strided:')
    L.append('    addi sp, sp, -40')
    for i in range(9):
        L.append(f'    sw s{i}, {i*4}(sp)')
    L.append('    mv s0, a0')
    L.append('    mv s1, a1')
    L.append('    mv s2, a2')
    L.append('    mv s3, a3')
    L.append('    mv s4, a4')
    L.append('    slli s5, a4, 3')  # B * 8
    L.append('    slli s6, a3, 5')  # CB * 32
    L.append('    mv s7, a7')       # V_c_stride = Cin * B * 8!
    L.append('    mv s8, a5')       # n_cplx
    L.append('.L_fcgs_s:')
    L.append('    li t0, 0')
    L.append('.L_fcgs_b:')
    L.append('    sub t1, s4, t0')
    L.append('    li t2, 2')
    L.append('    blt t1, t2, .L_fcgs_b1')
    L.append('    slli t1, t0, 3')
    L.append('    add t2, s2, t1')
    L.append('    add t3, t2, s5')
    L.append('    add t4, t3, s5')
    L.append('    add t5, t4, s5')
    L.append('    bnez a6, .L_fcgs2_ld')
    for i in range(16):
        L.append(f'    fmv.w.x f{i}, zero')
    L.append('    j .L_fcgs2_k')
    L.append('.L_fcgs2_ld:')
    for r, reg in enumerate(['t2', 't3', 't4', 't5']):
        for c in range(4):
            L.append(f'    flw f{4*r+c}, {c*4}({reg})')
    L.append('.L_fcgs2_k:')
    L.append('    mv a0, s0')
    L.append('    add a1, s1, t1')
    L.append('    mv t6, s3')
    L.append('.L_fcgs2_c:')
    L.append('    flw f16, 0(a1)'); L.append('    flw f17, 4(a1)')
    L.append('    flw f18, 8(a1)'); L.append('    flw f19, 12(a1)')
    for r in range(4):
        L.append(f'    flw f20, {r*8}(a0)'); L.append(f'    flw f21, {r*8+4}(a0)')
        L.append(f'    fmadd.s f{4*r}, f20, f16, f{4*r}')
        L.append(f'    fmadd.s f{4*r}, f21, f17, f{4*r}')
        L.append(f'    fmadd.s f{4*r+1}, f21, f16, f{4*r+1}')
        L.append(f'    fnmsub.s f{4*r+1}, f20, f17, f{4*r+1}')
        L.append(f'    fmadd.s f{4*r+2}, f20, f18, f{4*r+2}')
        L.append(f'    fmadd.s f{4*r+2}, f21, f19, f{4*r+2}')
        L.append(f'    fmadd.s f{4*r+3}, f21, f18, f{4*r+3}')
        L.append(f'    fnmsub.s f{4*r+3}, f20, f19, f{4*r+3}')
    L.append('    addi a0, a0, 32')
    L.append('    add a1, a1, s5')
    L.append('    addi t6, t6, -1')
    L.append('    bnez t6, .L_fcgs2_c')
    for r, reg in enumerate(['t2', 't3', 't4', 't5']):
        for c in range(4):
            L.append(f'    fsw f{4*r+c}, {c*4}({reg})')
    L.append('    addi t0, t0, 2')
    L.append('    blt t0, s4, .L_fcgs_b')
    L.append('    j .L_fcgs_snext')
    L.append('.L_fcgs_b1:')
    L.append('    slli t1, t0, 3')
    L.append('    add t2, s2, t1')
    L.append('    add t3, t2, s5')
    L.append('    add t4, t3, s5')
    L.append('    add t5, t4, s5')
    L.append('    bnez a6, .L_fcgs1_ld')
    for i in range(8):
        L.append(f'    fmv.w.x f{i}, zero')
    L.append('    j .L_fcgs1_k')
    L.append('.L_fcgs1_ld:')
    for r, reg in enumerate(['t2', 't3', 't4', 't5']):
        L.append(f'    flw f{2*r}, 0({reg})'); L.append(f'    flw f{2*r+1}, 4({reg})')
    L.append('.L_fcgs1_k:')
    L.append('    mv a0, s0')
    L.append('    add a1, s1, t1')
    L.append('    mv t6, s3')
    L.append('.L_fcgs1_c:')
    L.append('    flw f16, 0(a1)'); L.append('    flw f17, 4(a1)')
    for r in range(4):
        L.append(f'    flw f20, {r*8}(a0)'); L.append(f'    flw f21, {r*8+4}(a0)')
        L.append(f'    fmadd.s f{2*r}, f20, f16, f{2*r}')
        L.append(f'    fmadd.s f{2*r}, f21, f17, f{2*r}')
        L.append(f'    fmadd.s f{2*r+1}, f21, f16, f{2*r+1}')
        L.append(f'    fnmsub.s f{2*r+1}, f20, f17, f{2*r+1}')
    L.append('    addi a0, a0, 32')
    L.append('    add a1, a1, s5')
    L.append('    addi t6, t6, -1')
    L.append('    bnez t6, .L_fcgs1_c')
    for r, reg in enumerate(['t2', 't3', 't4', 't5']):
        L.append(f'    fsw f{2*r}, 0({reg})'); L.append(f'    fsw f{2*r+1}, 4({reg})')
    L.append('.L_fcgs_snext:')
    L.append('    add s0, s0, s6')
    L.append('    add s1, s1, s7')
    L.append('    slli t1, s5, 2')
    L.append('    add s2, s2, t1')
    L.append('    addi s8, s8, -1')
    L.append('    bnez s8, .L_fcgs_s')
    for i in range(9):
        L.append(f'    lw s{i}, {i*4}(sp)')
    L.append('    addi sp, sp, 40')
    L.append('    ret')
