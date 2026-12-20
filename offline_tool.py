#!/usr/bin/env python3
"""ScratchV杯 线下免编程调试工具 (支持直接测 .bin、输入维度、自动引擎择优与合规体检)."""
import os
import random
import re
import shutil
import struct
import subprocess
import sys
import tempfile

ROOT = os.path.dirname(os.path.abspath(__file__))
SIM_DIR = os.path.join(ROOT, 'rv32sim')
OUT_DIR = os.path.join(ROOT, 'out')
BAK_OUT_DIR = os.path.join(ROOT, 'bak_r6', 'out')
SRC_DIR = os.path.join(ROOT, 'src')

sys.path.insert(0, SIM_DIR)
import asm as rv_asm
from bench import check_close, f32, ref_conv2d, ref_fwht, ref_spgemm
import bench2

TOL = {'fwht': (1e-4, 1e-3), 'conv2d': (1e-4, 1e-4), 'spgemm': (1e-4, 1e-4)}
PROBS = ('fwht', 'conv2d', 'spgemm')

FORBIDDEN_DIR = re.compile(
    r'^\s*\.(?:option\s+rvc|2byte|balign|p2align|incbin|include|data|rodata|bss|'
    r'word|half|byte|float|double|ascii|asciz|string)\b'
)
FORBIDDEN_INST = re.compile(r'^\s*(?:c\.[a-z0-9_.]+|fld|fsd|f[a-z0-9_.]+\.d)\b')
LBL_RE = re.compile(r'^([A-Za-z_.$][A-Za-z0-9_.$]*):')


def find_sim_exe():
    exe_name = 'sim.exe' if os.name == 'nt' else 'sim'
    p = os.path.join(SIM_DIR, exe_name)
    if os.path.isfile(p):
        return p
    alt = os.path.join(SIM_DIR, 'sim.exe' if os.name != 'nt' else 'sim')
    if os.path.isfile(alt) and os.name != 'nt':
        pass
    print(f"[错误] 找不到仿真器 {p}")
    print("如果在 Linux/macOS 赛场机上使用，请先执行一条命令编译仿真器:")
    print(f"  gcc -O2 \"{os.path.join(SIM_DIR, 'sim.c')}\" -lm -o \"{p}\"")
    sys.exit(2)


def clean_path(raw):
    s = raw.strip()
    if len(s) >= 2 and ((s[0] == '"' and s[-1] == '"') or (s[0] == "'" and s[-1] == "'")):
        s = s[1:-1].strip()
    if not s:
        return s
    if os.path.exists(s):
        return os.path.abspath(s)
    # Relative to ROOT
    rel_cand = os.path.join(ROOT, s.replace('\\', '/'))
    if os.path.exists(rel_cand):
        return os.path.abspath(rel_cand)
    # Map pasted Windows (C:\...\scratchv-cup\...) or WSL (/mnt/c/.../scratchv-cup/...) paths inside Docker
    norm = s.replace('\\', '/')
    m = re.search(r'(?i)(?:^|/)scratchv-cup/(.+)$', norm)
    if m:
        mapped = os.path.join(ROOT, *m.group(1).split('/'))
        if os.path.exists(mapped):
            return os.path.abspath(mapped)
    # Check data/<basename> and ROOT/<basename>
    base = norm.rsplit('/', 1)[-1]
    for cand in (os.path.join(ROOT, 'data', base), os.path.join(ROOT, base)):
        if base and os.path.exists(cand):
            return os.path.abspath(cand)
    return s


def _missing_file_hint(path):
    print(f"[错误] 找不到文件: {path}")
    print("  [提示] 若在 Docker 容器内运行，容器只能访问 scratchv-cup/ 文件夹内的文件。")
    print("         请先把 .bin 文件放进 scratchv-cup/data/ 目录，再直接输入文件名或 data/文件名。")


def audit_one(path):
    if not os.path.isfile(path):
        print(f"[FAIL] 找不到文件: {path}")
        return False
    sz = os.path.getsize(path)
    raw_lines = open(path, 'r', encoding='utf-8').read().splitlines()
    has_norvc = any(re.match(r'^\s*\.option\s+norvc\b', l) for l in raw_lines)
    has_globl = any(re.match(r'^\s*\.globl\s+cnn_entry\b', l) for l in raw_lines)
    has_ret = any(re.match(r'^\s*ret\b', l) for l in raw_lines)

    seen_lbls = set()
    dup_lbls = []
    bad_dirs = []
    bad_insts = []
    for ln, raw in enumerate(raw_lines, 1):
        s = raw.split('#', 1)[0].strip()
        if not s:
            continue
        while True:
            m = LBL_RE.match(s)
            if not m:
                break
            lbl = m.group(1)
            if lbl in seen_lbls:
                dup_lbls.append((ln, lbl))
            seen_lbls.add(lbl)
            s = s[m.end():].strip()
        if not s:
            continue
        if FORBIDDEN_DIR.match(s):
            bad_dirs.append((ln, s))
        if FORBIDDEN_INST.match(s):
            bad_insts.append((ln, s))

    asm_err = None
    n_insts = 0
    text_sz = 0
    data_sz = 0
    try:
        pkg = rv_asm.assemble_file(path)
        n_insts = pkg['num_insts_static']
        text_sz = len(pkg['text'])
        data_sz = len(pkg['data'])
    except Exception as e:
        asm_err = str(e)

    ok = (
        sz <= 262144
        and has_norvc
        and has_globl
        and has_ret
        and not dup_lbls
        and not bad_dirs
        and not bad_insts
        and asm_err is None
        and data_sz == 0
    )
    headroom = 262144 - sz
    status = 'PASS' if ok else 'FAIL'
    rel = os.path.relpath(path, ROOT)
    print(
        f"[{status}] {rel:16s} 大小={sz:6d}B (余量 {headroom:+d}B) | "
        f"{n_insts:5d} insts ({text_sz}B text, {data_sz}B data)"
    )
    if not ok:
        print(f"       norvc={has_norvc}, globl={has_globl}, ret={has_ret}")
        if sz > 262144:
            print(f"       [超限] 超过 262,144B 限制 {-headroom} 字节!")
        if dup_lbls:
            print(f"       [重名标签] {dup_lbls[:5]}")
        if bad_dirs:
            print(f"       [禁用伪指令] {bad_dirs[:5]}")
        if bad_insts:
            print(f"       [禁用指令] {bad_insts[:5]}")
        if asm_err:
            print(f"       [汇编错误] {asm_err}")
    return ok


def cmd_audit(args):
    targets = [clean_path(a) for a in args] if args else [os.path.join(OUT_DIR, f'{p}.s') for p in PROBS]
    all_ok = True
    for t in targets:
        all_ok &= audit_one(t)
    print("结论:", "全部合规，可直接提交！" if all_ok else "存在不合规项，请先修复！")
    return 0 if all_ok else 1


def detect_prob_from_bin(data):
    n_bytes = len(data)
    if n_bytes >= 24 and n_bytes % 4 == 0:
        b, h, w, ci, co, k = struct.unpack_from('<6i', data, 0)
        if all(1 <= v <= 4096 for v in (b, h, w, ci, co)) and k in (1, 3, 5, 7):
            expected_bytes = 24 + 4 * (b * h * w * ci + co * ci * k * k)
            if expected_bytes == n_bytes:
                return 'conv2d'
    if n_bytes >= 20 and n_bytes % 4 == 0:
        m, k, n, nnza, nnzb = struct.unpack_from('<5i', data, 0)
        if all(1 <= v <= 65536 for v in (m, k, n)) and nnza >= 0 and nnzb >= 0:
            if 20 + 12 * (nnza + nnzb) == n_bytes:
                return 'spgemm'
    if n_bytes >= 4 and n_bytes % 4 == 0:
        elems = n_bytes // 4
        if elems & (elems - 1) == 0:
            return 'fwht'
    raise ValueError(f"无法从文件大小 ({n_bytes}B) 自动识别题型，请显式指定 fwht / conv2d / spgemm")


def parse_bin_case(prob, in_b, exp_b=None):
    if prob == 'fwht':
        n = len(in_b) // 4
        assert len(in_b) == 4 * n and n >= 1
        x = list(struct.unpack(f'<{n}f', in_b))
        exp = list(struct.unpack(f'<{len(exp_b)//4}f', exp_b)) if exp_b is not None else ref_fwht(x)
        ws = max(1024, 8 * n)
        info = f"FWHT: N={n} | in/out={4*n}B | WS={ws}B"
        return f"bin_fwht_N{n}", in_b, exp, n, ws, 4 * n, info

    if prob == 'conv2d':
        b, h, w, ci, co, k = struct.unpack_from('<6i', in_b, 0)
        nf = b * h * w * ci
        nw = co * ci * k * k
        assert len(in_b) == 24 + 4 * (nf + nw), f"Conv2D 文件长度异常: {len(in_b)} vs {24+4*(nf+nw)}"
        feat = list(struct.unpack_from(f'<{nf}f', in_b, 24))
        wt = list(struct.unpack_from(f'<{nw}f', in_b, 24 + 4 * nf))
        no = b * co * h * w
        exp = list(struct.unpack(f'<{len(exp_b)//4}f', exp_b)) if exp_b is not None else ref_conv2d(b, h, w, ci, co, k, feat, wt)
        ws = max(8192, 8 * (6 + nf + nw))
        info = (
            f"Conv2D: B={b}, H={h}, W={w}, Cin={ci}, Cout={co}, K={k} | "
            f"Cin*Cout={ci*co}, feat={nf} ({4*nf}B), wt={nw} ({4*nw}B), out={no} ({4*no}B) | WS={ws}B"
        )
        return f"{b}x{h}x{w}_c{ci}->{co}_k{k}", in_b, exp, nf, ws, 4 * no, info

    if prob == 'spgemm':
        m, k, n, nnza, nnzb = struct.unpack_from('<5i', in_b, 0)
        assert len(in_b) == 20 + 12 * (nnza + nnzb), f"SpGEMM 文件长度异常: {len(in_b)} vs {20+12*(nnza+nnzb)}"
        off = 20
        rA = list(struct.unpack_from(f'<{nnza}i', in_b, off)); off += 4 * nnza
        cA = list(struct.unpack_from(f'<{nnza}i', in_b, off)); off += 4 * nnza
        vA = list(struct.unpack_from(f'<{nnza}f', in_b, off)); off += 4 * nnza
        rB = list(struct.unpack_from(f'<{nnzb}i', in_b, off)); off += 4 * nnzb
        cB = list(struct.unpack_from(f'<{nnzb}i', in_b, off)); off += 4 * nnzb
        vB = list(struct.unpack_from(f'<{nnzb}f', in_b, off))
        exp = list(struct.unpack(f'<{len(exp_b)//4}f', exp_b)) if exp_b is not None else ref_spgemm(m, k, n, rA, cA, vA, rB, cB, vB)
        ws = max(8192, 8 * (5 + 3 * (nnza + nnzb)))
        dA = (100.0 * nnza / (m * k)) if m * k else 0.0
        dB = (100.0 * nnzb / (k * n)) if k * n else 0.0
        info = (
            f"SpGEMM: M={m}, K={k}, N={n}, nnzA={nnza} ({dA:.1f}%), nnzB={nnzb} ({dB:.1f}%), "
            f"nnzSum={nnza+nnzb}, M*N={m*n} (out={4*m*n}B) | WS={ws}B"
        )
        return f"{m}x{k}x{n}_{nnza}+{nnzb}", in_b, exp, nnza + nnzb, ws, 4 * m * n, info

    raise ValueError(f"未知题型: {prob}")


def make_shape_case(prob, dims):
    if prob == 'fwht':
        if len(dims) != 1:
            raise ValueError("fwht 需要 1 个参数: N (2的幂)")
        n = int(dims[0])
        rng = random.Random(20261220)
        x = [f32(rng.uniform(-1.0, 1.0)) for _ in range(n)]
        in_b = struct.pack(f'<{n}f', *x)
        return parse_bin_case('fwht', in_b)

    if prob == 'conv2d':
        if len(dims) != 6:
            raise ValueError("conv2d 需要 6 个参数: B H W Cin Cout K")
        b, h, w, ci, co, k = map(int, dims)
        nf, nw = b * h * w * ci, co * ci * k * k
        rng = random.Random(20261220)
        feat = [f32(rng.uniform(-1.0, 1.0)) for _ in range(nf)]
        wt = [f32(rng.uniform(-1.0, 1.0)) for _ in range(nw)]
        in_b = struct.pack('<6i', b, h, w, ci, co, k) + struct.pack(f'<{nf}f', *feat) + struct.pack(f'<{nw}f', *wt)
        return parse_bin_case('conv2d', in_b)

    if prob == 'spgemm':
        if len(dims) != 5:
            raise ValueError("spgemm 需要 5 个参数: M K N nnzA(或密度<1) nnzB(或密度<1)")
        m, k, n = int(dims[0]), int(dims[1]), int(dims[2])
        a_arg, b_arg = float(dims[3]), float(dims[4])
        nnza = int(round(m * k * a_arg)) if 0 < a_arg < 1.0 else int(a_arg)
        nnzb = int(round(k * n * b_arg)) if 0 < b_arg < 1.0 else int(b_arg)
        rng = random.Random(20261220)

        def gen(rows_n, cols_n, nnz):
            nnz = min(nnz, rows_n * cols_n)
            pairs = set()
            while len(pairs) < nnz:
                pairs.add((rng.randrange(rows_n), rng.randrange(cols_n)))
            by_r = [[] for _ in range(rows_n)]
            for r, c in pairs:
                by_r[r].append(c)
            rr, cc, vv = [], [], []
            for r in range(rows_n):
                cs = sorted(by_r[r])
                for c in cs:
                    rr.append(r); cc.append(c); vv.append(f32(rng.uniform(-1.0, 1.0)))
            return rr, cc, vv

        rA, cA, vA = gen(m, k, nnza)
        rB, cB, vB = gen(k, n, nnzb)
        nA, nB = len(rA), len(rB)
        in_b = (
            struct.pack('<5i', m, k, n, nA, nB)
            + struct.pack(f'<{nA}i', *rA) + struct.pack(f'<{nA}i', *cA) + struct.pack(f'<{nA}f', *vA)
            + struct.pack(f'<{nB}i', *rB) + struct.pack(f'<{nB}i', *cB) + struct.pack(f'<{nB}f', *vB)
        )
        return parse_bin_case('spgemm', in_b)

    raise ValueError(f"未知题型: {prob}")


def sim_single(sim_exe, asm_text_or_path, is_path, prob, in_b, exp, a2, ws, out_sz, td):
    rtol, atol = TOL[prob]
    if is_path:
        pkg = rv_asm.assemble_file(asm_text_or_path)
    else:
        asm_p = os.path.join(td, 'cand.s')
        open(asm_p, 'w', encoding='utf-8', newline='\n').write(asm_text_or_path)
        pkg = rv_asm.assemble_file(asm_p)
    pkg_p = os.path.join(td, 'prog.bin')
    in_p = os.path.join(td, 'in.bin')
    out_p = os.path.join(td, 'out.bin')
    rv_asm.write_bin_pkg(pkg, pkg_p)
    open(in_p, 'wb').write(in_b)
    r = subprocess.run([sim_exe, pkg_p, in_p, out_p, str(a2), str(ws), str(out_sz)], capture_output=True, text=True)
    if r.returncode != 0:
        return False, None, f"sim rc={r.returncode} {r.stderr.strip()}"
    m = re.search(r'insts=(\d+) icache_miss=(\d+) dcache_miss=(\d+) cost=(\d+)', r.stdout)
    if not m:
        return False, None, f"无法解析 sim 输出: {r.stdout.strip()}"
    insts, im, dm, cost = map(int, m.groups())
    got_b = open(out_p, 'rb').read()
    got = list(struct.unpack(f'<{len(got_b)//4}f', got_b))
    ok, msg = check_close(got, exp, rtol, atol)
    return ok, (insts, im, dm, cost), msg


def _is_below_stage2_range(prob, in_b):
    if prob == 'conv2d':
        b, h, w, ci, co, k = struct.unpack_from('<6i', in_b, 0)
        nf = b * h * w * ci
        nw = co * ci * k * k
        no = b * co * h * w
        return nf < 192 or nw < 72 or no < 128
    if prob == 'spgemm':
        m, k, n, nnza, nnzb = struct.unpack_from('<5i', in_b, 0)
        return (nnza + nnzb) < 256 or (m * n) < 768
    return False


def compare_two(prob, case_tuple):
    name, in_b, exp, a2, ws, out_sz, info = case_tuple
    print(f"\n[测试规模] {info}")
    if _is_below_stage2_range(prob, in_b):
        print("  [提示] 当前规模小于 Stage 2 官方范围（如官方小样本），此处仅校验正确性，不代表决赛隐藏点快慢！")
    sim_exe = find_sim_exe()
    cands = [
        ("Stage2 专项版 (out/)", os.path.join(OUT_DIR, f'{prob}.s')),
        ("Round6 备份版 (bak_r6/)", os.path.join(BAK_OUT_DIR, f'{prob}.s')),
    ]
    results = []
    with tempfile.TemporaryDirectory() as td:
        for label, path in cands:
            if not os.path.isfile(path):
                continue
            ok, stats, msg = sim_single(sim_exe, path, True, prob, in_b, exp, a2, ws, out_sz, td)
            if stats:
                insts, im, dm, cost = stats
                print(
                    f"  [{'PASS' if ok else 'FAIL'}] {label:24s} "
                    f"cost={cost:9d} (insts={insts:9d}, I$m={im:4d}, D$m={dm:5d})  {msg}"
                )
            else:
                print(f"  [FAIL] {label:24s} {msg}")
            results.append((label, path, ok, stats[3] if stats else 10**18))
    passing = [r for r in results if r[2]]
    if passing:
        best = min(passing, key=lambda r: r[3])
        print(f"--> 建议直接提交: {best[0]} ({os.path.relpath(best[1], ROOT)}, cost={best[3]})")
        return 0
    print("--> [警告] 两个版本均未通过，请用 probe-engines 排查是否 Winograd 误差或门限问题!")
    return 1


def cmd_run_bin(args):
    custom_asm = None
    filtered = []
    i = 0
    while i < len(args):
        if args[i] == '--asm' and i + 1 < len(args):
            custom_asm = clean_path(args[i + 1])
            i += 2
        else:
            filtered.append(args[i])
            i += 1
    if len(filtered) < 2:
        print("用法: offline_tool.py run-bin <auto|fwht|conv2d|spgemm> <input.bin> [expected.bin] [--asm path.s]")
        return 2
    prob_arg = filtered[0].lower()
    in_path = clean_path(filtered[1])
    exp_path = clean_path(filtered[2]) if len(filtered) >= 3 else None
    if not os.path.isfile(in_path):
        _missing_file_hint(in_path)
        return 2
    if exp_path and not os.path.isfile(exp_path):
        _missing_file_hint(exp_path)
        return 2
    in_b = open(in_path, 'rb').read()
    exp_b = open(exp_path, 'rb').read() if exp_path else None
    prob = detect_prob_from_bin(in_b) if prob_arg == 'auto' else prob_arg
    case_tuple = parse_bin_case(prob, in_b, exp_b)
    if custom_asm:
        name, in_b, exp, a2, ws, out_sz, info = case_tuple
        print(f"\n[测试规模] {info}")
        sim_exe = find_sim_exe()
        with tempfile.TemporaryDirectory() as td:
            ok, stats, msg = sim_single(sim_exe, custom_asm, True, prob, in_b, exp, a2, ws, out_sz, td)
            if stats:
                insts, im, dm, cost = stats
                print(f"  [{'PASS' if ok else 'FAIL'}] {os.path.relpath(custom_asm, ROOT)} cost={cost} insts={insts} I$m={im} D$m={dm} {msg}")
            else:
                print(f"  [FAIL] {msg}")
            return 0 if ok else 1
    return compare_two(prob, case_tuple)


def cmd_test_shape(args):
    if len(args) < 2:
        print("用法: offline_tool.py test-shape <fwht|conv2d|spgemm> <维度参数...>")
        return 2
    prob = args[0].lower()
    case_tuple = make_shape_case(prob, args[1:])
    return compare_two(prob, case_tuple)


def _patch_conv2d_engine(asm_src, target_fn):
    m = re.search(r'(?m)^[ \t]*(sw a5,\s*36\(s11\))[ \t]*\n.*?\n(?:.*?\n){0,60}?[ \t]*jal ra,\s*conv2d_\w+\s*\n[ \t]*j\s+(\S+)', asm_src)
    assert m, "未在 conv2d.s 中找到 sw a5,36(s11) / epilogue 分发锚点"
    anchor = m.group(1)
    epi_lbl = m.group(2)
    inject = f"{anchor}\njal ra,{target_fn}\nj {epi_lbl}"
    return asm_src[:m.start(1)] + inject + asm_src[m.end(1):]


def _patch_spgemm_path(asm_src, label_target):
    anchor = '.L_chk_p1:'
    assert anchor in asm_src, "未在 spgemm.s 中找到 .L_chk_p1 锚点"
    return asm_src.replace(anchor, f"{anchor}\n    j {label_target}", 1)


def _patch_spgemm_rowa_thresh(asm_src, new_thresh):
    out = re.sub(
        r'(\.L_gust_aos:.*?\n(?:.*?\n){0,12}?    li t0, )\d+',
        rf'\g<1>{new_thresh}',
        asm_src,
        count=1,
    )
    out = re.sub(
        r'(mul t0, s8, t0\n    bge s2, t0, \.L_gp2_prep)',
        rf'\1',
        out,
    )
    out = re.sub(
        r'(    li t0, )\d+(\n    mul t0, s8, t0\n    bge s2, t0, \.L_gp2_prep)',
        rf'\g<1>{new_thresh}\2',
        out,
        count=1,
    )
    return out


def cmd_probe_engines(args):
    if len(args) < 2:
        print("用法: offline_tool.py probe-engines <conv2d|spgemm> <input.bin | 维度参数...>")
        return 2
    prob = args[0].lower()
    first = clean_path(args[1])
    if os.path.isfile(first):
        in_b = open(first, 'rb').read()
        exp_b = None
        if len(args) >= 3:
            exp_p = clean_path(args[2])
            if not os.path.isfile(exp_p):
                _missing_file_hint(exp_p)
                return 2
            exp_b = open(exp_p, 'rb').read()
        case_tuple = parse_bin_case(prob, in_b, exp_b)
    elif re.search(r'\.bin$', first, re.I) or '/' in first or '\\' in first:
        _missing_file_hint(first)
        return 2
    else:
        case_tuple = make_shape_case(prob, args[1:])

    name, in_b, exp, a2, ws, out_sz, info = case_tuple
    print(f"\n[引擎自动择优] {info}")
    sim_exe = find_sim_exe()
    s2_path = os.path.join(OUT_DIR, f'{prob}.s')
    r6_path = os.path.join(BAK_OUT_DIR, f'{prob}.s')
    s2_src = open(s2_path, 'r', encoding='utf-8').read()
    r6_src = open(r6_path, 'r', encoding='utf-8').read() if os.path.isfile(r6_path) else None

    probes = [("当前 Stage2 默认自动分发", s2_src)]
    if r6_src:
        probes.append(("Round6 备份版默认自动分发", r6_src))

    if prob == 'conv2d':
        b, h, w, ci, co, k = struct.unpack_from('<6i', in_b, 0)
        if h * w <= 4:
            print("  提示: H*W <= 4 走的是 Path 0 tiny_direct，无需切换大核。")
        else:
            if k in (3, 5):
                probes.append(("强制 direct (Stage2 精调直算)", _patch_conv2d_engine(s2_src, 'conv2d_nchw_direct')))
                if r6_src and w >= 7:
                    probes.append(("强制 wino1d (需切回 bak_r6)", _patch_conv2d_engine(r6_src, 'conv2d_wino1d')))
            if k == 3 and h >= 3 and w >= 3:
                probes.append(("强制 ws_k3 (权重常驻滑窗)", _patch_conv2d_engine(s2_src, 'conv2d_ws_k3')))
            if k == 3:
                probes.append(("强制 wino4x4_k3 (2D Winograd)", _patch_conv2d_engine(s2_src, 'conv2d_wino4x4_k3')))
            probes.append(("强制 im2col (兜底打包矩阵乘)", _patch_conv2d_engine(s2_src, 'conv2d_im2col')))
    elif prob == 'spgemm':
        m, k, n, nnza, nnzb = struct.unpack_from('<5i', in_b, 0)
        avail_ws = max(8192, 8 * (5 + 3 * (nnza + nnzb))) - 512
        p1_need = ((4 * (k + 1) + 8 * nnza + 15) & ~15) + 80
        p2b_need = 8 * (k + nnzb) + 64
        if k <= 512 and m * n * 4 <= 24576 and p1_need <= avail_ws:
            probes.append(("强制 Path 1 (13-row q4 外积)", _patch_spgemm_path(s2_src, '.L_path_csc')))
        if p2b_need <= avail_ws:
            probes.append(("强制 Path 2B (B_aos Gustavson)", _patch_spgemm_path(s2_src, '.L_gust_aos')))
            if 5 * m <= nnza <= 10 * m:
                for th in (6, 7, 8, 9):
                    probes.append((f"Path 2B + ROWA_SCAN_THRESH={th}", _patch_spgemm_rowa_thresh(_patch_spgemm_path(s2_src, '.L_gust_aos'), th)))
            else:
                print(f"  [提示] 当前平均每行非零元 nnzA/M = {nnza/m:.2f}，不在 ROWA_SCAN_THRESH 敏感区间 [5, 10]，已省略重复阈值扫描。")
        probes.append(("强制 Path 2A (无拷贝 Gustavson)", _patch_spgemm_path(s2_src, '.L_gust_a2')))
    else:
        print("仅 conv2d 和 spgemm 需要多引擎择优；FWHT 请用 run-bin 或 test-shape。")
        return 2

    rows = []
    with tempfile.TemporaryDirectory() as td:
        for label, asm_txt in probes:
            ok, stats, msg = sim_single(sim_exe, asm_txt, False, prob, in_b, exp, a2, ws, out_sz, td)
            rows.append((label, ok, stats, msg))

    rows.sort(key=lambda x: (not x[1], x[2][3] if x[2] else 10**18))
    print("\n  排名（按 cost 从低到高）：")
    for idx, (label, ok, stats, msg) in enumerate(rows, 1):
        if stats:
            insts, im, dm, cost = stats
            print(f"  #{idx} [{'PASS' if ok else 'FAIL'}] {label:32s} cost={cost:9d} (insts={insts:9d}, I$m={im:4d}, D$m={dm:5d})  {msg}")
        else:
            print(f"  #{idx} [FAIL] {label:32s} {msg}")

    passing = [r for r in rows if r[1]]
    if passing:
        best = passing[0]
        cur = next((r for r in rows if r[0].startswith("当前 Stage2")), None)
        if cur and cur[1]:
            diff = cur[2][3] - best[2][3]
            if diff <= 100:
                print(f"\n--> 结论: 当前默认 out/{prob}.s 已经命中全局最优引擎！(差异 <=100 仅来自强制跳过分发判断)")
            else:
                print(f"\n--> 结论: 最优候选是 [{best[0]}] (比当前 Stage2 快 {diff} cost)。")
                if "bak_r6" in best[0]:
                    print("    [操作建议] 可直接提交 bak_r6/out/ 里的文件进行线上 AB 对比！")
                elif prob == 'conv2d':
                    print("    [操作建议] 打开 src/gen_conv2d.py 搜索 `.L_k3_dispatch:`，放宽或收紧对应分支门限，再执行重建。")
                else:
                    print("    [操作建议] 打开 src/gen_spgemm.py 修改顶部 `ROWA_SCAN_THRESH` 或 `.L_chk_p1:`/`.L_go_gust:` 门限。")
    return 0


def cmd_rebuild(args):
    targets = [args[0].lower()] if args else list(PROBS)
    if targets == ['all']:
        targets = list(PROBS)
    scripts = {'fwht': 'gen_fwht.py', 'conv2d': 'gen_conv2d.py', 'spgemm': 'gen_spgemm.py'}
    for p in targets:
        if p not in scripts:
            print(f"未知题型: {p}")
            return 2
        sp = os.path.join(SRC_DIR, scripts[p])
        print(f"正在运行 {os.path.relpath(sp, ROOT)} ...")
        r = subprocess.run([sys.executable, sp], cwd=ROOT)
        if r.returncode != 0:
            return r.returncode
    return cmd_audit([os.path.join(OUT_DIR, f'{p}.s') for p in targets])


def cmd_bench(args):
    targets = [args[0].lower()] if args else list(PROBS)
    if targets == ['all']:
        targets = list(PROBS)
    all_ok = True
    for p in targets:
        ok, _ = bench2.run(p, os.path.join(OUT_DIR, f'{p}.s'))
        all_ok &= ok
    return 0 if all_ok else 1


def _infer_prob_from_name(path, forced=None):
    if forced:
        return forced
    low = os.path.basename(path).lower()
    for p in PROBS:
        if p in low:
            return p
    return None


def _build_official_wrapper_asm(in_abs, a2, ws_sz, out_sz):
    # Align ws_sz up to 16 bytes for RV32 ilp32 ABI sp alignment
    ws_aligned = (ws_sz + 15) & ~15
    s_magics = {i: 0x13579B00 + i * 0x11 for i in range(12)}
    f_magics = {i: 0x3F800000 + i * 0x100 for i in range(12)}

    lines = [
        '.option norvc',
        '.section .data',
        '.align 4',
        'g_in_pre: .fill 256, 1, 0xA5',
        f'in_buf: .incbin "{in_abs.replace(chr(92), "/")}"',
        '.align 4',
        'g_in_post: .fill 256, 1, 0xA5',
        '.align 4',
        'g_ws_pre: .fill 256, 1, 0xA5',
        '.align 4',
        f'ws_buf: .fill {ws_aligned}, 1, 0xCC',
        'ws_top:',
        'g_ws_post: .fill 256, 1, 0xA5',
        '.align 4',
        'g_out_pre: .fill 256, 1, 0xA5',
        '.align 4',
        f'out_buf: .fill {out_sz}, 1, 0xDD',
        '.align 4',
        'g_out_post: .fill 256, 1, 0xA5',
        '.align 4',
        'saved_sp: .word 0',
        '',
        '.section .text',
        '.globl _start',
        '_start:',
        '    la t0, saved_sp',
        '    sw sp, 0(t0)',
    ]
    for i in range(12):
        lines.append(f'    li s{i}, 0x{s_magics[i]:08X}')
    for i in range(12):
        lines.append(f'    li t0, 0x{f_magics[i]:08X}')
        lines.append(f'    fmv.w.x fs{i}, t0')
    lines += [
        '    la sp, ws_top',
        '    la a0, in_buf',
        '    la a1, out_buf',
        f'    li a2, {a2}',
        '    jal ra, cnn_entry',
        '    # 1) Check sp unchanged',
        '    la t0, ws_top',
        '    bne sp, t0, .L_fail_sp',
        '    # 2) Restore host sp temporarily? No, read checks using t0/t1 only',
    ]
    for i in range(12):
        lines.append(f'    li t0, 0x{s_magics[i]:08X}')
        lines.append(f'    bne s{i}, t0, .L_fail_s')
    for i in range(12):
        lines.append(f'    li t0, 0x{f_magics[i]:08X}')
        lines.append(f'    fmv.x.w t1, fs{i}')
        lines.append('    bne t1, t0, .L_fail_fs')
    lines += [
        '    # 3) Check all 6 x 256B canary guard bands (0xA5)',
        '    li t2, 0xA5',
    ]
    for gname in ('g_in_pre', 'g_in_post', 'g_ws_pre', 'g_ws_post', 'g_out_pre', 'g_out_post'):
        lines += [
            f'    la t0, {gname}',
            '    addi t1, t0, 256',
            f'.L_chk_{gname}:',
            '    lbu t3, 0(t0)',
            '    bne t3, t2, .L_fail_guard',
            '    addi t0, t0, 1',
            f'    bne t0, t1, .L_chk_{gname}',
        ]
    lines += [
        '    # 4) Write out_buf to stdout via RV32 Linux syscall',
        '    la t0, saved_sp',
        '    lw sp, 0(t0)',
        '    li a0, 1',
        '    la a1, out_buf',
        f'    li a2, {out_sz}',
        '    li a7, 64',
        '    ecall',
        '    li a0, 0',
        '    li a7, 93',
        '    ecall',
        '.L_fail_sp:',
        '    li a0, 11',
        '    j .L_exit_err',
        '.L_fail_s:',
        '    li a0, 12',
        '    j .L_exit_err',
        '.L_fail_fs:',
        '    li a0, 13',
        '    j .L_exit_err',
        '.L_fail_guard:',
        '    li a0, 14',
        '.L_exit_err:',
        '    li a7, 93',
        '    ecall',
        '',
    ]
    return '\n'.join(lines)


def _resolve_verify_targets(args):
    forced_prob = None
    tokens = []
    i = 0
    while i < len(args):
        if args[i] == '--prob' and i + 1 < len(args):
            forced_prob = args[i + 1].lower()
            i += 2
        else:
            tokens.append(args[i])
            i += 1
    if not tokens or tokens == ['all']:
        items = [os.path.join(OUT_DIR, f'{p}.s') for p in PROBS]
        items += [os.path.join(BAK_OUT_DIR, f'{p}.s') for p in PROBS if os.path.isfile(os.path.join(BAK_OUT_DIR, f'{p}.s'))]
        return items, forced_prob
    items = []
    for tok in tokens:
        low = tok.lower()
        if low == 'out':
            items += [os.path.join(OUT_DIR, f'{p}.s') for p in PROBS]
        elif low in ('bak_r6', 'r6'):
            items += [os.path.join(BAK_OUT_DIR, f'{p}.s') for p in PROBS]
        elif low in PROBS:
            items.append(os.path.join(OUT_DIR, f'{low}.s'))
        else:
            items.append(clean_path(tok))
    return items, forced_prob


def cmd_verify_official(args):
    has_clang = shutil.which('clang') is not None
    has_qemu = shutil.which('qemu-riscv32') is not None
    if not (has_clang and has_qemu):
        if shutil.which('docker') is not None:
            chk = subprocess.run(['docker', 'image', 'inspect', 'scratchv-env:22.04'], capture_output=True)
            if chk.returncode == 0:
                print("[提示] 当前环境缺少 clang/qemu-riscv32，自动转发至 scratchv-env:22.04 容器执行官方核验...")
                cmd = ['docker', 'run', '--rm', '-v', f'{ROOT}:/work', '-w', '/work',
                       'scratchv-env:22.04', 'python3', 'offline_tool.py', 'verify-official'] + list(args)
                return subprocess.run(cmd).returncode
        print("[错误] 当前环境未检测到 clang 或 qemu-riscv32，且未发现可用的 scratchv-env:22.04 Docker 镜像。")
        print("请在官方容器内运行: python3 offline_tool.py verify-official")
        return 2

    targets, forced_prob = _resolve_verify_targets(args)
    print("\n=== 官方工具链核验 (clang + lld --no-relax + qemu-riscv32, ABI + 6x256B 保护带) ===")
    all_ok = True
    sample_cache = {}
    with tempfile.TemporaryDirectory() as td:
        for path in targets:
            rel = os.path.relpath(path, ROOT) if os.path.abspath(path).startswith(ROOT) else path
            if not os.path.isfile(path):
                print(f"  [FAIL] {rel:24s} 找不到文件")
                all_ok = False
                continue
            prob = _infer_prob_from_name(path, forced_prob)
            if prob not in PROBS:
                print(f"  [FAIL] {rel:24s} 无法从文件名识别题型，请加 --prob fwht|conv2d|spgemm")
                all_ok = False
                continue
            if prob not in sample_cache:
                in_p = os.path.join(ROOT, 'samples', f'{prob}-input.bin')
                exp_p = os.path.join(ROOT, 'samples', f'{prob}-expected.bin')
                in_b = open(in_p, 'rb').read()
                exp_b = open(exp_p, 'rb').read()
                sample_cache[prob] = (in_p, parse_bin_case(prob, in_b, exp_b))
            in_p, (_, _, exp, a2, ws, out_sz, _) = sample_cache[prob]
            wrap_p = os.path.join(td, 'wrapper.s')
            elf_p = os.path.join(td, 'execute.elf')
            open(wrap_p, 'w', encoding='utf-8', newline='\n').write(
                _build_official_wrapper_asm(os.path.abspath(in_p), a2, ws, out_sz)
            )
            c_cmd = [
                'clang', '--target=riscv32-linux-gnu', '-march=rv32imf', '-mabi=ilp32',
                '-nostdlib', '-static', '-fuse-ld=lld', '-Wl,--no-relax',
                wrap_p, path, '-o', elf_p,
            ]
            cr = subprocess.run(c_cmd, capture_output=True, text=True)
            if cr.returncode != 0:
                err_msg = (cr.stderr or cr.stdout).strip().splitlines()[:3]
                print(f"  [FAIL] {rel:24s} 编译/链接失败: {' | '.join(err_msg)}")
                all_ok = False
                continue
            elf_sz = os.path.getsize(elf_p)
            try:
                qr = subprocess.run(['qemu-riscv32', elf_p], capture_output=True, timeout=15)
            except subprocess.TimeoutExpired:
                print(f"  [FAIL] {rel:24s} ELF={elf_sz:6d}B | qemu-riscv32 超时 (>15s)")
                all_ok = False
                continue
            if qr.returncode != 0:
                reason = {
                    11: 'sp 未恢复!',
                    12: 's0..s11 被破坏!',
                    13: 'fs0..fs11 被破坏!',
                    14: '256B 保护带越界!',
                }.get(qr.returncode, f'异常退出 rc={qr.returncode}')
                stderr_txt = qr.stderr.decode('utf-8', errors='replace').strip()
                print(f"  [FAIL] {rel:24s} ELF={elf_sz:6d}B | {reason} {stderr_txt}")
                all_ok = False
                continue
            if len(qr.stdout) != out_sz:
                print(f"  [FAIL] {rel:24s} ELF={elf_sz:6d}B | 输出字节数不符: {len(qr.stdout)} vs {out_sz}")
                all_ok = False
                continue
            got = list(struct.unpack(f'<{out_sz//4}f', qr.stdout))
            rtol, atol = TOL[prob]
            ok, msg = check_close(got, exp, rtol, atol)
            all_ok &= ok
            print(f"  [{'PASS' if ok else 'FAIL'}] {rel:24s} ELF={elf_sz:6d}B | ABI+保护带=OK | {msg}")
    print("结论:", "全部通过官方 clang/lld/qemu 实跑校验！" if all_ok else "存在未通过项，请检查上方报错！")
    return 0 if all_ok else 1


def cmd_versions():
    print("\n当前文件版本字节数对比 (限制 <= 262,144B)：")
    print("提示：线上提交可以直接选择 bak_r6/out/ 里的文件，无需覆盖 out/。")
    for p in PROBS:
        s2p = os.path.join(OUT_DIR, f'{p}.s')
        r6p = os.path.join(BAK_OUT_DIR, f'{p}.s')
        bakp = s2p + '.stage2.bak'
        s2s = os.path.getsize(s2p) if os.path.isfile(s2p) else -1
        r6s = os.path.getsize(r6p) if os.path.isfile(r6p) else -1
        btag = f" | 已备 {os.path.basename(bakp)} ({os.path.getsize(bakp)}B)" if os.path.isfile(bakp) else ""
        print(f"  {p:6s}: out/{p}.s = {s2s:6d}B | bak_r6/out/{p}.s = {r6s:6d}B{btag}")
    print("\n操作说明：")
    print("  - 输入 fwht / conv2d / spgemm           -> 自动备份当前 out/*.s 为 *.stage2.bak 后用 bak_r6 替换")
    print("  - 输入 restore fwht / conv2d / spgemm   -> 从 *.stage2.bak 恢复原来的 Stage2 专项版")
    ans = input("请输入操作 [直接回车取消]: ").strip().lower()
    if ans.startswith('restore '):
        prob = ans.split(None, 1)[1].strip()
        if prob in PROBS:
            dst = os.path.join(OUT_DIR, f'{prob}.s')
            bakp = dst + '.stage2.bak'
            if os.path.isfile(bakp):
                shutil.copy2(bakp, dst)
                print(f"已从 {os.path.relpath(bakp, ROOT)} 恢复至 {os.path.relpath(dst, ROOT)}。")
            else:
                print(f"未找到备份文件 {os.path.relpath(bakp, ROOT)}。")
        else:
            print(f"未知题型: {prob}")
    elif ans in PROBS:
        src = os.path.join(BAK_OUT_DIR, f'{ans}.s')
        dst = os.path.join(OUT_DIR, f'{ans}.s')
        bakp = dst + '.stage2.bak'
        if os.path.isfile(src):
            if os.path.isfile(dst) and not os.path.isfile(bakp):
                shutil.copy2(dst, bakp)
                print(f"已先备份原 Stage2 文件 -> {os.path.relpath(bakp, ROOT)}")
            shutil.copy2(src, dst)
            print(f"已复制 {os.path.relpath(src, ROOT)} -> {os.path.relpath(dst, ROOT)}（下次若运行 gen_{ans}.py 会重新生成覆盖）。")
    else:
        print("已取消，未修改任何文件。")


def interactive():
    while True:
        print("\n================ ScratchV杯 线下调试助手 ================")
        print("  1. 测现场 .bin 数据（支持拖入路径或放在 data/ 下，对比 Stage2 vs R6）")
        print("  2. 手动输入维度测单组尺寸（FWHT / Conv2D / SpGEMM）")
        print("  3. 自动引擎/路径择优（Conv2D 全引擎 / SpGEMM 全路径）")
        print("  4. 一键静态合规与 256KB 体积体检（提交前必测）")
        print("  5. 跑全量 Stage 2 基准测试 (bench2.py)")
        print("  6. 修改 src/ 参数后重新生成汇编并体检")
        print("  7. 查看/安全切换 Stage2 与 Round6（自动保留 .stage2.bak 备份）")
        print("  8. 用官方编译器 (clang+lld+qemu) 复核 6 份汇编（ABI+保护带）")
        print("  0. 退出")
        ch = input("请选择操作编号 [0-8]: ").strip()
        try:
            if ch == '0':
                return 0
            elif ch == '1':
                prob = (input("题型 [回车自动识别 / fwht / conv2d / spgemm]: ").strip().lower() or 'auto')
                in_p = clean_path(input("请拖入或粘贴 input.bin 路径: "))
                exp_raw = input("如有 expected.bin 请拖入 [无则直接回车]: ").strip()
                args = [prob, in_p] + ([clean_path(exp_raw)] if exp_raw else [])
                cmd_run_bin(args)
            elif ch == '2':
                prob = input("题型 (fwht / conv2d / spgemm): ").strip().lower()
                if prob == 'fwht':
                    dims = input("输入 N (例如 16384): ").split()
                elif prob == 'conv2d':
                    dims = input("输入 B H W Cin Cout K (空格分隔，例如 1 16 16 4 4 5): ").split()
                else:
                    dims = input("输入 M K N nnzA nnzB (空格分隔，例如 128 256 32 0.08 0.15): ").split()
                cmd_test_shape([prob] + dims)
            elif ch == '3':
                prob = input("题型 (conv2d / spgemm): ").strip().lower()
                mode = input("输入 .bin 文件路径 或 直接输入维度 (空格分隔): ").strip()
                if os.path.isfile(clean_path(mode)):
                    exp_raw = input("如有 expected.bin 请拖入 [无则直接回车]: ").strip()
                    args = [prob, clean_path(mode)] + ([clean_path(exp_raw)] if exp_raw else [])
                else:
                    args = [prob] + mode.split()
                cmd_probe_engines(args)
            elif ch == '4':
                cmd_audit([])
            elif ch == '5':
                p = (input("题型 [回车跑全部 / fwht / conv2d / spgemm]: ").strip().lower() or 'all')
                cmd_bench([p])
            elif ch == '6':
                p = (input("重新生成哪个题 [回车全部 / fwht / conv2d / spgemm]: ").strip().lower() or 'all')
                cmd_rebuild([p])
            elif ch == '7':
                cmd_versions()
            elif ch == '8':
                cmd_verify_official([])
            else:
                print("无效选项，请输入 0-8。")
        except Exception as e:
            print(f"[运行异常] {e}")


def main():
    if len(sys.argv) <= 1 or sys.argv[1] == 'interactive':
        return interactive()
    sub = sys.argv[1].lower()
    rest = sys.argv[2:]
    if sub == 'audit':
        return cmd_audit(rest)
    if sub == 'run-bin':
        return cmd_run_bin(rest)
    if sub == 'test-shape':
        return cmd_test_shape(rest)
    if sub == 'probe-engines':
        return cmd_probe_engines(rest)
    if sub == 'rebuild':
        return cmd_rebuild(rest)
    if sub == 'bench':
        return cmd_bench(rest)
    if sub == 'verify-official':
        return cmd_verify_official(rest)
    print(__doc__)
    return 2


if __name__ == '__main__':
    sys.exit(main())
