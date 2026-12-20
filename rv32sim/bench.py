#!/usr/bin/env python3
"""Local verifier & cost profiler for ScratchV Cup (fwht, conv2d, spgemm)."""
import math
import os
import random
import re
import struct
import subprocess
import sys
import tempfile

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
ROOT_DIR = os.path.dirname(SCRIPT_DIR)
SAMPLES_DIR = os.path.join(ROOT_DIR, 'samples')
SIM_EXE = os.path.join(SCRIPT_DIR, 'sim.exe' if os.name == 'nt' else 'sim')
sys.path.insert(0, SCRIPT_DIR)
import asm as rv_asm

def f32(x):
    return struct.unpack('<f', struct.pack('<f', float(x)))[0]

def ref_fwht(x):
    a = [f32(v) for v in x]
    n = len(a)
    length = 1
    while length < n:
        step = length * 2
        for i in range(0, n, step):
            for j in range(length):
                u = a[i + j]
                v = a[i + j + length]
                a[i + j] = f32(u + v)
                a[i + j + length] = f32(u - v)
        length = step
    return a

def ref_conv2d(batch, H, W, Cin, Cout, K, feat, wt):
    pad = K // 2
    out = [0.0] * (batch * Cout * H * W)
    for b in range(batch):
        for oc in range(Cout):
            for oh in range(H):
                for ow in range(W):
                    acc = 0.0
                    for c in range(Cin):
                        for kh in range(K):
                            ih = oh - pad + kh
                            if 0 <= ih < H:
                                for kw in range(K):
                                    iw = ow - pad + kw
                                    if 0 <= iw < W:
                                        fv = feat[((b * H + ih) * W + iw) * Cin + c]
                                        wv = wt[((oc * Cin + c) * K + kh) * K + kw]
                                        acc = f32(acc + f32(fv * wv))
                    out[((b * Cout + oc) * H + oh) * W + ow] = acc
    return out

def ref_spgemm(M, K, N, rowA, colA, valA, rowB, colB, valB):
    b_rows = [[] for _ in range(K)]
    for r, c, v in zip(rowB, colB, valB):
        b_rows[r].append((c, f32(v)))
    out = [0.0] * (M * N)
    for r, k, av in zip(rowA, colA, valA):
        av = f32(av)
        base = r * N
        for c, bv in b_rows[k]:
            out[base + c] = f32(out[base + c] + f32(av * bv))
    return out

def check_close(got, exp, rtol, atol):
    if len(got) != len(exp):
        return False, f"len mismatch {len(got)} vs {len(exp)}"
    max_err = 0.0
    max_ratio = 0.0
    for i, (g, e) in enumerate(zip(got, exp)):
        if math.isnan(g) or math.isinf(g):
            return False, f"idx {i}: got {g}, exp {e}"
        err = abs(g - e)
        tol = atol + rtol * abs(e)
        if err > max_err:
            max_err = err
        if tol > 0 and err / tol > max_ratio:
            max_ratio = err / tol
        if err > tol:
            return False, f"idx {i}: got {g:.6g}, exp {e:.6g}, err={err:.3e} > tol={tol:.3e}"
    return True, f"max_err={max_err:.2e} ({max_ratio*100:.1f}% tol)"

def make_fwht_cases():
    cases = []
    # Official sample
    in_b = open(os.path.join(SAMPLES_DIR, 'fwht-input.bin'), 'rb').read()
    exp_b = open(os.path.join(SAMPLES_DIR, 'fwht-expected.bin'), 'rb').read()
    exp = list(struct.unpack(f'<{len(exp_b)//4}f', exp_b))
    cases.append(('sample_N4', in_b, exp, 4, max(1024, 8 * 4), 4 * 4))
    rng = random.Random(20261101)
    for n in [4, 8, 16, 32, 64, 128, 256, 512, 1024, 2048]:
        x = [f32(rng.uniform(-1.0, 1.0)) for _ in range(n)]
        in_b = struct.pack(f'<{n}f', *x)
        exp = ref_fwht(x)
        cases.append((f'N={n}', in_b, exp, n, max(1024, 8 * n), 4 * n))
    return cases

def make_conv2d_cases():
    cases = []
    in_b = open(os.path.join(SAMPLES_DIR, 'conv2d-input.bin'), 'rb').read()
    exp_b = open(os.path.join(SAMPLES_DIR, 'conv2d-expected.bin'), 'rb').read()
    b, h, w, ci, co, k = struct.unpack('<6i', in_b[:24])
    tot_el = len(in_b) // 4
    exp = list(struct.unpack(f'<{len(exp_b)//4}f', exp_b))
    cases.append((f'sample_{b}x{h}x{w}x{ci}->{co}_k{k}', in_b, exp, b*h*w*ci,
                  max(8192, 8 * tot_el), 4 * b * co * h * w))
    rng = random.Random(20261102)
    configs = [
        # (batch, H, W, Cin, Cout, K) spanning Stage 1 range:
        # feat in [8, 2048], wt in [72, 12800], out in [16, 1024], K in {3, 5}
        (1, 2, 2, 2, 4, 3),
        (1, 4, 4, 4, 8, 3),
        (1, 5, 5, 3, 6, 3),
        (1, 6, 6, 8, 8, 3),
        (1, 8, 8, 8, 16, 3),
        (1, 7, 7, 16, 16, 3),
        (2, 6, 6, 8, 12, 3),
        (1, 8, 8, 16, 16, 5),
        (1, 4, 4, 32, 16, 5),
        (1, 8, 8, 32, 16, 5),
    ]
    for cfg in configs:
        b, h, w, ci, co, k = cfg
        n_feat = b * h * w * ci
        n_wt = co * ci * k * k
        feat = [f32(rng.uniform(-1.0, 1.0)) for _ in range(n_feat)]
        wt = [f32(rng.uniform(-1.0, 1.0)) for _ in range(n_wt)]
        in_b = struct.pack('<6i', b, h, w, ci, co, k) + struct.pack(f'<{n_feat}f', *feat) + struct.pack(f'<{n_wt}f', *wt)
        exp = ref_conv2d(b, h, w, ci, co, k, feat, wt)
        tot_el = 6 + n_feat + n_wt
        cases.append((f'{b}x{h}x{w}_c{ci}->{co}_k{k}', in_b, exp, n_feat,
                      max(8192, 8 * tot_el), 4 * b * co * h * w))
    return cases

def make_spgemm_cases():
    cases = []
    in_b = open(os.path.join(SAMPLES_DIR, 'spgemm-input.bin'), 'rb').read()
    exp_b = open(os.path.join(SAMPLES_DIR, 'spgemm-expected.bin'), 'rb').read()
    M, K, N, nnzA, nnzB = struct.unpack('<5i', in_b[:20])
    tot_el = len(in_b) // 4
    exp = list(struct.unpack(f'<{len(exp_b)//4}f', exp_b))
    cases.append((f'sample_{M}x{K}x{N}_{nnzA}+{nnzB}', in_b, exp, nnzA + nnzB,
                  max(8192, 8 * tot_el), 4 * M * N))
    rng = random.Random(20261103)
    # Spanning nnzA+nnzB in [8, 2048], output M*N*4 in [24B, 14KB] (M*N <= 3584), 85%-97% zeros
    configs = [
        (4, 4, 4, 5, 5),
        (8, 8, 8, 12, 12),
        (16, 16, 16, 30, 30),
        (24, 24, 24, 60, 60),
        (32, 32, 32, 120, 120),
        (40, 48, 40, 200, 240),
        (48, 64, 48, 350, 350),
        (56, 64, 56, 500, 500),
        (60, 80, 56, 800, 800),
        (64, 96, 56, 1024, 1024),
    ]
    for M, K, N, nnzA, nnzB in configs:
        # Sample unique (r,c) sorted by (r,c) - note problem only guarantees non-decreasing row order!
        # Let's test non-decreasing row order (unsorted cols within row on some cases!)
        def gen_coo(R, C, nnz, shuffle_within_row=True):
            pairs = set()
            while len(pairs) < nnz:
                pairs.add((rng.randrange(R), rng.randrange(C)))
            by_row = [[] for _ in range(R)]
            for r, c in pairs:
                by_row[r].append(c)
            rows, cols, vals = [], [], []
            for r in range(R):
                cs = by_row[r]
                if shuffle_within_row:
                    rng.shuffle(cs)
                else:
                    cs.sort()
                for c in cs:
                    rows.append(r)
                    cols.append(c)
                    vals.append(f32(rng.uniform(-1.0, 1.0)))
            return rows, cols, vals
        rA, cA, vA = gen_coo(M, K, nnzA, True)
        rB, cB, vB = gen_coo(K, N, nnzB, True)
        in_b = (struct.pack('<5i', M, K, N, nnzA, nnzB)
                + struct.pack(f'<{nnzA}i', *rA) + struct.pack(f'<{nnzA}i', *cA) + struct.pack(f'<{nnzA}f', *vA)
                + struct.pack(f'<{nnzB}i', *rB) + struct.pack(f'<{nnzB}i', *cB) + struct.pack(f'<{nnzB}f', *vB))
        exp = ref_spgemm(M, K, N, rA, cA, vA, rB, cB, vB)
        tot_el = 5 + 3 * (nnzA + nnzB)
        cases.append((f'{M}x{K}x{N}_{nnzA}+{nnzB}', in_b, exp, nnzA + nnzB,
                      max(8192, 8 * tot_el), 4 * M * N))
    return cases

def run_bench(prob, asm_path):
    pkg = rv_asm.assemble_file(asm_path)
    print(f"=== {prob}: {os.path.basename(asm_path)} ({pkg['num_insts_static']} static insts, {len(pkg['text'])}B text, {len(pkg['data'])}B data) ===")
    if prob == 'fwht':
        cases = make_fwht_cases()
        rtol, atol = 1e-4, 1e-3
    elif prob == 'conv2d':
        cases = make_conv2d_cases()
        rtol, atol = 1e-4, 1e-4
    elif prob == 'spgemm':
        cases = make_spgemm_cases()
        rtol, atol = 1e-4, 1e-4
    else:
        raise ValueError(prob)

    with tempfile.TemporaryDirectory() as td:
        pkg_path = os.path.join(td, 'prog.bin')
        rv_asm.write_bin_pkg(pkg, pkg_path)
        all_ok = True
        total_cost = 0
        costs = []
        for name, in_b, exp, scale_a2, ws_sz, out_sz in cases:
            in_p = os.path.join(td, 'in.bin')
            out_p = os.path.join(td, 'out.bin')
            open(in_p, 'wb').write(in_b)
            res = subprocess.run([SIM_EXE, pkg_path, in_p, out_p, str(scale_a2), str(ws_sz), str(out_sz)],
                                 capture_output=True, text=True)
            if res.returncode != 0:
                print(f"  [FAIL] {name:24s} rc={res.returncode} {res.stderr.strip()}")
                all_ok = False
                continue
            m = re.search(r'insts=(\d+) icache_miss=(\d+) dcache_miss=(\d+) cost=(\d+)', res.stdout)
            insts, im, dm, cost = map(int, m.groups())
            got_b = open(out_p, 'rb').read()
            got = list(struct.unpack(f'<{len(got_b)//4}f', got_b))
            ok, msg = check_close(got, exp, rtol, atol)
            status = 'PASS' if ok else 'FAIL'
            if not ok:
                all_ok = False
            print(f"  [{status}] {name:24s} insts={insts:9d} I$m={im:4d} D$m={dm:5d} cost={cost:9d}  {msg}")
            if not name.startswith('sample'):
                total_cost += cost
                costs.append(cost)
        if costs:
            gmean = math.exp(sum(math.log(c) for c in costs) / len(costs))
            print(f"Summary: {'ALL PASS' if all_ok else 'FAILED'} | total_cost={total_cost} | geomean={gmean:.1f}")
        return all_ok

if __name__ == '__main__':
    if len(sys.argv) != 3:
        print("Usage: bench.py <fwht|conv2d|spgemm> <file.s>")
        sys.exit(1)
    ok = run_bench(sys.argv[1], sys.argv[2])
    sys.exit(0 if ok else 1)
