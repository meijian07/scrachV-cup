# ScratchV杯（RV32IMF 汇编性能优化竞赛）项目交接文档

**更新时间**：2026-12-19（**Stage 2 专项优化、零 Python 离线调试工具、官方 `scratchv-env:22.04` Docker 镜像及 `clang/lld/qemu-riscv32` 6/6 全量验证均已完成**；Round 6 原版已自包含备份于 `scratchv-cup\bak_r6\`）  
**工作目录**：`C:\Users\meijian\.gemini\antigravity\scratch\scratchv-cup`  
**参赛账号 / 队伍**：`meijian` / `neuromancer`  
**目标赛场**：`http://121.43.140.139:5000/c/demo/`（`ScratchV杯`；注：`/c/riscv-ai/` 与 `/c/riscv-ai-2/` 为无关内部热身赛）

---

## 1. 赛事规则与线上状态

### 1.1 决赛安排与硬件/评分约束
- **Stage 2 线下决赛时间与环境**：`2026-12-20 13:00–16:00`（UTC+8），线下 **WSL** 环境（不联网、不能使用 AI），3 小时；必须提前携带已准备好的 Docker 镜像导出文件（`scratchv-env-22.04-docker.tar.gz`）、代码与工具。决赛题目与 Stage 1 相同（`FWHT / Conv2D / SpGEMM`），采用另一组 10 个隐藏数据点逐点独立判定、独立给分，决赛成绩为最终排名唯一依据。
- **官方决赛说明 PDF**：[media_1797007395873_2479e653.pdf](file:///C:/Users/meijian/.gemini/antigravity/brain/a36baae6-e49d-4d0c-8c44-487b5ab01e06/.user_uploaded/media_1797007395873_2479e653.pdf)
- **后端编译命令**：
  ```bash
  clang --target=riscv32-linux-gnu -march=rv32imf -mabi=ilp32 -nostdlib -static -fuse-ld=lld -Wl,--no-relax wrapper.s player.s -o execute.elf
  ```
- **核心规范与硬限制**：
  - 提交 `.s` 源码大小 `<= 262,144` 字节（`256KB`）。Stage 1 配额为每人每天 `99` 次、成功提交冷却 `120` 秒；**Stage 2 决赛提交次数不限，以所有有效提交中分数最高的一次为准**。
  - 必须包含 `.option norvc` 与 `.globl cnn_entry`，使用普通 `ret` 返回，并严格保存/恢复 callee-saved 寄存器（`ra, sp, s0..s11, fs0..fs11`）。
  - **禁止项**：`c.*` 压缩指令、`f*.d` 双精度浮点指令、`.balign` / `.p2align` / `.2byte`、在 `.text` 中放数据（常量查表需放 `.data` / `.rodata` / `.bss`，本仓库产物保持 `0B data`）、`.incbin` / `.include`、重复符号标签（`duplicate labels`）。
  - 必须与规模无关（通用寄存器/内存逻辑，不能针对单一固定尺寸硬编码作弊）；输入输出缓冲区前后有 `256B` 保护带（guard bands）。
  - **评测时限**：单点 qemu `15s`、单点指令计数 `60s`、整次提交预算 `180s`。
- **计分代价模型**：
  - `cost = dynamic_insts + 15 * (I$m + D$m)`
  - 缓存规格：32KB 4-way 64B line LRU 指令缓存（I$）与数据缓存（D$）。

### 1.2 三道赛题规格与精度要求
| 题目 | 分值 | 输入规模与特性 | Workspace (`WS`) | 精度要求 |
| :--- | :--- | :--- | :--- | :--- |
| **FWHT** | 30 | `N ∈ [4, 65536]`（2 的幂） | `max(1024, 8 * N)`（`1KB–512KB`） | `rtol=1e-4, atol=1e-3` |
| **Conv2D** | 30 | SAME padding, stride=1, `K ∈ {3, 5}`, `feat ∈ [192, 2048]`, `wt = Cout*Cin*K*K ∈ [72, 400]`, `out ∈ [128, 2048]` | `max(8192, 8*(6 + feat + wt))`（`8KB–19.2KB`） | `rtol=1e-4, atol=1e-4` |
| **SpGEMM** | 40 | `[M, K, N, nnzA, nnzB]`，COO 行非降序，`nnzA+nnzB ∈ [256, 4096]`，`M*N ∈ [768, 4096]`，85%–97% 稀疏度 | `max(8192, 8*(5 + 3*(nnzA+nnzB)))`（`8KB–96KB`） | `rtol=1e-4, atol=1e-4` |

- **由官方范围直接推出的 Stage 2 结构红利（若放弃兼顾 Stage 1 做专项版）**：
  - **Stage 1 成绩不带入 Stage 2**，决赛按 10 个固定隐藏点重测重排（相邻点可能跳档）。
  - **Conv2D**：由 `Cout·Cin·K·K ∈ [72, 400]` 可推出 `K=3` 时 `Cin·Cout ∈ [8, 44]`、`K=5` 时 `Cin·Cout ∈ [3, 16]`；特征图 `<= 8KB`、权重 `<= 1.6KB`、输出 `<= 8KB`，但 `WS` 仅 `8KB–19.2KB`。一阶段服务于 `Cin·Cout >= 64/128` 的 `wino1d`、`2x2_k3_fast` 等在 Stage 2 几乎不命中，裁掉后可释放超 `60KB` 代码空间专攻小通道 `K=5` 与 `K=3`。
  - **FWHT**：`N=65536` 输入/输出各 `256KB`，而 `WS = 8*N` 高达 `512KB`，空间完全充裕。
  - **SpGEMM**：`M·N ∈ [768, 4096]` 意味着稠密输出 `C` 永远只有 `3KB–16KB`（可 100% 常驻 32KB L1 D$），且 `nnzA+nnzB >= 256`，小规模冷路径 `Path 0a/0b` 不再命中。

### 1.3 线上与最终决赛成绩
- **Stage 2 线下决赛最终结果（`2026-12-20`）**：
  - **最终排名**：**第 7 名**
  - **主力版 `out/`**：**`80` 分**
  - **保底版 `bak_r6/out/`**：**`77` 分**（`out/` 净赢 **`+3` 分**）
  - 赛后复盘与便携测试集见 [POSTMORTEM.md](./POSTMORTEM.md) 与 [tests/](./tests/)。
- **Stage 1 `/c/demo/` 历史提交记录（Round 6，`2026-12-18`）**：
  - `fwht`: `#1163`（`10/10 全部通过`，**`27.4122 / 30`**，由 `27.3954` 提升）
  - `conv2d`: `#1164`（`10/10 全部通过`，**`22.4901 / 30`**，由 `21.1529` 提升）
  - `spgemm`: `#1165`（`10/10 全部通过`，本轮 `35.61 / 40`，榜单保留历史最优 **`35.8123 / 40`**）
  - **线上排名**：`#8 / 23`，总分 **`85.7146 / 100`**（累计 `31` 次提交，Stage 1）。

---

## 2. 性能演进数据对比（实测验证）

### 2.1 Stage 2 基准 (`rv32sim\bench2.py`) 汇总

| 题目 | Initial 基线 | Round 6（线上提交版） | **Stage 2 专项版（当前最新）** | 相对 Round 6 降幅 | 相对 Initial 降幅 | 用例通过与几何均值 (`geomean`) |
| :--- | :---: | :---: | :---: | :---: | :---: | :--- |
| **FWHT** | `5,549,145` | `3,527,901` (`9,615.9`) | **`3,497,479`** (`9,586.5`) | **-30,422 (-0.86%)** | **-36.97%** | 15/15 PASS, `geomean=9586.5` |
| **Conv2D** | `1,546,933` | `1,097,660` (`46,813.9`) | **`1,082,331`** (`46,201.0`) | **-15,329 (-1.40%)** | **-30.03%** | 20/20 PASS, `geomean=46201.0`（随机压测 `geomean=43852.1`, vs R6 `-6.09%`） |
| **SpGEMM** | `674,866` | `619,323` (`35,097.3`) | **`618,258`** (`35,050.4`) | **-1,065 (-0.17%)** | **-8.39%** | 13/13 PASS, `geomean=35050.4`（随机压测 `geomean=34912.8`, vs R6 `-0.63%`） |

### 2.2 Stage 1 基准 (`rv32sim\bench.py`，含 `samples/*` 回归校验)

| 题目 | Round 6 `total_cost` (`geomean`) | **Stage 2 专项版 `total_cost` (`geomean`)** | 用例通过情况 | 说明 |
| :--- | :---: | :---: | :---: | :--- |
| **FWHT** | `71,193` (`1,485.4`) | **`71,193`** (`1,485.4`) | 11/11 PASS | 含 `sample_N4` (`79`)，`N<=2048` 零回退 |
| **Conv2D** | `1,552,088` (`44,646.3`) | **`2,113,905`** (`57,973.0`) | 11/11 PASS | 刻意裁去 Stage 1 大通道 `wino1d`/`2x2_k3_fast` 换取 Stage 2 提速 |
| **SpGEMM** | `267,051` (`9,790.3`) | **`267,996`** (`10,120.1`) | 11/11 PASS | 含 `sample_6x2x1_6+2` (`601`)，已裁去 `Path 0a/0b` |

> [!NOTE]
> 若需恢复 Stage 1/Round 6 提交版（`/c/demo/` 线上 `85.7146`），优先直接从工作区自包含备份 `C:\Users\meijian\.gemini\antigravity\scratch\scratchv-cup\bak_r6\` 复制回 `src\` 与 `out\`（历史存档副本亦保留于 `C:\Users\meijian\.gemini\antigravity\brain\14c2ed17-1a29-4f18-8d11-2cf86ed552ed\scratch\bak_r6\`）；切勿直接将 Stage 2 专项版覆盖提交至一阶段 `/c/demo/`。

### 2.3 Stage 2 专项版各题实测明细
- **FWHT (`bench2.py`, total=`3,497,479`, vs R6 `-30,422`)**：
  - `N=4..8192` 全面保持 R6 水平（`N=4096`: `83,846 -> 83,831`），三大规模核心收益：`N=16384: 423,390 -> 412,172`（`D$m: 3,691 -> 2,948`, `-11,218`）、`N=32768: 887,532 -> 873,269`（`D$m: 7,911 -> 7,044`, `-14,263`）、`N=65536: 1,882,861 -> 1,877,935`（`insts: 1,637,461 -> 1,632,490`, `-4,926`）。
  - 边界用例补充验证：`N=1` (`cost=133`)、`N=2` (`cost=154`)、`N=131072` (`cost=5,255,604`, 10.3% tol) 全部 PASS。
- **Conv2D (`bench2.py`, total=`1,082,331`, vs R6 `-15,329`)**：
  - 全部 20 例（均 PASS）：`1x8x8_c4->4_k3: 15910`, `1x8x6_c4->6_k3: 15913`, `1x16x16_c2->4_k3: 30017`, `1x16x16_c4->4_k3: 57951`, `1x16x16_c8->4_k3: 112594`, `1x16x16_c4->8_k3: 99318`, `2x8x8_c8->4_k3: 56184`, `1x12x12_c6->6_k3: 70832`, `1x16x16_c2->8_k3: 55788`, `1x8x8_c16->2_k3: 29197`, `4x8x8_c2->4_k3: 29773`, `1x24x24_c3->3_k3: 78070`, `1x14x14_c2->5_k3: 29368`, `3x8x8_c4->4_k3: 43548`, `1x16x16_c4->4_k5: 127604`, `1x16x16_c1->4_k5: 36292`, `1x32x16_c1->3_k5: 57103`, `2x16x16_c2->2_k5: 69018`, `1x8x8_c8->2_k5: 29765`, `1x10x10_c3->4_k5: 38086`。
  - 边界用例：[test_conv2d_edge.py](file:///C:/Users/meijian/.gemini/antigravity/brain/14c2ed17-1a29-4f18-8d11-2cf86ed552ed/scratch/test_conv2d_edge.py) 16/16 PASS（`1x14x14 c3->5 k5` 降至 `101,721`）。
- **SpGEMM (`bench2.py`, total=`618,258`, vs R6 `-1,065`)**：
  - 全部 13 例（均 PASS）：`96x64x8: 15558`, `128x128x32: 45822`, `128x256x32: 143688`, `64x64x16: 17012`, `48x96x16: 11322`, `256x64x16: 33362`, `32x128x32: 38787`, `128x32x24: 25582`, `64x256x64: 130718`, `170x128x24: 68039`, `512x32x8: 29877`, `96x48x32: 41932`, `64x128x48: 16559`。
  - 边界用例：[test_spgemm_edge.py](file:///C:/Users/meijian/.gemini/antigravity/brain/14c2ed17-1a29-4f18-8d11-2cf86ed552ed/scratch/test_spgemm_edge.py) 12/12 PASS。
- **全范围随机压测与薄弱区复核（264 + 320 例，[fuzz_report.md](file:///C:/Users/meijian/.gemini/antigravity/brain/14c2ed17-1a29-4f18-8d11-2cf86ed552ed/scratch/fuzz_report.md)）**：FWHT 正常 15/15 PASS（S2 胜 6 / R6 0）；Conv2D 正常 114/114 PASS（`>1%` 分发偏差 **`0`**，geomean `47,014.5 → 43,852.1`，S2 胜 78 / R6 42，极端 Winograd 压测 11 例超差）；薄弱区 320 例 **`320/320` 全过**（`K=5` geomean `60,814.2 → 56,684.8` 抹平 `W=5/6` 与 `Cout=1` `16%–47.7%` 短板；窄图 `K=3` `43,466.4` vs R6 `47,846.5`）；SpGEMM **100/100 PASS**（最差仅 `0.3% tol`，`>1%` 分发偏差 **15 → 5**，geomean `35,121.2 → 34,912.8`，S2 胜 89 / R6 11）。

---

## 3. 文件资产与静态合规状态

### 3.1 核心生成器与汇编产物（Stage 2 专项版均已通过静态合规审计）
| 文件 | 大小 | 说明 / 静态统计 |
| :--- | :---: | :--- |
| [gen_fwht.py](file:///C:/Users/meijian/.gemini/antigravity/scratch/scratchv-cup/src/gen_fwht.py) | `43,980B` | FWHT Stage 2 汇编生成器（`N=16384/32768` 4-way 超级块 + `N=65536` `ra,s3..s11` Half-B 缓存） |
| [fwht.s](file:///C:/Users/meijian/.gemini/antigravity/scratch/scratchv-cup/out/fwht.s) | `174,990B` | `7,259` 条指令，`29,036B` text，`0B` data |
| [gen_conv2d.py](file:///C:/Users/meijian/.gemini/antigravity/scratch/scratchv-cup/src/gen_conv2d.py) | `36,150B` | Conv2D Stage 2 主调度生成器（已移除 `wino1d` 与 `2x2_k3_fast`，紧缩冷 `mk_4x*`，精调 K=3 分发门限） |
| [ws_k3_emit.py](file:///C:/Users/meijian/.gemini/antigravity/scratch/scratchv-cup/src/ws_k3_emit.py) | `26,649B` | `conv2d_ws_k3` 权重常驻路径（`Cin∈{2,3,4}` 单趟解交织转置 + `nr1` 3x 展开边缘） |
| [direct_emit.py](file:///C:/Users/meijian/.gemini/antigravity/scratch/scratchv-cup/src/direct_emit.py) | `57,091B` | Direct Stage 2 发射器（`Cin∈{1,2,4}` `pad==2` 转置、`K=5 NR=2 NH=2` + `2x5/2x6/1x12_k5` 内核） |
| [wino4x4_k3_emit.py](file:///C:/Users/meijian/.gemini/antigravity/scratch/scratchv-cup/src/wino4x4_k3_emit.py) | `51,915B` | Winograd `F(4x4,3x3)` 发射器（新增 `CB % 4 == 0` 无尾循环展开 + 紧凑 `u=0` peel） |
| [wino1d_emit.py](file:///C:/Users/meijian/.gemini/antigravity/scratch/scratchv-cup/src/wino1d_emit.py) | `38,755B` | **未接入 Stage 2 主代码**：仅保留于磁盘（原 Stage 1 组件） |
| [conv2d.s](file:///C:/Users/meijian/.gemini/antigravity/scratch/scratchv-cup/out/conv2d.s) | `258,553B` | `15,279` 行，`14,658` 条指令，`58,632B` text，`0B` data（距离 256KB 上限余 **`3,591B`**） |
| [gen_spgemm.py](file:///C:/Users/meijian/.gemini/antigravity/scratch/scratchv-cup/src/gen_spgemm.py) | `50,947B` | SpGEMM Stage 2 汇编生成器（移除 `Path 0a/0b/Path 3`、前端 `Path 2B`、`ROWA_SCAN_THRESH=7`、`Path 1` 13-row `q4`、`nnzB>=7K/nnzA>=3K`、`Path 2B nnzA>=5K` 且移除 `nnzB<K` 跳过） |
| [spgemm.s](file:///C:/Users/meijian/.gemini/antigravity/scratch/scratchv-cup/out/spgemm.s) | `55,619B` | `2,815` 行，`2,639` 条指令，`10,556B` text，`0B` data |
| [asm.py](file:///C:/Users/meijian/.gemini/antigravity/scratch/scratchv-cup/rv32sim/asm.py) | `21,116B` | 本地 RV32IMF 汇编器（含重复 label 检测） |

- **合规性核验结果（[audit_r6.py](file:///C:/Users/meijian/.gemini/antigravity/brain/14c2ed17-1a29-4f18-8d11-2cf86ed552ed/scratch/audit_r6.py)）**：3 份 `.s` 产物全部满足 `<= 262,144B`、`norvc=True`、`globl=True`、`ret=True`、`data=0B`、`dup=[]`、`bad_dir=[]`、`bad_inst=[]`。

### 3.2 离线调试工具、Docker 交付件与官方工具链实测结果
| 文件 | 大小 | 说明 |
| :--- | :---: | :--- |
| [offline_tool.py](file:///C:/Users/meijian/.gemini/antigravity/scratch/scratchv-cup/offline_tool.py) | `26,196B` | 纯标准库便携调试工具（`audit` / `run-bin` / `test-shape` / `probe-engines` / `rebuild` / `bench` / 中文菜单 `interactive`） |
| [DEBUG_MENU.bat](file:///C:/Users/meijian/.gemini/antigravity/scratch/scratchv-cup/DEBUG_MENU.bat) | `81B` | Windows 双击启动零 Python 中文调试菜单 |
| [debug_menu.sh](file:///C:/Users/meijian/.gemini/antigravity/scratch/scratchv-cup/debug_menu.sh) | `516B` | Linux / WSL / Docker 容器内零 Python 中文调试菜单 |
| [setup_linux.sh](file:///C:/Users/meijian/.gemini/antigravity/scratch/scratchv-cup/setup_linux.sh) | `1,170B` | 容器内一键编译 Linux `rv32sim/sim`、执行静态审计并校验 `samples/*` |
| [START_DOCKER.bat](file:///C:/Users/meijian/.gemini/antigravity/scratch/scratchv-cup/START_DOCKER.bat) | `1,083B` | Windows 一键启动并挂载当前目录进入 `scratchv-env:22.04` 容器 |
| [OFFLINE_DEBUG.md](file:///C:/Users/meijian/.gemini/antigravity/scratch/scratchv-cup/OFFLINE_DEBUG.md) | `4,742B` | 面向零 Python 使用者的现场离线调试速查手册 |
| [scratchv-env-22.04-docker.tar.gz](file:///C:/Users/meijian/.gemini/antigravity/scratch/scratchv-cup/scratchv-env-22.04-docker.tar.gz) | `305,274,627B` | 官方离线 Docker 镜像包（`scratchv-env:22.04`，ID `0f766ef31e47`） |
| [bench.py](file:///C:/Users/meijian/.gemini/antigravity/scratch/scratchv-cup/rv32sim/bench.py) | 跨平台已适配 | 自动识别 Windows `rv32sim/sim.exe` 与 Linux/WSL/Docker `rv32sim/sim` |
| `rv32sim/sim` & `rv32sim/sim.exe` | 已编译 | Linux（容器内编译）与 Windows 双平台周期精确仿真器 |
| `bak_r6/out/{fwht,conv2d,spgemm}.s` | `205,568B` / `260,810B` / `67,596B` | 自包含 Round 6 保底汇编产物（同步含 `bak_r6/src/`） |

- **官方 `scratchv-env:22.04` 容器预演（2026-12-19 已实测）**：
  - 环境版本：`Ubuntu 22.04`、`clang 14.0.0-1ubuntu1.1`、`qemu-riscv32 6.2.0`、`Python 3.10.12`。
  - 容器内 `bash setup_linux.sh` 与 `bench2.py` 全量 PASS，代价与 Windows 端逐位一致。
  - 使用官方完全一致的编译链接参数（`clang --target=riscv32-linux-gnu -march=rv32imf -mabi=ilp32 -nostdlib -static -fuse-ld=lld -Wl,--no-relax`）+ `qemu-riscv32` 搭配严格 ABI（`sp, s0..s11, fs0..fs11`）与 6×256B 金丝雀保护带测试，**6/6 全部通过**（均 `<= 0.1% tol`）：

| 汇编产物 | 编译链接结果 (`ELF` 大小) | ABI + 6×256B 保护带 | `qemu-riscv32` 样本校验 |
| :--- | :---: | :---: | :---: |
| [out/fwht.s](file:///C:/Users/meijian/.gemini/antigravity/scratch/scratchv-cup/out/fwht.s) | `36,320B` | PASS | PASS |
| [out/conv2d.s](file:///C:/Users/meijian/.gemini/antigravity/scratch/scratchv-cup/out/conv2d.s) | `88,480B` | PASS | PASS |
| [out/spgemm.s](file:///C:/Users/meijian/.gemini/antigravity/scratch/scratchv-cup/out/spgemm.s) | `28,628B` | PASS | PASS |
| [bak_r6/out/fwht.s](file:///C:/Users/meijian/.gemini/antigravity/scratch/scratchv-cup/bak_r6/out/fwht.s) | `41,632B` | PASS | PASS |
| [bak_r6/out/conv2d.s](file:///C:/Users/meijian/.gemini/antigravity/scratch/scratchv-cup/bak_r6/out/conv2d.s) | `92,424B` | PASS | PASS |
| [bak_r6/out/spgemm.s](file:///C:/Users/meijian/.gemini/antigravity/scratch/scratchv-cup/bak_r6/out/spgemm.s) | `32,972B` | PASS | PASS |

### 3.3 备份与辅助验证脚本位置
- **首选随身备份（已自包含在工作区内）**：`C:\Users\meijian\.gemini\antigravity\scratch\scratchv-cup\bak_r6\`（拷贝整个 `scratchv-cup\` 到 U 盘即可自带 Round 6 完整 `src\` 与 `out\`）。
- 历史存档目录：`C:\Users\meijian\.gemini\antigravity\brain\14c2ed17-1a29-4f18-8d11-2cf86ed552ed\scratch\bak_r4\`、`bak_r5\` 与 `bak_r6\`。
- 边界与审计脚本：
  - [test_fwht_edge.py](file:///C:/Users/meijian/.gemini/antigravity/brain/14c2ed17-1a29-4f18-8d11-2cf86ed552ed/scratch/test_fwht_edge.py)
  - [test_conv2d_edge.py](file:///C:/Users/meijian/.gemini/antigravity/brain/14c2ed17-1a29-4f18-8d11-2cf86ed552ed/scratch/test_conv2d_edge.py)
  - [test_spgemm_edge.py](file:///C:/Users/meijian/.gemini/antigravity/brain/14c2ed17-1a29-4f18-8d11-2cf86ed552ed/scratch/test_spgemm_edge.py)
  - [compare_r6_conv2d.py](file:///C:/Users/meijian/.gemini/antigravity/brain/14c2ed17-1a29-4f18-8d11-2cf86ed552ed/scratch/compare_r6_conv2d.py)
  - [audit_r6.py](file:///C:/Users/meijian/.gemini/antigravity/brain/14c2ed17-1a29-4f18-8d11-2cf86ed552ed/scratch/audit_r6.py)

---

## 4. Round 5/6 核心优化架构与已排除的“死胡同”

### 4.1 FWHT
- **有效架构**：27 FP 寄存器缓存 Half-B scatter 路径（`N=65536`）、`N >= 16384` Pass 1 2x 展开、紧凑 `4+4` 结构 `N=16` 内核、`N <= 4096` 接近 L1 与指令下界。
- **Stage 2 瓶颈定位（实测）**：`N=16384/32768/65536` 的 `D$m` 比两趟理论下界分别多出 `+1,131 / +2,279 / +4,426` 次（对应 `+17k / +34k / +66k` 代价），根因是 Pass 2 按 `4096B` 跨块触发 4-way D$ 组冲突以及栈缓冲二次搬运。
- **已验证死胡同 / 约束**：`N >= 4096` 循环体超过 RISC-V 13-bit 分支跳转范围（`-4224B`），必须保持 `beq + j`。

### 4.2 Conv2D
- **Round 5/6 有效架构**：
  - `conv2d_ws_k3` 权重常驻滑窗路径（[ws_k3_emit.py](file:///C:/Users/meijian/.gemini/antigravity/scratch/scratchv-cup/src/ws_k3_emit.py)）。
  - `wino4x4_k3` `{0, ±1, ±2, ∞}` 变换 + `k2` SGEMM（[wino4x4_k3_emit.py](file:///C:/Users/meijian/.gemini/antigravity/scratch/scratchv-cup/src/wino4x4_k3_emit.py)）。
  - `wino1d` 无缩放 `G5` + 缩放 `AT5` + `CB=32` 配合切片 zig-zag 往返遍历（[wino1d_emit.py](file:///C:/Users/meijian/.gemini/antigravity/scratch/scratchv-cup/src/wino1d_emit.py)）；`emit_microkernel` `k4` 展开与零栈 `Cin==2` `emit_2x2_k3_fast`（[gen_conv2d.py](file:///C:/Users/meijian/.gemini/antigravity/scratch/scratchv-cup/src/gen_conv2d.py)）。
- **已验证死胡同（切勿重复尝试）**：
  - **2D/1D Winograd 在 Stage 2 小通道范围内全面败退**：实测 `wino23` (`F(2x2,3x3)`)、`wino2x2` (`F(2x2,5x5)`)、`wino_k5` (`F(4x4,5x5)`)、`wino35`、`wino1d` 在 Stage 2 的 20 个用例上均显著慢于 `direct`/`ws_k3`（仅大通道 `wino4x4_k3` 在 `16x16_c8->4/c4->8` 胜出）。Round 6 基线四引擎调度总分 `1,097,660` 距四引擎 Oracle `1,097,373` 仅差 `287`（当前 Stage 2 专项版已进一步优化至 `1,080,059`）。
  - `wino1d` fused-kh `U_all`（L1 D$ 抖动 + 破坏 `4x6` 列合并）、`wino4x4_k3` R4 `{0,±0.5,±2,∞}` 节点及 `w3k_sgemm36_nt` `k4` 尾循环均实测回退。

### 4.3 SpGEMM
- **Round 5/6 有效架构**：Path 0a/0b 置冷、Path 1 去 `lla` 并合并 `.L_ck_multi`、Path 2B `8B rowinfoB` + 条件 `B_aos` + 16-entry ladder。
- **Stage 2 分发核实**：对 13 个 Stage 2 用例的 Path 1 / Path 2A / Path 2B Oracle 对比显示，当前自动调度与 Oracle 仅差 `-16`（Path 2A/2B 切换）和 `+47`（误切 Path 1 会回退）。
- **已验证死胡同**：`Path 2B Inline-1`（`len_B >= 2` 显著回退）、降 `LAZY_Z_THRESH < 40960`、正向 `rowA` scatter、稠密 `Path 3`（85%–97% 稀疏度不触发）。

---

## 5. 离线调试与本地验证命令参考

### 5.1 WSL / Docker 现场零 Python 流程（推荐）
- **Windows 快速入口**：双击 [START_DOCKER.bat](file:///C:/Users/meijian/.gemini/antigravity/scratch/scratchv-cup/START_DOCKER.bat) 进入容器；或在本地双击 [DEBUG_MENU.bat](file:///C:/Users/meijian/.gemini/antigravity/scratch/scratchv-cup/DEBUG_MENU.bat) 打开中文交互菜单。
- **WSL / Linux 离线导入与启动**：
```bash
# 1. 导入官方离线镜像（首次执行）
docker load -i scratchv-env-22.04-docker.tar.gz

# 2. 启动并挂载当前 scratchv-cup 目录（WSL 原生目录建议加 --user $(id -u):$(id -g) 避免 root 属主）
docker run --rm -it -v "$PWD":/work -w /work scratchv-env:22.04 bash

# 3. 容器内一键编译 Linux 仿真器 + 审计 + 跑样本 + 官方工具链复核，并启动零 Python 中文菜单
bash setup_linux.sh
bash debug_menu.sh
```
- **`offline_tool.py` 常用子命令**（容器内 `python3`，Windows `python`）：
```bash
python3 offline_tool.py audit                          # 静态合规审计
python3 offline_tool.py run-bin auto data/input.bin    # 支持 data/ 目录及容器内 Windows/WSL 路径自动映射
python3 offline_tool.py test-shape conv2d ...          # 按指定尺寸构造测试
python3 offline_tool.py probe-engines conv2d ...       # 对比各引擎/路径（SpGEMM 仅在敏感区间扫描 ROWA_SCAN_THRESH）
python3 offline_tool.py rebuild                        # 重新生成三题汇编并审计
python3 offline_tool.py bench                          # 运行基准测试
python3 offline_tool.py verify-official                # 官方 clang+lld+qemu-riscv32 复核 6 份汇编（ABI + 6x256B 保护带）
```

### 5.2 Windows PowerShell 5.1 开发与全量基准命令

> [!NOTE]
> Windows PowerShell 5.1 不支持 `&&`，请使用分号 `;` 分隔命令并在关键步骤检查 `$LASTEXITCODE`。

在工作目录 `C:\Users\meijian\.gemini\antigravity\scratch\scratchv-cup` 下执行：

```powershell
# 1. 重新生成三题汇编
python src\gen_fwht.py; python src\gen_conv2d.py; python src\gen_spgemm.py

# 2. 运行 Stage 2 基准测评
python rv32sim\bench2.py fwht out\fwht.s
python rv32sim\bench2.py conv2d out\conv2d.s
python rv32sim\bench2.py spgemm out\spgemm.s

# 3. 运行 Stage 1 基准测评
python rv32sim\bench.py fwht out\fwht.s
python rv32sim\bench.py conv2d out\conv2d.s
python rv32sim\bench.py spgemm out\spgemm.s

# 4. 运行边界测试与静态合规审计
python C:\Users\meijian\.gemini\antigravity\brain\14c2ed17-1a29-4f18-8d11-2cf86ed552ed\scratch\test_fwht_edge.py
python C:\Users\meijian\.gemini\antigravity\brain\14c2ed17-1a29-4f18-8d11-2cf86ed552ed\scratch\test_conv2d_edge.py
python C:\Users\meijian\.gemini\antigravity\brain\14c2ed17-1a29-4f18-8d11-2cf86ed552ed\scratch\test_spgemm_edge.py
python C:\Users\meijian\.gemini\antigravity\brain\14c2ed17-1a29-4f18-8d11-2cf86ed552ed\scratch\audit_r6.py
```

---

## 6. Stage 2 专项化新增成果与 12-20 线下决赛清单

### 6.1 本轮 Stage 2 专项优化新增落地架构（已验证）
1. **FWHT（[gen_fwht.py](file:///C:/Users/meijian/.gemini/antigravity/scratch/scratchv-cup/src/gen_fwht.py)）**：
   - 保留 `N <= 8192` 全套高速内联内核不动；`N >= 16384` 进入 64B 对齐子栈帧保存 `ra, s3..s11`。
   - `N = 16384` 采用 `4 × fwht4096`（16KB 超级块）+ `R4(16KB)`；`N = 32768` 采用 `4 × fwht8192`（32KB 超级块）+ `R4(32KB)`；`N = 65536` 在 `.L_big_b64_scatter` 中追加用 `ra, s3..s11` 寄存器缓存 10 个 Half-B 浮点，减少 5,120 条栈搬运。
2. **Conv2D（[gen_conv2d.py](file:///C:/Users/meijian/.gemini/antigravity/scratch/scratchv-cup/src/gen_conv2d.py), [direct_emit.py](file:///C:/Users/meijian/.gemini/antigravity/scratch/scratchv-cup/src/direct_emit.py), [ws_k3_emit.py](file:///C:/Users/meijian/.gemini/antigravity/scratch/scratchv-cup/src/ws_k3_emit.py), [wino4x4_k3_emit.py](file:///C:/Users/meijian/.gemini/antigravity/scratch/scratchv-cup/src/wino4x4_k3_emit.py)）**：
   - **Stage 2 裁枝**：移出不命中的 `wino1d`、`2x2_k3_fast` 与冷 `W<=5` / `4x6_k5` / `left4_4_k3` 满行/冗余内核；保留 `tiny_direct` 与紧缩后 `im2col` 保证全尺寸任意边界正确。
   - **`K=5` `NH=2` 双行共享**：新增 `2x4_nh2_k5`（`fmul_init=True`）、`left2_4_nh2_k5`、`right2_4_nh2_k5`，并通过 `.L_dn_int2_dual_lp` 双子条带调度在 `Cin >= 2, H >= 6, W >= 16` 上覆盖 `2x8`；增加 `Cin∈{1,2,4}` `pad==2` 快速立即偏移转置。
   - **`ws_k3` & `wino4x4_k3`**：增加 `Cin∈{2,3,4}` 单趟解交织转置、`nr1` 三倍宽展开滑窗及 `w3k_sgemm36_nt{4,6}` `CB % 4 == 0` 无尾循环快路径。
   - **Stage 2 K=3 分发门限精调与 K=5 短板补回（2026-12-19 压测驱动）**：`wino4x4_k3` 低通道分支增加 `Cout >= 7 || Cin >= 8` 保护；全面放宽 `ws_k3` 覆盖 `H >= 3 && W >= 3`（仅偶宽 `W ∈ [6,12]`、偶 `Cout` 且 `Cin >= 5` 或 `W==6 && Cin>=4` 走 `direct`）；同时将低频 `K=3 left/right 4x6` 改回 `unroll_k=False` 并补回 `2x5_k5`、`2x6_k5`、`1x12_k5` 三个现成内核，将 `out/conv2d.s` 体积压至 `258,553B`（余量 `+3,591B`），随机集 `>1%` 分发偏差保持 **`0`**、`K=5` 薄弱区 `geomean` 从 `60,814.2` 降至 **`56,684.8`**。
   - **已踩实测坑**：对过多微内核开启 `unroll_k=True` 会使 `conv2d.s` 暴涨至 `524KB` 并引发严重 `I$m` 回退；`K=5` 切勿对 `Cin==1` 拆分 `NR=4 -> 2+2` 或 `NR=3 -> 2+1`。
3. **SpGEMM（[gen_spgemm.py](file:///C:/Users/meijian/.gemini/antigravity/scratch/scratchv-cup/src/gen_spgemm.py)）**：
   - 裁除冷路径 `Path 0a`、`Path 0b` 与实测偏慢的 `Path 3`（验证将阈值降至 `3*K*M*N` 在 `128x256x32` 上反增 `+3,108`），将 `Path 2B` 紧贴前端 I$ 排布。
   - `_emit_rowa_span_head` 及懒清零行扫描优先判定 `adv4` 后进 `adv8`；实测消融确定 `ROWA_SCAN_THRESH = 7`；`Path 1` 升级为 **13-row `q4` 4 列外积**（实测较 `15-row q2` 再降 `-406`）。
   - **Stage 2 分发门限精调（2026-12-19 压测驱动）**：`Path 1` 设为 `nnzB >= 7*K && nnzA >= 3*K`；`Path 2B` 设为 `nnzA >= 5*K` 并移除 `nnzB < K` 跳过条件，随机集 `>1%` 分发偏差由 `15` 处降至 `5` 处（`geomean: 35,121.2 -> 34,912.8`）。

### 6.2 12-20 线下 3 小时决赛现场操作清单
1. **拷贝唯一目录**：将整个 [scratchv-cup/](file:///C:/Users/meijian/.gemini/antigravity/scratch/scratchv-cup/) 拷到 U 盘与比赛机（已完全自包含 `src\`、`out\`、`bak_r6\`、`rv32sim\`、`samples\`、`scratchv-env-22.04-docker.tar.gz`、`START_DOCKER.bat`、`DEBUG_MENU.bat`、`debug_menu.sh`、`setup_linux.sh`、`offline_tool.py`、`OFFLINE_DEBUG.md` 与本文件；根目录下遗留的 `t1.py` 无害，忽略即可）。
2. **WSL 导入并启动容器**：执行 `docker load -i scratchv-env-22.04-docker.tar.gz`，再运行 `docker run --rm -it -v "$PWD":/work -w /work scratchv-env:22.04 bash`，进入后跑一次 `bash setup_linux.sh` 确认仿真器与样本全部正常。
3. **开赛 10 分钟内双版本保底提交**：决赛不限提交次数且取最高分，先直接提交 `out/{fwht,conv2d,spgemm}.s`（Stage 2 专项版），再依次提交 `bak_r6/out/{fwht,conv2d,spgemm}.s`（Round 6 均衡版），先锁定各题保底最高分。
4. **按需排障与调优**：如拿到现场 `.bin` 测试数据或发现个别慢点，在容器内运行 `bash debug_menu.sh`（Windows 双击 [DEBUG_MENU.bat](file:///C:/Users/meijian/.gemini/antigravity/scratch/scratchv-cup/DEBUG_MENU.bat)），使用菜单 `1/2/3/4/5` 定位最优引擎或阈值；详细操作步骤见 [OFFLINE_DEBUG.md](file:///C:/Users/meijian/.gemini/antigravity/scratch/scratchv-cup/OFFLINE_DEBUG.md)。
