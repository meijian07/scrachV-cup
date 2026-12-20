import os, sys, struct, random, subprocess, tempfile, re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'rv32sim'))
import bench, asm as rv_asm

pkg = rv_asm.assemble_file(os.path.join(ROOT, 'out', 'spgemm.s'))
rng = random.Random(2026777)

def gen_case(M, K, N, nnzA, nnzB, dup=False):
    def mk(R, C, nnz):
        rows, cols, vals = [], [], []
        by_r = [[] for _ in range(R)]
        if dup:
            for _ in range(nnz):
                by_r[rng.randrange(R)].append(rng.randrange(C))
        else:
            pairs = set()
            while len(pairs) < min(nnz, R*C):
                pairs.add((rng.randrange(R), rng.randrange(C)))
            for r, c in pairs:
                by_r[r].append(c)
        for r in range(R):
            rng.shuffle(by_r[r])
            for c in by_r[r]:
                rows.append(r); cols.append(c); vals.append(bench.f32(rng.uniform(-1.0, 1.0)))
        return rows, cols, vals
    rA, cA, vA = mk(M, K, nnzA)
    rB, cB, vB = mk(K, N, nnzB)
    nnzA, nnzB = len(rA), len(rB)
    in_b = (struct.pack('<5i', M, K, N, nnzA, nnzB)
            + struct.pack(f'<{nnzA}i', *rA) + struct.pack(f'<{nnzA}i', *cA) + struct.pack(f'<{nnzA}f', *vA)
            + struct.pack(f'<{nnzB}i', *rB) + struct.pack(f'<{nnzB}i', *cB) + struct.pack(f'<{nnzB}f', *vB))
    exp = bench.ref_spgemm(M, K, N, rA, cA, vA, rB, cB, vB)
    ws = max(8192, 8 * (5 + 3 * (nnzA + nnzB)))
    return in_b, exp, nnzA + nnzB, ws, 4 * M * N

configs = [
    ("empty_A", 8, 8, 8, 0, 10, False),
    ("empty_B", 8, 8, 8, 10, 0, False),
    ("1x1x1", 1, 1, 1, 1, 1, False),
    ("N1_dup", 12, 8, 1, 20, 10, True),
    ("N1_big", 64, 64, 1, 300, 50, False),
    ("gust_longrow_gt12", 16, 8, 32, 20, 160, False),
    ("gust_exact12", 8, 4, 24, 10, 48, False),
    ("csc_longcol_gt16", 40, 12, 24, 240, 100, False),
    ("csc_multiblk_40KB", 128, 32, 80, 900, 500, False),
    ("csc_dense_32x32", 32, 32, 32, 600, 600, False),
    ("gust_bigK_300", 32, 300, 32, 200, 200, False),
    ("tiny_dup", 4, 3, 3, 8, 5, True),
]
with tempfile.TemporaryDirectory() as td:
    pkg_path = os.path.join(td, 'prog.bin')
    rv_asm.write_bin_pkg(pkg, pkg_path)
    for name, M, K, N, nA, nB, dup in configs:
        in_b, exp, a2, ws, out_sz = gen_case(M, K, N, nA, nB, dup)
        in_p, out_p = os.path.join(td, 'in.bin'), os.path.join(td, 'out.bin')
        open(in_p, 'wb').write(in_b)
        res = subprocess.run([bench.SIM_EXE, pkg_path, in_p, out_p, str(a2), str(ws), str(out_sz)],
                             capture_output=True, text=True)
        if res.returncode != 0:
            print(f"[CRASH] {name}: {res.stderr.strip()}")
            sys.exit(1)
        m = re.search(r'insts=(\d+) icache_miss=(\d+) dcache_miss=(\d+) cost=(\d+)', res.stdout)
        insts, im, dm, cost = map(int, m.groups())
        got_b = open(out_p, 'rb').read()
        got = list(struct.unpack(f'<{len(got_b)//4}f', got_b))
        ok, msg = bench.check_close(got, exp, 1e-4, 1e-4)
        print(f"[{'PASS' if ok else 'FAIL'}] {name:20s}: insts={insts:7d} I$m={im:3d} D$m={dm:4d} cost={cost:7d} {msg}")
        if not ok:
            sys.exit(1)
print("ALL 12 SPGEMM EDGE CASES PASSED!")
