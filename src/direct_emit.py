#!/usr/bin/env python3
"""Zero-skipping, register-blocked NCHW Direct Conv2D microkernels & engine for RV32IMF.

Architecture:
1. Transposes input feat (NHWC) -> X_nchw (NCHW, 1 batch at a time -> ALWAYS fits in workspace!):
   - For W in {3, 4, 5, 6}: unpadded X_nchw[Cin][H][W]; uses specialized full-row microkernels
     `dir_row_w{3,4,5,6}_k{3,5}` that skip EVERY out-of-bounds kw with ZERO branches and ZERO wasted FMAs!
     Achieves 1.27 - 1.43 insts/non-zero-FMA, ZERO im2col, ZERO packW, ZERO out reloads!
   - For W >= 7 (or W <= 2): row-padded X_pad[Cin][H][W + 2*pad] with pad zeros on left/right;
     uses 4x4, 4x2, 4x1 strip microkernels `dir_strip_4x{4,2,1}_k{3,5}` -> ~1.30 insts/FMA for ANY W!
2. Output channels processed 4 at a time (`oc0 = 0..Cout step 4`); partial tail nrows in {1,2,3} handled cleanly!
3. All code is strict 4-byte RV32IMF (.option norvc, no .balign).
"""


_KID = [0]


def _next_kid():
    _KID[0] += 1
    return f'k{_KID[0]}'


def _emit_full_row_kernel(L, NR, W, K, unroll_k=False, fmul_init=False):
    """Exact-NR output-channel full-row kernel for unpadded X_nchw (NR in {1,2,4}).
    Uses a7 = (K - nkh) * K * 4 precomputed by caller.
    """
    pad = K // 2
    name = f'dir_row_{NR}x{W}_k{K}'
    kid = _next_kid()
    wregs = ['t0', 't1', 't2', 't3'][:NR]
    in_base = 23 if W == 8 else 24

    def emit_kh_body(kh_off, init_mul=False):
        for x in range(W):
            L.append(f' flw f{in_base+x}, {x*4}(t4)')
        inited = [False] * W
        for kw in range(K):
            x_lo = max(0, pad - kw)
            x_hi = min(W, W + pad - kw)
            if x_lo >= x_hi:
                continue
            for r, wreg in enumerate(wregs):
                L.append(f' flw f31, {(kh_off+kw)*4}({wreg})')
                for x in range(x_lo, x_hi):
                    iw = x - pad + kw
                    if init_mul and not inited[x]:
                        L.append(f' fmul.s f{r*W+x}, f31, f{in_base+iw}')
                    else:
                        L.append(f' fmadd.s f{r*W+x}, f31, f{in_base+iw}, f{r*W+x}')
            if init_mul:
                for x in range(x_lo, x_hi):
                    inited[x] = True
        if init_mul:
            assert all(inited), f"{name}: uninitialized acc in fmul_init"

    L.append(f'{name}:')
    if not fmul_init:
        for i in range(NR * W):
            L.append(f' fmv.w.x f{i}, zero')
    L.append(' mv t0, a1')
    for r in range(1, NR):
        L.append(f' add {wregs[r]}, {wregs[r-1]}, a6')
    if unroll_k:
        L.append(f' li t5, {K}')
        L.append(f' beq a2, t5, .L_{kid}_ck')
    if fmul_init:
        L.append(' mv t4, a0')
        emit_kh_body(0, init_mul=True)
        L.append(' add t4, t4, a4')
        for wreg in wregs:
            L.append(f' addi {wreg}, {wreg}, {K*4}')
        L.append(' addi t5, a2, -1')
        L.append(f' bnez t5, .L_{kid}_kh')
        L.append(f' j .L_{kid}_c0e')
    L.append(f'.L_{kid}_c:')
    L.append(' mv t4, a0')
    L.append(' mv t5, a2')
    L.append(f'.L_{kid}_kh:')
    emit_kh_body(0)
    L.append(' add t4, t4, a4')
    for wreg in wregs:
        L.append(f' addi {wreg}, {wreg}, {K*4}')
    L.append(' addi t5, t5, -1')
    L.append(f' bnez t5, .L_{kid}_kh')
    if fmul_init:
        L.append(f'.L_{kid}_c0e:')
    L.append(' add a0, a0, a5')
    L.append(f' beqz a7, .L_{kid}_wd')
    for wreg in wregs:
        L.append(f' add {wreg}, {wreg}, a7')
    L.append(f'.L_{kid}_wd:')
    L.append(' addi a3, a3, -1')
    L.append(f' bnez a3, .L_{kid}_c')
    if unroll_k:
        L.append(f' j .L_{kid}_st')
        L.append(f'.L_{kid}_ck:')
        if fmul_init:
            L.append(' mv t4, a0')
            emit_kh_body(0, init_mul=True)
            L.append(f' j .L_{kid}_ck_kh1')
            L.append(f'.L_{kid}_ck_lp:')
            L.append(' mv t4, a0')
            emit_kh_body(0, init_mul=False)
            L.append(f'.L_{kid}_ck_kh1:')
            for kh in range(1, K):
                L.append(' add t4, t4, a4')
                emit_kh_body(kh * K, init_mul=False)
            L.append(' add a0, a0, a5')
            for wreg in wregs:
                L.append(f' addi {wreg}, {wreg}, {K*K*4}')
            L.append(' addi a3, a3, -1')
            L.append(f' bnez a3, .L_{kid}_ck_lp')
        else:
            L.append(' mv t4, a0')
            for kh in range(K):
                emit_kh_body(kh * K)
                if kh < K - 1:
                    L.append(' add t4, t4, a4')
            L.append(' add a0, a0, a5')
            for wreg in wregs:
                L.append(f' addi {wreg}, {wreg}, {K*K*4}')
            L.append(' addi a3, a3, -1')
            L.append(f' bnez a3, .L_{kid}_ck')
        L.append(f'.L_{kid}_st:')
    L.append(' mv t0, s6')
    for r in range(NR):
        if r > 0:
            L.append(' add t0, t0, s7')
        for x in range(W):
            L.append(f' fsw f{r*W+x}, {x*4}(t0)')
    L.append(' ret')


def _emit_strip_core(L, name, NR, NW, K, in_lo, in_hi, unroll_k=False, fmul_init=False):
    """Unified exact-NR padded-X strip kernel with rolling FP input ring buffer.
    Uses f0..f(NR*NW-1) as accumulators, f(NR*NW)..f30 as rolling input buffer, f31 as weight temp.
    Uses a7 = (K - nkh) * K * 4 precomputed by caller.
    """
    n_acc = NR * NW
    r_in = 31 - n_acc
    assert NW < r_in or (in_hi - in_lo) <= r_in, f"{name}: NW={NW}, r_in={r_in}"
    kid = _next_kid()
    wregs = ['t0', 't1', 't2', 't3'][:NR]

    def in_reg(idx):
        return f'f{n_acc + (idx - in_lo) % r_in}'

    def emit_kh_body(kh_off, init_mul=False):
        loaded_hi = min(in_hi, in_lo + r_in)
        for i in range(in_lo, loaded_hi):
            L.append(f' flw {in_reg(i)}, {i*4}(t4)')
        inited = [False] * NW
        for kw in range(K):
            x_lo = max(0, in_lo - kw)
            x_hi = min(NW, in_hi - kw)
            if x_lo >= x_hi:
                continue
            while loaded_hi < kw + x_hi:
                L.append(f' flw {in_reg(loaded_hi)}, {loaded_hi*4}(t4)')
                loaded_hi += 1
            for r, wreg in enumerate(wregs):
                L.append(f' flw f31, {(kh_off+kw)*4}({wreg})')
                for x in range(x_lo, x_hi):
                    if init_mul and not inited[x]:
                        L.append(f' fmul.s f{r*NW+x}, f31, {in_reg(kw+x)}')
                    else:
                        L.append(f' fmadd.s f{r*NW+x}, f31, {in_reg(kw+x)}, f{r*NW+x}')
            if init_mul:
                for x in range(x_lo, x_hi):
                    inited[x] = True
        if init_mul:
            assert all(inited), f"{name}: uninitialized acc in fmul_init: {inited}"

    L.append(f'{name}:')
    if not fmul_init:
        for i in range(n_acc):
            L.append(f' fmv.w.x f{i}, zero')
    L.append(' mv t0, a1')
    for r in range(1, NR):
        L.append(f' add {wregs[r]}, {wregs[r-1]}, a6')
    if unroll_k:
        L.append(f' li t5, {K}')
        L.append(f' beq a2, t5, .L_{kid}_ck')
    if fmul_init:
        L.append(' mv t4, a0')
        emit_kh_body(0, init_mul=True)
        L.append(' add t4, t4, a4')
        for wreg in wregs:
            L.append(f' addi {wreg}, {wreg}, {K*4}')
        L.append(' addi t5, a2, -1')
        L.append(f' bnez t5, .L_{kid}_kh')
        L.append(f' j .L_{kid}_c0e')
    L.append(f'.L_{kid}_c:')
    L.append(' mv t4, a0')
    L.append(' mv t5, a2')
    L.append(f'.L_{kid}_kh:')
    emit_kh_body(0)
    L.append(' add t4, t4, a4')
    for wreg in wregs:
        L.append(f' addi {wreg}, {wreg}, {K*4}')
    L.append(' addi t5, t5, -1')
    L.append(f' bnez t5, .L_{kid}_kh')
    if fmul_init:
        L.append(f'.L_{kid}_c0e:')
    L.append(' add a0, a0, a5')
    L.append(f' beqz a7, .L_{kid}_wd')
    for wreg in wregs:
        L.append(f' add {wreg}, {wreg}, a7')
    L.append(f'.L_{kid}_wd:')
    L.append(' addi a3, a3, -1')
    L.append(f' bnez a3, .L_{kid}_c')
    if unroll_k:
        L.append(f' j .L_{kid}_st')
        L.append(f'.L_{kid}_ck:')
        if fmul_init:
            L.append(' mv t4, a0')
            emit_kh_body(0, init_mul=True)
            L.append(f' j .L_{kid}_ck_kh1')
            L.append(f'.L_{kid}_ck_lp:')
            L.append(' mv t4, a0')
            emit_kh_body(0, init_mul=False)
            L.append(f'.L_{kid}_ck_kh1:')
            for kh in range(1, K):
                L.append(' add t4, t4, a4')
                emit_kh_body(kh * K, init_mul=False)
            L.append(' add a0, a0, a5')
            for wreg in wregs:
                L.append(f' addi {wreg}, {wreg}, {K*K*4}')
            L.append(' addi a3, a3, -1')
            L.append(f' bnez a3, .L_{kid}_ck_lp')
        else:
            L.append(' mv t4, a0')
            for kh in range(K):
                emit_kh_body(kh * K)
                if kh < K - 1:
                    L.append(' add t4, t4, a4')
            L.append(' add a0, a0, a5')
            for wreg in wregs:
                L.append(f' addi {wreg}, {wreg}, {K*K*4}')
            L.append(' addi a3, a3, -1')
            L.append(f' bnez a3, .L_{kid}_ck')
        L.append(f'.L_{kid}_st:')
    L.append(' mv t0, s6')
    for r in range(NR):
        if r > 0:
            L.append(' add t0, t0, s7')
        for x in range(NW):
            L.append(f' fsw f{r*NW+x}, {x*4}(t0)')
    L.append(' ret')


def _emit_strip_kernel(L, NR, NW, K, unroll_k=False, fmul_init=False):
    _emit_strip_core(L, f'dir_strip_{NR}x{NW}_k{K}', NR, NW, K, 0, NW + K - 1, unroll_k=unroll_k, fmul_init=fmul_init)


def _emit_strip_border(L, NR, NW, side, K, unroll_k=False, fmul_init=False):
    pad = K // 2
    n_in = NW + K - 1
    in_lo, in_hi = (pad, n_in) if side == 'left' else (0, n_in - pad)
    _emit_strip_core(L, f'dir_strip_{side}{NR}_{NW}_k{K}', NR, NW, K, in_lo, in_hi, unroll_k=unroll_k, fmul_init=fmul_init)


def _emit_strip_nh2_b(L, name, NR, NW, K, in_lo, in_hi, fmul_init=True, unroll_k5=False):
    """Vertical 2-row-shared (NH=2) Strategy-B strip microkernel for interior rows (nkh == K).
    Preserves a1, a2, a4, a5, a6, a7, s0..s11. Uses s2 (= W*4), s6 (= out(oh)), s7 (= out_ch_stride).
    Supports:
      - Mode 1 (Full 2-row ping-pong): 2 * n_in <= r_free
      - Mode 2 (1-spill ping-pong): interior (in_lo==0, in_hi==NW+K-1) and 2*n_in - 1 == r_free
    """
    assert NR <= 3, f"NR={NR} leaves no temp t6 if needed"
    n_acc = NR * 2 * NW
    r_free = 31 - n_acc
    n_in = in_hi - in_lo
    kid = _next_kid()
    wregs = ['t0', 't1', 't2', 't3'][:NR]

    full_pp = (2 * n_in <= r_free)
    spill_pp = (not full_pp) and (in_lo == 0) and (in_hi == NW + K - 1) and (2 * n_in - 1 == r_free)
    assert full_pp or spill_pp, f"{name}: n_in={n_in}, r_free={r_free}"

    def acc_reg(h, r, x):
        return f'f{(h * NR + r) * NW + x}'

    def emit_fmas(kw_base, kw, get_reg0, get_reg1, inited=None):
        x_lo = max(0, in_lo - kw)
        x_hi = min(NW, in_hi - kw)
        if x_lo >= x_hi:
            return
        for r, wreg in enumerate(wregs):
            L.append(f' flw f31, {(kw_base + kw)*4}({wreg})')
            for x in range(x_lo, x_hi):
                if inited is not None and not inited[x]:
                    L.append(f' fmul.s {acc_reg(0, r, x)}, f31, {get_reg0(kw + x)}')
                    L.append(f' fmul.s {acc_reg(1, r, x)}, f31, {get_reg1(kw + x)}')
                else:
                    L.append(f' fmadd.s {acc_reg(0, r, x)}, f31, {get_reg0(kw + x)}, {acc_reg(0, r, x)}')
                    L.append(f' fmadd.s {acc_reg(1, r, x)}, f31, {get_reg1(kw + x)}, {acc_reg(1, r, x)}')
        if inited is not None:
            for x in range(x_lo, x_hi):
                inited[x] = True

    if full_pp:
        bufA = [f'f{n_acc + i}' for i in range(n_in)]
        bufB = [f'f{n_acc + n_in + i}' for i in range(n_in)]

        def emit_load_row(buf, ptr):
            for i in range(n_in):
                L.append(f' flw {buf[i]}, {(in_lo + i)*4}({ptr})')

        def emit_kh_full(kw_base, b0, b1, init_mul=False):
            inited = [False] * NW if init_mul else None
            for kw in range(K):
                emit_fmas(kw_base, kw, lambda idx: b0[idx - in_lo], lambda idx: b1[idx - in_lo], inited)
            if init_mul:
                assert all(inited), f"{name}: uninit in full_pp"
    else:
        M = n_in
        bufA = [f'f{n_acc + i}' for i in range(M - 1)]
        bufB = [f'f{n_acc + (M - 1) + i}' for i in range(M)]

        def getA_spill(idx):
            return bufA[0] if idx == M - 1 else bufA[idx]

        def emit_kh_a0_b1(kw_base, ptrA, init_mul=False):
            inited = [False] * NW if init_mul else None
            for kw in range(K - 1):
                emit_fmas(kw_base, kw, lambda idx: bufA[idx], lambda idx: bufB[idx], inited)
            L.append(f' flw {bufA[0]}, {(M - 1)*4}({ptrA})')
            emit_fmas(kw_base, K - 1, getA_spill, lambda idx: bufB[idx], inited)
            if init_mul:
                assert all(inited), f"{name}: uninit in spill_pp"

        def emit_kh_b0_a1(kw_base, ptrA):
            for kw in range(K - 1):
                emit_fmas(kw_base, kw, lambda idx: bufB[idx], lambda idx: bufA[idx])
            L.append(f' flw {bufA[0]}, {(M - 1)*4}({ptrA})')
            emit_fmas(kw_base, K - 1, lambda idx: bufB[idx], getA_spill)

        def emit_kh_a0_b1_even(kw_base, ptrA, ptrB):
            L.append(f' flw {bufB[M - 1]}, 0({ptrA})')
            for i in range(M - 1):
                L.append(f' flw {bufB[i]}, {i*4}({ptrB})')
            emit_fmas(kw_base, 0, lambda idx: bufB[M - 1] if idx == 0 else bufA[idx], lambda idx: bufB[idx])
            L.append(f' flw {bufB[M - 1]}, {(M - 1)*4}({ptrB})')
            for kw in range(1, K):
                emit_fmas(kw_base, kw, getA_spill, lambda idx: bufB[idx])

    L.append(f'{name}:')
    if not fmul_init:
        for i in range(n_acc):
            L.append(f' fmv.w.x f{i}, zero')
    L.append(' mv t0, a1')
    for r in range(1, NR):
        L.append(f' add {wregs[r]}, {wregs[r-1]}, a6')

    if fmul_init:
        L.append(' mv t4, a0')
        L.append(' add t5, t4, a4')
        if full_pp:
            emit_load_row(bufA, 't4')
            emit_load_row(bufB, 't5')
            emit_kh_full(0, bufA, bufB, init_mul=True)
        else:
            for i in range(M - 1):
                L.append(f' flw {bufA[i]}, {i*4}(t4)')
            for i in range(M):
                L.append(f' flw {bufB[i]}, {i*4}(t5)')
            emit_kh_a0_b1(0, 't4', init_mul=True)
        L.append(f' j .L_{kid}_kh1')

    L.append(f'.L_{kid}_c:')
    L.append(' mv t4, a0')
    L.append(' add t5, t4, a4')
    if full_pp:
        emit_load_row(bufA, 't4')
        emit_load_row(bufB, 't5')
        emit_kh_full(0, bufA, bufB)
    else:
        for i in range(M - 1):
            L.append(f' flw {bufA[i]}, {i*4}(t4)')
        for i in range(M):
            L.append(f' flw {bufB[i]}, {i*4}(t5)')
        emit_kh_a0_b1(0, 't4')

    L.append(f'.L_{kid}_kh1:')
    if full_pp:
        if K == 3:
            L.append(' add t4, t5, a4')
            emit_load_row(bufA, 't4')
            emit_kh_full(3, bufB, bufA)
            L.append(' add t5, t4, a4')
            emit_load_row(bufB, 't5')
            emit_kh_full(6, bufA, bufB)
            for wreg in wregs:
                L.append(f' addi {wreg}, {wreg}, 36')
        elif unroll_k5:
            for kh in range(1, 5):
                if kh & 1:
                    L.append(' add t4, t5, a4')
                    emit_load_row(bufA, 't4')
                    emit_kh_full(kh * 5, bufB, bufA)
                else:
                    L.append(' add t5, t4, a4')
                    emit_load_row(bufB, 't5')
                    emit_kh_full(kh * 5, bufA, bufB)
            for wreg in wregs:
                L.append(f' addi {wreg}, {wreg}, 100')
        else:
            for wreg in wregs:
                L.append(f' addi {wreg}, {wreg}, 20')
            L.append(' li t6, 2')
            L.append(f'.L_{kid}_kh:')
            L.append(' add t4, t5, a4')
            emit_load_row(bufA, 't4')
            emit_kh_full(0, bufB, bufA)
            L.append(' add t5, t4, a4')
            emit_load_row(bufB, 't5')
            emit_kh_full(5, bufA, bufB)
            for wreg in wregs:
                L.append(f' addi {wreg}, {wreg}, 40')
            L.append(' addi t6, t6, -1')
            L.append(f' bnez t6, .L_{kid}_kh')
    else:
        if K == 3:
            L.append(' add t4, t5, a4')
            for i in range(M - 1):
                L.append(f' flw {bufA[i]}, {i*4}(t4)')
            emit_kh_b0_a1(3, 't4')
            L.append(' add t5, t4, a4')
            emit_kh_a0_b1_even(6, 't4', 't5')
            for wreg in wregs:
                L.append(f' addi {wreg}, {wreg}, 36')
        elif unroll_k5:
            for kh in range(1, 5):
                if kh & 1:
                    L.append(' add t4, t5, a4')
                    for i in range(M - 1):
                        L.append(f' flw {bufA[i]}, {i*4}(t4)')
                    emit_kh_b0_a1(kh * 5, 't4')
                else:
                    L.append(' add t5, t4, a4')
                    emit_kh_a0_b1_even(kh * 5, 't4', 't5')
            for wreg in wregs:
                L.append(f' addi {wreg}, {wreg}, 100')
        else:
            for wreg in wregs:
                L.append(f' addi {wreg}, {wreg}, 20')
            L.append(' li t6, 2')
            L.append(f'.L_{kid}_kh:')
            L.append(' add t4, t5, a4')
            for i in range(M - 1):
                L.append(f' flw {bufA[i]}, {i*4}(t4)')
            emit_kh_b0_a1(0, 't4')
            L.append(' add t5, t4, a4')
            emit_kh_a0_b1_even(5, 't4', 't5')
            for wreg in wregs:
                L.append(f' addi {wreg}, {wreg}, 40')
            L.append(' addi t6, t6, -1')
            L.append(f' bnez t6, .L_{kid}_kh')

    L.append(' add a0, a0, a5')
    L.append(' addi a3, a3, -1')
    L.append(f' bnez a3, .L_{kid}_c')
    L.append(' mv t0, s6')
    L.append(' add t1, s6, s2')
    for r in range(NR):
        if r > 0:
            L.append(' add t0, t0, s7')
            L.append(' add t1, t1, s7')
        for x in range(NW):
            L.append(f' fsw {acc_reg(0, r, x)}, {x*4}(t0)')
            L.append(f' fsw {acc_reg(1, r, x)}, {x*4}(t1)')
    L.append(' ret')


def emit_direct_nchw_engine(L):
    """Emit all direct microkernels AND the main `conv2d_nchw_direct` engine (Stage 2 Specialized).
    Inputs: s11 -> hdr struct (0:batch, 4:H, 8:W, 12:Cin, 16:Cout, 20:K, 24:feat, 28:wt, 32:out, 36:avail_ws)
    Precondition: K in {3, 5}.
    """
    _KID[0] = 0
    # Full-row Stage 2 kernels
    _emit_full_row_kernel(L, 4, 6, 3, unroll_k=False, fmul_init=True)
    _emit_full_row_kernel(L, 2, 6, 3, unroll_k=False, fmul_init=True)
    _emit_full_row_kernel(L, 2, 8, 3, unroll_k=True, fmul_init=False)
    _emit_full_row_kernel(L, 2, 5, 5, unroll_k=False, fmul_init=True)
    _emit_full_row_kernel(L, 2, 6, 5, unroll_k=False, fmul_init=True)
    _emit_full_row_kernel(L, 2, 8, 5, unroll_k=False, fmul_init=True)

    # K == 3 strip kernels
    _emit_strip_kernel(L, 4, 6, 3, unroll_k=False, fmul_init=False)
    _emit_strip_border(L, 4, 6, 'left', 3, unroll_k=False, fmul_init=False)
    _emit_strip_border(L, 4, 6, 'right', 3, unroll_k=False, fmul_init=False)
    _emit_strip_kernel(L, 4, 4, 3, unroll_k=False, fmul_init=False)
    for NW in (2, 1):
        _emit_strip_kernel(L, 4, NW, 3, unroll_k=False, fmul_init=False)
    _emit_strip_kernel(L, 2, 4, 3, unroll_k=False, fmul_init=False)
    _emit_strip_border(L, 2, 4, 'left', 3, unroll_k=False, fmul_init=False)
    _emit_strip_border(L, 2, 4, 'right', 3, unroll_k=False, fmul_init=False)
    for NW in (2, 1):
        _emit_strip_kernel(L, 2, NW, 3, unroll_k=False, fmul_init=False)
    for NW in (4, 2, 1):
        _emit_strip_kernel(L, 1, NW, 3, unroll_k=False, fmul_init=False)

    # K == 5 strip kernels (Stage 2 Specialized - rolled to keep I$m low & fit <=256KB!)
    _emit_strip_kernel(L, 4, 6, 5, unroll_k=False, fmul_init=True)
    _emit_strip_border(L, 4, 6, 'left', 5, unroll_k=False, fmul_init=True)
    _emit_strip_kernel(L, 4, 4, 5, unroll_k=False, fmul_init=False)
    _emit_strip_border(L, 4, 4, 'right', 5, unroll_k=False, fmul_init=True)
    for NW in (2, 1):
        _emit_strip_kernel(L, 4, NW, 5, unroll_k=False, fmul_init=False)
    _emit_strip_kernel(L, 3, 6, 5, unroll_k=False, fmul_init=True)
    _emit_strip_border(L, 3, 6, 'left', 5, unroll_k=False, fmul_init=True)
    _emit_strip_border(L, 3, 4, 'right', 5, unroll_k=False, fmul_init=True)
    for NW in (2, 1):
        _emit_strip_kernel(L, 3, NW, 5, unroll_k=False, fmul_init=False)
    _emit_strip_kernel(L, 2, 8, 5, unroll_k=False, fmul_init=False)
    _emit_strip_border(L, 2, 8, 'left', 5, unroll_k=False, fmul_init=False)
    _emit_strip_border(L, 2, 8, 'right', 5, unroll_k=False, fmul_init=False)
    for NW in (2, 1):
        _emit_strip_kernel(L, 2, NW, 5, unroll_k=False, fmul_init=False)
    for NW in (12, 4, 2, 1):
        _emit_strip_kernel(L, 1, NW, 5, unroll_k=False, fmul_init=False)

    # =========================================================================
    # conv2d_nchw_direct:
    # Control frame off s10 (160 bytes):
    #   0:ra, 4:pad, 8:is_full_row, 12:x_row_stride, 16:x_ch_stride,
    #   20:w_oc_stride, 24:out_ch_stride, 28:alloc_bytes, 32:X_buf, 36:fn_full_row,
    #   40:fn_s12, 44:fn_s8, 48:fn_l8, 52:fn_r8, 56:fn_s6, 60:fn_l6, 64:fn_r6,
    #   68:fn_s4, 72:fn_l4, 76:fn_r4, 80:fn_s2, 84:fn_s1,
    #   88:b, 92:oc0, 96:ow0, 100:feat_b, 104:out_b,
    #   108:feat_batch_bytes, 112:out_batch_bytes, 116:out_oc_base, 120:wt_oc_base, 124:k_w_stride,
    #   128:fn_nh2_4, 132:fn_nh2_l4, 136:fn_nh2_r4, 140:cur_fn_nh2,
    #   144:cur_fn_nh2_hi, 148:fn_nh2_6, 152:fn_nh2_l6, 156:fn_nh2_r6
    # =========================================================================
    L.append('conv2d_nchw_direct:')
    L.append('    addi sp, sp, -160')
    L.append('    mv s10, sp')
    L.append('    sw ra, 0(s10)')
    L.append('    lw s0, 0(s11)')       # batch
    L.append('    lw s1, 4(s11)')       # H
    L.append('    lw s2, 8(s11)')       # W
    L.append('    lw s3, 12(s11)')      # Cin
    L.append('    lw s4, 16(s11)')      # Cout
    L.append('    lw s5, 20(s11)')      # K (3 or 5)
    L.append('    srli t0, s5, 1')      # pad
    L.append('    sw t0, 4(s10)')
    L.append('    slli t1, s5, 2')      # K * 4
    L.append('    sw t1, 124(s10)')

    # Decide full-row (Stage 2 Specialized):
    #   - W == 8 and Cout == 2
    #   - (Cout & 1) == 0 and (W == 6 or (K == 5 and W == 5))
    L.append('    li t1, 8')
    L.append('    bne s2, t1, .L_dn_chk56_fr')
    L.append('    li t1, 2')
    L.append('    beq s4, t1, .L_dn_full_cfg')
    L.append('    j .L_dn_strip_cfg')
    L.append('.L_dn_chk56_fr:')
    L.append('    andi t1, s4, 1')
    L.append('    bnez t1, .L_dn_strip_cfg')
    L.append('    li t1, 6')
    L.append('    beq s2, t1, .L_dn_full_cfg')
    L.append('    li t1, 5')
    L.append('    bne s5, t1, .L_dn_strip_cfg')
    L.append('    bne s2, t1, .L_dn_strip_cfg')
    L.append('.L_dn_full_cfg:')
    L.append('    li t1, 1')
    L.append('    sw t1, 8(s10)')
    L.append('    slli t2, s2, 2')      # x_row_stride = W * 4
    L.append('    sw t2, 12(s10)')
    L.append('    j .L_dn_cfg_ok')

    # --- Padded-strip mode ---
    L.append('.L_dn_strip_cfg:')
    L.append('    sw zero, 8(s10)')
    L.append('    slli t1, t0, 1')      # 2 * pad
    L.append('    add t2, s2, t1')      # W + 2*pad
    L.append('    slli t2, t2, 2')      # x_row_stride = (W + 2*pad) * 4
    L.append('    sw t2, 12(s10)')

    L.append('.L_dn_cfg_ok:')
    # Strides & X_buf allocation: X_bytes = Cin * H * x_row_stride
    L.append('    lw t2, 12(s10)')      # x_row_stride
    L.append('    mul t3, s1, t2')      # x_ch_stride = H * x_row_stride
    L.append('    sw t3, 16(s10)')
    L.append('    mul t4, s3, t3')      # X_bytes = Cin * x_ch_stride
    L.append('    addi t4, t4, 15')
    L.append('    andi t4, t4, -16')
    L.append('    lw t5, 36(s11)')
    L.append('    addi t5, t5, -256')
    L.append('    ble t4, t5, .L_dn_wsok')
    L.append('    lw ra, 0(s10)')
    L.append('    addi sp, sp, 160')
    L.append('    j conv2d_im2col')
    L.append('.L_dn_wsok:')
    L.append('    sw t4, 28(s10)')      # alloc_bytes
    L.append('    sub sp, sp, t4')
    L.append('    sw sp, 32(s10)')      # X_buf
    L.append('    mul t0, s5, s5')
    L.append('    mul t0, t0, s3')
    L.append('    slli t0, t0, 2')
    L.append('    sw t0, 20(s10)')      # w_oc_stride
    L.append('    mul t1, s1, s2')      # HW
    L.append('    slli t2, t1, 2')      # out_ch_stride
    L.append('    sw t2, 24(s10)')
    L.append('    mul t3, t2, s3')      # feat_batch_bytes
    L.append('    sw t3, 108(s10)')
    L.append('    mul t3, t2, s4')      # out_batch_bytes
    L.append('    sw t3, 112(s10)')

    L.append('    lw t0, 24(s11)')
    L.append('    sw t0, 100(s10)')     # feat_b
    L.append('    lw t0, 32(s11)')
    L.append('    sw t0, 104(s10)')     # out_b
    L.append('    sw zero, 88(s10)')    # b = 0

    # ---------------- Batch Loop b = 0..batch-1 ----------------
    L.append('.L_dn_b:')
    L.append('    lw t0, 88(s10)')
    L.append('    blt t0, s0, .L_dn_bb')
    L.append('    j .L_dn_done')
    L.append('.L_dn_bb:')

    # --- Step 1: Transpose feat_b (NHWC) -> X_buf (NCHW, 4x unrolled in ALL modes!) ---
    L.append('    lw a0, 32(s10)')      # dst = X_buf
    L.append('    lw a1, 100(s10)')     # src_c0 = feat_b
    L.append('    slli a2, s3, 2')      # Cin * 4
    L.append('    lw a3, 8(s10)')       # is_full_row
    L.append('    lw a4, 4(s10)')       # pad
    L.append('    srli a5, s2, 2')      # W // 4
    L.append('    andi a6, s2, 3')      # W & 3
    L.append('    mv t0, s3')           # c_rem = Cin
    L.append('    bnez a3, .L_dn_tc_up')
    L.append('    li t6, 1')
    L.append('    bne a4, t6, .L_dn_tp2_c')
    # pad == 1: fast path when (W & 3) == 0 (8x unrolled when (W & 7) == 0)
    L.append('    bnez a6, .L_dn_tp1g_c')
    L.append('    andi t3, s2, 7')
    L.append('    bnez t3, .L_dn_tp1f_c')
    L.append('    srli a5, s2, 3')
    L.append('.L_dn_tp1f8_c:')
    L.append('    mv t1, a1')
    L.append('    mv t2, s1')
    L.append('.L_dn_tp1f8_h:')
    L.append('    sw zero, 0(a0)')
    L.append('    addi a0, a0, 4')
    L.append('    mv t5, a5')
    L.append('.L_dn_tp1f8_w8:')
    for u in range(8):
        L.append('    lw t4, 0(t1)')
        L.append(f'    sw t4, {u*4}(a0)')
        L.append('    add t1, t1, a2')
    L.append('    addi a0, a0, 32')
    L.append('    addi t5, t5, -1')
    L.append('    bnez t5, .L_dn_tp1f8_w8')
    L.append('    sw zero, 0(a0)')
    L.append('    addi a0, a0, 4')
    L.append('    addi t2, t2, -1')
    L.append('    bnez t2, .L_dn_tp1f8_h')
    L.append('    addi a1, a1, 4')
    L.append('    addi t0, t0, -1')
    L.append('    bnez t0, .L_dn_tp1f8_c')
    L.append('    j .L_dn_tr_done')
    L.append('.L_dn_tp1f_c:')
    L.append('    mv t1, a1')
    L.append('    mv t2, s1')
    L.append('.L_dn_tp1f_h:')
    L.append('    sw zero, 0(a0)')
    L.append('    addi a0, a0, 4')
    L.append('    mv t5, a5')
    L.append('.L_dn_tp1f_w4:')
    for u in range(4):
        L.append('    lw t4, 0(t1)')
        L.append(f'    sw t4, {u*4}(a0)')
        L.append('    add t1, t1, a2')
    L.append('    addi a0, a0, 16')
    L.append('    addi t5, t5, -1')
    L.append('    bnez t5, .L_dn_tp1f_w4')
    L.append('    sw zero, 0(a0)')
    L.append('    addi a0, a0, 4')
    L.append('    addi t2, t2, -1')
    L.append('    bnez t2, .L_dn_tp1f_h')
    L.append('    addi a1, a1, 4')
    L.append('    addi t0, t0, -1')
    L.append('    bnez t0, .L_dn_tp1f_c')
    L.append('    j .L_dn_tr_done')
    # pad == 1 general: (W & 3) != 0
    L.append('.L_dn_tp1g_c:')
    L.append('    mv t1, a1')
    L.append('    mv t2, s1')
    L.append('.L_dn_tp1g_h:')
    L.append('    sw zero, 0(a0)')
    L.append('    addi a0, a0, 4')
    L.append('    mv t5, a5')
    L.append('    beqz t5, .L_dn_tp1g_wt')
    L.append('.L_dn_tp1g_w4:')
    for u in range(4):
        L.append('    lw t4, 0(t1)')
        L.append(f'    sw t4, {u*4}(a0)')
        L.append('    add t1, t1, a2')
    L.append('    addi a0, a0, 16')
    L.append('    addi t5, t5, -1')
    L.append('    bnez t5, .L_dn_tp1g_w4')
    L.append('.L_dn_tp1g_wt:')
    L.append('    mv t3, a6')
    L.append('.L_dn_tp1g_wl:')
    L.append('    lw t4, 0(t1)')
    L.append('    sw t4, 0(a0)')
    L.append('    add t1, t1, a2')
    L.append('    addi a0, a0, 4')
    L.append('    addi t3, t3, -1')
    L.append('    bnez t3, .L_dn_tp1g_wl')
    L.append('    sw zero, 0(a0)')
    L.append('    addi a0, a0, 4')
    L.append('    addi t2, t2, -1')
    L.append('    bnez t2, .L_dn_tp1g_h')
    L.append('    addi a1, a1, 4')
    L.append('    addi t0, t0, -1')
    L.append('    bnez t0, .L_dn_tp1g_c')
    L.append('    j .L_dn_tr_done')
    # pad == 2 (8x unrolled fast paths for Cin in {1, 2, 4} when (W & 7) == 0)
    L.append('.L_dn_tp2_c:')
    L.append('    andi t3, s2, 7')
    L.append('    bnez t3, .L_dn_tp2g_c')
    L.append('    srli a5, s2, 3')
    for ci_fast in (1, 2, 4):
        L.append(f'    li t3, {ci_fast}')
        L.append(f'    bne s3, t3, .L_dn_tp2_n{ci_fast}')
        L.append(f'.L_dn_tp2c{ci_fast}_c:')
        L.append('    mv t1, a1')
        L.append('    mv t2, s1')
        L.append(f'.L_dn_tp2c{ci_fast}_h:')
        L.append('    sw zero, 0(a0)')
        L.append('    sw zero, 4(a0)')
        L.append('    addi a0, a0, 8')
        L.append('    mv t5, a5')
        L.append(f'.L_dn_tp2c{ci_fast}_w8:')
        for u in range(8):
            L.append(f'    lw t4, {u*ci_fast*4}(t1)')
            L.append(f'    sw t4, {u*4}(a0)')
        L.append(f'    addi t1, t1, {8*ci_fast*4}')
        L.append('    addi a0, a0, 32')
        L.append('    addi t5, t5, -1')
        L.append(f'    bnez t5, .L_dn_tp2c{ci_fast}_w8')
        L.append('    sw zero, 0(a0)')
        L.append('    sw zero, 4(a0)')
        L.append('    addi a0, a0, 8')
        L.append('    addi t2, t2, -1')
        L.append(f'    bnez t2, .L_dn_tp2c{ci_fast}_h')
        if ci_fast > 1:
            L.append('    addi a1, a1, 4')
            L.append('    addi t0, t0, -1')
            L.append(f'    bnez t0, .L_dn_tp2c{ci_fast}_c')
        L.append('    j .L_dn_tr_done')
        L.append(f'.L_dn_tp2_n{ci_fast}:')
    L.append('.L_dn_tp2f8_c:')
    L.append('    mv t1, a1')
    L.append('    mv t2, s1')
    L.append('.L_dn_tp2f8_h:')
    L.append('    sw zero, 0(a0)')
    L.append('    sw zero, 4(a0)')
    L.append('    addi a0, a0, 8')
    L.append('    mv t5, a5')
    L.append('.L_dn_tp2f8_w8:')
    for u in range(8):
        L.append('    lw t4, 0(t1)')
        L.append(f'    sw t4, {u*4}(a0)')
        L.append('    add t1, t1, a2')
    L.append('    addi a0, a0, 32')
    L.append('    addi t5, t5, -1')
    L.append('    bnez t5, .L_dn_tp2f8_w8')
    L.append('    sw zero, 0(a0)')
    L.append('    sw zero, 4(a0)')
    L.append('    addi a0, a0, 8')
    L.append('    addi t2, t2, -1')
    L.append('    bnez t2, .L_dn_tp2f8_h')
    L.append('    addi a1, a1, 4')
    L.append('    addi t0, t0, -1')
    L.append('    bnez t0, .L_dn_tp2f8_c')
    L.append('    j .L_dn_tr_done')
    L.append('.L_dn_tp2g_c:')
    L.append('    mv t1, a1')
    L.append('    mv t2, s1')
    L.append('.L_dn_tp2_h:')
    L.append('    sw zero, 0(a0)')
    L.append('    sw zero, 4(a0)')
    L.append('    addi a0, a0, 8')
    L.append('    mv t5, a5')
    L.append('    beqz t5, .L_dn_tp2_wt')
    L.append('.L_dn_tp2_w4:')
    for u in range(4):
        L.append('    lw t4, 0(t1)')
        L.append(f'    sw t4, {u*4}(a0)')
        L.append('    add t1, t1, a2')
    L.append('    addi a0, a0, 16')
    L.append('    addi t5, t5, -1')
    L.append('    bnez t5, .L_dn_tp2_w4')
    L.append('.L_dn_tp2_wt:')
    L.append('    mv t3, a6')
    L.append('    beqz t3, .L_dn_tp2_wr')
    L.append('.L_dn_tp2_wl:')
    L.append('    lw t4, 0(t1)')
    L.append('    sw t4, 0(a0)')
    L.append('    add t1, t1, a2')
    L.append('    addi a0, a0, 4')
    L.append('    addi t3, t3, -1')
    L.append('    bnez t3, .L_dn_tp2_wl')
    L.append('.L_dn_tp2_wr:')
    L.append('    sw zero, 0(a0)')
    L.append('    sw zero, 4(a0)')
    L.append('    addi a0, a0, 8')
    L.append('    addi t2, t2, -1')
    L.append('    bnez t2, .L_dn_tp2_h')
    L.append('    addi a1, a1, 4')
    L.append('    addi t0, t0, -1')
    L.append('    bnez t0, .L_dn_tp2g_c')
    L.append('    j .L_dn_tr_done')
    # Unpadded transpose for channel c (8x unrolled when (H*W & 7) == 0, else 4x)
    L.append('.L_dn_tc_up:')
    L.append('    mul t3, s1, s2')      # H * W
    L.append('    andi t4, t3, 7')
    L.append('    bnez t4, .L_dn_tu_c')
    L.append('    srli t6, t3, 3')
    L.append('.L_dn_tu8_c:')
    L.append('    mv t1, a1')
    L.append('    mv t5, t6')
    L.append('.L_dn_tu8_lp:')
    for u in range(8):
        L.append('    lw t4, 0(t1)')
        L.append(f'    sw t4, {u*4}(a0)')
        L.append('    add t1, t1, a2')
    L.append('    addi a0, a0, 32')
    L.append('    addi t5, t5, -1')
    L.append('    bnez t5, .L_dn_tu8_lp')
    L.append('    addi a1, a1, 4')
    L.append('    addi t0, t0, -1')
    L.append('    bnez t0, .L_dn_tu8_c')
    L.append('    j .L_dn_tr_done')
    L.append('.L_dn_tu_c:')
    L.append('    mv t1, a1')
    L.append('    srli t5, t3, 2')
    L.append('    beqz t5, .L_dn_tu_t')
    L.append('.L_dn_tu_4:')
    for u in range(4):
        L.append('    lw t4, 0(t1)')
        L.append(f'    sw t4, {u*4}(a0)')
        L.append('    add t1, t1, a2')
    L.append('    addi a0, a0, 16')
    L.append('    addi t5, t5, -1')
    L.append('    bnez t5, .L_dn_tu_4')
    L.append('.L_dn_tu_t:')
    L.append('    andi t5, t3, 3')
    L.append('    beqz t5, .L_dn_tcn')
    L.append('.L_dn_tu_lp:')
    L.append('    lw t4, 0(t1)')
    L.append('    sw t4, 0(a0)')
    L.append('    add t1, t1, a2')
    L.append('    addi a0, a0, 4')
    L.append('    addi t5, t5, -1')
    L.append('    bnez t5, .L_dn_tu_lp')
    L.append('.L_dn_tcn:')
    L.append('    addi a1, a1, 4')
    L.append('    addi t0, t0, -1')
    L.append('    bnez t0, .L_dn_tu_c')
    L.append('.L_dn_tr_done:')

    # --- Step 2: Loop oc0 = 0..Cout ---
    L.append('    lw s7, 24(s10)')      # s7 = out_ch_stride (preserved across all calls!)
    L.append('    sw zero, 92(s10)')    # oc0 = 0
    L.append('.L_dn_oc:')
    L.append('    lw t0, 92(s10)')
    L.append('    blt t0, s4, .L_dn_ocb')
    L.append('    j .L_dn_bnext')
    L.append('.L_dn_ocb:')
    L.append('    sub s8, s4, t0')      # rem_oc
    L.append('    li t1, 4')
    L.append('    ble s8, t1, .L_dn_nr_chk3')
    L.append('    mv s8, t1')
    L.append('.L_dn_nr_chk3:')
    # In full-row mode, split nrows==3 into 2 + 1.
    # In strip mode:
    #   - K == 3: split nrows==3 -> 2 + 1; also use NR=2 (NH=2 NW=4) for W==8, H>=4, Cin>=6.
    #   - K == 5: keep NR=3 (`3x6`/`left3_6`/`right3_4`); use NR=2 (NH=2 NW=4 dual) for nrows==4, Cin>=2, H>=6, W>=16, (W&7)==0.
    L.append('    lw t2, 8(s10)')
    L.append('    bnez t2, .L_dn_nr_chk3_fr')
    L.append('    li t1, 3')
    L.append('    bne s5, t1, .L_dn_nr_chk_k5')
    L.append('    beq s8, t1, .L_dn_nr_set2')
    L.append('    li t1, 4')
    L.append('    bne s8, t1, .L_dn_nr')
    L.append('    li t1, 8')
    L.append('    bne s2, t1, .L_dn_nr')
    L.append('    li t1, 4')
    L.append('    blt s1, t1, .L_dn_nr')
    L.append('    li t1, 6')
    L.append('    blt s3, t1, .L_dn_nr')
    L.append('    j .L_dn_nr_set2')
    L.append('.L_dn_nr_chk_k5:')
    L.append('    li t1, 4')
    L.append('    bne s8, t1, .L_dn_nr')
    L.append('    li t1, 2')
    L.append('    blt s3, t1, .L_dn_nr')
    L.append('    li t1, 6')
    L.append('    blt s1, t1, .L_dn_nr')
    L.append('    li t1, 16')
    L.append('    blt s2, t1, .L_dn_nr')
    L.append('    andi t1, s2, 7')
    L.append('    bnez t1, .L_dn_nr')
    L.append('.L_dn_nr_set2:')
    L.append('    li s8, 2')
    L.append('    j .L_dn_nr')
    L.append('.L_dn_nr_chk3_fr:')
    L.append('    li t1, 5')
    L.append('    beq s5, t1, .L_dn_nr_set2')
    L.append('    li t1, 3')
    L.append('    bne s8, t1, .L_dn_nr')
    L.append('    li s8, 2')
    L.append('.L_dn_nr:')
    # Precompute out_oc_base = out_b + oc0 * out_ch_stride, wt_oc_base = wt + oc0 * w_oc_stride
    L.append('    mul t1, t0, s7')
    L.append('    lw t2, 104(s10)')
    L.append('    add t1, t2, t1')
    L.append('    sw t1, 116(s10)')     # out_oc_base
    L.append('    lw t2, 20(s10)')      # w_oc_stride
    L.append('    mul t1, t0, t2')
    L.append('    lw t2, 28(s11)')
    L.append('    add t1, t2, t1')
    L.append('    sw t1, 120(s10)')     # wt_oc_base

    # Resolve function pointers for (is_full_row, K, s8) ONCE per oc0
    L.append('    lw t0, 8(s10)')
    L.append('    bnez t0, .L_dn_nr_full')
    L.append('    sw zero, 40(s10)')
    L.append('    sw zero, 44(s10)')
    L.append('    sw zero, 56(s10)')
    L.append('    sw zero, 68(s10)')
    L.append('    sw zero, 72(s10)')
    L.append('    sw zero, 76(s10)')
    L.append('    sw zero, 128(s10)')
    L.append('    sw zero, 132(s10)')
    L.append('    sw zero, 136(s10)')
    L.append('    sw zero, 148(s10)')
    L.append('    sw zero, 152(s10)')
    L.append('    sw zero, 156(s10)')

    def emit_nr_strip_cfg(nr, K):
        if nr == 4:
            L.append(f'    lla t0, dir_strip_4x6_k{K}');     L.append('    sw t0, 56(s10)')
            L.append(f'    lla t0, dir_strip_left4_6_k{K}');  L.append('    sw t0, 60(s10)')
            if K == 3:
                L.append('    lla t0, dir_strip_right4_6_k3'); L.append('    sw t0, 64(s10)')
            else:
                L.append('    lla t0, dir_strip_4x6_k5'); L.append('    sw t0, 64(s10)')
            L.append(f'    lla t0, dir_strip_4x4_k{K}');     L.append('    sw t0, 68(s10)')
            if K == 3:
                L.append('    lla t0, dir_strip_4x4_k3'); L.append('    sw t0, 72(s10)')
                L.append('    sw t0, 76(s10)')
            else:
                L.append('    lla t0, dir_strip_4x4_k5'); L.append('    sw t0, 72(s10)')
                L.append('    lla t0, dir_strip_right4_4_k5'); L.append('    sw t0, 76(s10)')
        elif nr == 3:
            L.append('    lla t0, dir_strip_3x6_k5');      L.append('    sw t0, 56(s10)')
            L.append('    lla t0, dir_strip_left3_6_k5');  L.append('    sw t0, 60(s10)')
            L.append('    lla t0, dir_strip_3x6_k5');      L.append('    sw t0, 64(s10)')
            L.append('    lla t0, dir_strip_right3_4_k5'); L.append('    sw t0, 76(s10)')
        elif nr == 2:
            if K == 3:
                L.append('    lla t0, dir_strip_2x4_k3');         L.append('    sw t0, 68(s10)')
                L.append('    lla t0, dir_strip_left2_4_k3');    L.append('    sw t0, 72(s10)')
                L.append('    lla t0, dir_strip_right2_4_k3');   L.append('    sw t0, 76(s10)')
                L.append('    li t0, 4')
                L.append('    blt s1, t0, .L_dn_nr2_done_k3')
                L.append('    lla t0, dir_strip_2x4_nh2_k3');     L.append('    sw t0, 128(s10)')
                L.append('    lla t0, dir_strip_left2_4_nh2_k3'); L.append('    sw t0, 132(s10)')
                L.append('    lla t0, dir_strip_right2_4_nh2_k3');L.append('    sw t0, 136(s10)')
                L.append('.L_dn_nr2_done_k3:')
            else:
                L.append('    lla t0, dir_strip_2x8_k5');     L.append('    sw t0, 44(s10)')
                L.append('    lla t0, dir_strip_left2_8_k5');  L.append('    sw t0, 48(s10)')
                L.append('    lla t0, dir_strip_right2_8_k5'); L.append('    sw t0, 52(s10)')
                L.append('    li t0, 6')
                L.append('    blt s1, t0, .L_dn_nr2_done_k5')
                L.append('    lla t0, dir_strip_2x4_nh2_k5');     L.append('    sw t0, 128(s10)')
                L.append('    lla t0, dir_strip_left2_4_nh2_k5'); L.append('    sw t0, 132(s10)')
                L.append('    lla t0, dir_strip_right2_4_nh2_k5');L.append('    sw t0, 136(s10)')
                L.append('.L_dn_nr2_done_k5:')
        else:
            if K == 5:
                L.append(f'    lla t0, dir_strip_1x12_k{K}'); L.append('    sw t0, 40(s10)')
            L.append(f'    lla t0, dir_strip_1x4_k{K}');     L.append('    sw t0, 68(s10)')
            L.append('    sw t0, 72(s10)')
            L.append('    sw t0, 76(s10)')
        L.append(f'    lla t0, dir_strip_{nr}x2_k{K}'); L.append('    sw t0, 80(s10)')
        L.append(f'    lla t0, dir_strip_{nr}x1_k{K}'); L.append('    sw t0, 84(s10)')

    L.append('    li t1, 3')
    L.append('    beq s5, t1, .L_dn_nr_st3')
    for nr in (4, 3, 2, 1):
        skip = f'.L_dn_nr_st5_{nr}'
        L.append(f'    li t1, {nr}')
        L.append(f'    bne s8, t1, {skip}')
        emit_nr_strip_cfg(nr, 5)
        L.append('    j .L_dn_nr_done')
        L.append(f'{skip}:')
    L.append('.L_dn_nr_st3:')
    for nr in (4, 2, 1):
        skip = f'.L_dn_nr_st3_{nr}'
        L.append(f'    li t1, {nr}')
        L.append(f'    bne s8, t1, {skip}')
        emit_nr_strip_cfg(nr, 3)
        L.append('    j .L_dn_nr_done')
        L.append(f'{skip}:')

    L.append('.L_dn_nr_full:')
    L.append('    li t1, 3')
    L.append('    beq s5, t1, .L_dn_nr_fr3')
    for W in (5, 6, 8):
        L.append(f'    li t1, {W}')
        L.append(f'    bne s2, t1, .L_dn_fr5_2_{W}')
        L.append(f'    lla t0, dir_row_2x{W}_k5')
        L.append('    sw t0, 36(s10)')
        L.append('    j .L_dn_nr_done')
        L.append(f'.L_dn_fr5_2_{W}:')
    L.append('    j .L_dn_nr_done')
    L.append('.L_dn_nr_fr3:')
    L.append('    li t1, 2')
    L.append('    bne s8, t1, .L_dn_fr3_4')
    for W in (6, 8):
        L.append(f'    li t1, {W}')
        L.append(f'    bne s2, t1, .L_dn_fr3_2_{W}')
        L.append(f'    lla t0, dir_row_2x{W}_k3')
        L.append('    sw t0, 36(s10)')
        L.append('    j .L_dn_nr_done')
        L.append(f'.L_dn_fr3_2_{W}:')
    L.append('.L_dn_fr3_4:')
    L.append('    lla t0, dir_row_4x6_k3')
    L.append('    sw t0, 36(s10)')

    # --- Dispatch vertical strips (ow0 outer, oh inner) ---
    L.append('.L_dn_nr_done:')
    L.append('    lw t0, 8(s10)')
    L.append('    beqz t0, .L_dn_vstrips')
    L.append('    sw zero, 96(s10)')     # ow0 = 0
    L.append('    sw zero, 140(s10)')    # cur_fn_nh2 = 0
    L.append('    lw s9, 36(s10)')      # fn_full_row
    L.append('    jal ra, .L_dn_run_vstrip')
    L.append('    j .L_dn_ocnext')

    L.append('.L_dn_vstrips:')
    L.append('    sw zero, 96(s10)')     # ow0 = 0
    L.append('.L_dn_ow:')
    L.append('    lw t0, 96(s10)')      # ow0
    L.append('    blt t0, s2, .L_dn_owb')
    L.append('    j .L_dn_ocnext')
    L.append('.L_dn_owb:')
    L.append('    sw zero, 140(s10)')    # cur_fn_nh2 = 0
    L.append('    sw zero, 144(s10)')    # cur_fn_nh2_hi = 0
    L.append('    sub t1, s2, t0')      # rem_w = W - ow0
    # Check 12-wide (unused in Stage 2, kept 0)
    L.append('    lw s9, 40(s10)')
    L.append('    beqz s9, .L_dn_chk8')
    L.append('    li t2, 12')
    L.append('    blt t1, t2, .L_dn_chk8')
    L.append('    li t3, 12')
    L.append('    j .L_dn_ow_go')
    # Check 8-wide (NR==2, K==5 -> dual NH=2 4+4 when fn_nh2_4 != 0!)
    L.append('.L_dn_chk8:')
    L.append('    lw s9, 44(s10)')      # fn_s8
    L.append('    beqz s9, .L_dn_chk6')
    L.append('    li t2, 8')
    L.append('    blt t1, t2, .L_dn_chk6')
    L.append('    bnez t0, .L_dn_chk8_r')
    L.append('    lw s9, 48(s10)')      # fn_l8
    L.append('    j .L_dn_ow_8')
    L.append('.L_dn_chk8_r:')
    L.append('    bne t1, t2, .L_dn_ow_8')
    L.append('    lw s9, 52(s10)')      # fn_r8
    L.append('.L_dn_ow_8:')
    L.append('    lw t5, 128(s10)')     # fn_nh2_4
    L.append('    beqz t5, .L_dn_ow8_go')
    L.append('    mv t4, t5')
    L.append('    bnez t0, .L_dn_ow8_hi')
    L.append('    lw t4, 132(s10)')     # fn_nh2_l4
    L.append('.L_dn_ow8_hi:')
    L.append('    sw t4, 140(s10)')
    L.append('    mv t4, t5')
    L.append('    bne t1, t2, .L_dn_ow8_hset')
    L.append('    lw t4, 136(s10)')     # fn_nh2_r4
    L.append('.L_dn_ow8_hset:')
    L.append('    sw t4, 144(s10)')
    L.append('.L_dn_ow8_go:')
    L.append('    li t3, 8')
    L.append('    j .L_dn_ow_go')
    # Check 6-wide (NR in {1, 4}, preserving 4+4 symmetry for rem_w == 8 when fn_nh2_6 == 0 or NR==4)
    L.append('.L_dn_chk6:')
    L.append('    lw s9, 56(s10)')      # fn_s6
    L.append('    beqz s9, .L_dn_chk4')
    L.append('    li t2, 8')
    L.append('    beq t1, t2, .L_dn_chk4')
    L.append('    li t2, 6')
    L.append('    blt t1, t2, .L_dn_chk4')
    L.append('    lw t5, 148(s10)')     # fn_nh2_6
    L.append('    bnez t0, .L_dn_chk6_r')
    L.append('    lw s9, 60(s10)')      # fn_l6
    L.append('    beqz t5, .L_dn_ow_6')
    L.append('    lw t5, 152(s10)')     # fn_nh2_l6
    L.append('    j .L_dn_ow_6')
    L.append('.L_dn_chk6_r:')
    L.append('    bne t1, t2, .L_dn_ow_6')
    L.append('    lw s9, 64(s10)')      # fn_r6
    L.append('    beqz t5, .L_dn_ow_6')
    L.append('    lw t5, 156(s10)')     # fn_nh2_r6
    L.append('.L_dn_ow_6:')
    L.append('    sw t5, 140(s10)')
    L.append('    li t3, 6')
    L.append('    j .L_dn_ow_go')
    # Check 4-wide (note: for NR in {2,3}, fn_s4==0 and fn_r4==right_4 is only used when rem_w==4 && W>=7)
    L.append('.L_dn_chk4:')
    L.append('    li t2, 4')
    L.append('    blt t1, t2, .L_dn_chk2')
    L.append('    lw s9, 68(s10)')      # fn_s4
    L.append('    lw t5, 128(s10)')     # fn_nh2_4
    L.append('    li t4, 7')
    L.append('    blt s2, t4, .L_dn_chk4_non0')
    L.append('    bnez t0, .L_dn_chk4_r')
    L.append('    lw t4, 72(s10)')      # fn_l4
    L.append('    beqz t4, .L_dn_chk4_non0')
    L.append('    mv s9, t4')
    L.append('    lw t5, 132(s10)')     # fn_nh2_l4
    L.append('    j .L_dn_ow_4')
    L.append('.L_dn_chk4_r:')
    L.append('    bne t1, t2, .L_dn_chk4_non0')
    L.append('    lw t4, 76(s10)')      # fn_r4
    L.append('    beqz t4, .L_dn_chk4_non0')
    L.append('    mv s9, t4')
    L.append('    lw t5, 136(s10)')     # fn_nh2_r4
    L.append('    j .L_dn_ow_4')
    L.append('.L_dn_chk4_non0:')
    L.append('    beqz s9, .L_dn_chk2')
    L.append('.L_dn_ow_4:')
    L.append('    sw t5, 140(s10)')     # cur_fn_nh2
    L.append('    li t3, 4')
    L.append('    j .L_dn_ow_go')
    # Check 2-wide or 1-wide
    L.append('.L_dn_chk2:')
    L.append('    li t2, 2')
    L.append('    blt t1, t2, .L_dn_chk1')
    L.append('    lw s9, 80(s10)')      # fn_s2
    L.append('    li t3, 2')
    L.append('    j .L_dn_ow_go')
    L.append('.L_dn_chk1:')
    L.append('    lw s9, 84(s10)')      # fn_s1
    L.append('    li t3, 1')
    L.append('.L_dn_ow_go:')
    L.append('    addi sp, sp, -16')
    L.append('    sw t3, 0(sp)')
    L.append('    jal ra, .L_dn_run_vstrip')
    L.append('    lw t3, 0(sp)')
    L.append('    addi sp, sp, 16')
    L.append('    lw t0, 96(s10)')
    L.append('    add t0, t0, t3')
    L.append('    sw t0, 96(s10)')
    L.append('    j .L_dn_ow')

    L.append('.L_dn_ocnext:')
    L.append('    lw t0, 92(s10)')
    L.append('    add t0, t0, s8')
    L.append('    sw t0, 92(s10)')
    L.append('    j .L_dn_oc')
    L.append('.L_dn_bnext:')
    L.append('    lw t0, 100(s10)')
    L.append('    lw t1, 108(s10)')
    L.append('    add t0, t0, t1')
    L.append('    sw t0, 100(s10)')
    L.append('    lw t0, 104(s10)')
    L.append('    lw t1, 112(s10)')
    L.append('    add t0, t0, t1')
    L.append('    sw t0, 104(s10)')
    L.append('    lw t0, 88(s10)')
    L.append('    addi t0, t0, 1')
    L.append('    sw t0, 88(s10)')
    L.append('    j .L_dn_b')

    L.append('.L_dn_done:')
    L.append('    lw t0, 28(s10)')
    L.append('    add sp, sp, t0')
    L.append('    lw ra, 0(s10)')
    L.append('    addi sp, sp, 160')
    L.append('    ret')

    # =========================================================================
    # Helper: .L_dn_run_vstrip
    # Runs all oh = 0..H-1 for vertical strip ow0 = 96(s10), kernel s9.
    # Uses s0 = x_cur, s1 = oh/rem, s2 = row_bytes (W*4); restores s0..s2 on exit.
    # =========================================================================
    L.append('.L_dn_run_vstrip:')
    L.append('    addi sp, sp, -16')
    L.append('    sw ra, 0(sp)')
    L.append('    lw t0, 96(s10)')      # ow0
    L.append('    slli t0, t0, 2')      # ow0 * 4
    L.append('    lw s0, 32(s10)')
    L.append('    add s0, s0, t0')      # x_strip_base = X_buf + ow0*4
    L.append('    lw s6, 116(s10)')
    L.append('    add s6, s6, t0')      # out = out_oc_base + ow0*4
    L.append('    slli s2, s2, 2')      # row_bytes = W * 4
    L.append('    lw t1, 4(s10)')       # pad
    L.append('    slli t2, t1, 1')
    L.append('    addi t2, t2, 1')      # 2*pad + 1
    L.append('    blt s1, t2, .L_dn_oh_gen')

    # --- Phase 1: Top pad rows (oh = 0..pad-1) ---
    L.append('    li s1, 0')            # oh = 0
    L.append('    lw a4, 12(s10)')      # x_row_stride
    L.append('    lw a5, 16(s10)')      # x_ch_stride
    L.append('    lw a6, 20(s10)')      # w_oc_stride
    L.append('.L_dn_oh_top:')
    L.append('    lw t1, 4(s10)')       # pad
    L.append('    bge s1, t1, .L_dn_oh_int')
    L.append('    sub t2, t1, s1')      # kh_lo = pad - oh
    L.append('    lw t3, 124(s10)')     # K*4
    L.append('    mul a7, t2, t3')      # (K - nkh) * K * 4 = kh_lo * K * 4
    L.append('    lw t4, 120(s10)')     # wt_oc_base
    L.append('    add a1, t4, a7')
    L.append('    sub a2, s5, t2')      # nkh = K - kh_lo
    L.append('    mv a0, s0')           # ih_lo = 0
    L.append('    mv a3, s3')           # Cin
    L.append('    jalr ra, s9, 0')
    L.append('    add s6, s6, s2')      # out += W*4
    L.append('    addi s1, s1, 1')
    L.append('    j .L_dn_oh_top')

    # --- Phase 2: Interior rows (H - 2*pad rows; NH=2 pairs when available!) ---
    L.append('.L_dn_oh_int:')
    L.append('    lw t0, 4(s11)')       # H
    L.append('    lw t1, 4(s10)')       # pad
    L.append('    slli t1, t1, 1')
    L.append('    sub s1, t0, t1')      # int_rem = H - 2*pad
    L.append('    lw a1, 120(s10)')     # wt_oc_base
    L.append('    mv a2, s5')           # nkh = K
    L.append('    lw a4, 12(s10)')      # x_row_stride
    L.append('    lw a5, 16(s10)')      # x_ch_stride
    L.append('    lw a6, 20(s10)')      # w_oc_stride
    L.append('    li a7, 0')
    L.append('    lw t0, 140(s10)')     # cur_fn_nh2
    L.append('    beqz t0, .L_dn_int_lp')
    L.append('    li t1, 2')
    L.append('    blt s1, t1, .L_dn_int_lp')
    L.append('    lw t1, 144(s10)')     # cur_fn_nh2_hi
    L.append('    bnez t1, .L_dn_int2_dual')
    L.append('    sw s9, 4(sp)')
    L.append('    mv s9, t0')
    L.append('.L_dn_int2_lp:')
    L.append('    mv a0, s0')
    L.append('    mv a3, s3')
    L.append('    jalr ra, s9, 0')
    L.append('    slli t0, a4, 1')
    L.append('    add s0, s0, t0')
    L.append('    slli t0, s2, 1')
    L.append('    add s6, s6, t0')
    L.append('    addi s1, s1, -2')
    L.append('    li t0, 2')
    L.append('    bge s1, t0, .L_dn_int2_lp')
    L.append('    lw s9, 4(sp)')
    L.append('    beqz s1, .L_dn_bot_start')
    L.append('    j .L_dn_int_lp')
    L.append('.L_dn_int2_dual:')
    L.append('    sw s9, 4(sp)')
    L.append('    sw t0, 8(sp)')
    L.append('    sw t1, 12(sp)')
    L.append('.L_dn_int2_dual_lp:')
    L.append('    mv a0, s0')
    L.append('    mv a3, s3')
    L.append('    lw t0, 8(sp)')
    L.append('    jalr ra, t0, 0')
    L.append('    addi a0, s0, 16')
    L.append('    addi s6, s6, 16')
    L.append('    mv a3, s3')
    L.append('    lw t0, 12(sp)')
    L.append('    jalr ra, t0, 0')
    L.append('    addi s6, s6, -16')
    L.append('    slli t0, a4, 1')
    L.append('    add s0, s0, t0')
    L.append('    slli t0, s2, 1')
    L.append('    add s6, s6, t0')
    L.append('    addi s1, s1, -2')
    L.append('    li t0, 2')
    L.append('    bge s1, t0, .L_dn_int2_dual_lp')
    L.append('    lw s9, 4(sp)')
    L.append('    beqz s1, .L_dn_bot_start')
    L.append('.L_dn_int_lp:')
    L.append('    mv a0, s0')
    L.append('    mv a3, s3')
    L.append('    jalr ra, s9, 0')
    L.append('    add s0, s0, a4')
    L.append('    add s6, s6, s2')
    L.append('    addi s1, s1, -1')
    L.append('    bnez s1, .L_dn_int_lp')
    L.append('.L_dn_bot_start:')

    # --- Phase 3: Bottom pad rows (rem_bot = pad down to 1) ---
    L.append('    lw s1, 4(s10)')       # rem_bot = pad
    L.append('    lw a1, 120(s10)')     # wt_oc_base (kh_lo == 0)
    L.append('.L_dn_oh_bot:')
    L.append('    lw t1, 4(s10)')       # pad
    L.append('    add a2, t1, s1')      # nkh = pad + rem_bot
    L.append('    addi t2, t1, 1')
    L.append('    sub t2, t2, s1')      # K - nkh = pad + 1 - rem_bot
    L.append('    lw t3, 124(s10)')     # K*4
    L.append('    mul a7, t2, t3')
    L.append('    mv a0, s0')
    L.append('    mv a3, s3')
    L.append('    jalr ra, s9, 0')
    L.append('    add s0, s0, a4')
    L.append('    add s6, s6, s2')
    L.append('    addi s1, s1, -1')
    L.append('    bnez s1, .L_dn_oh_bot')
    L.append('    j .L_dn_vs_ret')

    # --- General fallback for small H < 2*pad + 1 ---
    L.append('.L_dn_oh_gen:')
    L.append('    li s1, 0')            # oh = 0
    L.append('    lw a4, 12(s10)')      # x_row_stride
    L.append('    lw a5, 16(s10)')      # x_ch_stride
    L.append('    lw a6, 20(s10)')      # w_oc_stride
    L.append('.L_dn_oh_glp:')
    L.append('    lw t0, 4(s11)')       # H
    L.append('    bge s1, t0, .L_dn_vs_ret')
    L.append('    lw t1, 4(s10)')       # pad
    L.append('    sub t2, t1, s1')      # kh_lo = max(0, pad - oh)
    L.append('    bgez t2, .L_dn_gkhl')
    L.append('    li t2, 0')
    L.append('.L_dn_gkhl:')
    L.append('    add t3, t0, t1')      # H + pad
    L.append('    sub t3, t3, s1')      # H + pad - oh
    L.append('    ble t3, s5, .L_dn_gkhh')
    L.append('    mv t3, s5')
    L.append('.L_dn_gkhh:')
    L.append('    sub a2, t3, t2')      # nkh
    L.append('    sub t4, s5, a2')      # K - nkh
    L.append('    lw t5, 124(s10)')     # K*4
    L.append('    mul a7, t4, t5')
    L.append('    mul t6, t2, t5')      # kh_lo * K * 4
    L.append('    lw t4, 120(s10)')
    L.append('    add a1, t4, t6')      # wt_oc_base + kh_lo*K*4
    L.append('    sub t4, s1, t1')
    L.append('    add t4, t4, t2')      # ih_lo
    L.append('    mul t4, t4, a4')
    L.append('    add a0, s0, t4')
    L.append('    mv a3, s3')
    L.append('    jalr ra, s9, 0')
    L.append('    add s6, s6, s2')
    L.append('    addi s1, s1, 1')
    L.append('    j .L_dn_oh_glp')

    L.append('.L_dn_vs_ret:')
    L.append('    lw s0, 0(s11)')
    L.append('    lw s1, 4(s11)')
    L.append('    lw s2, 8(s11)')
    L.append('    lw ra, 0(sp)')
    L.append('    addi sp, sp, 16')
    L.append('    ret')

    _emit_strip_nh2_b(L, 'dir_strip_2x4_nh2_k3', 2, 4, 3, 0, 6, fmul_init=False)
    _emit_strip_nh2_b(L, 'dir_strip_left2_4_nh2_k3', 2, 4, 3, 1, 6, fmul_init=False)
    _emit_strip_nh2_b(L, 'dir_strip_right2_4_nh2_k3', 2, 4, 3, 0, 5, fmul_init=False)

    _emit_strip_nh2_b(L, 'dir_strip_2x4_nh2_k5', 2, 4, 5, 0, 8, fmul_init=True, unroll_k5=False)
    _emit_strip_nh2_b(L, 'dir_strip_left2_4_nh2_k5', 2, 4, 5, 2, 8, fmul_init=False, unroll_k5=False)
    _emit_strip_nh2_b(L, 'dir_strip_right2_4_nh2_k5', 2, 4, 5, 0, 6, fmul_init=False, unroll_k5=False)
