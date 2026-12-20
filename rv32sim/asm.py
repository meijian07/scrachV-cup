#!/usr/bin/env python3
"""RV32IMF assembler & validator for ScratchV Cup (.s -> binary image for sim.exe).

Validates strict RV32IMF 4-byte instruction compliance, immediate bounds,
no data in .text, no forbidden directives, and emits a flat binary package
for sim.exe to execute and profile.
"""
import re
import struct
import sys

REG_MAP = {
    'zero': 0, 'ra': 1, 'sp': 2, 'gp': 3, 'tp': 4,
    't0': 5, 't1': 6, 't2': 7,
    's0': 8, 'fp': 8, 's1': 9,
    'a0': 10, 'a1': 11, 'a2': 12, 'a3': 13, 'a4': 14, 'a5': 15, 'a6': 16, 'a7': 17,
    's2': 18, 's3': 19, 's4': 20, 's5': 21, 's6': 22, 's7': 23,
    's8': 24, 's9': 25, 's10': 26, 's11': 27,
    't3': 28, 't4': 29, 't5': 30, 't6': 31,
}
for _i in range(32):
    REG_MAP[f'x{_i}'] = _i

FREG_MAP = {
    'ft0': 0, 'ft1': 1, 'ft2': 2, 'ft3': 3, 'ft4': 4, 'ft5': 5, 'ft6': 6, 'ft7': 7,
    'fs0': 8, 'fs1': 9,
    'fa0': 10, 'fa1': 11, 'fa2': 12, 'fa3': 13, 'fa4': 14, 'fa5': 15, 'fa6': 16, 'fa7': 17,
    'fs2': 18, 'fs3': 19, 'fs4': 20, 'fs5': 21, 'fs6': 22, 'fs7': 23,
    'fs8': 24, 'fs9': 25, 'fs10': 26, 'fs11': 27,
    'ft8': 28, 'ft9': 29, 'ft10': 30, 'ft11': 31,
}
for _i in range(32):
    FREG_MAP[f'f{_i}'] = _i

TEXT_BASE = 0x00010000
DATA_BASE = 0x00080000

def parse_reg(tok):
    t = tok.strip()
    if t not in REG_MAP:
        raise ValueError(f"Unknown integer register: {tok!r}")
    return REG_MAP[t]

def parse_freg(tok):
    t = tok.strip()
    if t not in FREG_MAP:
        raise ValueError(f"Unknown float register: {tok!r}")
    return FREG_MAP[t]

def parse_int(tok):
    return int(tok.strip(), 0)

def split_args(s):
    if not s.strip():
        return []
    return [p.strip() for p in s.split(',')]

def parse_mem_op(tok, labels, pc):
    m = re.match(r'^(.+?)\(([^()]+)\)$', tok.strip())
    if not m:
        raise ValueError(f"Invalid memory operand: {tok!r}")
    imm_s, reg_s = m.group(1).strip(), m.group(2).strip()
    reg = parse_reg(reg_s)
    imm = eval_imm(imm_s, labels, pc)
    return imm, reg

def eval_imm(tok, labels, pc):
    tok = tok.strip()
    m = re.match(r'^%hi\((.+)\)$', tok)
    if m:
        val = eval_imm(m.group(1), labels, pc)
        return ((val + 0x800) >> 12) & 0xFFFFF
    m = re.match(r'^%lo\((.+)\)$', tok)
    if m:
        val = eval_imm(m.group(1), labels, pc)
        lo = val & 0xFFF
        return lo - 0x1000 if lo >= 0x800 else lo
    m = re.match(r'^%pcrel_hi\((.+)\)$', tok)
    if m:
        val = eval_imm(m.group(1), labels, pc) - pc
        return ((val + 0x800) >> 12) & 0xFFFFF
    m = re.match(r'^%pcrel_lo\((.+)\)$', tok)
    if m:
        # Simplified: expects symbol at auipc address
        raise ValueError("Use la or %hi/%lo instead of %pcrel_lo in local sim")
    # Handle symbol + offset or symbol - offset
    if tok in labels:
        return labels[tok]
    m = re.match(r'^([A-Za-z_.$][\w.$]*)\s*([+-])\s*(.+)$', tok)
    if m and m.group(1) in labels:
        base = labels[m.group(1)]
        off = int(m.group(3), 0)
        return base + off if m.group(2) == '+' else base - off
    return int(tok, 0)

def check_simm(val, bits, ctx):
    lo = -(1 << (bits - 1))
    hi = (1 << (bits - 1)) - 1
    if not (lo <= val <= hi):
        raise ValueError(f"Signed {bits}-bit immediate out of range ({val}) in {ctx}")
    return val & ((1 << bits) - 1)

def check_uimm(val, bits, ctx):
    if not (0 <= val < (1 << bits)):
        raise ValueError(f"Unsigned {bits}-bit immediate out of range ({val}) in {ctx}")
    return val

def enc_r(opcode, rd, funct3, rs1, rs2, funct7):
    return (funct7 << 25) | (rs2 << 20) | (rs1 << 15) | (funct3 << 12) | (rd << 7) | opcode

def enc_r4(opcode, rd, funct3, rs1, rs2, rs3, fmt=0):
    return (rs3 << 27) | (fmt << 25) | (rs2 << 20) | (rs1 << 15) | (funct3 << 12) | (rd << 7) | opcode

def enc_i(opcode, rd, funct3, rs1, imm):
    imm12 = check_simm(imm, 12, f"I-type imm={imm}")
    return (imm12 << 20) | (rs1 << 15) | (funct3 << 12) | (rd << 7) | opcode

def enc_s(opcode, funct3, rs1, rs2, imm):
    imm12 = check_simm(imm, 12, f"S-type imm={imm}")
    return ((imm12 >> 5) << 25) | (rs2 << 20) | (rs1 << 15) | (funct3 << 12) | ((imm12 & 0x1F) << 7) | opcode

def enc_b(opcode, funct3, rs1, rs2, imm):
    if imm & 1:
        raise ValueError(f"Branch offset not 2-byte aligned: {imm}")
    imm13 = check_simm(imm, 13, f"B-type imm={imm}")
    b12 = (imm13 >> 12) & 1
    b11 = (imm13 >> 11) & 1
    b10_5 = (imm13 >> 5) & 0x3F
    b4_1 = (imm13 >> 1) & 0xF
    return (b12 << 31) | (b10_5 << 25) | (rs2 << 20) | (rs1 << 15) | (funct3 << 12) | (b4_1 << 8) | (b11 << 7) | opcode

def enc_u(opcode, rd, imm20):
    return ((imm20 & 0xFFFFF) << 12) | (rd << 7) | opcode

def enc_j(opcode, rd, imm):
    if imm & 1:
        raise ValueError(f"JAL offset not 2-byte aligned: {imm}")
    imm21 = check_simm(imm, 21, f"J-type imm={imm}")
    b20 = (imm21 >> 20) & 1
    b10_1 = (imm21 >> 1) & 0x3FF
    b11 = (imm21 >> 11) & 1
    b19_12 = (imm21 >> 12) & 0xFF
    return (b20 << 31) | (b10_1 << 21) | (b11 << 20) | (b19_12 << 12) | (rd << 7) | opcode

def strip_comment(line):
    # Remove # or // comments (not inside quotes)
    in_q = False
    out = []
    i = 0
    while i < len(line):
        c = line[i]
        if c == '"':
            in_q = not in_q
            out.append(c)
        elif not in_q:
            if c == '#':
                break
            if c == '/' and i + 1 < len(line) and line[i + 1] == '/':
                break
            out.append(c)
        else:
            out.append(c)
        i += 1
    return ''.join(out)

def expand_pseudo(op, args):
    """Expand pseudo-instructions into exact 4-byte RV32IMF instructions (as Clang does)."""
    if op == 'nop':
        return [('addi', ['x0', 'x0', '0'])]
    if op == 'mv':
        return [('addi', [args[0], args[1], '0'])]
    if op == 'not':
        return [('xori', [args[0], args[1], '-1'])]
    if op == 'neg':
        return [('sub', [args[0], 'x0', args[1]])]
    if op == 'seqz':
        return [('sltiu', [args[0], args[1], '1'])]
    if op == 'snez':
        return [('sltu', [args[0], 'x0', args[1]])]
    if op == 'sltz':
        return [('slt', [args[0], args[1], 'x0'])]
    if op == 'sgtz':
        return [('slt', [args[0], 'x0', args[1]])]
    if op == 'fmv.s':
        return [('fsgnj.s', [args[0], args[1], args[1]])]
    if op == 'fabs.s':
        return [('fsgnjx.s', [args[0], args[1], args[1]])]
    if op == 'fneg.s':
        return [('fsgnjn.s', [args[0], args[1], args[1]])]
    if op == 'beqz':
        return [('beq', [args[0], 'x0', args[1]])]
    if op == 'bnez':
        return [('bne', [args[0], 'x0', args[1]])]
    if op == 'blez':
        return [('bge', ['x0', args[0], args[1]])]
    if op == 'bgez':
        return [('bge', [args[0], 'x0', args[1]])]
    if op == 'bltz':
        return [('blt', [args[0], 'x0', args[1]])]
    if op == 'bgtz':
        return [('blt', ['x0', args[0], args[1]])]
    if op == 'bgt':
        return [('blt', [args[1], args[0], args[2]])]
    if op == 'ble':
        return [('bge', [args[1], args[0], args[2]])]
    if op == 'bgtu':
        return [('bltu', [args[1], args[0], args[2]])]
    if op == 'bleu':
        return [('bgeu', [args[1], args[0], args[2]])]
    if op == 'j':
        return [('jal', ['x0', args[0]])]
    if op == 'jr':
        return [('jalr', ['x0', args[0], '0'])]
    if op == 'ret':
        return [('jalr', ['x0', 'ra', '0'])]
    if op == 'call':
        if len(args) == 1:
            return [('jal', ['ra', args[0]])]
        return [('jal', [args[0], args[1]])]
    if op == 'tail':
        return [('jal', ['x0', args[0]])]
    if op == 'jal' and len(args) == 1:
        return [('jal', ['ra', args[0]])]
    if op == 'jalr' and len(args) == 1:
        return [('jalr', ['ra', args[0], '0'])]
    if op == 'li':
        rd = args[0]
        val = int(args[1], 0)
        # Convert to signed 32-bit
        val = ((val + 0x80000000) & 0xFFFFFFFF) - 0x80000000
        if -2048 <= val <= 2047:
            return [('addi', [rd, 'x0', str(val)])]
        hi = ((val + 0x800) >> 12) & 0xFFFFF
        lo = val - ((hi if hi < 0x80000 else hi - 0x100000) << 12)
        if lo == 0:
            return [('lui', [rd, str(hi)])]
        return [('lui', [rd, str(hi)]), ('addi', [rd, rd, str(lo)])]
    if op in ('la', 'lla'):
        # Two instructions: lui + addi (matches auipc + addi cost = 2 instructions)
        rd, sym = args[0], args[1]
        return [('lui', [rd, f'%hi({sym})']), ('addi', [rd, rd, f'%lo({sym})'])]
    return [(op, args)]

def assemble_file(src_path):
    with open(src_path, 'r', encoding='utf-8') as f:
        raw_lines = f.readlines()

    # Strip C-style /* ... */ block comments
    full_text = ''.join(raw_lines)
    full_text = re.sub(r'/\*.*?\*/', '', full_text, flags=re.S)
    lines = full_text.splitlines()

    section = '.text'
    text_items = []  # list of (lineno, op, args)
    data_bytes = bytearray()
    labels = {}
    globals_set = set()
    text_pc = TEXT_BASE
    data_pc = DATA_BASE

    FORBIDDEN_DIRECTIVES = {'.incbin', '.include', '.2byte', '.half', '.short'}

    for lineno, raw in enumerate(lines, 1):
        line = strip_comment(raw).strip()
        if not line:
            continue

        # Handle multiple statements separated by ;
        for stmt in line.split(';'):
            stmt = stmt.strip()
            if not stmt:
                continue

            # Extract labels
            while True:
                m = re.match(r'^([A-Za-z_.$0-9][\w.$]*):(.*)$', stmt)
                if not m:
                    break
                lbl = m.group(1)
                if lbl in labels:
                    raise ValueError(f"Line {lineno}: Duplicate label definition: {lbl}")
                if section == '.text':
                    labels[lbl] = text_pc
                else:
                    labels[lbl] = data_pc
                stmt = m.group(2).strip()
            if not stmt:
                continue

            # Directives
            if stmt.startswith('.'):
                parts = stmt.split(None, 1)
                d = parts[0]
                rest = parts[1].strip() if len(parts) > 1 else ''
                if d in FORBIDDEN_DIRECTIVES:
                    raise ValueError(f"Line {lineno}: Forbidden directive {d}")
                if d == '.option' and 'rvc' in rest and 'norvc' not in rest:
                    raise ValueError(f"Line {lineno}: Forbidden .option rvc")
                if d in ('.globl', '.global'):
                    for sym in split_args(rest):
                        globals_set.add(sym)
                elif d == '.text':
                    section = '.text'
                elif d in ('.data', '.rodata', '.bss'):
                    section = d
                elif d == '.section':
                    sec_name = rest.split(',')[0].strip().strip('"')
                    if sec_name.startswith('.text'):
                        section = '.text'
                    else:
                        section = sec_name
                elif d in ('.align', '.p2align'):
                    p2 = int(rest.split(',')[0].strip(), 0)
                    align = 1 << p2
                    if section == '.text':
                        if align > 4:
                            while text_pc % align != 0:
                                text_items.append((lineno, 'addi', ['x0', 'x0', '0']))
                                text_pc += 4
                    else:
                        while data_pc % align != 0:
                            data_bytes.append(0)
                            data_pc += 1
                elif d == '.balign':
                    align = int(rest.split(',')[0].strip(), 0)
                    if section == '.text':
                        while text_pc % align != 0:
                            text_items.append((lineno, 'addi', ['x0', 'x0', '0']))
                            text_pc += 4
                    else:
                        while data_pc % align != 0:
                            data_bytes.append(0)
                            data_pc += 1
                elif d in ('.word', '.4byte', '.long'):
                    if section == '.text':
                        raise ValueError(f"Line {lineno}: Data directive {d} forbidden in .text")
                    for v in split_args(rest):
                        val = int(v, 0) & 0xFFFFFFFF
                        data_bytes.extend(struct.pack('<I', val))
                        data_pc += 4
                elif d == '.float':
                    if section == '.text':
                        raise ValueError(f"Line {lineno}: Data directive .float forbidden in .text")
                    for v in split_args(rest):
                        data_bytes.extend(struct.pack('<f', float(v)))
                        data_pc += 4
                elif d == '.zero' or d == '.space':
                    if section == '.text':
                        raise ValueError(f"Line {lineno}: Data directive {d} forbidden in .text")
                    n = int(rest.split(',')[0].strip(), 0)
                    data_bytes.extend(b'\x00' * n)
                    data_pc += n
                elif d == '.byte':
                    if section == '.text':
                        raise ValueError(f"Line {lineno}: Data directive .byte forbidden in .text")
                    for v in split_args(rest):
                        data_bytes.append(int(v, 0) & 0xFF)
                        data_pc += 1
                elif d in ('.type', '.size', '.file', '.ident', '.attribute', '.cfi_startproc',
                           '.cfi_endproc', '.cfi_def_cfa_offset', '.cfi_offset', '.cfi_restore',
                           '.option', '.local'):
                    pass
                else:
                    raise ValueError(f"Line {lineno}: Unsupported directive {d}")
                continue

            if section != '.text':
                raise ValueError(f"Line {lineno}: Instruction in non-.text section {section}: {stmt}")

            parts = stmt.split(None, 1)
            op = parts[0].lower()
            args = split_args(parts[1]) if len(parts) > 1 else []
            if op.startswith('c.') or op.endswith('.d'):
                raise ValueError(f"Line {lineno}: Forbidden instruction {op} (must be RV32IMF 4-byte)")

            expanded = expand_pseudo(op, args)
            for eop, eargs in expanded:
                text_items.append((lineno, eop, eargs))
                text_pc += 4

    if 'cnn_entry' not in labels:
        raise ValueError("Missing entry symbol: cnn_entry")
    if 'cnn_entry' not in globals_set:
        raise ValueError("cnn_entry must be declared .globl cnn_entry")

    # Pass 2: encode all instructions
    R_ALU = {
        'add':  (0x33, 0, 0x00), 'sub':  (0x33, 0, 0x20),
        'sll':  (0x33, 1, 0x00), 'slt':  (0x33, 2, 0x00),
        'sltu': (0x33, 3, 0x00), 'xor':  (0x33, 4, 0x00),
        'srl':  (0x33, 5, 0x00), 'sra':  (0x33, 5, 0x20),
        'or':   (0x33, 6, 0x00), 'and':  (0x33, 7, 0x00),
        'mul':  (0x33, 0, 0x01), 'mulh': (0x33, 1, 0x01),
        'mulhsu': (0x33, 2, 0x01), 'mulhu': (0x33, 3, 0x01),
        'div':  (0x33, 4, 0x01), 'divu': (0x33, 5, 0x01),
        'rem':  (0x33, 6, 0x01), 'remu': (0x33, 7, 0x01),
    }
    I_ALU = {
        'addi': 0, 'slti': 2, 'sltiu': 3, 'xori': 4, 'ori': 6, 'andi': 7,
    }
    I_SHIFT = {
        'slli': (1, 0x00), 'srli': (5, 0x00), 'srai': (5, 0x20),
    }
    LOADS = {'lb': 0, 'lh': 1, 'lw': 2, 'lbu': 4, 'lhu': 5}
    STORES = {'sb': 0, 'sh': 1, 'sw': 2}
    BRANCHES = {'beq': 0, 'bne': 1, 'blt': 4, 'bge': 5, 'bltu': 6, 'bgeu': 7}
    FP_BIN = {
        'fadd.s': (0x00, 7), 'fsub.s': (0x04, 7),
        'fmul.s': (0x08, 7), 'fdiv.s': (0x0C, 7),
        'fsgnj.s': (0x10, 0), 'fsgnjn.s': (0x10, 1), 'fsgnjx.s': (0x10, 2),
        'fmin.s': (0x14, 0), 'fmax.s': (0x14, 1),
    }
    FP_CMP = {'feq.s': 2, 'flt.s': 1, 'fle.s': 0}
    FP_R4 = {'fmadd.s': 0x43, 'fmsub.s': 0x47, 'fnmsub.s': 0x4B, 'fnmadd.s': 0x4F}

    code_words = []
    for idx, (lineno, op, args) in enumerate(text_items):
        pc = TEXT_BASE + idx * 4
        try:
            if op in R_ALU:
                opc, f3, f7 = R_ALU[op]
                w = enc_r(opc, parse_reg(args[0]), f3, parse_reg(args[1]), parse_reg(args[2]), f7)
            elif op in I_ALU:
                imm = eval_imm(args[2], labels, pc)
                w = enc_i(0x13, parse_reg(args[0]), I_ALU[op], parse_reg(args[1]), imm)
            elif op in I_SHIFT:
                f3, f7 = I_SHIFT[op]
                sh = check_uimm(eval_imm(args[2], labels, pc), 5, f"{op} line {lineno}")
                w = enc_r(0x13, parse_reg(args[0]), f3, parse_reg(args[1]), sh, f7)
            elif op in LOADS:
                imm, rs1 = parse_mem_op(args[1], labels, pc)
                w = enc_i(0x03, parse_reg(args[0]), LOADS[op], rs1, imm)
            elif op == 'flw':
                imm, rs1 = parse_mem_op(args[1], labels, pc)
                w = enc_i(0x07, parse_freg(args[0]), 2, rs1, imm)
            elif op in STORES:
                imm, rs1 = parse_mem_op(args[1], labels, pc)
                w = enc_s(0x23, STORES[op], rs1, parse_reg(args[0]), imm)
            elif op == 'fsw':
                imm, rs1 = parse_mem_op(args[1], labels, pc)
                w = enc_s(0x27, 2, rs1, parse_freg(args[0]), imm)
            elif op in BRANCHES:
                target = eval_imm(args[2], labels, pc)
                w = enc_b(0x63, BRANCHES[op], parse_reg(args[0]), parse_reg(args[1]), target - pc)
            elif op == 'lui':
                imm = eval_imm(args[1], labels, pc)
                w = enc_u(0x37, parse_reg(args[0]), imm)
            elif op == 'auipc':
                imm = eval_imm(args[1], labels, pc)
                w = enc_u(0x17, parse_reg(args[0]), imm)
            elif op == 'jal':
                target = eval_imm(args[1], labels, pc)
                w = enc_j(0x6F, parse_reg(args[0]), target - pc)
            elif op == 'jalr':
                if len(args) == 2 and '(' in args[1]:
                    imm, rs1 = parse_mem_op(args[1], labels, pc)
                    rd = parse_reg(args[0])
                elif len(args) == 3:
                    rd = parse_reg(args[0])
                    rs1 = parse_reg(args[1])
                    imm = eval_imm(args[2], labels, pc)
                else:
                    raise ValueError(f"Bad jalr args: {args}")
                w = enc_i(0x67, rd, 0, rs1, imm)
            elif op in FP_BIN:
                f7, f3 = FP_BIN[op]
                w = enc_r(0x53, parse_freg(args[0]), f3, parse_freg(args[1]), parse_freg(args[2]), f7)
            elif op == 'fsqrt.s':
                w = enc_r(0x53, parse_freg(args[0]), 7, parse_freg(args[1]), 0, 0x2C)
            elif op in FP_CMP:
                w = enc_r(0x53, parse_reg(args[0]), FP_CMP[op], parse_freg(args[1]), parse_freg(args[2]), 0x50)
            elif op in FP_R4:
                w = enc_r4(FP_R4[op], parse_freg(args[0]), 7, parse_freg(args[1]), parse_freg(args[2]), parse_freg(args[3]))
            elif op == 'fmv.w.x' or op == 'fmv.s.x':
                w = enc_r(0x53, parse_freg(args[0]), 0, parse_reg(args[1]), 0, 0x78)
            elif op == 'fmv.x.w' or op == 'fmv.x.s':
                w = enc_r(0x53, parse_reg(args[0]), 0, parse_freg(args[1]), 0, 0x70)
            elif op == 'fcvt.s.w':
                w = enc_r(0x53, parse_freg(args[0]), 7, parse_reg(args[1]), 0, 0x68)
            elif op == 'fcvt.s.wu':
                w = enc_r(0x53, parse_freg(args[0]), 7, parse_reg(args[1]), 1, 0x68)
            elif op == 'fcvt.w.s':
                rm = 1 if (len(args) > 2 and args[2] == 'rtz') else 7
                w = enc_r(0x53, parse_reg(args[0]), rm, parse_freg(args[1]), 0, 0x60)
            elif op == 'fcvt.wu.s':
                rm = 1 if (len(args) > 2 and args[2] == 'rtz') else 7
                w = enc_r(0x53, parse_reg(args[0]), rm, parse_freg(args[1]), 1, 0x60)
            else:
                raise ValueError(f"Unsupported instruction: {op} {args}")
        except Exception as e:
            raise ValueError(f"Line {lineno} ({op} {args}): {e}") from e
        code_words.append(w)

    return {
        'entry': labels['cnn_entry'],
        'text_base': TEXT_BASE,
        'text': b''.join(struct.pack('<I', w) for w in code_words),
        'data_base': DATA_BASE,
        'data': bytes(data_bytes),
        'num_insts_static': len(code_words),
    }

def write_bin_pkg(pkg, out_path):
    # Format: magic(4) entry(4) text_base(4) text_len(4) data_base(4) data_len(4) text data
    hdr = struct.pack('<4sIIIII', b'RV32', pkg['entry'], pkg['text_base'], len(pkg['text']),
                      pkg['data_base'], len(pkg['data']))
    with open(out_path, 'wb') as f:
        f.write(hdr)
        f.write(pkg['text'])
        f.write(pkg['data'])

if __name__ == '__main__':
    pkg = assemble_file(sys.argv[1])
    write_bin_pkg(pkg, sys.argv[2])
    print(f"Assembled {pkg['num_insts_static']} instructions ({len(pkg['text'])}B text, {len(pkg['data'])}B data), entry=0x{pkg['entry']:x}")
