import os, sys, struct, random, subprocess, tempfile, re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'rv32sim'))
import bench, asm as rv_asm

pkg = rv_asm.assemble_file(os.path.join(ROOT, 'out', 'conv2d.s'))
cases = [
    (1,1,1,1,1,3), (1,2,2,1,3,3), (1,2,2,2,5,5), (2,2,1,3,7,3),
    (1,3,5,1,5,3), (1,4,4,2,3,5), (1,3,3,2,3,5), (2,5,7,6,9,5),
    (2,7,9,5,7,3), (1,9,7,7,5,5), (1,11,11,4,5,3), (1,14,14,3,5,5),
    (1,17,17,2,4,3), (1,8,8,1,1,5), (3,6,6,5,7,3), (1,10,10,4,8,5),
]
rng = random.Random(2026999)
with tempfile.TemporaryDirectory() as td:
    pkg_path = os.path.join(td, 'prog.bin')
    rv_asm.write_bin_pkg(pkg, pkg_path)
    for idx, (B,H,W,Ci,Co,K) in enumerate(cases):
        feat = [bench.f32(rng.uniform(-1.0, 1.0)) for _ in range(B*H*W*Ci)]
        wt = [bench.f32(rng.uniform(-1.0, 1.0)) for _ in range(Co*Ci*K*K)]
        in_b = struct.pack('<6i', B, H, W, Ci, Co, K) + struct.pack(f'<{len(feat)}f', *feat) + struct.pack(f'<{len(wt)}f', *wt)
        exp = bench.ref_conv2d(B, H, W, Ci, Co, K, feat, wt)
        ws = max(8192, 8 * (6 + len(feat) + len(wt)))
        out_sz = 4 * B * Co * H * W
        in_p, out_p = os.path.join(td, 'in.bin'), os.path.join(td, 'out.bin')
        open(in_p, 'wb').write(in_b)
        res = subprocess.run([bench.SIM_EXE, pkg_path, in_p, out_p, str(B*H*W*Ci), str(ws), str(out_sz)],
                             capture_output=True, text=True)
        if res.returncode != 0:
            print(f"[CRASH] {B}x{H}x{W} c{Ci}->{Co} k{K}: {res.stderr.strip()}")
            sys.exit(1)
        m = re.search(r'insts=(\d+) icache_miss=(\d+) dcache_miss=(\d+) cost=(\d+)', res.stdout)
        insts, im, dm, cost = map(int, m.groups())
        got_b = open(out_p, 'rb').read()
        got = list(struct.unpack(f'<{len(got_b)//4}f', got_b))
        ok, msg = bench.check_close(got, exp, 1e-4, 1e-4)
        print(f"[{'PASS' if ok else 'FAIL'}] {B}x{H}x{W} c{Ci}->{Co} k{K}: cost={cost:7d} I$m={im:3d} D$m={dm:4d} {msg}")
        if not ok:
            sys.exit(1)
print('ALL 16 EDGE CASES PASSED!')
