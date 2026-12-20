#include <stdio.h>
#include <stdlib.h>
#include <stdint.h>
#include <string.h>
#include <math.h>

#define MEM_SIZE (4 * 1024 * 1024)
#define INPUT_BASE 0x00100000u
#define REGION_BASE 0x00200000u
#define GUARD_SIZE 256u
#define GUARD_BYTE 0xA5u
#define RET_SENTINEL 0xDEADBEE0u

/* 32KB, 4-way, 64B line -> 128 sets */
#define CACHE_SETS 128
#define CACHE_WAYS 4
#define LINE_SHIFT 6

typedef struct {
    uint32_t tag[CACHE_SETS][CACHE_WAYS];
    uint8_t valid[CACHE_SETS][CACHE_WAYS];
    uint8_t lru[CACHE_SETS][CACHE_WAYS]; /* 0 = MRU, 3 = LRU */
    uint64_t accesses;
    uint64_t misses;
} Cache;

static inline void cache_init(Cache *c) {
    memset(c, 0, sizeof(*c));
}

static inline void cache_access(Cache *c, uint32_t addr) {
    c->accesses++;
    uint32_t line = addr >> LINE_SHIFT;
    uint32_t set = line & (CACHE_SETS - 1);
    uint32_t tag = line >> 7;

    int hit = -1;
    for (int w = 0; w < CACHE_WAYS; w++) {
        if (c->valid[set][w] && c->tag[set][w] == tag) {
            hit = w;
            break;
        }
    }
    if (hit >= 0) {
        uint8_t old_lru = c->lru[set][hit];
        for (int w = 0; w < CACHE_WAYS; w++) {
            if (c->valid[set][w] && c->lru[set][w] < old_lru) {
                c->lru[set][w]++;
            }
        }
        c->lru[set][hit] = 0;
        return;
    }

    c->misses++;
    int victim = -1;
    for (int w = 0; w < CACHE_WAYS; w++) {
        if (!c->valid[set][w]) {
            victim = w;
            break;
        }
    }
    if (victim < 0) {
        for (int w = 0; w < CACHE_WAYS; w++) {
            if (c->lru[set][w] == CACHE_WAYS - 1) {
                victim = w;
                break;
            }
        }
    }
    for (int w = 0; w < CACHE_WAYS; w++) {
        if (c->valid[set][w]) c->lru[set][w]++;
    }
    c->valid[set][victim] = 1;
    c->tag[set][victim] = tag;
    c->lru[set][victim] = 0;
}

static uint8_t mem[MEM_SIZE];
static Cache icache, dcache;

static inline float u2f(uint32_t u) {
    float f;
    memcpy(&f, &u, 4);
    return f;
}

static inline uint32_t f2u(float f) {
    uint32_t u;
    memcpy(&u, &f, 4);
    return u;
}

static inline int32_t sext(uint32_t val, int bits) {
    uint32_t shift = 32 - bits;
    return (int32_t)(val << shift) >> shift;
}

static uint32_t input_end_addr = 0;
static uint32_t text_base_g = 0, text_end_g = 0;

static inline void check_write_addr(uint32_t addr, uint32_t size, uint32_t pc) {
    if (addr + size > MEM_SIZE || addr < 0x00080000u ||
        (addr >= INPUT_BASE && addr < input_end_addr)) {
        fprintf(stderr, "ERROR: Illegal memory write at 0x%08x (size %u) from pc=0x%08x\n", addr, size, pc);
        exit(2);
    }
}

static inline void check_read_addr(uint32_t addr, uint32_t size, uint32_t pc) {
    if (addr + size > MEM_SIZE) {
        fprintf(stderr, "ERROR: Illegal memory read at 0x%08x (size %u) from pc=0x%08x\n", addr, size, pc);
        exit(2);
    }
}

int main(int argc, char **argv) {
    if (argc < 7) {
        fprintf(stderr, "Usage: %s <pkg.bin> <input.bin> <output.bin> <scale_a2> <ws_size> <out_size> [max_insts]\n", argv[0]);
        return 1;
    }
    const char *pkg_path = argv[1];
    const char *in_path = argv[2];
    const char *out_path = argv[3];
    uint32_t scale_a2 = (uint32_t)strtoul(argv[4], NULL, 0);
    uint32_t ws_size = (uint32_t)strtoul(argv[5], NULL, 0);
    uint32_t out_size = (uint32_t)strtoul(argv[6], NULL, 0);
    uint64_t max_insts = (argc >= 8) ? strtoull(argv[7], NULL, 0) : 200000000ULL;

    memset(mem, 0, sizeof(mem));
    cache_init(&icache);
    cache_init(&dcache);

    FILE *fp = fopen(pkg_path, "rb");
    if (!fp) { perror("open pkg"); return 1; }
    char magic[4];
    uint32_t hdr[5];
    if (fread(magic, 1, 4, fp) != 4 || memcmp(magic, "RV32", 4) != 0 || fread(hdr, 4, 5, fp) != 5) {
        fprintf(stderr, "Bad pkg header\n"); return 1;
    }
    uint32_t entry = hdr[0];
    uint32_t text_base = hdr[1], text_len = hdr[2];
    uint32_t data_base = hdr[3], data_len = hdr[4];
    if (fread(mem + text_base, 1, text_len, fp) != text_len) { fprintf(stderr, "Bad text\n"); return 1; }
    if (data_len > 0 && fread(mem + data_base, 1, data_len, fp) != data_len) { fprintf(stderr, "Bad data\n"); return 1; }
    fclose(fp);
    text_base_g = text_base;
    text_end_g = text_base + text_len;

    FILE *fin = fopen(in_path, "rb");
    if (!fin) { perror("open input"); return 1; }
    fseek(fin, 0, SEEK_END);
    long in_len = ftell(fin);
    fseek(fin, 0, SEEK_SET);
    if (fread(mem + INPUT_BASE, 1, (size_t)in_len, fin) != (size_t)in_len) { fprintf(stderr, "Bad input\n"); return 1; }
    fclose(fin);
    input_end_addr = INPUT_BASE + (uint32_t)in_len;

    /* Layout: Guard1 | Workspace | Guard2 | Output | Guard3 */
    uint32_t g1_addr = REGION_BASE;
    uint32_t ws_addr = g1_addr + GUARD_SIZE;
    uint32_t g2_addr = ws_addr + ws_size;
    uint32_t out_addr = g2_addr + GUARD_SIZE;
    uint32_t g3_addr = out_addr + out_size;
    if (g3_addr + GUARD_SIZE > MEM_SIZE) {
        fprintf(stderr, "Memory layout overflow\n"); return 1;
    }
    memset(mem + g1_addr, GUARD_BYTE, GUARD_SIZE);
    memset(mem + ws_addr, 0xCC, ws_size); /* uninitialized workspace pattern */
    memset(mem + g2_addr, GUARD_BYTE, GUARD_SIZE);
    memset(mem + out_addr, 0xDD, out_size); /* uninitialized output pattern */
    memset(mem + g3_addr, GUARD_BYTE, GUARD_SIZE);

    uint32_t x[32];
    float f[32];
    uint32_t x_init[32];
    uint32_t f_init[32];
    for (int i = 0; i < 32; i++) {
        x[i] = 0xCAFE0000u + (uint32_t)i;
        x_init[i] = x[i];
        f_init[i] = 0x3F800000u + (uint32_t)i * 0x100u;
        f[i] = u2f(f_init[i]);
    }
    x[0] = 0;
    x[1] = RET_SENTINEL; /* ra */
    x[2] = ws_addr + ws_size; /* sp at top of workspace */
    x_init[2] = x[2];
    x[10] = INPUT_BASE; /* a0 */
    x[11] = out_addr;   /* a1 */
    x[12] = scale_a2;   /* a2 */

    uint32_t pc = entry;
    uint64_t insts = 0;

    while (pc != RET_SENTINEL) {
        if (insts >= max_insts) {
            fprintf(stderr, "ERROR: Timeout (>%llu insts) at pc=0x%08x\n", (unsigned long long)max_insts, pc);
            return 3;
        }
        if (pc < text_base_g || pc >= text_end_g || (pc & 3)) {
            fprintf(stderr, "ERROR: PC out of .text bounds: 0x%08x\n", pc);
            return 2;
        }
        cache_access(&icache, pc);
        uint32_t insn;
        memcpy(&insn, mem + pc, 4);
        insts++;

        uint32_t opc = insn & 0x7Fu;
        uint32_t rd  = (insn >> 7) & 0x1Fu;
        uint32_t f3  = (insn >> 12) & 0x7u;
        uint32_t rs1 = (insn >> 15) & 0x1Fu;
        uint32_t rs2 = (insn >> 20) & 0x1Fu;
        uint32_t f7  = (insn >> 25) & 0x7Fu;
        uint32_t next_pc = pc + 4;

        switch (opc) {
        case 0x37: /* LUI */
            x[rd] = insn & 0xFFFFF000u;
            break;
        case 0x17: /* AUIPC */
            x[rd] = pc + (insn & 0xFFFFF000u);
            break;
        case 0x6F: { /* JAL */
            uint32_t imm = (((insn >> 31) & 1) << 20) |
                           (((insn >> 12) & 0xFF) << 12) |
                           (((insn >> 20) & 1) << 11) |
                           (((insn >> 21) & 0x3FF) << 1);
            x[rd] = next_pc;
            next_pc = pc + (uint32_t)sext(imm, 21);
            break;
        }
        case 0x67: { /* JALR */
            int32_t imm = sext(insn >> 20, 12);
            uint32_t target = (x[rs1] + (uint32_t)imm) & ~1u;
            x[rd] = next_pc;
            next_pc = target;
            break;
        }
        case 0x63: { /* BRANCH */
            uint32_t imm = (((insn >> 31) & 1) << 12) |
                           (((insn >> 7) & 1) << 11) |
                           (((insn >> 25) & 0x3F) << 5) |
                           (((insn >> 8) & 0xF) << 1);
            int take = 0;
            uint32_t a = x[rs1], b = x[rs2];
            switch (f3) {
                case 0: take = (a == b); break;
                case 1: take = (a != b); break;
                case 4: take = ((int32_t)a < (int32_t)b); break;
                case 5: take = ((int32_t)a >= (int32_t)b); break;
                case 6: take = (a < b); break;
                case 7: take = (a >= b); break;
                default: fprintf(stderr, "Bad branch f3=%u\n", f3); return 2;
            }
            if (take) next_pc = pc + (uint32_t)sext(imm, 13);
            break;
        }
        case 0x03: { /* LOAD */
            uint32_t addr = x[rs1] + (uint32_t)sext(insn >> 20, 12);
            uint32_t sz = (f3 == 0 || f3 == 4) ? 1 : ((f3 == 1 || f3 == 5) ? 2 : 4);
            check_read_addr(addr, sz, pc);
            cache_access(&dcache, addr);
            if ((addr & 63) + sz > 64) cache_access(&dcache, addr + sz - 1);
            switch (f3) {
                case 0: x[rd] = (uint32_t)(int32_t)(int8_t)mem[addr]; break;
                case 1: { int16_t v; memcpy(&v, mem + addr, 2); x[rd] = (uint32_t)(int32_t)v; break; }
                case 2: { uint32_t v; memcpy(&v, mem + addr, 4); x[rd] = v; break; }
                case 4: x[rd] = mem[addr]; break;
                case 5: { uint16_t v; memcpy(&v, mem + addr, 2); x[rd] = v; break; }
                default: fprintf(stderr, "Bad load f3=%u\n", f3); return 2;
            }
            break;
        }
        case 0x07: { /* FLW */
            uint32_t addr = x[rs1] + (uint32_t)sext(insn >> 20, 12);
            check_read_addr(addr, 4, pc);
            cache_access(&dcache, addr);
            if ((addr & 63) + 4 > 64) cache_access(&dcache, addr + 3);
            memcpy(&f[rd], mem + addr, 4);
            break;
        }
        case 0x23: { /* STORE */
            uint32_t imm = ((insn >> 25) << 5) | ((insn >> 7) & 0x1F);
            uint32_t addr = x[rs1] + (uint32_t)sext(imm, 12);
            uint32_t sz = (f3 == 0) ? 1 : (f3 == 1 ? 2 : 4);
            check_write_addr(addr, sz, pc);
            cache_access(&dcache, addr);
            if ((addr & 63) + sz > 64) cache_access(&dcache, addr + sz - 1);
            switch (f3) {
                case 0: mem[addr] = (uint8_t)x[rs2]; break;
                case 1: { uint16_t v = (uint16_t)x[rs2]; memcpy(mem + addr, &v, 2); break; }
                case 2: memcpy(mem + addr, &x[rs2], 4); break;
                default: fprintf(stderr, "Bad store f3=%u\n", f3); return 2;
            }
            break;
        }
        case 0x27: { /* FSW */
            uint32_t imm = ((insn >> 25) << 5) | ((insn >> 7) & 0x1F);
            uint32_t addr = x[rs1] + (uint32_t)sext(imm, 12);
            check_write_addr(addr, 4, pc);
            cache_access(&dcache, addr);
            if ((addr & 63) + 4 > 64) cache_access(&dcache, addr + 3);
            memcpy(mem + addr, &f[rs2], 4);
            break;
        }
        case 0x13: { /* OP-IMM */
            int32_t imm = sext(insn >> 20, 12);
            uint32_t sh = rs2;
            switch (f3) {
                case 0: x[rd] = x[rs1] + (uint32_t)imm; break;
                case 2: x[rd] = ((int32_t)x[rs1] < imm) ? 1u : 0u; break;
                case 3: x[rd] = (x[rs1] < (uint32_t)imm) ? 1u : 0u; break;
                case 4: x[rd] = x[rs1] ^ (uint32_t)imm; break;
                case 6: x[rd] = x[rs1] | (uint32_t)imm; break;
                case 7: x[rd] = x[rs1] & (uint32_t)imm; break;
                case 1: x[rd] = x[rs1] << sh; break;
                case 5: x[rd] = (f7 == 0x20) ? (uint32_t)((int32_t)x[rs1] >> sh) : (x[rs1] >> sh); break;
            }
            break;
        }
        case 0x33: { /* OP */
            uint32_t a = x[rs1], b = x[rs2];
            if (f7 == 0x01) { /* RV32M */
                switch (f3) {
                    case 0: x[rd] = (uint32_t)((int32_t)a * (int32_t)b); break;
                    case 1: x[rd] = (uint32_t)(((int64_t)(int32_t)a * (int64_t)(int32_t)b) >> 32); break;
                    case 2: x[rd] = (uint32_t)(((int64_t)(int32_t)a * (uint64_t)b) >> 32); break;
                    case 3: x[rd] = (uint32_t)(((uint64_t)a * (uint64_t)b) >> 32); break;
                    case 4: x[rd] = (b == 0) ? 0xFFFFFFFFu : ((a == 0x80000000u && b == 0xFFFFFFFFu) ? 0x80000000u : (uint32_t)((int32_t)a / (int32_t)b)); break;
                    case 5: x[rd] = (b == 0) ? 0xFFFFFFFFu : (a / b); break;
                    case 6: x[rd] = (b == 0) ? a : ((a == 0x80000000u && b == 0xFFFFFFFFu) ? 0u : (uint32_t)((int32_t)a % (int32_t)b)); break;
                    case 7: x[rd] = (b == 0) ? a : (a % b); break;
                }
            } else {
                switch (f3) {
                    case 0: x[rd] = (f7 == 0x20) ? (a - b) : (a + b); break;
                    case 1: x[rd] = a << (b & 31); break;
                    case 2: x[rd] = ((int32_t)a < (int32_t)b) ? 1u : 0u; break;
                    case 3: x[rd] = (a < b) ? 1u : 0u; break;
                    case 4: x[rd] = a ^ b; break;
                    case 5: x[rd] = (f7 == 0x20) ? (uint32_t)((int32_t)a >> (b & 31)) : (a >> (b & 31)); break;
                    case 6: x[rd] = a | b; break;
                    case 7: x[rd] = a & b; break;
                }
            }
            break;
        }
        case 0x43: { uint32_t rs3 = (insn >> 27) & 0x1F; f[rd] = fmaf(f[rs1], f[rs2], f[rs3]); break; }
        case 0x47: { uint32_t rs3 = (insn >> 27) & 0x1F; f[rd] = fmaf(f[rs1], f[rs2], -f[rs3]); break; }
        case 0x4B: { uint32_t rs3 = (insn >> 27) & 0x1F; f[rd] = fmaf(-f[rs1], f[rs2], f[rs3]); break; }
        case 0x4F: { uint32_t rs3 = (insn >> 27) & 0x1F; f[rd] = fmaf(-f[rs1], f[rs2], -f[rs3]); break; }
        case 0x53: { /* OP-FP */
            switch (f7) {
                case 0x00: f[rd] = f[rs1] + f[rs2]; break;
                case 0x04: f[rd] = f[rs1] - f[rs2]; break;
                case 0x08: f[rd] = f[rs1] * f[rs2]; break;
                case 0x0C: f[rd] = f[rs1] / f[rs2]; break;
                case 0x2C: f[rd] = sqrtf(f[rs1]); break;
                case 0x10: {
                    uint32_t a = f2u(f[rs1]), b = f2u(f[rs2]);
                    uint32_t s = (f3 == 0) ? (b & 0x80000000u) :
                                 (f3 == 1) ? (~b & 0x80000000u) : ((a ^ b) & 0x80000000u);
                    f[rd] = u2f((a & 0x7FFFFFFFu) | s);
                    break;
                }
                case 0x14: f[rd] = (f3 == 0) ? fminf(f[rs1], f[rs2]) : fmaxf(f[rs1], f[rs2]); break;
                case 0x50:
                    if (f3 == 2) x[rd] = (f[rs1] == f[rs2]) ? 1u : 0u;
                    else if (f3 == 1) x[rd] = (f[rs1] < f[rs2]) ? 1u : 0u;
                    else x[rd] = (f[rs1] <= f[rs2]) ? 1u : 0u;
                    break;
                case 0x60:
                    if (rs2 == 0) x[rd] = (uint32_t)(int32_t)(f3 == 1 ? truncf(f[rs1]) : rintf(f[rs1]));
                    else x[rd] = (uint32_t)(f3 == 1 ? truncf(f[rs1]) : rintf(f[rs1]));
                    break;
                case 0x68:
                    if (rs2 == 0) f[rd] = (float)(int32_t)x[rs1];
                    else f[rd] = (float)x[rs1];
                    break;
                case 0x70: x[rd] = f2u(f[rs1]); break;
                case 0x78: f[rd] = u2f(x[rs1]); break;
                default: fprintf(stderr, "Bad FP f7=0x%x at pc=0x%08x\n", f7, pc); return 2;
            }
            break;
        }
        default:
            fprintf(stderr, "Unknown opcode 0x%x (insn=0x%08x) at pc=0x%08x\n", opc, insn, pc);
            return 2;
        }
        x[0] = 0;
        pc = next_pc;
    }

    /* Verify guard bands */
    for (uint32_t i = 0; i < GUARD_SIZE; i++) {
        if (mem[g1_addr + i] != GUARD_BYTE) { fprintf(stderr, "ERROR: Guard1 corrupted at +%u\n", i); return 4; }
        if (mem[g2_addr + i] != GUARD_BYTE) { fprintf(stderr, "ERROR: Guard2 corrupted at +%u\n", i); return 4; }
        if (mem[g3_addr + i] != GUARD_BYTE) { fprintf(stderr, "ERROR: Guard3 corrupted at +%u\n", i); return 4; }
    }
    /* Verify ABI callee-saved registers */
    const int saved_x[] = {2, 8, 9, 18, 19, 20, 21, 22, 23, 24, 25, 26, 27};
    for (size_t i = 0; i < sizeof(saved_x)/sizeof(saved_x[0]); i++) {
        int r = saved_x[i];
        if (x[r] != x_init[r]) {
            fprintf(stderr, "ERROR: Callee-saved x%d clobbered (was 0x%08x, now 0x%08x)\n", r, x_init[r], x[r]);
            return 5;
        }
    }
    const int saved_f[] = {8, 9, 18, 19, 20, 21, 22, 23, 24, 25, 26, 27};
    for (size_t i = 0; i < sizeof(saved_f)/sizeof(saved_f[0]); i++) {
        int r = saved_f[i];
        if (f2u(f[r]) != f_init[r]) {
            fprintf(stderr, "ERROR: Callee-saved f%d clobbered\n", r);
            return 5;
        }
    }

    FILE *fout = fopen(out_path, "wb");
    if (!fout) { perror("open output"); return 1; }
    fwrite(mem + out_addr, 1, out_size, fout);
    fclose(fout);

    uint64_t total_misses = icache.misses + dcache.misses;
    uint64_t cost = insts + 15ULL * total_misses;
    printf("OK insts=%llu icache_miss=%llu dcache_miss=%llu cost=%llu\n",
           (unsigned long long)insts, (unsigned long long)icache.misses,
           (unsigned long long)dcache.misses, (unsigned long long)cost);
    return 0;
}
