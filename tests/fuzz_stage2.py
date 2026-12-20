#!/usr/bin/env python3
"""Full-range Stage 2 randomized fuzzing + engine-dispatch audit (read-only on src/ and out/)."""
from concurrent.futures import ThreadPoolExecutor
import math
import os
import random
import re
import struct
import subprocess
import sys
import tempfile
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SIM_DIR = os.path.join(ROOT, 'rv32sim')
OUT_DIR = os.path.join(ROOT, 'out')
BAK_OUT_DIR = os.path.join(ROOT, 'bak_r6', 'out')
REPORT_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'fuzz_report.md')

sys.path.insert(0, ROOT)
sys.path.insert(0, SIM_DIR)
import asm as rv_asm
from bench import check_close, f32, ref_conv2d, ref_fwht, ref_spgemm
import offline_tool as ot

SIM_EXE = os.path.join(SIM_DIR, 'sim.exe' if os.name == 'nt' else 'sim')
TOL = {'fwht': (1e-4, 1e-3), 'conv2d': (1e-4, 1e-4), 'spgemm': (1e-4, 1e-4)}
COST_RE = re.compile(r'insts=(\d+) icache_miss=(\d+) dcache_miss=(\d+) cost=(\d+)')
TOL_RE = re.compile(r'max_err=([^\s]+)\s+\(([0-9.]+)% tol\)')


def parse_tol_pct(msg):
    m = TOL_RE.search(msg)
    return float(m.group(2)) if m else -1.0


def run_sim_pkg(pkg_path, in_b, exp, a2, ws, out_sz, prob, td, tag):
    rtol, atol = TOL[prob]
    ip = os.path.join(td, f'in_{tag}.bin')
    op = os.path.join(td, f'out_{tag}.bin')
    with open(ip, 'wb') as f:
        f.write(in_b)
    r = subprocess.run([SIM_EXE, pkg_path, ip, op, str(a2), str(ws), str(out_sz)], capture_output=True, text=True)
    if r.returncode != 0:
        return False, None, f'rc={r.returncode} {r.stderr.strip()}', -1.0
    m = COST_RE.search(r.stdout)
    if not m:
        return False, None, f'unparsed: {r.stdout.strip()}', -1.0
    insts, im, dm, cost = map(int, m.groups())
    got_b = open(op, 'rb').read()
    got = list(struct.unpack(f'<{len(got_b)//4}f', got_b))
    ok, msg = check_close(got, exp, rtol, atol)
    return ok, (insts, im, dm, cost), msg, parse_tol_pct(msg)


def build_fwht_cases():
    cases = []
    rng = random.Random(20261219)
    for k in range(2, 17):
        n = 1 << k
        # 1) uniform [-1, 1]
        x1 = [f32(rng.uniform(-1.0, 1.0)) for _ in range(n)]
        cases.append((f'N={n}_unif', struct.pack(f'<{n}f', *x1), ref_fwht(x1), n, max(1024, 8 * n), 4 * n))
        # 2) mixed-scale / impulse / large magnitude
        x2 = [f32(rng.uniform(-100.0, 100.0) if (i % 7 == 0) else rng.uniform(-1e-3, 1e-3)) for i in range(n)]
        x2[rng.randrange(n)] = f32(50.0)
        cases.append((f'N={n}_mixed', struct.pack(f'<{n}f', *x2), ref_fwht(x2), n, max(1024, 8 * n), 4 * n))
    return cases


def make_conv2d_case(name, b, h, w, ci, co, k, feat, wt):
    nf, nw, no = b * h * w * ci, co * ci * k * k, b * co * h * w
    assert 192 <= nf <= 2048 and 72 <= nw <= 400 and 128 <= no <= 2048, (name, nf, nw, no)
    in_b = struct.pack('<6i', b, h, w, ci, co, k) + struct.pack(f'<{nf}f', *feat) + struct.pack(f'<{nw}f', *wt)
    exp = ref_conv2d(b, h, w, ci, co, k, feat, wt)
    return (name, (b, h, w, ci, co, k), in_b, exp, nf, max(8192, 8 * (6 + nf + nw)), 4 * no)


def build_conv2d_cases():
    rng = random.Random(20261220)
    cases = []
    seen = set()

    def valid(b, h, w, ci, co, k):
        nf, nw, no = b * h * w * ci, co * ci * k * k, b * co * h * w
        return 192 <= nf <= 2048 and 72 <= nw <= 400 and 128 <= no <= 2048

    # 1) Curated edge / odd / prime / boundary shapes (exact corners of Stage 2 box)
    curated = [
        # Tiny H / W strips, wide rectangular, prime sizes
        (1, 1, 64, 3, 3, 3), (1, 64, 1, 3, 3, 3), (1, 2, 32, 3, 3, 3), (1, 32, 2, 3, 3, 3),
        (1, 3, 31, 3, 3, 3), (1, 31, 3, 3, 3, 3), (1, 5, 23, 2, 4, 3), (1, 23, 5, 2, 4, 3),
        (1, 7, 17, 2, 5, 3), (1, 17, 7, 2, 5, 3), (1, 11, 13, 2, 6, 3), (1, 13, 11, 3, 4, 3),
        (1, 9, 15, 2, 7, 3), (1, 15, 9, 4, 3, 3), (1, 1, 64, 3, 2, 5), (1, 64, 1, 2, 3, 5),
        (1, 2, 32, 3, 2, 5), (1, 32, 2, 3, 2, 5), (1, 3, 32, 2, 2, 5), (1, 4, 24, 2, 4, 5),
        # Exact boundary corners: feat=192/2048, wt=72/400, out=128/2048
        (1, 8, 8, 3, 3, 3),   # feat=192, wt=81, out=192
        (1, 8, 12, 2, 4, 3),  # feat=192, wt=72, out=384
        (1, 16, 16, 8, 4, 3), # feat=2048, wt=288, out=1024
        (1, 16, 16, 4, 8, 3), # feat=1024, wt=288, out=2048
        (1, 8, 8, 2, 22, 3),  # wt=396, out=1408
        (1, 8, 8, 22, 2, 3),  # feat=1408, wt=396, out=128
        (1, 8, 8, 1, 16, 5),  # wt=400, out=1024
        (1, 8, 8, 16, 1, 5),  # feat=1024, wt=400, out=64 -> invalid out, handled below
        (1, 8, 16, 16, 1, 5), # feat=2048, wt=400, out=128
        (1, 16, 16, 1, 8, 5), # wt=200, out=2048
        (1, 16, 16, 8, 1, 5), # feat=2048, wt=200, out=256
        (1, 8, 8, 3, 1, 5),   # feat=192, wt=75, out=64 -> skip
        (1, 8, 16, 3, 1, 5),  # feat=384, wt=75, out=128
        (1, 8, 8, 4, 2, 5),   # feat=256, wt=200, out=128
        (1, 8, 8, 4, 4, 5),   # wt=400
        (1, 16, 8, 4, 4, 5),  # wt=400
        (1, 12, 12, 3, 4, 5), # wt=300
        (1, 14, 14, 2, 4, 5), # wt=200
        (1, 10, 14, 2, 8, 5), # wt=400
        (1, 10, 10, 2, 8, 5), # wt=400
        (2, 8, 8, 2, 4, 5),   # B=2
        (4, 4, 8, 3, 5, 5),   # B=4 odd C
        (8, 4, 4, 2, 4, 3),   # B=8
        (1, 16, 16, 2, 22, 3), # feat=512, wt=396, out=5632 -> skip
        (1, 8, 8, 6, 7, 3),   # wt=378
        (1, 8, 8, 7, 6, 3),   # wt=378
        (1, 11, 11, 4, 5, 3),
        (1, 13, 13, 3, 6, 3),
        (1, 15, 15, 2, 9, 3),
        (1, 17, 17, 2, 4, 3),
        (1, 19, 19, 2, 4, 3),
        (1, 21, 21, 2, 4, 3),
        (1, 25, 25, 1, 8, 3),
        (1, 32, 32, 1, 2, 5), # H=W=32 K=5
        (1, 32, 32, 2, 2, 5), # feat=2048, out=2048
        (1, 16, 16, 5, 8, 3), # wino4x4_k3 eligible odd Cin=5
        (1, 16, 16, 6, 6, 3), # wino4x4_k3 eligible Cin=6,Cout=6
        (1, 16, 16, 7, 5, 3), # wino4x4_k3 eligible odd Cin=7,Cout=5
        (1, 16, 16, 4, 10, 3),# wino4x4_k3 eligible
        (1, 16, 16, 4, 11, 3),# wino4x4_k3 eligible
        (1, 16, 16, 5, 7, 3), # wino4x4_k3 eligible
        (1, 16, 16, 6, 7, 3), # wino4x4_k3 eligible
        (1, 20, 20, 4, 4, 3), # wino4x4_k3 Cin*Cout=16 (not 32)
        (1, 18, 18, 4, 8, 3), # feat=5184 -> skip
        (1, 8, 16, 4, 8, 3),  # wino4x4_k3 H=8,W=16
        (1, 16, 8, 4, 8, 3),  # wino4x4_k3 H=16,W=8
        (1, 8, 8, 4, 11, 3),  # H=W=8 Cin*Cout=44
        (1, 8, 8, 11, 4, 3),  # H=W=8 Cin*Cout=44
        (2, 16, 16, 2, 4, 3), # B=2, feat=1024, out=2048
        (3, 10, 10, 3, 5, 3),
        (5, 6, 7, 4, 4, 3),
        (1, 9, 21, 3, 5, 3),
        (1, 24, 16, 2, 4, 5),
        (1, 16, 24, 2, 4, 5),
        (1, 7, 19, 3, 3, 5),
        (1, 19, 7, 3, 3, 5),
        (1, 5, 32, 3, 5, 5),
    ]
    for cfg in curated:
        if cfg in seen or not valid(*cfg):
            continue
        seen.add(cfg)
        b, h, w, ci, co, k = cfg
        nf, nw = b * h * w * ci, co * ci * k * k
        feat = [f32(rng.uniform(-1.0, 1.0)) for _ in range(nf)]
        wt = [f32(rng.uniform(-1.0, 1.0)) for _ in range(nw)]
        cases.append(make_conv2d_case(f'cur_{b}x{h}x{w}_c{ci}->{co}_k{k}', b, h, w, ci, co, k, feat, wt))

    # 2) Random valid shapes until total >= 120
    hw_pool = [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 19, 20, 23, 24, 28, 31, 32, 48, 64]
    attempts = 0
    while len(cases) < 120 and attempts < 50000:
        attempts += 1
        k = 3 if rng.random() < 0.65 else 5
        b = rng.choice([1, 1, 1, 2, 2, 3, 4, 6, 8])
        h = rng.choice(hw_pool)
        w = rng.choice(hw_pool)
        ci = rng.randint(1, 20 if k == 3 else 16)
        co = rng.randint(1, 20 if k == 3 else 16)
        cfg = (b, h, w, ci, co, k)
        if cfg in seen or not valid(*cfg):
            continue
        seen.add(cfg)
        nf, nw = b * h * w * ci, co * ci * k * k
        feat = [f32(rng.uniform(-1.0, 1.0)) for _ in range(nf)]
        wt = [f32(rng.uniform(-1.0, 1.0)) for _ in range(nw)]
        cases.append(make_conv2d_case(f'rnd_{b}x{h}x{w}_c{ci}->{co}_k{k}', b, h, w, ci, co, k, feat, wt))

    # 3) 20 Winograd F(4x4,3x3) wide-dynamic-range accuracy stress tests
    wino_stress_cfgs = [
        (1, 16, 16, 4, 8, 3),
        (1, 16, 16, 8, 4, 3),
        (1, 16, 16, 5, 8, 3),
        (1, 16, 16, 6, 6, 3),
        (1, 16, 16, 7, 5, 3),
        (1, 16, 16, 4, 10, 3),
        (1, 16, 16, 4, 9, 3),
        (1, 16, 16, 4, 11, 3),
        (1, 16, 16, 5, 7, 3),
        (1, 16, 16, 6, 7, 3),
    ]
    for idx, (b, h, w, ci, co, k) in enumerate(wino_stress_cfgs):
        if not valid(b, h, w, ci, co, k):
            continue
        nf, nw = b * h * w * ci, co * ci * k * k
        # Mode A: wide dynamic range [-50, 50] mixed with 0.01
        feat_a = [f32(rng.uniform(-50.0, 50.0) if rng.random() < 0.25 else rng.uniform(-0.05, 0.05)) for _ in range(nf)]
        wt_a = [f32(rng.uniform(-50.0, 50.0) if rng.random() < 0.25 else rng.uniform(-0.05, 0.05)) for _ in range(nw)]
        cases.append(make_conv2d_case(f'wstress_wide_{idx}_{b}x{h}x{w}_c{ci}->{co}_k3', b, h, w, ci, co, k, feat_a, wt_a))
        # Mode B: skewed cancellation (large +/- canceling to small values)
        feat_b = [f32(rng.choice([-10.0, 10.0]) + rng.uniform(-0.1, 0.1)) for _ in range(nf)]
        wt_b = [f32(rng.choice([-10.0, 10.0]) + rng.uniform(-0.1, 0.1)) for _ in range(nw)]
        cases.append(make_conv2d_case(f'wstress_cancel_{idx}_{b}x{h}x{w}_c{ci}->{co}_k3', b, h, w, ci, co, k, feat_b, wt_b))

    return cases


def make_spgemm_case(name, m, k, n, rA, cA, vA, rB, cB, vB):
    nA, nB = len(rA), len(rB)
    in_b = (
        struct.pack('<5i', m, k, n, nA, nB)
        + struct.pack(f'<{nA}i', *rA) + struct.pack(f'<{nA}i', *cA) + struct.pack(f'<{nA}f', *vA)
        + struct.pack(f'<{nB}i', *rB) + struct.pack(f'<{nB}i', *cB) + struct.pack(f'<{nB}f', *vB)
    )
    exp = ref_spgemm(m, k, n, rA, cA, vA, rB, cB, vB)
    return (name, (m, k, n, nA, nB), in_b, exp, nA + nB, max(8192, 8 * (5 + 3 * (nA + nB))), 4 * m * n)


def gen_coo(rng, rows_n, cols_n, nnz, sort_cols=True, mode='uniform'):
    nnz = max(1, min(nnz, rows_n * cols_n))
    by_r = [[] for _ in range(rows_n)]
    if mode == 'uniform':
        pairs = set()
        while len(pairs) < nnz:
            pairs.add((rng.randrange(rows_n), rng.randrange(cols_n)))
        for r, c in pairs:
            by_r[r].append(c)
    elif mode == 'empty_edges':
        # Force first, middle, and last rows empty when rows_n >= 6
        lo = 2 if rows_n >= 6 else 0
        hi = rows_n - 2 if rows_n >= 6 else rows_n
        mid = rows_n // 2
        avail = [r for r in range(lo, hi) if r != mid] or list(range(rows_n))
        cap = len(avail) * cols_n
        target = min(nnz, cap)
        pairs = set()
        while len(pairs) < target:
            pairs.add((rng.choice(avail), rng.randrange(cols_n)))
        for r, c in pairs:
            by_r[r].append(c)
    elif mode == 'skewed':
        # Heavy power-law rows (some empty, some packed up to cols_n)
        weights = [((i + 1) ** -1.6) if (i % 3 != 0) else 0.0 for i in range(rows_n)]
        if sum(weights) == 0:
            weights = [1.0] * rows_n
        rng.shuffle(weights)
        pairs = set()
        guard = 0
        while len(pairs) < nnz and guard < nnz * 20:
            guard += 1
            r = rng.choices(range(rows_n), weights=weights, k=1)[0]
            c = rng.randrange(cols_n)
            pairs.add((r, c))
        while len(pairs) < nnz:
            pairs.add((rng.randrange(rows_n), rng.randrange(cols_n)))
        for r, c in pairs:
            by_r[r].append(c)
    rr, cc, vv = [], [], []
    for r in range(rows_n):
        cs = by_r[r]
        if sort_cols:
            cs.sort()
        else:
            rng.shuffle(cs)
        for c in cs:
            rr.append(r)
            cc.append(c)
            vv.append(f32(rng.uniform(-1.0, 1.0)))
    return rr, cc, vv


def build_spgemm_cases():
    rng = random.Random(20261221)
    cases = []

    def valid(m, k, n, nA, nB):
        return 256 <= nA + nB <= 4096 and 768 <= m * n <= 4096

    # 1) 70 diverse shapes inside official range
    m_pool = [12, 16, 24, 32, 48, 64, 80, 96, 128, 170, 192, 256, 320, 384, 512]
    k_pool = [16, 24, 32, 48, 64, 96, 128, 160, 192, 256, 384, 512]
    n_pool = [4, 6, 8, 12, 16, 24, 32, 48, 64, 96, 128]
    attempts = 0
    while len(cases) < 70 and attempts < 20000:
        attempts += 1
        m = rng.choice(m_pool)
        k = rng.choice(k_pool)
        n = rng.choice(n_pool)
        if not (768 <= m * n <= 4096):
            continue
        dA = rng.uniform(0.03, 0.15)
        dB = rng.uniform(0.03, 0.15)
        nA = max(1, int(round(m * k * dA)))
        nB = max(1, int(round(k * n * dB)))
        if not valid(m, k, n, nA, nB):
            continue
        srt = rng.random() < 0.75
        rA, cA, vA = gen_coo(rng, m, k, nA, srt, 'uniform')
        rB, cB, vB = gen_coo(rng, k, n, nB, srt, 'uniform')
        cases.append(make_spgemm_case(f'rnd_{len(cases)}_{m}x{k}x{n}_{len(rA)}+{len(rB)}', m, k, n, rA, cA, vA, rB, cB, vB))

    # 2) 30 stress cases: empty edge rows, heavy skew, exact boundaries, nnzA/M in [5,10]
    stress_specs = [
        # Empty edge rows in A and B
        (64, 64, 16, 400, 150, 'empty_edges', True),
        (128, 128, 32, 900, 500, 'empty_edges', True),
        (256, 64, 16, 1200, 150, 'empty_edges', False),
        (64, 256, 64, 800, 1200, 'empty_edges', True),
        (32, 128, 32, 500, 500, 'empty_edges', True),
        (96, 96, 24, 700, 300, 'empty_edges', False),
        # Skewed power-law rows (some empty, some 20-40+ nnz)
        (64, 128, 32, 800, 400, 'skewed', True),
        (128, 64, 24, 900, 200, 'skewed', True),
        (48, 256, 64, 600, 1400, 'skewed', True),
        (256, 32, 16, 1000, 70, 'skewed', False),
        (96, 128, 32, 1100, 500, 'skewed', True),
        (128, 256, 32, 2200, 1200, 'skewed', True),
        # Near exact boundaries (nnzSum=256 / 4096, M*N=768 / 4096)
        (48, 32, 16, 190, 66, 'uniform', True),     # nnzSum=256, M*N=768
        (64, 32, 12, 160, 96, 'uniform', False),    # nnzSum=256, M*N=768
        (128, 256, 32, 2600, 1496, 'uniform', True),# nnzSum=4096, M*N=4096
        (64, 512, 64, 2048, 2048, 'uniform', True), # nnzSum=4096, K=512, M*N=4096
        (512, 64, 8, 3500, 500, 'uniform', True),   # M=512, N=8, M*N=4096
        (32, 512, 128, 1200, 2800, 'uniform', True),# N=128, K=512, M*N=4096
        (64, 512, 16, 1500, 900, 'uniform', True),  # K=512, Path1 candidate
        (16, 512, 64, 800, 2000, 'uniform', True),  # small M, K=512
        # nnzA/M right around ROWA_SCAN_THRESH (5..10)
        (128, 128, 16, 640, 200, 'uniform', True),   # 5.0
        (128, 128, 16, 768, 240, 'uniform', True),   # 6.0
        (128, 128, 16, 896, 260, 'uniform', True),   # 7.0
        (128, 128, 16, 1024, 280, 'uniform', True),  # 8.0
        (128, 128, 16, 1152, 300, 'uniform', True),  # 9.0
        (128, 128, 16, 1280, 320, 'uniform', True),  # 10.0
        (64, 128, 32, 384, 500, 'uniform', True),    # 6.0
        (64, 128, 32, 448, 500, 'uniform', True),    # 7.0
        (64, 128, 32, 512, 500, 'uniform', True),    # 8.0
        (64, 128, 32, 576, 500, 'uniform', True),    # 9.0
    ]
    for i, (m, k, n, nA, nB, mode, srt) in enumerate(stress_specs):
        rA, cA, vA = gen_coo(rng, m, k, nA, srt, mode)
        rB, cB, vB = gen_coo(rng, k, n, nB, srt, mode)
        cases.append(make_spgemm_case(f'str_{mode}_{i}_{m}x{k}x{n}_{len(rA)}+{len(rB)}', m, k, n, rA, cA, vA, rB, cB, vB))

    return cases


def main():
    t0 = time.time()
    report = [
        '# Stage 2 全范围随机压测与引擎分发审计报告',
        '',
        f'生成时间: {time.strftime("%Y-%m-%d %H:%M:%S")}',
        '',
    ]

    with tempfile.TemporaryDirectory() as td:
        # Assemble all 6 binaries once
        pkgs = {}
        for prob in ('fwht', 'conv2d', 'spgemm'):
            for tag, d in (('s2', OUT_DIR), ('r6', BAK_OUT_DIR)):
                asm_p = os.path.join(d, f'{prob}.s')
                pkg_p = os.path.join(td, f'{prob}_{tag}.bin')
                rv_asm.write_bin_pkg(rv_asm.assemble_file(asm_p), pkg_p)
                pkgs[(prob, tag)] = pkg_p

        # ---------------- FWHT ----------------
        print('[1/3] Running FWHT fuzz (30 cases)...', flush=True)
        fwht_cases = build_fwht_cases()
        fwht_s2_res, fwht_r6_res = [], []
        with ThreadPoolExecutor(max_workers=8) as ex:
            f_s2 = [ex.submit(run_sim_pkg, pkgs[('fwht', 's2')], c[1], c[2], c[3], c[4], c[5], 'fwht', td, f'fw_s2_{i}') for i, c in enumerate(fwht_cases)]
            f_r6 = [ex.submit(run_sim_pkg, pkgs[('fwht', 'r6')], c[1], c[2], c[3], c[4], c[5], 'fwht', td, f'fw_r6_{i}') for i, c in enumerate(fwht_cases)]
            for c, fut in zip(fwht_cases, f_s2):
                fwht_s2_res.append((c[0], *fut.result()))
            for c, fut in zip(fwht_cases, f_r6):
                fwht_r6_res.append((c[0], *fut.result()))

        # ---------------- Conv2D ----------------
        print('[2/3] Running Conv2D fuzz + dispatch audit...', flush=True)
        conv_cases = build_conv2d_cases()
        print(f'      Generated {len(conv_cases)} Conv2D cases.', flush=True)
        conv_s2_res, conv_r6_res = [], []
        with ThreadPoolExecutor(max_workers=8) as ex:
            c_s2 = [ex.submit(run_sim_pkg, pkgs[('conv2d', 's2')], c[2], c[3], c[4], c[5], c[6], 'conv2d', td, f'cv_s2_{i}') for i, c in enumerate(conv_cases)]
            c_r6 = [ex.submit(run_sim_pkg, pkgs[('conv2d', 'r6')], c[2], c[3], c[4], c[5], c[6], 'conv2d', td, f'cv_r6_{i}') for i, c in enumerate(conv_cases)]
            for c, fut in zip(conv_cases, c_s2):
                conv_s2_res.append((c[0], c[1], *fut.result()))
            for c, fut in zip(conv_cases, c_r6):
                conv_r6_res.append((c[0], c[1], *fut.result()))

        # Stratified 60-case dispatch audit for Conv2D (exclude wstress duplicates)
        conv_s2_src = open(os.path.join(OUT_DIR, 'conv2d.s'), encoding='utf-8').read()
        conv_r6_src = open(os.path.join(BAK_OUT_DIR, 'conv2d.s'), encoding='utf-8').read()
        conv_eng_pkgs = {}
        for ename, src, fn in [
            ('direct', conv_s2_src, 'conv2d_nchw_direct'),
            ('ws_k3', conv_s2_src, 'conv2d_ws_k3'),
            ('wino4x4_k3', conv_s2_src, 'conv2d_wino4x4_k3'),
            ('im2col', conv_s2_src, 'conv2d_im2col'),
            ('r6_wino1d', conv_r6_src, 'conv2d_wino1d'),
        ]:
            patched = ot._patch_conv2d_engine(src, fn)
            sp = os.path.join(td, f'cv_eng_{ename}.s')
            pp = os.path.join(td, f'cv_eng_{ename}.bin')
            open(sp, 'w', encoding='utf-8', newline='\n').write(patched)
            rv_asm.write_bin_pkg(rv_asm.assemble_file(sp), pp)
            conv_eng_pkgs[ename] = pp

        non_stress = [(i, c) for i, c in enumerate(conv_cases) if not c[0].startswith('wstress_')]
        step = max(1, len(non_stress) // 60)
        conv_audit_subset = non_stress[::step][:60]
        conv_gaps = []
        with ThreadPoolExecutor(max_workers=8) as ex:
            tasks = []
            for idx, c in conv_audit_subset:
                b, h, w, ci, co, k = c[1]
                if h * w <= 4:
                    continue
                valid_engs = ['im2col']
                if k in (3, 5):
                    valid_engs.append('direct')
                    if w >= 7:
                        valid_engs.append('r6_wino1d')
                if k == 3 and h >= 3 and w >= 3:
                    valid_engs.append('ws_k3')
                if k == 3:
                    valid_engs.append('wino4x4_k3')
                for en in valid_engs:
                    tasks.append((idx, c[0], en, ex.submit(run_sim_pkg, conv_eng_pkgs[en], c[2], c[3], c[4], c[5], c[6], 'conv2d', td, f'ca_{idx}_{en}')))
            best_by_idx = {}
            for idx, cname, en, fut in tasks:
                ok, stats, msg, _ = fut.result()
                if ok and stats:
                    cur = best_by_idx.get(idx)
                    if cur is None or stats[3] < cur[1]:
                        best_by_idx[idx] = (en, stats[3], cname)
            for idx, (best_en, best_cost, cname) in best_by_idx.items():
                s2_ok = conv_s2_res[idx][2]
                s2_cost = conv_s2_res[idx][3][3] if (s2_ok and conv_s2_res[idx][3]) else None
                if s2_cost and s2_cost > best_cost * 1.01 and (s2_cost - best_cost) > 100:
                    gap_pct = 100.0 * (s2_cost - best_cost) / s2_cost
                    conv_gaps.append((gap_pct, cname, s2_cost, best_en, best_cost))
        conv_gaps.sort(reverse=True)

        # ---------------- SpGEMM ----------------
        print('[3/3] Running SpGEMM fuzz + dispatch audit...', flush=True)
        spg_cases = build_spgemm_cases()
        print(f'      Generated {len(spg_cases)} SpGEMM cases.', flush=True)
        spg_s2_res, spg_r6_res = [], []
        with ThreadPoolExecutor(max_workers=8) as ex:
            s_s2 = [ex.submit(run_sim_pkg, pkgs[('spgemm', 's2')], c[2], c[3], c[4], c[5], c[6], 'spgemm', td, f'sp_s2_{i}') for i, c in enumerate(spg_cases)]
            s_r6 = [ex.submit(run_sim_pkg, pkgs[('spgemm', 'r6')], c[2], c[3], c[4], c[5], c[6], 'spgemm', td, f'sp_r6_{i}') for i, c in enumerate(spg_cases)]
            for c, fut in zip(spg_cases, s_s2):
                spg_s2_res.append((c[0], c[1], *fut.result()))
            for c, fut in zip(spg_cases, s_r6):
                spg_r6_res.append((c[0], c[1], *fut.result()))

        spg_s2_src = open(os.path.join(OUT_DIR, 'spgemm.s'), encoding='utf-8').read()
        spg_eng_pkgs = {}
        for pname, lbl in [('Path1', '.L_path_csc'), ('Path2B', '.L_gust_aos'), ('Path2A', '.L_gust_a2')]:
            patched = ot._patch_spgemm_path(spg_s2_src, lbl)
            sp = os.path.join(td, f'sp_eng_{pname}.s')
            pp = os.path.join(td, f'sp_eng_{pname}.bin')
            open(sp, 'w', encoding='utf-8', newline='\n').write(patched)
            rv_asm.write_bin_pkg(rv_asm.assemble_file(sp), pp)
            spg_eng_pkgs[pname] = pp

        step_sp = max(1, len(spg_cases) // 60)
        spg_audit_subset = list(enumerate(spg_cases))[::step_sp][:60]
        spg_gaps = []
        with ThreadPoolExecutor(max_workers=8) as ex:
            tasks = []
            for idx, c in spg_audit_subset:
                m, k, n, nA, nB = c[1]
                avail_ws = max(8192, 8 * (5 + 3 * (nA + nB))) - 512
                p1_need = ((4 * (k + 1) + 8 * nA + 15) & ~15) + 80
                p2b_need = 8 * (k + nB) + 64
                valid_paths = ['Path2A']
                if k <= 512 and m * n * 4 <= 24576 and p1_need <= avail_ws:
                    valid_paths.append('Path1')
                if p2b_need <= avail_ws:
                    valid_paths.append('Path2B')
                for pn in valid_paths:
                    tasks.append((idx, c[0], pn, ex.submit(run_sim_pkg, spg_eng_pkgs[pn], c[2], c[3], c[4], c[5], c[6], 'spgemm', td, f'sa_{idx}_{pn}')))
            best_by_idx = {}
            for idx, cname, pn, fut in tasks:
                ok, stats, msg, _ = fut.result()
                if ok and stats:
                    cur = best_by_idx.get(idx)
                    if cur is None or stats[3] < cur[1]:
                        best_by_idx[idx] = (pn, stats[3], cname)
            for idx, (best_pn, best_cost, cname) in best_by_idx.items():
                s2_ok = spg_s2_res[idx][2]
                s2_cost = spg_s2_res[idx][3][3] if (s2_ok and spg_s2_res[idx][3]) else None
                if s2_cost and s2_cost > best_cost * 1.01 and (s2_cost - best_cost) > 100:
                    gap_pct = 100.0 * (s2_cost - best_cost) / s2_cost
                    spg_gaps.append((gap_pct, cname, s2_cost, best_pn, best_cost))
        spg_gaps.sort(reverse=True)

    # ---------------- Build Report ----------------
    def summarize_op(title, s2_rows, r6_rows, has_dims=False):
        def unpack(r):
            return (r[0], r[2], r[3], r[4], r[5]) if has_dims else (r[0], r[1], r[2], r[3], r[4])

        s2_u = [unpack(r) for r in s2_rows]
        r6_u = [unpack(r) for r in r6_rows]
        s2_pass = sum(1 for x in s2_u if x[1])
        r6_pass = sum(1 for x in r6_u if x[1])
        s2_fails = [x for x in s2_u if not x[1]]
        r6_fails = [x for x in r6_u if not x[1]]
        s2_worst = max((x[4], x[0], x[3]) for x in s2_u)
        r6_worst = max((x[4], x[0], x[3]) for x in r6_u)

        wins, losses, ties = 0, 0, 0
        s2_costs, r6_costs = [], []
        biggest_r6_wins = []
        for a, b in zip(s2_u, r6_u):
            if a[1] and b[1] and a[2] and b[2]:
                ca, cb = a[2][3], b[2][3]
                s2_costs.append(ca)
                r6_costs.append(cb)
                if ca < cb:
                    wins += 1
                elif cb < ca:
                    losses += 1
                    biggest_r6_wins.append((100.0 * (ca - cb) / ca, a[0], ca, cb))
                else:
                    ties += 1
        biggest_r6_wins.sort(reverse=True)
        gm_s2 = math.exp(sum(math.log(c) for c in s2_costs) / len(s2_costs)) if s2_costs else 0.0
        gm_r6 = math.exp(sum(math.log(c) for c in r6_costs) / len(r6_costs)) if r6_costs else 0.0

        report.append(f'## {title}（共 {len(s2_u)} 例）')
        report.append(f'- **Stage 2 (`out/`)**: {s2_pass}/{len(s2_u)} PASS | 最差精度占用 `{s2_worst[0]:.1f}% tol` (`{s2_worst[1]}`, `{s2_worst[2]}`) | geomean=`{gm_s2:.1f}`')
        report.append(f'- **Round 6 (`bak_r6/`)**: {r6_pass}/{len(r6_u)} PASS | 最差精度占用 `{r6_worst[0]:.1f}% tol` (`{r6_worst[1]}`, `{r6_worst[2]}`) | geomean=`{gm_r6:.1f}`')
        report.append(f'- **头对头对比 (`out/` vs `bak_r6/`)**: Stage2 胜 `{wins}` / R6 胜 `{losses}` / 平 `{ties}`')
        if s2_fails:
            report.append(f'- **[FAIL] Stage 2 失败用例 ({len(s2_fails)})**:')
            for name, _, stats, msg, pct in s2_fails[:15]:
                report.append(f'  - `{name}`: {msg} (cost={stats[3] if stats else None}, {pct:.1f}% tol)')
        if r6_fails:
            report.append(f'- **[FAIL] Round 6 失败用例 ({len(r6_fails)})**:')
            for name, _, stats, msg, pct in r6_fails[:15]:
                report.append(f'  - `{name}`: {msg} (cost={stats[3] if stats else None}, {pct:.1f}% tol)')
        if biggest_r6_wins:
            report.append('- **R6 领先幅度最大的前 5 例**:')
            for pct, name, ca, cb in biggest_r6_wins[:5]:
                report.append(f'  - `{name}`: S2=`{ca}` vs R6=`{cb}` (R6 快 `{pct:.2f}%`)')
        report.append('')

    summarize_op('FWHT', fwht_s2_res, fwht_r6_res, has_dims=False)
    summarize_op('Conv2D', conv_s2_res, conv_r6_res, has_dims=True)
    report.append(f'### Conv2D 分发偏差审计（抽样 {len(conv_audit_subset)} 例，阈值 `> 1%` 且差值 `> 100`）')
    if conv_gaps:
        for pct, name, s2c, en, bc in conv_gaps[:15]:
            report.append(f'- `{name}`: 默认=`{s2c}` vs 最优 `{en}`=`{bc}`（差距 **`{pct:.2f}%`**）')
    else:
        report.append('- 无超过 1% 的分发偏差！')
    report.append('')

    summarize_op('SpGEMM', spg_s2_res, spg_r6_res, has_dims=True)
    report.append(f'### SpGEMM 分发偏差审计（抽样 {len(spg_audit_subset)} 例，阈值 `> 1%` 且差值 `> 100`）')
    if spg_gaps:
        for pct, name, s2c, pn, bc in spg_gaps[:15]:
            report.append(f'- `{name}`: 默认=`{s2c}` vs 最优 `{pn}`=`{bc}`（差距 **`{pct:.2f}%`**）')
    else:
        report.append('- 无超过 1% 的分发偏差！')
    report.append('')
    report.append(f'总耗时: `{time.time() - t0:.1f}s`')

    open(REPORT_PATH, 'w', encoding='utf-8', newline='\n').write('\n'.join(report))
    print('\n'.join(report))
    print(f'\nReport saved to {REPORT_PATH}')


if __name__ == '__main__':
    main()
