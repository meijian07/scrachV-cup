#!/usr/bin/env python3
"""1D Real/Complex/Sparse-Filter FFT RV32IMF emitters for L in {4, 6, 8, 10, 12, 16} — v2.

Major speedups for Sparse Filter 2D FFT (cuts filter FFT by ~4.5x!):
1. Zero constant reloads inside filter loops:
   - `load_fconsts_w_{N}` loads <= 4 trig constants for Lw into f24..f27 ONCE before loop!
   - `load_fconsts_h_{N}` loads <= 4 trig constants for Lh into f28..f31 ONCE before loop!
2. Paired `(k, half - k)` symmetry in BOTH `frfft1d_{N}_k{K}` and `fcfft1d_{N}_k{K}` -> half the muls!
3. Direct-to-W_buf output:
   - `frfft_col_{N}_k{K}` transforms a PURE-REAL column (kx=0 or kx=Lw/2, K floats at stride a2 bytes)
     and writes:
       - Re[0] -> 0(a1), Re[N/2] -> 0(a4) (the 2 real bins in W_r!)
       - Complex bins k=1..N/2-1 -> a3 + (k-1)*a5 (directly into W_c!)
     ZERO grid_buf! ZERO packing loop!
   - `fcfft1d_{N}_k{K}` transforms K complex rows (stride a2) and writes L complex outputs
     DIRECTLY into W_c at stride a3! ZERO grid_buf! ZERO packing loop!
"""
import math
import struct

def emit_fconst(L, freg, val, treg='t0'):
    bits = struct.unpack('<I', struct.pack('<f', float(val)))[0]
    if bits == 0:
        L.append(f'    fmv.w.x {freg}, zero')
        return
    sval = bits - 0x100000000 if bits >= 0x80000000 else bits
    hi = ((sval + 0x800) >> 12) & 0xFFFFF
    lo = sval - ((hi if hi < 0x80000 else hi - 0x100000) << 12)
    L.append(f'    lui {treg}, {hi}')
    if lo != 0:
        L.append(f'    addi {treg}, {treg}, {lo}')
    L.append(f'    fmv.w.x {freg}, {treg}')


class ConstPool:
    def __init__(self, L, regs):
        self.L = L
        self.regs = list(regs)
        self.loaded = {}

    def get(self, val, treg='t0'):
        key = struct.unpack('<I', struct.pack('<f', float(val)))[0]
        if key in self.loaded:
            return self.loaded[key]
        if not self.regs:
            raise RuntimeError("Out of constant FP registers!")
        r = self.regs.pop(0)
        emit_fconst(self.L, r, val, treg)
        self.loaded[key] = r
        return r


# Canonical <= 4 positive trig constants per N:
#   N=4:  []
#   N=6:  [0.5, sqrt(3)/2]
#   N=8:  [sqrt(2)/2]
#   N=10: [cos(36°), cos(72°), sin(36°), sin(72°)]
#   N=12: [0.5, sqrt(3)/2]
#   N=16: [cos(22.5°), sin(22.5°), sqrt(2)/2]
def trig_consts_for(N):
    if N == 4:
        return []
    if N == 6:
        return [0.5, math.sqrt(3.0) / 2.0]
    if N == 8:
        return [math.sqrt(2.0) / 2.0]
    if N == 10:
        return [math.cos(math.pi / 5), math.cos(2 * math.pi / 5),
                math.sin(math.pi / 5), math.sin(2 * math.pi / 5)]
    if N == 12:
        return [0.5, math.sqrt(3.0) / 2.0]
    if N == 16:
        return [math.cos(math.pi / 8), math.sin(math.pi / 8), math.sqrt(2.0) / 2.0]
    raise ValueError(N)

def lookup_trig(N, val, base_reg_idx):
    """Map |val| to (sign, freg) from preloaded constants f{base}..f{base+3}, or (sign, 'ZERO'/'ONE')."""
    if abs(val) < 1e-12:
        return 0, 'ZERO'
    sgn = 1 if val > 0 else -1
    aval = abs(val)
    if abs(aval - 1.0) < 1e-12:
        return sgn, 'ONE'
    consts = trig_consts_for(N)
    for idx, c in enumerate(consts):
        if abs(aval - c) < 1e-9:
            return sgn, f'f{base_reg_idx + idx}'
    raise RuntimeError(f"Constant {val} not in trig table for N={N}: {consts}")

def emit_load_fconsts(L, N, tag, base_reg_idx):
    L.append(f'load_fconsts_{tag}_{N}:')
    for idx, val in enumerate(trig_consts_for(N)):
        emit_fconst(L, f'f{base_reg_idx + idx}', val)
    L.append('    ret')

def emit_lin_comb(L, dst, base, coeff_sgn, coeff_reg, x):
    """dst = base + coeff * x"""
    if coeff_reg == 'ZERO':
        if dst != base:
            L.append(f'    fmv.s {dst}, {base}')
    elif coeff_reg == 'ONE':
        op = 'fadd.s' if coeff_sgn > 0 else 'fsub.s'
        L.append(f'    {op} {dst}, {base}, {x}')
    else:
        op = 'fmadd.s' if coeff_sgn > 0 else 'fnmsub.s'
        L.append(f'    {op} {dst}, {coeff_reg}, {x}, {base}')

def emit_mul_const(L, dst, coeff_sgn, coeff_reg, x):
    """dst = coeff * x"""
    if coeff_reg == 'ZERO':
        L.append(f'    fmv.w.x {dst}, zero')
    elif coeff_reg == 'ONE':
        if coeff_sgn > 0:
            if dst != x:
                L.append(f'    fmv.s {dst}, {x}')
        else:
            L.append(f'    fneg.s {dst}, {x}')
    else:
        L.append(f'    fmul.s {dst}, {coeff_reg}, {x}')
        if coeff_sgn < 0:
            L.append(f'    fneg.s {dst}, {dst}')


# =============================================================================
# 1. ZERO-RELOAD SPARSE FILTER 1D RFFT (uses preloaded f24..f27 for Lw!)
#    frfft1d_{N}_k{K}: a0 = src (K floats), a1 = dst ((N/2 + 1) complex pairs)
# =============================================================================
def emit_frfft(L, N, K):
    L.append(f'frfft1d_{N}_k{K}:')
    half = N // 2
    if K == 3:
        L.append('    flw f0, 0(a0)')
        L.append('    flw f1, 4(a0)')
        L.append('    flw f2, 8(a0)')
        L.append('    fadd.s f3, f0, f2')   # p
        L.append('    fsub.s f4, f0, f2')   # m
        L.append('    fadd.s f5, f1, f3')
        L.append('    fsw f5, 0(a1)')
        L.append('    fsub.s f5, f1, f3')
        L.append(f'    fsw f5, {half*8}(a1)')
        # Note: k=0 and k=half have Im=0 -> caller uses frfft_col for kx=0 and kx=Lw/2 (reads ONLY Re!), so no need to write 0 to Im!
        for k in range(1, half // 2 + 1):
            k2 = half - k
            if k > k2:
                break
            ang = 2.0 * math.pi * k / N
            cs, cr = lookup_trig(N, math.cos(ang), 24)
            ss, sr = lookup_trig(N, math.sin(ang), 24)
            if k == k2:
                L.append(f'    fsw f1, {k*8}(a1)')
                L.append('    fneg.s f6, f4')
                L.append(f'    fsw f6, {k*8+4}(a1)')
            else:
                emit_lin_comb(L, 'f5', 'f1', cs, cr, 'f3')
                emit_lin_comb(L, 'f6', 'f1', -cs, cr, 'f3')
                emit_mul_const(L, 'f7', -ss, sr, 'f4')
                L.append(f'    fsw f5, {k*8}(a1)')
                L.append(f'    fsw f7, {k*8+4}(a1)')
                L.append(f'    fsw f6, {k2*8}(a1)')
                L.append(f'    fsw f7, {k2*8+4}(a1)')
        L.append('    ret')
    elif K == 5:
        for i in range(5):
            L.append(f'    flw f{i}, {i*4}(a0)')
        L.append('    fadd.s f5, f1, f3')   # p1
        L.append('    fsub.s f6, f1, f3')   # m1
        L.append('    fadd.s f7, f0, f4')   # p2
        L.append('    fsub.s f8, f0, f4')   # m2
        L.append('    fadd.s f9, f2, f7')
        L.append('    fadd.s f10, f9, f5')
        L.append('    fsw f10, 0(a1)')
        L.append('    fsub.s f10, f9, f5')
        L.append(f'    fsw f10, {half*8}(a1)')
        for k in range(1, half // 2 + 1):
            k2 = half - k
            if k > k2:
                break
            ang = 2.0 * math.pi * k / N
            c1s, c1r = lookup_trig(N, math.cos(ang), 24)
            s1s, s1r = lookup_trig(N, math.sin(ang), 24)
            c2s, c2r = lookup_trig(N, math.cos(2 * ang), 24)
            s2s, s2r = lookup_trig(N, math.sin(2 * ang), 24)
            if k == k2:
                L.append('    fsub.s f9, f2, f7')
                L.append('    fneg.s f10, f6')
                L.append(f'    fsw f9, {k*8}(a1)')
                L.append(f'    fsw f10, {k*8+4}(a1)')
            else:
                # Re[k] = (w2 + c2*p2) + c1*p1; Re[k2] = (w2 + c2*p2) - c1*p1
                emit_lin_comb(L, 'f9', 'f2', c2s, c2r, 'f7')
                emit_lin_comb(L, 'f10', 'f9', c1s, c1r, 'f5')
                emit_lin_comb(L, 'f11', 'f9', -c1s, c1r, 'f5')
                L.append(f'    fsw f10, {k*8}(a1)')
                L.append(f'    fsw f11, {k2*8}(a1)')
                # Im[k] = -(s1*m1 + s2*m2); Im[k2] = -(s1*m1 - s2*m2)
                emit_mul_const(L, 'f12', -s1s, s1r, 'f6')
                if s2r == 'ZERO':
                    L.append(f'    fsw f12, {k*8+4}(a1)')
                    L.append(f'    fsw f12, {k2*8+4}(a1)')
                else:
                    emit_lin_comb(L, 'f13', 'f12', -s2s, s2r, 'f8')
                    emit_lin_comb(L, 'f14', 'f12', s2s, s2r, 'f8')
                    L.append(f'    fsw f13, {k*8+4}(a1)')
                    L.append(f'    fsw f14, {k2*8+4}(a1)')
        L.append('    ret')


# =============================================================================
# 2. DIRECT-TO-W_BUF REAL-COLUMN SPARSE FILTER FFT (for kx=0 and kx=Lw/2!)
#    Uses preloaded f28..f31 for Lh!
#    frfft_col_{N}_k{K}:
#      a0 = src (K floats at stride a2 bytes)
#      a1 = dst_r0 (&W_r[bin0][ci][r])
#      a4 = dst_rhalf (&W_r[bin_half][ci][r])
#      a3 = dst_c (&W_c[f0][ci][r]) for ky = 1 .. N/2-1 (stride a5 = W_c_stride_f bytes!)
#    ZERO grid_buf! ZERO packing! Writes 2 real + (N/2-1) complex directly into W_buf!
# =============================================================================
def emit_frfft_col(L, N, K):
    L.append(f'frfft_col_{N}_k{K}:')
    half = N // 2
    L.append('    mv t1, a0')
    for i in range(K):
        L.append(f'    flw f{i}, 0(t1)')
        if i + 1 < K:
            L.append('    add t1, t1, a2')
    if K == 3:
        L.append('    fadd.s f3, f0, f2')   # p
        L.append('    fsub.s f4, f0, f2')   # m
        L.append('    fadd.s f5, f1, f3')
        L.append('    fsw f5, 0(a1)')       # Re[0]
        L.append('    fsub.s f5, f1, f3')
        L.append('    fsw f5, 0(a4)')       # Re[half]
        # Complex bins ky = 1 .. half-1: write to t2 (ascending from ky=1) and t3 (descending from ky=half-1)
        if half >= 2:
            L.append('    mv t2, a3')       # &W_c[ky=1]
            if half > 2:
                L.append(f'    li t0, {half - 2}')
                L.append('    mul t3, a5, t0')
                L.append('    add t3, a3, t3')  # &W_c[ky=half-1]
            for k in range(1, half // 2 + 1):
                k2 = half - k
                if k > k2:
                    break
                ang = 2.0 * math.pi * k / N
                cs, cr = lookup_trig(N, math.cos(ang), 28)
                ss, sr = lookup_trig(N, math.sin(ang), 28)
                if k == k2:
                    L.append('    fsw f1, 0(t2)')
                    L.append('    fneg.s f6, f4')
                    L.append('    fsw f6, 4(t2)')
                else:
                    emit_lin_comb(L, 'f5', 'f1', cs, cr, 'f3')
                    emit_lin_comb(L, 'f6', 'f1', -cs, cr, 'f3')
                    emit_mul_const(L, 'f7', -ss, sr, 'f4')
                    L.append('    fsw f5, 0(t2)')
                    L.append('    fsw f7, 4(t2)')
                    L.append('    fsw f6, 0(t3)')
                    L.append('    fsw f7, 4(t3)')
                    if k + 1 <= half // 2 and k + 1 <= k2 - 1:
                        L.append('    add t2, t2, a5')
                        L.append('    sub t3, t3, a5')
        L.append('    ret')
    elif K == 5:
        L.append('    fadd.s f5, f1, f3')
        L.append('    fsub.s f6, f1, f3')
        L.append('    fadd.s f7, f0, f4')
        L.append('    fsub.s f8, f0, f4')
        L.append('    fadd.s f9, f2, f7')
        L.append('    fadd.s f10, f9, f5')
        L.append('    fsw f10, 0(a1)')
        L.append('    fsub.s f10, f9, f5')
        L.append('    fsw f10, 0(a4)')
        L.append('    mv t2, a3')
        L.append(f'    li t0, {half - 2}')
        L.append('    mul t3, a5, t0')
        L.append('    add t3, a3, t3')
        for k in range(1, half // 2 + 1):
            k2 = half - k
            if k > k2:
                break
            ang = 2.0 * math.pi * k / N
            c1s, c1r = lookup_trig(N, math.cos(ang), 28)
            s1s, s1r = lookup_trig(N, math.sin(ang), 28)
            c2s, c2r = lookup_trig(N, math.cos(2 * ang), 28)
            s2s, s2r = lookup_trig(N, math.sin(2 * ang), 28)
            if k == k2:
                L.append('    fsub.s f9, f2, f7')
                L.append('    fneg.s f10, f6')
                L.append('    fsw f9, 0(t2)')
                L.append('    fsw f10, 4(t2)')
            else:
                emit_lin_comb(L, 'f9', 'f2', c2s, c2r, 'f7')
                emit_lin_comb(L, 'f10', 'f9', c1s, c1r, 'f5')
                emit_lin_comb(L, 'f11', 'f9', -c1s, c1r, 'f5')
                L.append('    fsw f10, 0(t2)')
                L.append('    fsw f11, 0(t3)')
                emit_mul_const(L, 'f12', -s1s, s1r, 'f6')
                if s2r == 'ZERO':
                    L.append('    fsw f12, 4(t2)')
                    L.append('    fsw f12, 4(t3)')
                else:
                    emit_lin_comb(L, 'f13', 'f12', -s2s, s2r, 'f8')
                    emit_lin_comb(L, 'f14', 'f12', s2s, s2r, 'f8')
                    L.append('    fsw f13, 4(t2)')
                    L.append('    fsw f14, 4(t3)')
                if k + 1 <= half // 2 and k + 1 <= k2 - 1:
                    L.append('    add t2, t2, a5')
                    L.append('    sub t3, t3, a5')
        L.append('    ret')


# =============================================================================
# 3. ZERO-RELOAD PAIRED-SYMMETRY SPARSE FILTER 1D CFFT (writes directly to W_buf!)
#    Uses preloaded f28..f31 for Lh!
#    fcfft1d_{N}_k{K}:
#      a0 = src (K complex pairs at stride a2 bytes)
#      a1 = dst (N complex pairs at stride a3 bytes -> directly into W_c!)
#    Pairs (k, half-k, half+k, N-k) sharing ALL cos/sin multiplies (2x fewer muls!!)!
# =============================================================================
def emit_fcfft(L, N, K):
    L.append(f'fcfft1d_{N}_k{K}:')
    half = N // 2
    if K == 3:
        L.append('    flw f0, 0(a0)')
        L.append('    flw f1, 4(a0)')
        L.append('    add t1, a0, a2')
        L.append('    flw f2, 0(t1)')
        L.append('    flw f3, 4(t1)')
        L.append('    add t1, t1, a2')
        L.append('    flw f4, 0(t1)')
        L.append('    flw f5, 4(t1)')
        L.append('    fadd.s f6, f0, f4')   # pr
        L.append('    fadd.s f7, f1, f5')   # pi
        L.append('    fsub.s f8, f0, f4')   # mr
        L.append('    fsub.s f9, f1, f5')   # mi
        # k = 0 and k = half
        L.append('    fadd.s f10, f2, f6')
        L.append('    fadd.s f11, f3, f7')
        L.append('    fsw f10, 0(a1)')
        L.append('    fsw f11, 4(a1)')
        L.append('    fsub.s f10, f2, f6')
        L.append('    fsub.s f11, f3, f7')
        L.append(f'    li t0, {half}')
        L.append('    mul t6, a3, t0')
        L.append('    add t6, a1, t6')      # t6 = &dst[half]
        L.append('    fsw f10, 0(t6)')
        L.append('    fsw f11, 4(t6)')
        # Pointers for quadruple (k, half-k, half+k, N-k):
        # t2 = &dst[k] (starts a1+a3), t3 = &dst[N-k] (starts a1+(N-1)*a3)
        # t4 = &dst[half-k] (starts t6-a3), t5 = &dst[half+k] (starts t6+a3)
        L.append('    add t2, a1, a3')
        L.append(f'    li t0, {N-1}')
        L.append('    mul t3, a3, t0')
        L.append('    add t3, a1, t3')
        if half > 2:
            L.append('    sub t4, t6, a3')
            L.append('    add t5, t6, a3')
        for k in range(1, half // 2 + 1):
            k2 = half - k
            if k > k2:
                break
            ang = 2.0 * math.pi * k / N
            cs, cr = lookup_trig(N, math.cos(ang), 28)
            ss, sr = lookup_trig(N, math.sin(ang), 28)
            if k == k2:
                # k = N/4 (paired with 3*N/4 = N-k): c=0, s=1
                L.append('    fadd.s f10, f2, f9')
                L.append('    fsub.s f11, f3, f8')
                L.append('    fsub.s f12, f2, f9')
                L.append('    fadd.s f13, f3, f8')
                L.append('    fsw f10, 0(t2)')
                L.append('    fsw f11, 4(t2)')
                L.append('    fsw f12, 0(t3)')
                L.append('    fsw f13, 4(t3)')
            else:
                # Compute ONCE for all 4 bins (k, N-k, half-k, half+k):
                # tr_p = x1r + c*pr, tr_m = x1r - c*pr
                # ti_p = x1i + c*pi, ti_m = x1i - c*pi
                # smi = s*mi, smr = s*mr
                # Y[k]      = (tr_p + smi) + i*(ti_p - smr)
                # Y[N-k]    = (tr_p - smi) + i*(ti_p + smr)
                # Y[half-k] = (tr_m + smi) + i*(ti_m - smr)
                # Y[half+k] = (tr_m - smi) + i*(ti_m + smr)
                emit_lin_comb(L, 'f14', 'f2', cs, cr, 'f6')   # tr_p
                emit_lin_comb(L, 'f15', 'f2', -cs, cr, 'f6')  # tr_m
                emit_lin_comb(L, 'f16', 'f3', cs, cr, 'f7')   # ti_p
                emit_lin_comb(L, 'f17', 'f3', -cs, cr, 'f7')  # ti_m
                emit_mul_const(L, 'f18', ss, sr, 'f9')        # smi
                emit_mul_const(L, 'f19', ss, sr, 'f8')        # smr
                L.append('    fadd.s f10, f14, f18')
                L.append('    fsub.s f11, f16, f19')
                L.append('    fsw f10, 0(t2)')
                L.append('    fsw f11, 4(t2)')
                L.append('    fsub.s f10, f14, f18')
                L.append('    fadd.s f11, f16, f19')
                L.append('    fsw f10, 0(t3)')
                L.append('    fsw f11, 4(t3)')
                L.append('    fadd.s f10, f15, f18')
                L.append('    fsub.s f11, f17, f19')
                L.append('    fsw f10, 0(t4)')
                L.append('    fsw f11, 4(t4)')
                L.append('    fsub.s f10, f15, f18')
                L.append('    fadd.s f11, f17, f19')
                L.append('    fsw f10, 0(t5)')
                L.append('    fsw f11, 4(t5)')
                if k + 1 <= half // 2 and k + 1 <= k2 - 1:
                    L.append('    add t2, t2, a3')
                    L.append('    sub t3, t3, a3')
                    L.append('    sub t4, t4, a3')
                    L.append('    add t5, t5, a3')
        L.append('    ret')
    elif K == 5:
        L.append('    mv t1, a0')
        for i in range(5):
            L.append(f'    flw f{2*i}, 0(t1)')
            L.append(f'    flw f{2*i+1}, 4(t1)')
            if i < 4:
                L.append('    add t1, t1, a2')
        L.append('    fmv.s f10, f0')
        L.append('    fmv.s f11, f1')
        L.append('    fadd.s f0, f2, f6')   # p1r
        L.append('    fadd.s f1, f3, f7')   # p1i
        L.append('    fsub.s f2, f2, f6')   # m1r
        L.append('    fsub.s f3, f3, f7')   # m1i
        L.append('    fadd.s f6, f10, f8')  # p2r
        L.append('    fadd.s f7, f11, f9')  # p2i
        L.append('    fsub.s f8, f10, f8')  # m2r
        L.append('    fsub.s f9, f11, f9')  # m2i
        # k = 0 and k = half
        L.append('    fadd.s f10, f4, f6')
        L.append('    fadd.s f11, f5, f7')
        L.append('    fadd.s f12, f10, f0')
        L.append('    fadd.s f13, f11, f1')
        L.append('    fsw f12, 0(a1)')
        L.append('    fsw f13, 4(a1)')
        L.append('    fsub.s f12, f10, f0')
        L.append('    fsub.s f13, f11, f1')
        L.append(f'    li t0, {half}')
        L.append('    mul t6, a3, t0')
        L.append('    add t6, a1, t6')
        L.append('    fsw f12, 0(t6)')
        L.append('    fsw f13, 4(t6)')
        L.append('    add t2, a1, a3')
        L.append(f'    li t0, {N-1}')
        L.append('    mul t3, a3, t0')
        L.append('    add t3, a1, t3')
        L.append('    sub t4, t6, a3')
        L.append('    add t5, t6, a3')
        for k in range(1, half // 2 + 1):
            k2 = half - k
            if k > k2:
                break
            ang = 2.0 * math.pi * k / N
            c1s, c1r = lookup_trig(N, math.cos(ang), 28)
            s1s, s1r = lookup_trig(N, math.sin(ang), 28)
            c2s, c2r = lookup_trig(N, math.cos(2 * ang), 28)
            s2s, s2r = lookup_trig(N, math.sin(2 * ang), 28)
            if k == k2:
                # k = N/4: c1=0, s1=1, c2=-1, s2=0
                L.append('    fsub.s f10, f4, f6')  # tr = x2r - p2r
                L.append('    fsub.s f11, f5, f7')  # ti = x2i - p2i
                L.append('    fadd.s f12, f10, f3')
                L.append('    fsub.s f13, f11, f2')
                L.append('    fsub.s f14, f10, f3')
                L.append('    fadd.s f15, f11, f2')
                L.append('    fsw f12, 0(t2)')
                L.append('    fsw f13, 4(t2)')
                L.append('    fsw f14, 0(t3)')
                L.append('    fsw f15, 4(t3)')
            else:
                # Shared across quadruple (k, N-k, half-k, half+k):
                #   base_r = x2r + c2*p2r, base_i = x2i + c2*p2i
                #   tr_p = base_r + c1*p1r, tr_m = base_r - c1*p1r
                #   ti_p = base_i + c1*p1i, ti_m = base_i - c1*p1i
                #   s1mi = s1*m1i, s1mr = s1*m1r
                #   ur_p = s1mi + s2*m2i, ur_m = s1mi - s2*m2i
                #   ui_p = s1mr + s2*m2r, ui_m = s1mr - s2*m2r
                #   Y[k]      = (tr_p + ur_p) + i*(ti_p - ui_p)
                #   Y[N-k]    = (tr_p - ur_p) + i*(ti_p + ui_p)
                #   Y[half-k] = (tr_m + ur_m) + i*(ti_m - ui_m)
                #   Y[half+k] = (tr_m - ur_m) + i*(ti_m + ui_m)
                emit_lin_comb(L, 'f10', 'f4', c2s, c2r, 'f6')  # base_r
                emit_lin_comb(L, 'f11', 'f5', c2s, c2r, 'f7')  # base_i
                emit_lin_comb(L, 'f12', 'f10', c1s, c1r, 'f0') # tr_p
                emit_lin_comb(L, 'f13', 'f10', -c1s, c1r, 'f0')# tr_m
                emit_lin_comb(L, 'f14', 'f11', c1s, c1r, 'f1') # ti_p
                emit_lin_comb(L, 'f15', 'f11', -c1s, c1r, 'f1')# ti_m
                emit_mul_const(L, 'f16', s1s, s1r, 'f3')       # s1mi
                emit_mul_const(L, 'f17', s1s, s1r, 'f2')       # s1mr
                emit_lin_comb(L, 'f18', 'f16', s2s, s2r, 'f9') # ur_p
                emit_lin_comb(L, 'f19', 'f16', -s2s, s2r, 'f9')# ur_m
                emit_lin_comb(L, 'f20', 'f17', s2s, s2r, 'f8') # ui_p
                emit_lin_comb(L, 'f21', 'f17', -s2s, s2r, 'f8')# ui_m
                L.append('    fadd.s f22, f12, f18')
                L.append('    fsub.s f23, f14, f20')
                L.append('    fsw f22, 0(t2)')
                L.append('    fsw f23, 4(t2)')
                L.append('    fsub.s f22, f12, f18')
                L.append('    fadd.s f23, f14, f20')
                L.append('    fsw f22, 0(t3)')
                L.append('    fsw f23, 4(t3)')
                L.append('    fadd.s f22, f13, f19')
                L.append('    fsub.s f23, f15, f21')
                L.append('    fsw f22, 0(t4)')
                L.append('    fsw f23, 4(t4)')
                L.append('    fsub.s f22, f13, f19')
                L.append('    fadd.s f23, f15, f21')
                L.append('    fsw f22, 0(t5)')
                L.append('    fsw f23, 4(t5)')
                if k + 1 <= half // 2 and k + 1 <= k2 - 1:
                    L.append('    add t2, t2, a3')
                    L.append('    sub t3, t3, a3')
                    L.append('    sub t4, t4, a3')
                    L.append('    add t5, t5, a3')
        L.append('    ret')


# =============================================================================
# 4. GENERAL 1D RFFT, IRFFT, CFFT, ICFFT FOR L in {4, 6, 8, 10, 12, 16}
# =============================================================================
def emit_cfft_inline_core(L, N, inv, xr_regs, xi_regs, tmp_regs, cp):
    sgn = 1.0 if inv else -1.0
    t0, t1, t2, t3, t4, t5 = tmp_regs[:6]

    def bfly2(a, b):
        L.append(f'    fadd.s {t0}, {xr_regs[a]}, {xr_regs[b]}')
        L.append(f'    fsub.s {xr_regs[b]}, {xr_regs[a]}, {xr_regs[b]}')
        L.append(f'    fmv.s {xr_regs[a]}, {t0}')
        L.append(f'    fadd.s {t1}, {xi_regs[a]}, {xi_regs[b]}')
        L.append(f'    fsub.s {xi_regs[b]}, {xi_regs[a]}, {xi_regs[b]}')
        L.append(f'    fmv.s {xi_regs[a]}, {t1}')

    def mul_i(idx, plus_i):
        L.append(f'    fmv.s {t0}, {xr_regs[idx]}')
        if plus_i:
            L.append(f'    fneg.s {xr_regs[idx]}, {xi_regs[idx]}')
            L.append(f'    fmv.s {xi_regs[idx]}, {t0}')
        else:
            L.append(f'    fmv.s {xr_regs[idx]}, {xi_regs[idx]}')
            L.append(f'    fneg.s {xi_regs[idx]}, {t0}')

    def mul_tw(idx, ang):
        c, s = math.cos(ang), math.sin(ang)
        if abs(c - 1.0) < 1e-12 and abs(s) < 1e-12:
            return
        if abs(c + 1.0) < 1e-12 and abs(s) < 1e-12:
            L.append(f'    fneg.s {xr_regs[idx]}, {xr_regs[idx]}')
            L.append(f'    fneg.s {xi_regs[idx]}, {xi_regs[idx]}')
            return
        if abs(c) < 1e-12 and abs(s - 1.0) < 1e-12:
            mul_i(idx, True); return
        if abs(c) < 1e-12 and abs(s + 1.0) < 1e-12:
            mul_i(idx, False); return
        rc = cp.get(c)
        rs = cp.get(s)
        L.append(f'    fmul.s {t0}, {rc}, {xr_regs[idx]}')
        L.append(f'    fnmsub.s {t0}, {rs}, {xi_regs[idx]}, {t0}')
        L.append(f'    fmul.s {t1}, {rs}, {xr_regs[idx]}')
        L.append(f'    fmadd.s {xi_regs[idx]}, {rc}, {xi_regs[idx]}, {t1}')
        L.append(f'    fmv.s {xr_regs[idx]}, {t0}')

    def dft3(i0, i1, i2):
        c120 = cp.get(-0.5)
        s120 = cp.get(sgn * math.sqrt(3.0) / 2.0)
        L.append(f'    fadd.s {t0}, {xr_regs[i1]}, {xr_regs[i2]}')
        L.append(f'    fadd.s {t1}, {xi_regs[i1]}, {xi_regs[i2]}')
        L.append(f'    fsub.s {t2}, {xr_regs[i1]}, {xr_regs[i2]}')
        L.append(f'    fsub.s {t3}, {xi_regs[i1]}, {xi_regs[i2]}')
        L.append(f'    fmadd.s {t4}, {c120}, {t0}, {xr_regs[i0]}')
        L.append(f'    fmadd.s {t5}, {c120}, {t1}, {xi_regs[i0]}')
        L.append(f'    fadd.s {xr_regs[i0]}, {xr_regs[i0]}, {t0}')
        L.append(f'    fadd.s {xi_regs[i0]}, {xi_regs[i0]}, {t1}')
        L.append(f'    fnmsub.s {xr_regs[i1]}, {s120}, {t3}, {t4}')
        L.append(f'    fmadd.s {xr_regs[i2]}, {s120}, {t3}, {t4}')
        L.append(f'    fmadd.s {xi_regs[i1]}, {s120}, {t2}, {t5}')
        L.append(f'    fnmsub.s {xi_regs[i2]}, {s120}, {t2}, {t5}')

    def dft4(i0, i1, i2, i3):
        bfly2(i0, i2)
        bfly2(i1, i3)
        mul_i(i3, inv)
        bfly2(i0, i1)
        bfly2(i2, i3)
        L.append(f'    fmv.s {t0}, {xr_regs[i1]}')
        L.append(f'    fmv.s {xr_regs[i1]}, {xr_regs[i2]}')
        L.append(f'    fmv.s {xr_regs[i2]}, {t0}')
        L.append(f'    fmv.s {t1}, {xi_regs[i1]}')
        L.append(f'    fmv.s {xi_regs[i1]}, {xi_regs[i2]}')
        L.append(f'    fmv.s {xi_regs[i2]}, {t1}')

    def dft5(i0, i1, i2, i3, i4):
        c1 = math.cos(2 * math.pi / 5)
        c2 = math.cos(4 * math.pi / 5)
        s1 = sgn * math.sin(2 * math.pi / 5)
        s2 = sgn * math.sin(4 * math.pi / 5)
        rc1 = cp.get(c1); rc2 = cp.get(c2); rs1 = cp.get(s1); rs2 = cp.get(s2)
        bfly2(i1, i4)
        bfly2(i2, i3)
        L.append(f'    fmadd.s {t0}, {rc1}, {xr_regs[i1]}, {xr_regs[i0]}')
        L.append(f'    fmadd.s {t0}, {rc2}, {xr_regs[i2]}, {t0}')
        L.append(f'    fmadd.s {t1}, {rc1}, {xi_regs[i1]}, {xi_regs[i0]}')
        L.append(f'    fmadd.s {t1}, {rc2}, {xi_regs[i2]}, {t1}')
        L.append(f'    fmadd.s {t2}, {rc2}, {xr_regs[i1]}, {xr_regs[i0]}')
        L.append(f'    fmadd.s {t2}, {rc1}, {xr_regs[i2]}, {t2}')
        L.append(f'    fmadd.s {t3}, {rc2}, {xi_regs[i1]}, {xi_regs[i0]}')
        L.append(f'    fmadd.s {t3}, {rc1}, {xi_regs[i2]}, {t3}')
        L.append(f'    fadd.s {xr_regs[i0]}, {xr_regs[i0]}, {xr_regs[i1]}')
        L.append(f'    fadd.s {xr_regs[i0]}, {xr_regs[i0]}, {xr_regs[i2]}')
        L.append(f'    fadd.s {xi_regs[i0]}, {xi_regs[i0]}, {xi_regs[i1]}')
        L.append(f'    fadd.s {xi_regs[i0]}, {xi_regs[i0]}, {xi_regs[i2]}')
        L.append(f'    fmul.s {t4}, {rs1}, {xr_regs[i4]}')
        L.append(f'    fmadd.s {t4}, {rs2}, {xr_regs[i3]}, {t4}')
        L.append(f'    fmul.s {t5}, {rs1}, {xi_regs[i4]}')
        L.append(f'    fmadd.s {t5}, {rs2}, {xi_regs[i3]}, {t5}')
        L.append(f'    fsub.s {xr_regs[i1]}, {t0}, {t5}')
        L.append(f'    fadd.s {xi_regs[i1]}, {t1}, {t4}')
        L.append(f'    fmul.s {xr_regs[i2]}, {rs2}, {xr_regs[i4]}')
        L.append(f'    fnmsub.s {xr_regs[i2]}, {rs1}, {xr_regs[i3]}, {xr_regs[i2]}')
        L.append(f'    fmul.s {xi_regs[i2]}, {rs2}, {xi_regs[i4]}')
        L.append(f'    fnmsub.s {xi_regs[i2]}, {rs1}, {xi_regs[i3]}, {xi_regs[i2]}')
        L.append(f'    fadd.s {xr_regs[i4]}, {t0}, {t5}')
        L.append(f'    fsub.s {xi_regs[i4]}, {t1}, {t4}')
        L.append(f'    fadd.s {xr_regs[i3]}, {t2}, {xi_regs[i2]}')
        L.append(f'    fsub.s {xi_regs[i3]}, {t3}, {xr_regs[i2]}')
        L.append(f'    fmv.s {t4}, {xr_regs[i2]}')
        L.append(f'    fsub.s {xr_regs[i2]}, {t2}, {xi_regs[i2]}')
        L.append(f'    fadd.s {xi_regs[i2]}, {t3}, {t4}')

    if N == 3:
        dft3(0, 1, 2)
    elif N == 4:
        dft4(0, 1, 2, 3)
    elif N == 5:
        dft5(0, 1, 2, 3, 4)
    elif N == 6:
        dft3(0, 2, 4)
        dft3(1, 3, 5)
        mul_tw(3, sgn * 2 * math.pi * 1 / 6)
        mul_tw(5, sgn * 2 * math.pi * 2 / 6)
        bfly2(0, 1); bfly2(2, 3); bfly2(4, 5)
        for arr in (xr_regs, xi_regs):
            L.append(f'    fmv.s {t0}, {arr[1]}')
            L.append(f'    fmv.s {arr[1]}, {arr[2]}')
            L.append(f'    fmv.s {arr[2]}, {arr[4]}')
            L.append(f'    fmv.s {arr[4]}, {arr[3]}')
            L.append(f'    fmv.s {arr[3]}, {t0}')
    elif N == 8:
        dft4(0, 2, 4, 6)
        dft4(1, 3, 5, 7)
        mul_tw(3, sgn * 2 * math.pi * 1 / 8)
        mul_i(5, inv)
        mul_tw(7, sgn * 2 * math.pi * 3 / 8)
        bfly2(0, 1); bfly2(2, 3); bfly2(4, 5); bfly2(6, 7)
        for arr in (xr_regs, xi_regs):
            L.append(f'    fmv.s {t0}, {arr[1]}')
            L.append(f'    fmv.s {arr[1]}, {arr[2]}')
            L.append(f'    fmv.s {arr[2]}, {arr[4]}')
            L.append(f'    fmv.s {arr[4]}, {t0}')
            L.append(f'    fmv.s {t0}, {arr[3]}')
            L.append(f'    fmv.s {arr[3]}, {arr[6]}')
            L.append(f'    fmv.s {arr[6]}, {arr[5]}')
            L.append(f'    fmv.s {arr[5]}, {t0}')


def emit_cfft_sub(L, N, inv):
    name = f'{"icfft" if inv else "cfft"}1d_{N}'
    L.append(f'{name}:')
    if N <= 8:
        xr = [f'f{2*i}' for i in range(N)]
        xi = [f'f{2*i+1}' for i in range(N)]
        L.append('    mv t1, a0')
        for i in range(N):
            L.append(f'    flw {xr[i]}, 0(t1)')
            L.append(f'    flw {xi[i]}, 4(t1)')
            if i + 1 < N:
                L.append('    add t1, t1, a1')
        cp = ConstPool(L, [f'f{i}' for i in range(22, 32)])
        emit_cfft_inline_core(L, N, inv, xr, xi, [f'f{i}' for i in range(16, 22)], cp)
        L.append('    mv t1, a0')
        for i in range(N):
            L.append(f'    fsw {xr[i]}, 0(t1)')
            L.append(f'    fsw {xi[i]}, 4(t1)')
            if i + 1 < N:
                L.append('    add t1, t1, a1')
        L.append('    ret')
    elif N == 10:
        L.append('    addi sp, sp, -48')
        L.append('    slli t2, a1, 1')
        L.append('    mv t1, a0')
        for i in range(5):
            L.append(f'    flw f{2*i}, 0(t1)')
            L.append(f'    flw f{2*i+1}, 4(t1)')
            if i < 4:
                L.append('    add t1, t1, t2')
        cp = ConstPool(L, [f'f{i}' for i in range(20, 32)])
        xr5 = [f'f{2*i}' for i in range(5)]
        xi5 = [f'f{2*i+1}' for i in range(5)]
        emit_cfft_inline_core(L, 5, inv, xr5, xi5, [f'f{i}' for i in range(10, 16)], cp)
        for i in range(10):
            L.append(f'    fsw f{i}, {i*4}(sp)')
        L.append('    add t1, a0, a1')
        for i in range(5):
            L.append(f'    flw f{2*i}, 0(t1)')
            L.append(f'    flw f{2*i+1}, 4(t1)')
            if i < 4:
                L.append('    add t1, t1, t2')
        emit_cfft_inline_core(L, 5, inv, xr5, xi5, [f'f{i}' for i in range(10, 16)], cp)
        sgn = 1.0 if inv else -1.0
        L.append('    mv t1, a0')
        L.append('    slli t3, a1, 2')
        L.append('    add t3, t3, a1')
        L.append('    add t3, a0, t3')
        for k in range(5):
            L.append(f'    flw f10, {2*k*4}(sp)')
            L.append(f'    flw f11, {(2*k+1)*4}(sp)')
            if k == 0:
                or_r, oi_r = 'f0', 'f1'
            else:
                ang = sgn * 2.0 * math.pi * k / 10.0
                rc = cp.get(math.cos(ang))
                rs = cp.get(math.sin(ang))
                L.append(f'    fmul.s f12, {rc}, f{2*k}')
                L.append(f'    fnmsub.s f12, {rs}, f{2*k+1}, f12')
                L.append(f'    fmul.s f13, {rs}, f{2*k}')
                L.append(f'    fmadd.s f13, {rc}, f{2*k+1}, f13')
                or_r, oi_r = 'f12', 'f13'
            L.append(f'    fadd.s f14, f10, {or_r}')
            L.append(f'    fadd.s f15, f11, {oi_r}')
            L.append(f'    fsub.s f16, f10, {or_r}')
            L.append(f'    fsub.s f17, f11, {oi_r}')
            L.append('    fsw f14, 0(t1)')
            L.append('    fsw f15, 4(t1)')
            L.append('    fsw f16, 0(t3)')
            L.append('    fsw f17, 4(t3)')
            if k < 4:
                L.append('    add t1, t1, a1')
                L.append('    add t3, t3, a1')
        L.append('    addi sp, sp, 48')
        L.append('    ret')
    elif N == 12:
        sub6 = f'{"icfft" if inv else "cfft"}1d_6'
        sgn = 1.0 if inv else -1.0
        L.append('    addi sp, sp, -64')
        L.append('    sw ra, 0(sp)')
        L.append('    sw a0, 4(sp)')
        L.append('    sw a1, 8(sp)')
        L.append('    slli a1, a1, 1')
        L.append(f'    jal ra, {sub6}')
        L.append('    lw a0, 4(sp)')
        L.append('    lw t0, 8(sp)')
        L.append('    add a0, a0, t0')
        L.append('    slli a1, t0, 1')
        L.append(f'    jal ra, {sub6}')
        L.append('    lw a0, 4(sp)')
        L.append('    lw a1, 8(sp)')
        L.append('    slli t2, a1, 1')
        L.append('    mv t1, a0')
        for k in range(6):
            L.append(f'    flw f{2*k}, 0(t1)')
            L.append(f'    flw f{2*k+1}, 4(t1)')
            L.append('    add t3, t1, a1')
            L.append('    lw t4, 0(t3)')
            L.append('    lw t5, 4(t3)')
            L.append(f'    sw t4, {16+2*k*4}(sp)')
            L.append(f'    sw t5, {16+(2*k+1)*4}(sp)')
            if k < 5:
                L.append('    add t1, t1, t2')
        cp = ConstPool(L, [f'f{i}' for i in range(20, 32)])
        L.append('    mv t1, a0')
        L.append('    li t0, 6')
        L.append('    mul t3, a1, t0')
        L.append('    add t3, a0, t3')
        for k in range(6):
            L.append(f'    flw f12, {16+2*k*4}(sp)')
            L.append(f'    flw f13, {16+(2*k+1)*4}(sp)')
            if k == 0:
                or_r, oi_r = 'f12', 'f13'
            elif k == 3:
                if inv:
                    L.append('    fneg.s f14, f13')
                    L.append('    fmv.s f15, f12')
                else:
                    L.append('    fmv.s f14, f13')
                    L.append('    fneg.s f15, f12')
                or_r, oi_r = 'f14', 'f15'
            else:
                ang = sgn * 2.0 * math.pi * k / 12.0
                rc = cp.get(math.cos(ang))
                rs = cp.get(math.sin(ang))
                L.append(f'    fmul.s f14, {rc}, f12')
                L.append(f'    fnmsub.s f14, {rs}, f13, f14')
                L.append(f'    fmul.s f15, {rs}, f12')
                L.append(f'    fmadd.s f15, {rc}, f13, f15')
                or_r, oi_r = 'f14', 'f15'
            L.append(f'    fadd.s f16, f{2*k}, {or_r}')
            L.append(f'    fadd.s f17, f{2*k+1}, {oi_r}')
            L.append(f'    fsub.s f18, f{2*k}, {or_r}')
            L.append(f'    fsub.s f19, f{2*k+1}, {oi_r}')
            L.append('    fsw f16, 0(t1)')
            L.append('    fsw f17, 4(t1)')
            L.append('    fsw f18, 0(t3)')
            L.append('    fsw f19, 4(t3)')
            if k < 5:
                L.append('    add t1, t1, a1')
                L.append('    add t3, t3, a1')
        L.append('    lw ra, 0(sp)')
        L.append('    addi sp, sp, 64')
        L.append('    ret')
    elif N == 16:
        sub8 = f'{"icfft" if inv else "cfft"}1d_8'
        sgn = 1.0 if inv else -1.0
        L.append('    addi sp, sp, -80')
        L.append('    sw ra, 0(sp)')
        L.append('    sw a0, 4(sp)')
        L.append('    sw a1, 8(sp)')
        L.append('    slli a1, a1, 1')
        L.append(f'    jal ra, {sub8}')
        L.append('    lw a0, 4(sp)')
        L.append('    lw t0, 8(sp)')
        L.append('    add a0, a0, t0')
        L.append('    slli a1, t0, 1')
        L.append(f'    jal ra, {sub8}')
        L.append('    lw a0, 4(sp)')
        L.append('    lw a1, 8(sp)')
        L.append('    slli t2, a1, 1')
        L.append('    mv t1, a0')
        for k in range(8):
            L.append(f'    flw f{2*k}, 0(t1)')
            L.append(f'    flw f{2*k+1}, 4(t1)')
            L.append('    add t3, t1, a1')
            L.append('    lw t4, 0(t3)')
            L.append('    lw t5, 4(t3)')
            L.append(f'    sw t4, {16+2*k*4}(sp)')
            L.append(f'    sw t5, {16+(2*k+1)*4}(sp)')
            if k < 7:
                L.append('    add t1, t1, t2')
        cp = ConstPool(L, [f'f{i}' for i in range(24, 32)])
        L.append('    mv t1, a0')
        L.append('    slli t3, a1, 3')
        L.append('    add t3, a0, t3')
        for k in range(8):
            L.append(f'    flw f16, {16+2*k*4}(sp)')
            L.append(f'    flw f17, {16+(2*k+1)*4}(sp)')
            if k == 0:
                or_r, oi_r = 'f16', 'f17'
            elif k == 4:
                if inv:
                    L.append('    fneg.s f18, f17')
                    L.append('    fmv.s f19, f16')
                else:
                    L.append('    fmv.s f18, f17')
                    L.append('    fneg.s f19, f16')
                or_r, oi_r = 'f18', 'f19'
            else:
                ang = sgn * 2.0 * math.pi * k / 16.0
                rc = cp.get(math.cos(ang))
                rs = cp.get(math.sin(ang))
                L.append(f'    fmul.s f18, {rc}, f16')
                L.append(f'    fnmsub.s f18, {rs}, f17, f18')
                L.append(f'    fmul.s f19, {rs}, f16')
                L.append(f'    fmadd.s f19, {rc}, f17, f19')
                or_r, oi_r = 'f18', 'f19'
            L.append(f'    fadd.s f20, f{2*k}, {or_r}')
            L.append(f'    fadd.s f21, f{2*k+1}, {oi_r}')
            L.append(f'    fsub.s f22, f{2*k}, {or_r}')
            L.append(f'    fsub.s f23, f{2*k+1}, {oi_r}')
            L.append('    fsw f20, 0(t1)')
            L.append('    fsw f21, 4(t1)')
            L.append('    fsw f22, 0(t3)')
            L.append('    fsw f23, 4(t3)')
            if k < 7:
                L.append('    add t1, t1, a1')
                L.append('    add t3, t3, a1')
        L.append('    lw ra, 0(sp)')
        L.append('    addi sp, sp, 80')
        L.append('    ret')


def emit_rfft_sub(L, N):
    M = N // 2
    L.append(f'rfft1d_{N}:')
    if M == 2:
        for i in range(4):
            L.append(f'    flw f{i}, {i*4}(a0)')
        L.append('    fadd.s f4, f0, f2')
        L.append('    fsub.s f5, f0, f2')
        L.append('    fadd.s f6, f1, f3')
        L.append('    fsub.s f7, f1, f3')
        L.append('    fadd.s f8, f4, f6')
        L.append('    fsub.s f9, f4, f6')
        L.append('    fneg.s f7, f7')
        L.append('    fsw f8, 0(a1)')
        L.append('    sw zero, 4(a1)')
        L.append('    fsw f5, 8(a1)')
        L.append('    fsw f7, 12(a1)')
        L.append('    fsw f9, 16(a1)')
        L.append('    sw zero, 20(a1)')
        L.append('    ret')
        return

    if M in (4, 6, 8):
        L.append('    addi sp, sp, -16')
        L.append('    sw ra, 0(sp)')
        L.append('    sw a1, 4(sp)')
        for i in range(N):
            L.append(f'    lw t0, {i*4}(a0)')
            L.append(f'    sw t0, {i*4}(a1)')
        L.append('    mv a0, a1')
        L.append('    li a1, 8')
        L.append(f'    jal ra, cfft1d_{M}')
        L.append('    lw a1, 4(sp)')
    else:
        for i in range(N):
            L.append(f'    flw f{i}, {i*4}(a0)')
        cp_in = ConstPool(L, [f'f{i}' for i in range(20, 32)])
        emit_cfft_inline_core(L, M, False, [f'f{2*i}' for i in range(M)], [f'f{2*i+1}' for i in range(M)],
                              [f'f{i}' for i in range(10, 16)], cp_in)
        for i in range(N):
            L.append(f'    fsw f{i}, {i*4}(a1)')

    L.append('    flw f0, 0(a1)')
    L.append('    flw f1, 4(a1)')
    L.append('    fadd.s f2, f0, f1')
    L.append('    fsub.s f3, f0, f1')
    L.append('    fsw f2, 0(a1)')
    L.append('    sw zero, 4(a1)')
    L.append(f'    fsw f3, {M*8}(a1)')
    L.append(f'    sw zero, {M*8+4}(a1)')

    cp = ConstPool(L, [f'f{i}' for i in range(16, 32)])
    rhalf = cp.get(0.5)
    for k in range(1, M // 2 + 1):
        k2 = M - k
        if k == k2:
            L.append(f'    flw f1, {k*8+4}(a1)')
            L.append('    fneg.s f1, f1')
            L.append(f'    fsw f1, {k*8+4}(a1)')
        else:
            L.append(f'    flw f0, {k*8}(a1)')
            L.append(f'    flw f1, {k*8+4}(a1)')
            L.append(f'    flw f2, {k2*8}(a1)')
            L.append(f'    flw f3, {k2*8+4}(a1)')
            L.append('    fadd.s f4, f0, f2')
            L.append('    fsub.s f5, f1, f3')
            L.append('    fadd.s f6, f1, f3')
            L.append('    fsub.s f7, f2, f0')
            L.append(f'    fmul.s f4, f4, {rhalf}')
            L.append(f'    fmul.s f5, f5, {rhalf}')
            L.append(f'    fmul.s f6, f6, {rhalf}')
            L.append(f'    fmul.s f7, f7, {rhalf}')
            ang = 2.0 * math.pi * k / N
            rc = cp.get(math.cos(ang))
            rs = cp.get(math.sin(ang))
            L.append(f'    fmul.s f8, {rc}, f6')
            L.append(f'    fmadd.s f8, {rs}, f7, f8')
            L.append(f'    fmul.s f9, {rc}, f7')
            L.append(f'    fnmsub.s f9, {rs}, f6, f9')
            L.append('    fadd.s f10, f4, f8')
            L.append('    fadd.s f11, f5, f9')
            L.append('    fsub.s f12, f4, f8')
            L.append('    fsub.s f13, f9, f5')
            L.append(f'    fsw f10, {k*8}(a1)')
            L.append(f'    fsw f11, {k*8+4}(a1)')
            L.append(f'    fsw f12, {k2*8}(a1)')
            L.append(f'    fsw f13, {k2*8+4}(a1)')

    if M in (4, 6, 8):
        L.append('    lw ra, 0(sp)')
        L.append('    addi sp, sp, 16')
    L.append('    ret')


def emit_irfft_sub(L, N):
    M = N // 2
    L.append(f'irfft1d_{N}:')
    if M == 2:
        L.append('    flw f0, 0(a0)')
        L.append('    flw f1, 8(a0)')
        L.append('    flw f2, 12(a0)')
        L.append('    flw f3, 16(a0)')
        L.append('    fadd.s f4, f0, f3')
        L.append('    fsub.s f5, f0, f3')
        L.append('    fadd.s f1, f1, f1')
        L.append('    fadd.s f2, f2, f2')
        L.append('    fadd.s f6, f4, f1')
        L.append('    fsub.s f7, f5, f2')
        L.append('    fsub.s f8, f4, f1')
        L.append('    fadd.s f9, f5, f2')
        L.append('    fmul.s f6, f6, fa0')
        L.append('    fmul.s f7, f7, fa0')
        L.append('    fmul.s f8, f8, fa0')
        L.append('    fmul.s f9, f9, fa0')
        L.append('    fsw f6, 0(a1)')
        L.append('    fsw f7, 4(a1)')
        L.append('    fsw f8, 8(a1)')
        L.append('    fsw f9, 12(a1)')
        L.append('    ret')
        return

    L.append('    flw f0, 0(a0)')
    L.append(f'    flw f1, {M*8}(a0)')
    L.append('    fadd.s f2, f0, f1')
    L.append('    fsub.s f3, f0, f1')
    L.append('    fsw f2, 0(a1)')
    L.append('    fsw f3, 4(a1)')

    cp = ConstPool(L, [f'f{i}' for i in range(18, 32)])
    for k in range(1, M // 2 + 1):
        k2 = M - k
        if k == k2:
            L.append(f'    flw f0, {k*8}(a0)')
            L.append(f'    flw f1, {k*8+4}(a0)')
            L.append('    fadd.s f0, f0, f0')
            L.append('    fadd.s f1, f1, f1')
            L.append('    fneg.s f1, f1')
            L.append(f'    fsw f0, {k*8}(a1)')
            L.append(f'    fsw f1, {k*8+4}(a1)')
        else:
            L.append(f'    flw f0, {k*8}(a0)')
            L.append(f'    flw f1, {k*8+4}(a0)')
            L.append(f'    flw f2, {k2*8}(a0)')
            L.append(f'    flw f3, {k2*8+4}(a0)')
            L.append('    fadd.s f4, f0, f2')
            L.append('    fsub.s f5, f1, f3')
            L.append('    fsub.s f6, f0, f2')
            L.append('    fadd.s f7, f1, f3')
            ang = 2.0 * math.pi * k / N
            rc = cp.get(math.cos(ang))
            rs = cp.get(math.sin(ang))
            L.append(f'    fmul.s f8, {rs}, f6')
            L.append(f'    fmadd.s f8, {rc}, f7, f8')
            L.append(f'    fmul.s f9, {rc}, f6')
            L.append(f'    fnmsub.s f9, {rs}, f7, f9')
            L.append('    fsub.s f11, f4, f8')
            L.append('    fadd.s f12, f5, f9')
            L.append('    fadd.s f13, f4, f8')
            L.append('    fsub.s f14, f9, f5')
            L.append(f'    fsw f11, {k*8}(a1)')
            L.append(f'    fsw f12, {k*8+4}(a1)')
            L.append(f'    fsw f13, {k2*8}(a1)')
            L.append(f'    fsw f14, {k2*8+4}(a1)')

    if M in (4, 6, 8):
        L.append('    addi sp, sp, -16')
        L.append('    sw ra, 0(sp)')
        L.append('    sw a1, 4(sp)')
        L.append('    fsw fa0, 8(sp)')
        L.append('    mv a0, a1')
        L.append('    li a1, 8')
        L.append(f'    jal ra, icfft1d_{M}')
        L.append('    lw a1, 4(sp)')
        L.append('    flw fa0, 8(sp)')
        for i in range(N):
            L.append(f'    flw f0, {i*4}(a1)')
            L.append('    fmul.s f0, f0, fa0')
            L.append(f'    fsw f0, {i*4}(a1)')
        L.append('    lw ra, 0(sp)')
        L.append('    addi sp, sp, 16')
        L.append('    ret')
    else:
        L.append('    fmv.s f31, fa0')
        for i in range(N):
            L.append(f'    flw f{i}, {i*4}(a1)')
        cp_in = ConstPool(L, [f'f{i}' for i in range(20, 31)])
        emit_cfft_inline_core(L, M, True, [f'f{2*i}' for i in range(M)], [f'f{2*i+1}' for i in range(M)],
                              [f'f{i}' for i in range(10, 16)], cp_in)
        for i in range(N):
            L.append(f'    fmul.s f{i}, f{i}, f31')
            L.append(f'    fsw f{i}, {i*4}(a1)')
        L.append('    ret')


def emit_all_fft1d(L, sizes=(4, 6, 8, 10, 12, 16)):
    for N in sizes:
        emit_load_fconsts(L, N, 'w', 24)
        emit_load_fconsts(L, N, 'h', 28)
        emit_cfft_sub(L, N, inv=False)
        emit_cfft_sub(L, N, inv=True)
        emit_rfft_sub(L, N)
        emit_irfft_sub(L, N)
        emit_frfft(L, N, 3)
        emit_frfft_col(L, N, 3)
        emit_fcfft(L, N, 3)
        if N >= 6:
            emit_frfft(L, N, 5)
            emit_frfft_col(L, N, 5)
            emit_fcfft(L, N, 5)
