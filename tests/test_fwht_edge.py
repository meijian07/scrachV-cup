import os, re, struct, subprocess, sys, tempfile, random

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'rv32sim'))
import asm as rv_asm
import bench

asm_path = os.path.join(ROOT, 'out', 'fwht.s')
pkg = rv_asm.assemble_file(asm_path)
rng = random.Random(20261218)

with tempfile.TemporaryDirectory() as td:
    pp = os.path.join(td, 'p.bin')
    rv_asm.write_bin_pkg(pkg, pp)
    all_ok = True
    for n in [1, 2, 131072]:
        x = [bench.f32(rng.uniform(-1.0, 1.0)) for _ in range(n)]
        in_b = struct.pack(f'<{n}f', *x)
        exp = bench.ref_fwht(x)
        ip, op = os.path.join(td, 'i.bin'), os.path.join(td, 'o.bin')
        open(ip, 'wb').write(in_b)
        ws = max(1024, 8 * n)
        r = subprocess.run([bench.SIM_EXE, pp, ip, op, str(n), str(ws), str(4 * n)], capture_output=True, text=True)
        if r.returncode != 0:
            print(f"[FAIL] N={n}: rc={r.returncode} {r.stderr}")
            all_ok = False
            continue
        m = re.search(r'insts=(\d+) icache_miss=(\d+) dcache_miss=(\d+) cost=(\d+)', r.stdout)
        insts, im, dm, cost = map(int, m.groups())
        got = list(struct.unpack(f'<{n}f', open(op, 'rb').read()))
        ok, msg = bench.check_close(got, exp, 1e-4, 1e-3)
        all_ok &= ok
        print(f"[{'PASS' if ok else 'FAIL'}] N={n:<6d} insts={insts:9d} I$m={im:3d} D$m={dm:6d} cost={cost:9d}  {msg}")
    sys.exit(0 if all_ok else 1)
