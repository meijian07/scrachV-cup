#!/usr/bin/env python3
"""Generator for hyper-optimized RV32IMF FWHT assembly (out/fwht.s) 鈥?v4.

Optimizations over v3:
- Exact live-harness cache-line alignment (off=10 insts for N<=32, off=12 for N>=64)
  using explicit `nop` padding (ZERO .balign/.p2align in .text -> ld.lld --no-relax safe!).
- Entry places `bgt a2, 8` and `beq a2, 8` + N=4 in lines 0..1 (N=4 drops to 3 live I$m!).
- Single-cache-line .L_gt8 dispatcher for N=16..512 (zero wasted dispatch lines).
- N=16 uses 1-pass in-register kernel packed right after .L_gt8 (exact 7 lines total).
- N=32 uses backwards-a1 inlined 8+4 fitting in EXACTLY 64 static insts (4.000 I$ lines!).
- N=64/128/256 use backwards-a1 inlined 8+8 / 16+8 / 16+16 (zero jal/ret, zero mv t1/t2).
- N=512/1024/2048 inline all fwht16 blocks and use negative-offset single/dual-pointer Pass 2
  (eliminating t4 in N=1024 and a4/a6 in N=2048!).
- Full general power-of-2 fallback for any N >= 1 (including 1, 2, 4096+).
"""
import os

CS16 = [
    'ft0', 'ft1', 'ft2', 'ft3', 'ft4', 'ft5', 'ft6', 'ft7',
    'fa0', 'fa1', 'fa2', 'fa3', 'fa4', 'fa5', 'fa6', 'fa7',
]
FTWO_CS = 'ft11'
FTWO_ALL = 'f31'
CALLEE_F = ['fs0', 'fs1', 'fs2', 'fs3', 'fs4', 'fs5', 'fs6', 'fs7', 'fs8', 'fs9', 'fs10', 'fs11']


def count_insts(L):
    """Exact count of 4-byte RV32IMF instructions emitted so far."""
    n = 0
    for line in L:
        s = line.strip()
        if not s or s.startswith('#') or s.startswith('.') or s.endswith(':'):
            continue
        parts = s.replace(',', ' ').split()
        op = parts[0]
        if op == 'li':
            val = int(parts[2], 0)
            n += 1 if (-2048 <= val <= 2047 or (val & 0xfff) == 0) else 2
        elif op in ('la', 'lla'):
            n += 2
        else:
            n += 1
    return n


def align_for_offset(L, live_off):
    """Pad with explicit `nop`s so (count_insts(L) + live_off) % 16 == 0."""
    rem = (count_insts(L) + live_off) % 16
    if rem != 0:
        for _ in range(16 - rem):
            L.append('    nop')


def emit_butterfly_inplace(lines, regs, ftwo, stages):
    n = len(regs)
    for s in range(stages):
        step = 1 << s
        for i in range(0, n, step * 2):
            for j in range(step):
                u = regs[i + j]
                v = regs[i + j + step]
                lines.append(f'    fadd.s {u}, {u}, {v}')
                lines.append(f'    fnmsub.s {v}, {ftwo}, {v}, {u}')


def emit_butterfly_pingpong(lines, src, dst, stages):
    n = len(src)
    cur, nxt = src, dst
    for s in range(stages):
        step = 1 << s
        for i in range(0, n, step * 2):
            for j in range(step):
                u = cur[i + j]
                v = cur[i + j + step]
                du = nxt[i + j]
                dv = nxt[i + j + step]
                lines.append(f'    fadd.s {du}, {u}, {v}')
                lines.append(f'    fsub.s {dv}, {u}, {v}')
        cur, nxt = nxt, cur
    return cur


def emit_save_fs(lines):
    lines.append('    addi sp, sp, -48')
    for i, r in enumerate(CALLEE_F):
        lines.append(f'    fsw {r}, {i*4}(sp)')


def emit_restore_fs(lines):
    for i, r in enumerate(CALLEE_F):
        lines.append(f'    flw {r}, {i*4}(sp)')
    lines.append('    addi sp, sp, 48')


def emit_load_two(lines, freg, treg='t0'):
    lines.append(f'    lui {treg}, 0x40000')
    lines.append(f'    fmv.w.x {freg}, {treg}')


def emit_r32_stage5_contig_store(L, ptr, base_off=0):
    """Stage 5 of Radix-32: f0..f14 + t6 (f15) paired with f15..f30 -> store to ptr[base_off..base_off+124]."""
    L.append('    fadd.s f0, f0, f15')
    L.append('    fnmsub.s f15, f31, f15, f0')
    L.append(f'    fsw f0, {base_off}({ptr})')
    L.append(f'    fsw f15, {base_off + 64}({ptr})')
    L.append('    fmv.w.x f0, t6')
    for i in range(1, 15):
        L.append(f'    fadd.s f{i}, f{i}, f{15+i}')
        L.append(f'    fnmsub.s f{15+i}, f31, f{15+i}, f{i}')
        L.append(f'    fsw f{i}, {base_off + i*4}({ptr})')
        L.append(f'    fsw f{15+i}, {base_off + (16+i)*4}({ptr})')
    L.append('    fadd.s f0, f0, f30')
    L.append('    fnmsub.s f30, f31, f30, f0')
    L.append(f'    fsw f0, {base_off + 60}({ptr})')
    L.append(f'    fsw f30, {base_off + 124}({ptr})')


def _emit_r4_4lanes_load_a1_store_sp(L, a_ptrs, sp_base, sp_strides, load_order=(3, 2, 1, 0), sub_lanes=4):
    """Load 4*sub_lanes floats from 4 a1 pointers, Radix-4 in regs, store to sp_base + sp_strides."""
    for c in range(sub_lanes):
        off_a = c * 16
        for b in load_order:
            ptr = a_ptrs[b]
            for k in range(4):
                L.append(f'    flw f{b*4+k}, {off_a + k*4}({ptr})')
        for k in range(4):
            emit_butterfly_inplace(L, [f'f{k}', f'f{4+k}', f'f{8+k}', f'f{12+k}'], FTWO_ALL, 2)
        for b in range(4):
            sp_off = sp_strides[b] + off_a
            for k in range(4):
                L.append(f'    fsw f{b*4+k}, {sp_off + k*4}({sp_base})')


def _emit_r4_4lanes_load_sp_store_a1(L, sp_base, sp_strides, a_ptrs, sub_lanes=4):
    """Load 4*sub_lanes floats from sp_base + sp_strides, Radix-4 in regs, store to 4 a1 pointers."""
    for c in range(sub_lanes):
        off_a = c * 16
        for b in range(4):
            sp_off = sp_strides[b] + off_a
            for k in range(4):
                L.append(f'    flw f{b*4+k}, {sp_off + k*4}({sp_base})')
        for k in range(4):
            emit_butterfly_inplace(L, [f'f{k}', f'f{4+k}', f'f{8+k}', f'f{12+k}'], FTWO_ALL, 2)
        for b in range(4):
            ptr = a_ptrs[b]
            for k in range(4):
                L.append(f'    fsw f{b*4+k}, {off_a + k*4}({ptr})')


def _emit_select_disjoint_buf(L, buf_bytes, lbl_ok):
    """Set s2 = sp, or sp + buf_bytes if chunk a3's cache set overlaps [sp, sp + buf_bytes) mod 4096."""
    nlines = buf_bytes >> 6
    if nlines == 32:
        # Branchless: s2 = sp + (((~(a3 - sp) >> 11) & 1) << 11)
        L.append('    sub t1, a3, sp')
        L.append('    not t1, t1')
        L.append('    slli t1, t1, 20')
        L.append('    srli t1, t1, 31')
        L.append('    slli t1, t1, 11')
        L.append('    add s2, sp, t1')
        return
    shift = {8: 29, 16: 30}[nlines]
    L.append('    mv s2, sp')
    L.append('    sub t1, a3, sp')
    L.append('    slli t1, t1, 20')
    L.append(f'    srli t1, t1, {shift}')
    L.append(f'    bne t1, zero, {lbl_ok}')
    L.append(f'    addi s2, sp, {buf_bytes}')
    L.append(f'{lbl_ok}:')


def _emit_r8_2lanes_load_a1_store_sp(L, a_ptrs, sp_base, sp_strides, sub_lanes=8, load_order=(0, 1, 2, 3, 4, 5, 6, 7)):
    """Load 8*2*sub_lanes floats from 8 a1 ptrs, Radix-8 in regs, store to sp_base + sp_strides."""
    for c in range(sub_lanes):
        off_a = c * 8
        for b in load_order:
            ptr = a_ptrs[b]
            L.append(f'    flw f{b}, {off_a}({ptr})')
            L.append(f'    flw f{8+b}, {off_a + 4}({ptr})')
        emit_butterfly_inplace(L, [f'f{b}' for b in range(8)], FTWO_ALL, 3)
        emit_butterfly_inplace(L, [f'f{8+b}' for b in range(8)], FTWO_ALL, 3)
        for b in range(8):
            base_reg, sp_off = sp_strides[b]
            L.append(f'    fsw f{b}, {sp_off + off_a}({base_reg})')
            L.append(f'    fsw f{8+b}, {sp_off + off_a + 4}({base_reg})')


def _emit_big_buffered_pass2(L, B):
    """Pass 2 on 1024-float (4096B) blocks for B in {8, 16, 32, 64} (N in {8192..65536})."""
    if B == 8:
        # N == 8192: direct in-register Radix-8 (4 even + 4 odd blocks = 100% L1-resident, 0 stack buffer!)
        # Load order: blk4..7 first to hit Pass 1 MRU lines!
        L.append('.L_big_b8:')
        L.append('    mv a0, s1')
        L.append('    add a1, a0, t4')
        L.append('    add a2, a1, t4')
        L.append('    add a3, a2, t4')
        L.append('    add a4, a3, t4')
        L.append('    add a5, a4, t4')
        L.append('    add a6, a5, t4')
        L.append('    add a7, a6, t4')
        L.append('    mv t3, a1')
        L.append('.L_big_b8_loop:')
        ptrs = ['a0', 'a1', 'a2', 'a3', 'a4', 'a5', 'a6', 'a7']
        for c in range(8):
            off = c * 8
            for b in (4, 5, 6, 7, 0, 1, 2, 3):
                ptr = ptrs[b]
                L.append(f'    flw f{b}, {off}({ptr})')
                L.append(f'    flw f{8+b}, {off + 4}({ptr})')
            emit_butterfly_inplace(L, [f'f{b}' for b in range(8)], FTWO_ALL, 3)
            emit_butterfly_inplace(L, [f'f{8+b}' for b in range(8)], FTWO_ALL, 3)
            for b, ptr in enumerate(ptrs):
                L.append(f'    fsw f{b}, {off}({ptr})')
                L.append(f'    fsw f{8+b}, {off + 4}({ptr})')
        for ptr in ptrs:
            L.append(f'    addi {ptr}, {ptr}, 64')
        L.append('    bne a0, t3, .L_big_b8_loop')
        L.append('    j .L_big_epilogue')
        return

    if B == 16:
        # N == 16384: 4x4 buffered Pass 2 (2048B buffer, 128B chunks, mod-4096 disjoint), 1x-rolled Gather & Scatter
        # Gather: stages (0,1) on (4g..4g+3) for g=3,2,1,0 (g=3 hits Pass 1 MRU) -> s2 + b*512 + g*128
        # Scatter: stages (2,3) on (b, b+4, b+8, b+12) for b=0..3 -> a3 + b*4096 + k*16384
        L.append('.L_big_b16:')
        L.append('    li t5, -4096')
        L.append('    add sp, sp, t5')
        L.append('    li t5, 16384')
        L.append('    li t6, 49152')
        L.append('    mv a3, s1')
        L.append('    add t3, s1, t4')
        L.append('.L_big_b16_chunk:')
        _emit_select_disjoint_buf(L, 2048, '.L_big_b16_bufok')
        L.append('    add a5, a3, t6')
        L.append('    add a6, a5, t4')
        L.append('    add a7, a6, t4')
        L.append('    add t1, a7, t4')
        L.append('    addi t2, s2, 384')
        L.append('.L_big_b16_gather:')
        _emit_r4_4lanes_load_a1_store_sp(
            L, ['a5', 'a6', 'a7', 't1'], 't2', [0, 512, 1024, 1536], load_order=(0, 1, 2, 3), sub_lanes=8
        )
        L.append('    beq t2, s2, .L_big_b16_gdone')
        L.append('    sub a5, a5, t5')
        L.append('    sub a6, a6, t5')
        L.append('    sub a7, a7, t5')
        L.append('    sub t1, t1, t5')
        L.append('    addi t2, t2, -128')
        L.append('    j .L_big_b16_gather')
        L.append('.L_big_b16_gdone:')
        L.append('    mv a5, a3')
        L.append('    add a6, a5, t5')
        L.append('    add a7, a6, t5')
        L.append('    add t1, a7, t5')
        L.append('    mv t2, s2')
        L.append('    addi t0, s2, 1536')
        L.append('.L_big_b16_scatter:')
        _emit_r4_4lanes_load_sp_store_a1(
            L, 't2', [0, 128, 256, 384], ['a5', 'a6', 'a7', 't1'], sub_lanes=8
        )
        L.append('    beq t2, t0, .L_big_b16_sdone')
        L.append('    add a5, a5, t4')
        L.append('    add a6, a6, t4')
        L.append('    add a7, a7, t4')
        L.append('    add t1, t1, t4')
        L.append('    addi t2, t2, 512')
        L.append('    j .L_big_b16_scatter')
        L.append('.L_big_b16_sdone:')
        L.append('    addi a3, a3, 128')
        L.append('    beq a3, t3, .L_big_b16_done')
        L.append('    j .L_big_b16_chunk')
        L.append('.L_big_b16_done:')
        L.append('    li t5, 4096')
        L.append('    add sp, sp, t5')
        L.append('    j .L_big_epilogue')
        return

    if B == 32:
        # N == 32768: 8x4 buffered Pass 2 (2048B buffer, mod-4096 disjoint)
        # Gather does Radix-8 on contiguous groups (8g..8g+7) for g=3,2,1,0 (4 even+4 odd = 0 thrash!)
        # Scatter does Radix-4 on strided groups (b, b+8, b+16, b+24) for b=0..7 (4 ways = 0 thrash!)
        L.append('.L_big_b32:')
        L.append('    li t5, -4096')
        L.append('    add sp, sp, t5')
        L.append('    li t5, 32768')
        L.append('    li t6, 98304')
        L.append('    mv a3, s1')
        L.append('    add t3, s1, t4')
        L.append('.L_big_b32_chunk:')
        _emit_select_disjoint_buf(L, 2048, '.L_big_b32_bufok')
        L.append('    add a0, a3, t6')
        L.append('    add a1, a0, t4')
        L.append('    add a2, a1, t4')
        L.append('    add a4, a2, t4')
        L.append('    add a5, a4, t4')
        L.append('    add a6, a5, t4')
        L.append('    add a7, a6, t4')
        L.append('    add t1, a7, t4')
        L.append('    addi t2, s2, 1536')
        L.append('.L_big_b32_gather:')
        ptrs = ['a0', 'a1', 'a2', 'a4', 'a5', 'a6', 'a7', 't1']
        _emit_r8_2lanes_load_a1_store_sp(L, ptrs, 't2', [('t2', k * 64) for k in range(8)], load_order=(4, 5, 6, 7, 0, 1, 2, 3))
        L.append('    beq t2, s2, .L_big_b32_gdone')
        for ptr in ptrs:
            L.append(f'    sub {ptr}, {ptr}, t5')
        L.append('    addi t2, t2, -512')
        L.append('    j .L_big_b32_gather')
        L.append('.L_big_b32_gdone:')
        L.append('    mv a5, a3')
        L.append('    add a6, a5, t5')
        L.append('    add a7, a6, t5')
        L.append('    add t1, a7, t5')
        L.append('    mv t2, s2')
        L.append('    addi t0, s2, 384')
        L.append('.L_big_b32_scatter:')
        _emit_r4_4lanes_load_sp_store_a1(L, 't2', [0, 512, 1024, 1536], ['a5', 'a6', 'a7', 't1'])
        L.append('    add a5, a5, t4')
        L.append('    add a6, a6, t4')
        L.append('    add a7, a7, t4')
        L.append('    add t1, t1, t4')
        _emit_r4_4lanes_load_sp_store_a1(L, 't2', [64, 576, 1088, 1600], ['a5', 'a6', 'a7', 't1'])
        L.append('    beq t2, t0, .L_big_b32_sdone')
        L.append('    addi t2, t2, 128')
        L.append('    add a5, a5, t4')
        L.append('    add a6, a6, t4')
        L.append('    add a7, a7, t4')
        L.append('    add t1, t1, t4')
        L.append('    j .L_big_b32_scatter')
        L.append('.L_big_b32_sdone:')
        L.append('    addi a3, a3, 64')
        L.append('    beq a3, t3, .L_big_b32_done')
        L.append('    j .L_big_b32_chunk')
        L.append('.L_big_b32_done:')
        L.append('    li t5, 4096')
        L.append('    add sp, sp, t5')
        L.append('    j .L_big_epilogue')
        return

    assert B == 64
    # N == 65536: 8x8 buffered Pass 2 (two disjoint 2048B quadrants s2 & s0 = s2 + 4096, 0 cache overlap with a1!)
    # Gather: Radix-8 on contiguous groups (8g..8g+7) for g=7..0 -> k=0..3 in s2, k=4..7 in s0 (0 thrash!)
    # Scatter: Radix-8 on strided groups (b + 8k) for b=0..7 -> Half A (k=0,2,4,6) directly to a1,
    #          Half B (k=1,3,5,7) staged in s2/s0 then copied 4 lanes/iter to a1 (<=4 same-parity ways = 0 thrash!)
    L.append('.L_big_b64:')
    L.append('    li t5, -8192')
    L.append('    add sp, sp, t5')
    L.append('    li t5, 32768')
    L.append('    li t6, 229376')  # 56 * 4096
    L.append('    mv a3, s1')
    L.append('    add t3, s1, t4')
    L.append('.L_big_b64_chunk:')
    _emit_select_disjoint_buf(L, 2048, '.L_big_b64_bufok')
    L.append('    add s0, s2, t4')
    L.append('    add a0, a3, t6')
    L.append('    add a1, a0, t4')
    L.append('    add a2, a1, t4')
    L.append('    add a4, a2, t4')
    L.append('    add a5, a4, t4')
    L.append('    add a6, a5, t4')
    L.append('    add a7, a6, t4')
    L.append('    add t1, a7, t4')
    L.append('    addi t2, s2, 1792')
    L.append('    addi t0, s0, 1792')
    L.append('.L_big_b64_gather:')
    ptrs = ['a0', 'a1', 'a2', 'a4', 'a5', 'a6', 'a7', 't1']
    _emit_r8_2lanes_load_a1_store_sp(
        L, ptrs, 't2',
        [('t2', 0), ('t2', 64), ('t2', 128), ('t2', 192),
         ('t0', 0), ('t0', 64), ('t0', 128), ('t0', 192)],
        load_order=(4, 5, 6, 7, 0, 1, 2, 3),
    )
    L.append('    beq t2, s2, .L_big_b64_gdone')
    for ptr in ptrs:
        L.append(f'    sub {ptr}, {ptr}, t5')
    L.append('    addi t2, t2, -256')
    L.append('    addi t0, t0, -256')
    L.append('    j .L_big_b64_gather')
    L.append('.L_big_b64_gdone:')
    # Scatter: b = 0..3 using t2 in [s2, s2+256), then b = 4..7 using t2 in [s0, s0+256)
    # Pointers: Half A = (a0, a2, a5, a7) at +0, +65536, +131072, +196608;
    #           Half B = (a1, a4, a6, t1) at +32768, +98304, +163840, +229376
    L.append('    li t0, 65536')
    L.append('    mv a0, a3')
    L.append('    add a1, a0, t5')
    L.append('    add a2, a0, t0')
    L.append('    add a4, a1, t0')
    L.append('    add a5, a2, t0')
    L.append('    add a6, a4, t0')
    L.append('    add a7, a5, t0')
    L.append('    add t1, a6, t0')
    L.append('    mv t2, s2')
    L.append('    addi t0, s2, 256')
    L.append('.L_big_b64_scatter:')
    # 1-lane Radix-8 keeping 27 Half-B floats directly in FP regs (0 fmv.s!):
    # - Lanes 0..8  (36 Half-B floats): computed in f0..f7, Half-B staged to t2.
    # - Lane  9     (1 staged, 3 in f28..f30): computed in [f0,f1,f2,f28,f4,f29,f6,f30], f1 staged to t2.
    # - Lane  10    (4 in f1,f3,f5,f7): computed in f0..f7; f1,f3,f5,f7 remain untouched thereafter.
    # - Lanes 11..15 (20 in f8..f27): computed directly in [f0,c0,f2,c1,f4,c2,f6,c3].
    half_a_ptrs = ('a0', 'a2', 'a5', 'a7')
    half_b_ptrs = ('a1', 'a4', 'a6', 't1')
    for lane in range(16):
        off_a = lane * 4
        if lane <= 8 or lane == 10:
            regs = [f'f{g}' for g in range(8)]
        elif lane == 9:
            regs = ['f0', 'f1', 'f2', 'f28', 'f4', 'f29', 'f6', 'f30']
        else:
            base = 8 + (lane - 11) * 4
            regs = ['f0', f'f{base}', 'f2', f'f{base+1}', 'f4', f'f{base+2}', 'f6', f'f{base+3}']
        for g in range(8):
            L.append(f'    flw {regs[g]}, {g * 256 + off_a}(t2)')
        emit_butterfly_inplace(L, regs, FTWO_ALL, 3)
        for idx, ptr in enumerate(half_a_ptrs):
            L.append(f'    fsw {regs[idx * 2]}, {off_a}({ptr})')
        if lane <= 8:
            for idx in range(4):
                k = idx * 2 + 1
                L.append(f'    fsw {regs[k]}, {k * 256 + off_a}(t2)')
        elif lane == 9:
            L.append(f'    fsw f1, {256 + off_a}(t2)')
    # Flush Half B (k=1,3,5,7) -> a1, a4, a6, t1 (4 ways = 0 D$ thrash)
    scratch4 = ('f0', 'f2', 'f4', 'f6')
    for lane in range(9):
        off_a = lane * 4
        for idx in range(4):
            k = idx * 2 + 1
            L.append(f'    flw {scratch4[idx]}, {k * 256 + off_a}(t2)')
        for idx, ptr in enumerate(half_b_ptrs):
            L.append(f'    fsw {scratch4[idx]}, {off_a}({ptr})')
    # Lane 9: k=1 from t2, k=3,5,7 from f28..f30
    L.append(f'    flw f0, {256 + 36}(t2)')
    L.append('    fsw f0, 36(a1)')
    L.append('    fsw f28, 36(a4)')
    L.append('    fsw f29, 36(a6)')
    L.append('    fsw f30, 36(t1)')
    # Lane 10: directly from f1, f3, f5, f7
    for idx, ptr in enumerate(half_b_ptrs):
        L.append(f'    fsw f{idx * 2 + 1}, 40({ptr})')
    # Lanes 11..15: directly from f8..f27
    for lane in range(11, 16):
        off_a = lane * 4
        base = 8 + (lane - 11) * 4
        for idx, ptr in enumerate(half_b_ptrs):
            L.append(f'    fsw f{base + idx}, {off_a}({ptr})')
    for ptr in ptrs:
        L.append(f'    add {ptr}, {ptr}, t4')
    L.append('    addi t2, t2, 64')
    L.append('    bne t2, t0, .L_big_b64_scatter')
    L.append('    addi t2, s0, 256')
    L.append('    beq t0, t2, .L_big_b64_chunk_done')
    L.append('    mv t0, t2')
    L.append('    mv t2, s0')
    L.append('    j .L_big_b64_scatter')
    L.append('.L_big_b64_chunk_done:')
    L.append('    addi a3, a3, 64')
    L.append('    beq a3, t3, .L_big_b64_done')
    L.append('    j .L_big_b64_chunk')
    L.append('.L_big_b64_done:')
    L.append('    li t5, 8192')
    L.append('    add sp, sp, t5')
    L.append('    j .L_big_epilogue')


def _emit_fwht1024_pass1_body(L, loop_in_lbl, loop_out_lbl, unroll=1):
    """Inline L1-resident 1024-float FWHT block body (a0 -> a1, advances both by +4096; requires t4=4096)."""
    L.append('    add t3, a0, t4')
    L.append(f'{loop_in_lbl}:')
    for u in range(unroll):
        off_u = u * 128
        for i in range(16):
            L.append(f'    flw f{i}, {off_u + i*4}(a0)')
        emit_butterfly_inplace(L, [f'f{i}' for i in range(16)], FTWO_ALL, 4)
        L.append('    fmv.x.w t6, f15')
        for i in range(16):
            L.append(f'    flw f{15+i}, {off_u + (16+i)*4}(a0)')
        emit_butterfly_inplace(L, [f'f{15+i}' for i in range(16)], FTWO_ALL, 4)
        emit_r32_stage5_contig_store(L, 'a1', off_u)
    L.append(f'    addi a0, a0, {128 * unroll}')
    L.append(f'    addi a1, a1, {128 * unroll}')
    L.append(f'    bne a0, t3, {loop_in_lbl}')
    L.append('    addi a1, a1, -2048')
    L.append('    addi t3, a1, 128')
    L.append(f'{loop_out_lbl}:')
    for u in range(unroll):
        off_u = u * 4
        for i in range(16):
            L.append(f'    flw f{i}, {(i-16)*128 + off_u}(a1)')
        emit_butterfly_inplace(L, [f'f{i}' for i in range(16)], FTWO_ALL, 4)
        L.append('    fmv.x.w t6, f15')
        for i in range(16):
            L.append(f'    flw f{15+i}, {i*128 + off_u}(a1)')
        emit_butterfly_inplace(L, [f'f{15+i}' for i in range(16)], FTWO_ALL, 4)
        L.append('    fadd.s f0, f0, f15')
        L.append('    fnmsub.s f15, f31, f15, f0')
        L.append(f'    fsw f0, {-2048 + off_u}(a1)')
        L.append(f'    fsw f15, {off_u}(a1)')
        L.append('    fmv.w.x f0, t6')
        for i in range(1, 15):
            L.append(f'    fadd.s f{i}, f{i}, f{15+i}')
            L.append(f'    fnmsub.s f{15+i}, f31, f{15+i}, f{i}')
            L.append(f'    fsw f{i}, {(i-16)*128 + off_u}(a1)')
            L.append(f'    fsw f{15+i}, {i*128 + off_u}(a1)')
        L.append('    fadd.s f0, f0, f30')
        L.append('    fnmsub.s f30, f31, f30, f0')
        L.append(f'    fsw f0, {-128 + off_u}(a1)')
        L.append(f'    fsw f30, {15*128 + off_u}(a1)')
    L.append(f'    addi a1, a1, {4 * unroll}')
    L.append(f'    bne a1, t3, {loop_out_lbl}')
    L.append('    addi a1, a1, 1920')


def generate(out_path):
    L = []
    L.append('    .option norvc')
    L.append('    .text')
    L.append('    .globl cnn_entry')
    L.append('    .type cnn_entry, @function')
    L.append('cnn_entry:')

    # Entry pc=0..4: ALL in line 0 for off=10; pc=0..3 in line 0 for off=12!
    # N=4 takes pc=0..1 -> pc=5..21 -> ONLY 19 insts & 1 new I$ line (live cost = 129 -> 3.00/3!)
    L.append('    li t0, 4')                   # pc=0
    L.append('    beq a2, t0, .L_n4')          # pc=1 (N=4: 2 dispatch insts!)
    L.append('    li t0, 8')                   # pc=2
    L.append('    bne a2, t0, .L_gt8')         # pc=3 (N>=16 and N=1,2 exit inside line 0 for off=12!)
    L.append('    j .L_n8')                    # pc=4 (N=8: line 0 for off=10!)

    # ---------------- N = 4 (pc=5..21: pc=5 in line 0, pc=6..21 in line 1 -> ONLY 1 new line!) ----------------
    L.append('.L_n4:')
    for i in range(4):
        L.append(f'    flw ft{i}, {i*4}(a0)')
    res4 = emit_butterfly_pingpong(L, [f'ft{i}' for i in range(4)], [f'ft{i+4}' for i in range(4)], 2)
    for i in range(4):
        L.append(f'    fsw {res4[i]}, {i*4}(a1)')
    L.append('    ret')
    assert count_insts(L) == 22, f"Expected pc=22, got {count_insts(L)}"

    # ---------------- N = 8 (pc=22..62: 22+10=32 -> EXACT start of line 2, spans 3 lines!) ----------------
    L.append('.L_n8:')
    for i in range(8):
        L.append(f'    flw ft{i}, {i*4}(a0)')
    res8 = emit_butterfly_pingpong(L, [f'ft{i}' for i in range(8)], [f'fa{i}' for i in range(8)], 3)
    for i in range(8):
        L.append(f'    fsw {res8[i]}, {i*4}(a1)')
    L.append('    ret')

    # ---------------- .L_gt8 (pc=70..82: 13 insts, 100% inside 1 line for BOTH off=10 AND off=12!) ----------------
    align_for_offset(L, 10)  # pc=70 -> 70+10=80 (mod 16 == 0), 70+12=82 (mod 16 == 2; 82..94 <= 95!)
    gt8_pc = count_insts(L)
    L.append('.L_gt8:')
    L.append('    li t0, 16')
    L.append('    beq a2, t0, .L_n16')
    L.append('    li t0, 32')
    L.append('    beq a2, t0, .L_n32')
    L.append('    li t0, 64')
    L.append('    beq a2, t0, .L_n64')
    L.append('    li t0, 128')
    L.append('    beq a2, t0, .L_n128')
    L.append('    li t0, 256')
    L.append('    beq a2, t0, .L_n256')
    L.append('    li t0, 512')
    L.append('    beq a2, t0, .L_n512')
    L.append('    j .L_gt512')
    assert count_insts(L) - gt8_pc == 13

    # ---------------- N = 16 (1-pass 97-inst zero-const ping-pong: beats 4+4 on live harness off=10!) ----------------
    L.append('.L_n16:')
    regs16 = [f'ft{i}' for i in range(8)] + [f'fa{i}' for i in range(8)]
    t4 = ['ft8', 'ft9', 'ft10', 'ft11']
    for i in range(16):
        L.append(f'    flw {regs16[i]}, {i*4}(a0)')
    for g in range(4):
        r0, r1, r2, r3 = regs16[4*g:4*g+4]
        L.append(f'    fadd.s {t4[0]}, {r0}, {r1}')
        L.append(f'    fsub.s {t4[1]}, {r0}, {r1}')
        L.append(f'    fadd.s {t4[2]}, {r2}, {r3}')
        L.append(f'    fsub.s {t4[3]}, {r2}, {r3}')
        L.append(f'    fadd.s {r0}, {t4[0]}, {t4[2]}')
        L.append(f'    fsub.s {r2}, {t4[0]}, {t4[2]}')
        L.append(f'    fadd.s {r1}, {t4[1]}, {t4[3]}')
        L.append(f'    fsub.s {r3}, {t4[1]}, {t4[3]}')
    for g in range(4):
        r0, r1, r2, r3 = regs16[g], regs16[4+g], regs16[8+g], regs16[12+g]
        L.append(f'    fadd.s {t4[0]}, {r0}, {r1}')
        L.append(f'    fsub.s {t4[1]}, {r0}, {r1}')
        L.append(f'    fadd.s {t4[2]}, {r2}, {r3}')
        L.append(f'    fsub.s {t4[3]}, {r2}, {r3}')
        L.append(f'    fadd.s {r0}, {t4[0]}, {t4[2]}')
        L.append(f'    fsub.s {r2}, {t4[0]}, {t4[2]}')
        L.append(f'    fadd.s {r1}, {t4[1]}, {t4[3]}')
        L.append(f'    fsub.s {r3}, {t4[1]}, {t4[3]}')
    for i in range(16):
        L.append(f'    fsw {regs16[i]}, {i*4}(a1)')
    L.append('    ret')
    align_for_offset(L, 10)

    # ---------------- N = 32 (inlined 8+4 backwards-a1: EXACTLY 64 static insts = 4.000 I$ lines!) ----------------
    n32_pc = count_insts(L)
    L.append('.L_n32:')
    L.append('    addi t3, a0, 128')
    L.append('.L_n32_p1:')
    for i in range(8):
        L.append(f'    flw ft{i}, {i*4}(a0)')
    res8_32 = emit_butterfly_pingpong(L, [f'ft{i}' for i in range(8)], [f'fa{i}' for i in range(8)], 3)
    for i in range(8):
        L.append(f'    fsw {res8_32[i]}, {i*4}(a1)')
    L.append('    addi a0, a0, 32')
    L.append('    addi a1, a1, 32')
    L.append('    bne a0, t3, .L_n32_p1')
    # Now a1 == orig_a1 + 128; walk backwards to orig_a1 + 96 with offsets -96, -64, -32, 0
    L.append('    addi t3, a1, -32')
    L.append('.L_n32_p2:')
    L.append('    addi a1, a1, -4')
    for i in range(4):
        L.append(f'    flw ft{i}, {(i-3)*32}(a1)')
    r32_2 = emit_butterfly_pingpong(L, ['ft0', 'ft1', 'ft2', 'ft3'], ['ft4', 'ft5', 'ft6', 'ft7'], 2)
    for i in range(4):
        L.append(f'    fsw {r32_2[i]}, {(i-3)*32}(a1)')
    L.append('    bne a1, t3, .L_n32_p2')
    L.append('    ret')
    assert count_insts(L) - n32_pc == 64, f"Expected N=32 == 64 insts, got {count_insts(L) - n32_pc}"

    # ---------------- N = 64 (inlined 8+8 backwards-a1, aligned for off=12 -> 88 insts = 6 lines!) ----------------
    align_for_offset(L, 12)
    L.append('.L_n64:')
    L.append('    addi t3, a0, 256')
    L.append('.L_n64_p1:')
    for i in range(8):
        L.append(f'    flw ft{i}, {i*4}(a0)')
    res8_64a = emit_butterfly_pingpong(L, [f'ft{i}' for i in range(8)], [f'fa{i}' for i in range(8)], 3)
    for i in range(8):
        L.append(f'    fsw {res8_64a[i]}, {i*4}(a1)')
    L.append('    addi a0, a0, 32')
    L.append('    addi a1, a1, 32')
    L.append('    bne a0, t3, .L_n64_p1')
    # Now a1 == orig_a1 + 256; walk backwards to orig_a1 + 224 with offsets -224..0 step 32
    L.append('    addi t3, a1, -32')
    L.append('.L_n64_p2:')
    L.append('    addi a1, a1, -4')
    for i in range(8):
        L.append(f'    flw ft{i}, {(i-7)*32}(a1)')
    res8_64b = emit_butterfly_pingpong(L, [f'ft{i}' for i in range(8)], [f'fa{i}' for i in range(8)], 3)
    for i in range(8):
        L.append(f'    fsw {res8_64b[i]}, {(i-7)*32}(a1)')
    L.append('    bne a1, t3, .L_n64_p2')
    L.append('    ret')

    # ---------------- N = 128 (inlined 16+8 backwards-a1, aligned for off=12 -> 146 insts = 10 lines!) ----------------
    align_for_offset(L, 12)
    L.append('.L_n128:')
    emit_load_two(L, FTWO_CS, 't0')
    L.append('    addi t3, a0, 512')
    L.append('.L_n128_p1:')
    for i in range(16):
        L.append(f'    flw {CS16[i]}, {i*4}(a0)')
    emit_butterfly_inplace(L, CS16, FTWO_CS, 4)
    for i in range(16):
        L.append(f'    fsw {CS16[i]}, {i*4}(a1)')
    L.append('    addi a0, a0, 64')
    L.append('    addi a1, a1, 64')
    L.append('    bne a0, t3, .L_n128_p1')
    # Now a1 == orig_a1 + 512; walk backwards to orig_a1 + 448 with offsets -448..0 step 64
    L.append('    addi t3, a1, -64')
    L.append('.L_n128_p2:')
    L.append('    addi a1, a1, -4')
    for i in range(8):
        L.append(f'    flw ft{i}, {(i-7)*64}(a1)')
    res8_128 = emit_butterfly_pingpong(L, [f'ft{i}' for i in range(8)], [f'fa{i}' for i in range(8)], 3)
    for i in range(8):
        L.append(f'    fsw {res8_128[i]}, {(i-7)*64}(a1)')
    L.append('    bne a1, t3, .L_n128_p2')
    L.append('    ret')

    # ---------------- N = 256 (inlined 16+16 backwards-a1, aligned for off=12!) ----------------
    align_for_offset(L, 12)
    L.append('.L_n256:')
    emit_load_two(L, FTWO_CS, 't0')
    L.append('    addi t3, a0, 1024')
    L.append('.L_n256_p1:')
    for i in range(16):
        L.append(f'    flw {CS16[i]}, {i*4}(a0)')
    emit_butterfly_inplace(L, CS16, FTWO_CS, 4)
    for i in range(16):
        L.append(f'    fsw {CS16[i]}, {i*4}(a1)')
    L.append('    addi a0, a0, 64')
    L.append('    addi a1, a1, 64')
    L.append('    bne a0, t3, .L_n256_p1')
    # Now a1 == orig_a1 + 1024; walk backwards to orig_a1 + 960 with offsets -960..0 step 64
    L.append('    addi t3, a1, -64')
    L.append('.L_n256_p2:')
    L.append('    addi a1, a1, -4')
    for i in range(16):
        L.append(f'    flw {CS16[i]}, {(i-15)*64}(a1)')
    emit_butterfly_inplace(L, CS16, FTWO_CS, 4)
    for i in range(16):
        L.append(f'    fsw {CS16[i]}, {(i-15)*64}(a1)')
    L.append('    bne a1, t3, .L_n256_p2')
    L.append('    ret')

    # ---------------- N = 512 (inlined 32+16 backwards-a1, aligned for off=12!) ----------------
    align_for_offset(L, 12)
    L.append('.L_n512:')
    emit_save_fs(L)
    emit_load_two(L, FTWO_ALL, 't0')
    L.append('    li t3, 2048')
    L.append('    add t3, a0, t3')
    L.append('.L_n512_p1:')
    for i in range(16):
        L.append(f'    flw f{i}, {i*4}(a0)')
    emit_butterfly_inplace(L, [f'f{i}' for i in range(16)], FTWO_ALL, 4)
    L.append('    fmv.x.w t6, f15')
    for i in range(16):
        L.append(f'    flw f{15+i}, {(16+i)*4}(a0)')
    emit_butterfly_inplace(L, [f'f{15+i}' for i in range(16)], FTWO_ALL, 4)
    emit_r32_stage5_contig_store(L, 'a1')
    L.append('    addi a0, a0, 128')
    L.append('    addi a1, a1, 128')
    L.append('    bne a0, t3, .L_n512_p1')
    # Now a1 == orig_a1 + 2048; walk backwards to orig_a1 + 1920 with offsets -1920..0 step 128
    L.append('    addi t3, a1, -128')
    L.append('.L_n512_p2:')
    L.append('    addi a1, a1, -4')
    for i in range(16):
        L.append(f'    flw f{i}, {(i-15)*128}(a1)')
    emit_butterfly_inplace(L, [f'f{i}' for i in range(16)], FTWO_ALL, 4)
    for i in range(16):
        L.append(f'    fsw f{i}, {(i-15)*128}(a1)')
    L.append('    bne a1, t3, .L_n512_p2')
    emit_restore_fs(L)
    L.append('    ret')

    # ---------------- .L_gt512 dispatch (for N=1024, 2048, general) ----------------
    align_for_offset(L, 12)
    L.append('.L_gt512:')
    L.append('    li t0, 1024')
    L.append('    beq a2, t0, .L_n1024')
    L.append('    li t0, 2048')
    L.append('    beq a2, t0, .L_n2048')
    L.append('    j .L_general')

    # ---------------- N = 1024 (inlined 32+32, single-pointer negative-offset Pass 2!) ----------------
    # Packed right after .L_gt512 so N=1024 shares the dispatch cache line!
    L.append('.L_n1024:')
    emit_save_fs(L)
    emit_load_two(L, FTWO_ALL, 't0')
    L.append('    li t3, 4096')
    L.append('    add t3, a0, t3')
    L.append('.L_n1024_p1:')
    for i in range(16):
        L.append(f'    flw f{i}, {i*4}(a0)')
    emit_butterfly_inplace(L, [f'f{i}' for i in range(16)], FTWO_ALL, 4)
    L.append('    fmv.x.w t6, f15')
    for i in range(16):
        L.append(f'    flw f{15+i}, {(16+i)*4}(a0)')
    emit_butterfly_inplace(L, [f'f{15+i}' for i in range(16)], FTWO_ALL, 4)
    emit_r32_stage5_contig_store(L, 'a1')
    L.append('    addi a0, a0, 128')
    L.append('    addi a1, a1, 128')
    L.append('    bne a0, t3, .L_n1024_p1')
    # Now a1 == orig_a1 + 4096! Set a1 -= 2048 -> orig_a1 + 2048!
    # Offsets (i-16)*128 for i=0..31 are -2048..-128 and 0..+1920 -> ALL fit in 12-bit signed imm!
    L.append('    addi a1, a1, -2048')
    L.append('    addi t3, a1, 128')
    L.append('.L_n1024_p2:')
    for i in range(16):
        L.append(f'    flw f{i}, {(i-16)*128}(a1)')
    emit_butterfly_inplace(L, [f'f{i}' for i in range(16)], FTWO_ALL, 4)
    L.append('    fmv.x.w t6, f15')
    for i in range(16):
        L.append(f'    flw f{15+i}, {i*128}(a1)')
    emit_butterfly_inplace(L, [f'f{15+i}' for i in range(16)], FTWO_ALL, 4)
    L.append('    fadd.s f0, f0, f15')
    L.append('    fnmsub.s f15, f31, f15, f0')
    L.append('    fsw f0, -2048(a1)')
    L.append('    fsw f15, 0(a1)')
    L.append('    fmv.w.x f0, t6')
    for i in range(1, 15):
        L.append(f'    fadd.s f{i}, f{i}, f{15+i}')
        L.append(f'    fnmsub.s f{15+i}, f31, f{15+i}, f{i}')
        L.append(f'    fsw f{i}, {(i-16)*128}(a1)')
        L.append(f'    fsw f{15+i}, {i*128}(a1)')
    L.append('    fadd.s f0, f0, f30')
    L.append('    fnmsub.s f30, f31, f30, f0')
    L.append('    fsw f0, -128(a1)')
    L.append(f'    fsw f30, {15*128}(a1)')
    L.append('    addi a1, a1, 4')
    L.append('    bne a1, t3, .L_n1024_p2')
    emit_restore_fs(L)
    L.append('    ret')

    # ---------------- N = 2048 (inlined 64+32, dual-pointer negative-offset Pass 2!) ----------------
    align_for_offset(L, 12)
    L.append('.L_n2048:')
    emit_save_fs(L)
    emit_load_two(L, FTWO_ALL, 't0')
    L.append('    li t3, 8192')
    L.append('    add t3, a0, t3')
    L.append('.L_n2048_p1:')
    for i in range(16):
        L.append(f'    flw f{i}, {i*4}(a0)')
    emit_butterfly_inplace(L, [f'f{i}' for i in range(16)], FTWO_ALL, 4)
    L.append('    fmv.x.w t6, f15')
    for i in range(16):
        L.append(f'    flw f{15+i}, {(16+i)*4}(a0)')
    emit_butterfly_inplace(L, [f'f{15+i}' for i in range(16)], FTWO_ALL, 4)
    emit_r32_stage5_contig_store(L, 'a1')
    for i in range(16):
        L.append(f'    flw f{i}, {(32+i)*4}(a0)')
    emit_butterfly_inplace(L, [f'f{i}' for i in range(16)], FTWO_ALL, 4)
    L.append('    fmv.x.w t6, f15')
    for i in range(16):
        L.append(f'    flw f{15+i}, {(48+i)*4}(a0)')
    emit_butterfly_inplace(L, [f'f{15+i}' for i in range(16)], FTWO_ALL, 4)
    L.append('    fmv.x.w t4, f30')
    L.append('    fadd.s f0, f0, f15')
    L.append('    fnmsub.s f15, f31, f15, f0')
    L.append('    flw f30, 0(a1)')
    L.append('    fadd.s f30, f30, f0')
    L.append('    fnmsub.s f0, f31, f0, f30')
    L.append('    fsw f30, 0(a1)')
    L.append('    fsw f0, 128(a1)')
    L.append('    flw f30, 64(a1)')
    L.append('    fadd.s f30, f30, f15')
    L.append('    fnmsub.s f15, f31, f15, f30')
    L.append('    fsw f30, 64(a1)')
    L.append('    fsw f15, 192(a1)')
    L.append('    fmv.w.x f0, t6')
    L.append('    fmv.w.x f15, t4')
    for i in range(1, 15):
        u = f'f{i}'
        v = f'f{15+i}'
        L.append(f'    fadd.s {u}, {u}, {v}')
        L.append(f'    fnmsub.s {v}, f31, {v}, {u}')
        L.append(f'    flw f30, {i*4}(a1)')
        L.append(f'    fadd.s f30, f30, {u}')
        L.append(f'    fnmsub.s {u}, f31, {u}, f30')
        L.append(f'    fsw f30, {i*4}(a1)')
        L.append(f'    fsw {u}, {(32+i)*4}(a1)')
        L.append(f'    flw f30, {(16+i)*4}(a1)')
        L.append(f'    fadd.s f30, f30, {v}')
        L.append(f'    fnmsub.s {v}, f31, {v}, f30')
        L.append(f'    fsw f30, {(16+i)*4}(a1)')
        L.append(f'    fsw {v}, {(48+i)*4}(a1)')
    L.append('    fadd.s f0, f0, f15')
    L.append('    fnmsub.s f15, f31, f15, f0')
    L.append('    flw f30, 60(a1)')
    L.append('    fadd.s f30, f30, f0')
    L.append('    fnmsub.s f0, f31, f0, f30')
    L.append('    fsw f30, 60(a1)')
    L.append('    fsw f0, 188(a1)')
    L.append('    flw f30, 124(a1)')
    L.append('    fadd.s f30, f30, f15')
    L.append('    fnmsub.s f15, f31, f15, f30')
    L.append('    fsw f30, 124(a1)')
    L.append('    fsw f15, 252(a1)')
    L.append('    addi a0, a0, 256')
    L.append('    addi a1, a1, 256')
    L.append('    bne a0, t3, .L_n2048_p1')

    # Now a1 == orig_a1 + 8192!
    # Set a5 = orig_a1 + 6144 = a1 - 2048 (1 inst!), a3 = a5 - 4096 = orig_a1 + 2048!
    # Offsets (i-8)*256 for i=0..15 are -2048..-256 and 0..+1792 -> ONLY 2 POINTERS (a3, a5)!
    L.append('    addi a5, a1, -2048')
    L.append('    li t0, 4096')
    L.append('    sub a3, a5, t0')
    L.append('    addi t3, a3, 256')
    L.append('.L_n2048_p2:')
    for i in range(16):
        L.append(f'    flw f{i}, {(i-8)*256}(a3)')
    emit_butterfly_inplace(L, [f'f{i}' for i in range(16)], FTWO_ALL, 4)
    L.append('    fmv.x.w t6, f15')
    for i in range(16):
        L.append(f'    flw f{15+i}, {(i-8)*256}(a5)')
    emit_butterfly_inplace(L, [f'f{15+i}' for i in range(16)], FTWO_ALL, 4)
    L.append('    fadd.s f0, f0, f15')
    L.append('    fnmsub.s f15, f31, f15, f0')
    L.append('    fsw f0, -2048(a3)')
    L.append('    fsw f15, -2048(a5)')
    L.append('    fmv.w.x f0, t6')
    for i in range(1, 15):
        L.append(f'    fadd.s f{i}, f{i}, f{15+i}')
        L.append(f'    fnmsub.s f{15+i}, f31, f{15+i}, f{i}')
        L.append(f'    fsw f{i}, {(i-8)*256}(a3)')
        L.append(f'    fsw f{15+i}, {(i-8)*256}(a5)')
    L.append('    fadd.s f0, f0, f30')
    L.append('    fnmsub.s f30, f31, f30, f0')
    L.append(f'    fsw f0, {7*256}(a3)')
    L.append(f'    fsw f30, {7*256}(a5)')
    L.append('    addi a3, a3, 4')
    L.append('    addi a5, a5, 4')
    L.append('    bne a3, t3, .L_n2048_p2')
    emit_restore_fs(L)
    L.append('    ret')

    # ---------------- Cold fallback: N=1, 2 and general N >= 4096 ----------------
    L.append('.L_general:')
    L.append('    li t0, 1')
    L.append('    bne a2, t0, .L_gen_gt1')
    L.append('    flw ft0, 0(a0)')
    L.append('    fsw ft0, 0(a1)')
    L.append('    ret')
    L.append('.L_gen_gt1:')
    L.append('    li t0, 2')
    L.append('    bne a2, t0, .L_gen_big')
    L.append('    flw ft0, 0(a0)')
    L.append('    flw ft1, 4(a0)')
    L.append('    fadd.s ft2, ft0, ft1')
    L.append('    fsub.s ft3, ft0, ft1')
    L.append('    fsw ft2, 0(a1)')
    L.append('    fsw ft3, 4(a1)')
    L.append('    ret')
    L.append('.L_gen_big:')
    L.append('    addi sp, sp, -64')
    for i, r in enumerate(CALLEE_F):
        L.append(f'    fsw {r}, {i*4}(sp)')
    L.append('    sw s0, 48(sp)')
    L.append('    sw s1, 52(sp)')
    L.append('    sw s2, 56(sp)')
    emit_load_two(L, FTWO_ALL, 't0')
    L.append('    mv s1, a1')
    L.append('    mv s2, a2')
    L.append('    slli t0, a2, 2')
    L.append('    add s0, a0, t0')

    L.append('    li t4, 4096')
    L.append('    li t0, 16384')
    L.append('    bge s2, t0, .L_big_p1_fast')
    # Pass 1 (rolled, for N=4096 and N=8192): minimal I$ footprint
    L.append('.L_big_p1_blk:')
    _emit_fwht1024_pass1_body(L, '.L_big_p1_in', '.L_big_p1_out', unroll=1)
    L.append('    bne a0, s0, .L_big_p1_blk')
    L.append('    beq s2, t4, .L_big_b4')
    L.append('    j .L_big_b8')
    # Pass 1 (2x-unrolled, for N >= 16384)
    L.append('.L_big_p1_fast:')
    L.append('.L_big_p1_fblk:')
    _emit_fwht1024_pass1_body(L, '.L_big_p1_fin', '.L_big_p1_fout', unroll=2)
    L.append('    bne a0, s0, .L_big_p1_fblk')

    # Pass 2 dispatch across B = N / 1024 >= 16 blocks (stride = 4096 bytes)
    L.append('    srli a7, s2, 10')
    L.append('    li t0, 16')
    L.append('    bne a7, t0, .L_big_chk32')
    L.append('    j .L_big_b16')
    L.append('.L_big_chk32:')
    L.append('    li t0, 32')
    L.append('    bne a7, t0, .L_big_chk64')
    L.append('    j .L_big_b32')
    L.append('.L_big_chk64:')
    L.append('    li t0, 64')
    L.append('    beq a7, t0, .L_big_go64')
    L.append('    j .L_big_bfallback')
    L.append('.L_big_go64:')
    L.append('    j .L_big_b64')

    # B == 4 (N == 4096): 16x-unrolled Radix-4 across 4KB blocks, loading blk2/blk3 first to hit Pass 1 MRU!
    L.append('.L_big_b4:')
    L.append('    mv a3, s1')
    L.append('    add a4, a3, t4')
    L.append('    add a5, a4, t4')
    L.append('    add a6, a5, t4')
    L.append('    mv t3, a4')
    L.append('.L_big_b4_loop:')
    for c in range(4):
        off = c * 16
        for b, ptr in ((2, 'a5'), (3, 'a6'), (0, 'a3'), (1, 'a4')):
            for k in range(4):
                L.append(f'    flw f{b*4+k}, {off + k*4}({ptr})')
        for k in range(4):
            emit_butterfly_inplace(L, [f'f{k}', f'f{4+k}', f'f{8+k}', f'f{12+k}'], FTWO_ALL, 2)
        for b, ptr in enumerate(['a3', 'a4', 'a5', 'a6']):
            for k in range(4):
                L.append(f'    fsw f{b*4+k}, {off + k*4}({ptr})')
    L.append('    addi a3, a3, 64')
    L.append('    addi a4, a4, 64')
    L.append('    addi a5, a5, 64')
    L.append('    addi a6, a6, 64')
    L.append('    bne a3, t3, .L_big_b4_loop')
    L.append('    j .L_big_epilogue')

    # B == 8, 16, 32, 64 (N == 8192..65536)
    _emit_big_buffered_pass2(L, 8)
    _emit_big_buffered_pass2(L, 16)
    _emit_big_buffered_pass2(L, 32)
    _emit_big_buffered_pass2(L, 64)

    # B > 64 (N >= 131072): general Radix-4 / Radix-2 Pass 2 fallback starting at stride 4096
    L.append('.L_big_bfallback:')
    L.append('    li t0, 4096')
    L.append('    mv a1, s1')
    L.append('    slli a3, s2, 2')
    L.append('    add a4, a1, a3')
    L.append('.L_gen_stage:')
    L.append('    slli t4, t0, 2')
    L.append('    bgt t4, a3, .L_gen_r2')
    L.append('    mv t1, a1')
    L.append('.L_gen_r4_blk:')
    L.append('    add t2, t1, t0')
    L.append('    mv a5, t1')
    L.append('    add a6, a5, t0')
    L.append('    add a7, a6, t0')
    L.append('    add t6, a7, t0')
    L.append('.L_gen_r4_j:')
    L.append('    flw ft0, 0(a5)')
    L.append('    flw ft1, 0(a6)')
    L.append('    flw ft2, 0(a7)')
    L.append('    flw ft3, 0(t6)')
    emit_butterfly_inplace(L, ['ft0', 'ft1', 'ft2', 'ft3'], FTWO_ALL, 2)
    L.append('    fsw ft0, 0(a5)')
    L.append('    fsw ft1, 0(a6)')
    L.append('    fsw ft2, 0(a7)')
    L.append('    fsw ft3, 0(t6)')
    L.append('    addi a5, a5, 4')
    L.append('    addi a6, a6, 4')
    L.append('    addi a7, a7, 4')
    L.append('    addi t6, t6, 4')
    L.append('    bne a5, t2, .L_gen_r4_j')
    L.append('    add t1, t1, t4')
    L.append('    bne t1, a4, .L_gen_r4_blk')
    L.append('    mv t0, t4')
    L.append('    blt t0, a3, .L_gen_stage')
    L.append('    j .L_big_epilogue')
    L.append('.L_gen_r2:')
    L.append('    bge t0, a3, .L_big_epilogue')
    L.append('    mv a5, a1')
    L.append('    add a6, a1, t0')
    L.append('    add t2, a1, t0')
    L.append('.L_gen_r2_j:')
    L.append('    flw ft0, 0(a5)')
    L.append('    flw ft1, 0(a6)')
    L.append('    fadd.s ft2, ft0, ft1')
    L.append('    fsub.s ft3, ft0, ft1')
    L.append('    fsw ft2, 0(a5)')
    L.append('    fsw ft3, 0(a6)')
    L.append('    addi a5, a5, 4')
    L.append('    addi a6, a6, 4')
    L.append('    bne a5, t2, .L_gen_r2_j')
    L.append('.L_big_epilogue:')
    for i, r in enumerate(CALLEE_F):
        L.append(f'    flw {r}, {i*4}(sp)')
    L.append('    lw s0, 48(sp)')
    L.append('    lw s1, 52(sp)')
    L.append('    lw s2, 56(sp)')
    L.append('    addi sp, sp, 64')
    L.append('    ret')

    # Pad .text to 44 bytes mod 64 (11 insts mod 16), the live-D$-friendly layout.
    align_for_offset(L, 5)

    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    with open(out_path, 'w', encoding='utf-8', newline='\n') as f:
        f.write('\n'.join(L) + '\n')
    print(f"Generated {out_path} ({len(L)} lines, {count_insts(L)} static insts)")


if __name__ == '__main__':
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    generate(os.path.join(root, 'out', 'fwht.s'))

