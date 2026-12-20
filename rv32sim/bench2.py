#!/usr/bin/env python3
"""Stage 2 (final) local verifier: shapes drawn from the official Stage 2 ranges.

FWHT   : N in [4, 65536] (all 15 powers of 2)
conv2d : feat B*H*W*Cin in [192, 2048], wt Cout*Cin*K*K in [72, 400], out B*Cout*H*W in [128, 2048]
spgemm : nnzA+nnzB in [256, 4096], M*N in [768, 4096], 85%-97% zeros, N in {8,16,24,32,64}
Workspace = max(1024, 8N) (FWHT) / max(8192, 8*input_elems) (conv2d, spgemm).
Usage: bench2.py <fwht|conv2d|spgemm> <file.s> [filter_substring]
"""
import math, os, random, re, struct, subprocess, sys, tempfile

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, SCRIPT_DIR)
import asm as rv_asm
from bench import f32, ref_fwht, ref_conv2d, ref_spgemm, check_close, SIM_EXE

FWHT_SIZES = [1 << k for k in range(2, 17)]

CONV_CFGS = [
    # (B, H, W, Cin, Cout, K)
    (1, 8, 8, 4, 4, 3),
    (1, 8, 6, 4, 6, 3),
    (1, 16, 16, 2, 4, 3),
    (1, 16, 16, 4, 4, 3),
    (1, 16, 16, 8, 4, 3),
    (1, 16, 16, 4, 8, 3),
    (2, 8, 8, 8, 4, 3),
    (1, 12, 12, 6, 6, 3),
    (1, 16, 16, 2, 8, 3),
    (1, 8, 8, 16, 2, 3),
    (4, 8, 8, 2, 4, 3),
    (1, 24, 24, 3, 3, 3),
    (1, 14, 14, 2, 5, 3),
    (3, 8, 8, 4, 4, 3),
    (1, 16, 16, 4, 4, 5),
    (1, 16, 16, 1, 4, 5),
    (1, 32, 16, 1, 3, 5),
    (2, 16, 16, 2, 2, 5),
    (1, 8, 8, 8, 2, 5),
    (1, 10, 10, 3, 4, 5),
]

SPG_CFGS = [
    # (M, K, N, densA, densB, sorted_cols)
    (96, 64, 8, 0.10, 0.10, True),
    (128, 128, 32, 0.05, 0.10, True),
    (128, 256, 32, 0.08, 0.15, True),
    (64, 64, 16, 0.10, 0.12, False),
    (48, 96, 16, 0.06, 0.08, True),
    (256, 64, 16, 0.05, 0.10, True),
    (32, 128, 32, 0.15, 0.15, True),
    (128, 32, 24, 0.12, 0.12, False),
    (64, 256, 64, 0.10, 0.12, True),
    (170, 128, 24, 0.08, 0.10, True),
    (512, 32, 8, 0.05, 0.15, True),
    (96, 48, 32, 0.15, 0.15, True),
    (64, 128, 48, 0.03, 0.03, True),
]


def make_cases(prob):
    cases = []
    if prob == 'fwht':
        rng = random.Random(20261201)
        for n in FWHT_SIZES:
            x = [f32(rng.uniform(-1.0, 1.0)) for _ in range(n)]
            cases.append((f'N={n}', struct.pack(f'<{n}f', *x), ref_fwht(x), n, max(1024, 8 * n), 4 * n))
    elif prob == 'conv2d':
        rng = random.Random(20261202)
        for b, h, w, ci, co, k in CONV_CFGS:
            nf, nw, no = b * h * w * ci, co * ci * k * k, b * co * h * w
            assert 192 <= nf <= 2048 and 72 <= nw <= 400 and 128 <= no <= 2048, (b, h, w, ci, co, k)
            feat = [f32(rng.uniform(-1, 1)) for _ in range(nf)]
            wt = [f32(rng.uniform(-1, 1)) for _ in range(nw)]
            in_b = struct.pack('<6i', b, h, w, ci, co, k) + struct.pack(f'<{nf}f', *feat) + struct.pack(f'<{nw}f', *wt)
            cases.append((f'{b}x{h}x{w}_c{ci}->{co}_k{k}', in_b, ref_conv2d(b, h, w, ci, co, k, feat, wt),
                          nf, max(8192, 8 * (6 + nf + nw)), 4 * no))
    elif prob == 'spgemm':
        rng = random.Random(20261203)

        def gen(R, C, dens, sort_cols):
            nnz = max(1, int(round(R * C * dens)))
            pairs = set()
            while len(pairs) < nnz:
                pairs.add((rng.randrange(R), rng.randrange(C)))
            by_row = [[] for _ in range(R)]
            for r, c in pairs:
                by_row[r].append(c)
            rows, cols, vals = [], [], []
            for r in range(R):
                cs = by_row[r]
                if sort_cols:
                    cs.sort()
                else:
                    rng.shuffle(cs)
                for c in cs:
                    rows.append(r); cols.append(c); vals.append(f32(rng.uniform(-1, 1)))
            return rows, cols, vals

        for M, K, N, dA, dB, srt in SPG_CFGS:
            rA, cA, vA = gen(M, K, dA, srt)
            rB, cB, vB = gen(K, N, dB, srt)
            nA, nB = len(rA), len(rB)
            assert 256 <= nA + nB <= 4096 and 768 <= M * N <= 4096, (M, K, N, nA, nB)
            in_b = (struct.pack('<5i', M, K, N, nA, nB)
                    + struct.pack(f'<{nA}i', *rA) + struct.pack(f'<{nA}i', *cA) + struct.pack(f'<{nA}f', *vA)
                    + struct.pack(f'<{nB}i', *rB) + struct.pack(f'<{nB}i', *cB) + struct.pack(f'<{nB}f', *vB))
            cases.append((f'{M}x{K}x{N}_{nA}+{nB}', in_b, ref_spgemm(M, K, N, rA, cA, vA, rB, cB, vB),
                          nA + nB, max(8192, 8 * (5 + 3 * (nA + nB))), 4 * M * N))
    return cases


TOL = {'fwht': (1e-4, 1e-3), 'conv2d': (1e-4, 1e-4), 'spgemm': (1e-4, 1e-4)}


def run(prob, asm_path, filt=None, quiet=False):
    pkg = rv_asm.assemble_file(asm_path)
    if not quiet:
        print(f"=== [Stage2] {prob}: {os.path.basename(asm_path)} ({pkg['num_insts_static']} static insts) ===")
    rtol, atol = TOL[prob]
    results = {}
    all_ok = True
    with tempfile.TemporaryDirectory() as td:
        pp = os.path.join(td, 'p.bin')
        rv_asm.write_bin_pkg(pkg, pp)
        for name, in_b, exp, a2, ws, osz in make_cases(prob):
            if filt and filt not in name:
                continue
            ip, op = os.path.join(td, 'i.bin'), os.path.join(td, 'o.bin')
            open(ip, 'wb').write(in_b)
            r = subprocess.run([SIM_EXE, pp, ip, op, str(a2), str(ws), str(osz)], capture_output=True, text=True)
            if r.returncode != 0:
                print(f"  [FAIL] {name:24s} rc={r.returncode} {r.stderr.strip()}")
                all_ok = False
                results[name] = None
                continue
            m = re.search(r'insts=(\d+) icache_miss=(\d+) dcache_miss=(\d+) cost=(\d+)', r.stdout)
            insts, im, dm, cost = map(int, m.groups())
            got = list(struct.unpack(f'<{osz//4}f', open(op, 'rb').read()))
            ok, msg = check_close(got, exp, rtol, atol)
            all_ok &= ok
            results[name] = cost if ok else None
            if not quiet:
                print(f"  [{'PASS' if ok else 'FAIL'}] {name:24s} insts={insts:9d} I$m={im:4d} D$m={dm:5d} cost={cost:9d}  {msg}")
    costs = [c for c in results.values() if c]
    if costs and not quiet:
        g = math.exp(sum(math.log(c) for c in costs) / len(costs))
        print(f"Summary: {'ALL PASS' if all_ok else 'FAILED'} | total={sum(costs)} | geomean={g:.1f}")
    return all_ok, results


if __name__ == '__main__':
    ok, _ = run(sys.argv[1], sys.argv[2], sys.argv[3] if len(sys.argv) > 3 else None)
    sys.exit(0 if ok else 1)
