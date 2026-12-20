# ScratchV杯 2026（RV32IMF 汇编性能优化竞赛）归档与操作指南

> **比赛结果（2026-12-20 线下决赛）**：**第 7 名** ｜ Stage 2 专项版（`out/`）**`80` 分** vs Round 6 保底版（`bak_r6/out/`）**`77` 分**（`+3` 分净收益）。  
> 赛后复盘见 [POSTMORTEM.md](./POSTMORTEM.md)，技术细节与已排除死胡同见 [HANDOFF.md](./HANDOFF.md)，离线调试速查见 [OFFLINE_DEBUG.md](./OFFLINE_DEBUG.md)。

## 仓库目录结构

| 目录 / 文件 | 说明 |
| :--- | :--- |
| `src/` | FWHT / Conv2D / SpGEMM 的 Python 汇编生成器（Stage 2 专项版） |
| `out/` | 决赛主力提交汇编（`fwht.s` / `conv2d.s` / `spgemm.s`，决赛 **`80` 分**） |
| `bak_r6/` | Round 6 通用均衡版完整备份（`src/` + `out/`，决赛 **`77` 分**） |
| `rv32sim/` | 本地 RV32IMF 汇编器 `asm.py`、周期/缓存精确仿真器源码 `sim.c` 及基准脚本 `bench.py` / `bench2.py` |
| `tests/` | 便携化边界测试（`test_*_edge.py`）、全范围随机压测与分发审计（`fuzz_stage2.py`、`sweep_weak.py`、`fuzz_report.md`） |
| `samples/` | 官方样本数据与参考 C 实现 |
| `offline_tool.py` | 纯标准库离线调试助手（`audit` / `run-bin` / `test-shape` / `probe-engines` / `rebuild` / `bench` / `verify-official`） |
| `START_DOCKER.bat` / `DEBUG_MENU.bat` / `debug_menu.sh` / `setup_linux.sh` | 跨平台 Docker 启动、环境自检与中文交互菜单脚本 |
| `data/` | 现场测试 `.bin` 数据投递目录（见 [data/README.txt](./data/README.txt)） |
| `POSTMORTEM.md` / `HANDOFF.md` / `OFFLINE_DEBUG.md` | 赛后复盘、技术交接与现场速查文档 |

> **克隆后重建仿真器**（仓库不含编译产物及 `291MB` 离线镜像 `scratchv-env-22.04-docker.tar.gz`，镜像包需单独备份）：  
> Linux / WSL / 容器内执行 `bash setup_linux.sh`（或 `gcc -O2 rv32sim/sim.c -lm -o rv32sim/sim`）。

---

## 决赛现场操作流程（归档留存）

> 比赛时间：`2026-12-20 13:00–16:00`（UTC+8），线下断网、无 AI 环境。

---

## 第 1 步：开赛前 10 分钟——直接交两套成品，先锁死保底高分

决赛**不限提交次数、取历史最高分**，先不用急着开 Docker 调试：

1. 先把**主力版** [out/](./out/) 里的 3 份文件依次提交：`fwht.s`、`conv2d.s`、`spgemm.s`。
2. 再把**备用版** [bak_r6/out/](./bak_r6/out/) 里的 3 份文件依次提交：`fwht.s`、`conv2d.s`、`spgemm.s`。
3. 观察网页每题的得分和通过情况（`10/10`），这一步做完就已经拿到两套架构的最高分兜底。

---

## 第 2 步：在赛场 WSL / Windows 启动离线 Docker 环境

先确保电脑里的 **Docker 引擎已运行**（如果是 Windows 机，打开 Docker Desktop 等左下角变为绿色 `Engine running`），然后把整个 `scratchv-cup` 文件夹拷到赛场机：

### WSL 终端（按官方决赛环境）

```bash
cd scratchv-cup

# 1. 导入离线镜像（只需执行一次）
docker load -i scratchv-env-22.04-docker.tar.gz

# 2. 启动官方容器（把当前目录挂载到容器里的 /work）
docker run --rm -it -v "$PWD":/work -w /work scratchv-env:22.04 bash

# 3. 首次进入跑一次自检（编译 Linux 仿真器 + 审计 + 官方编译器 6/6 复核）
bash setup_linux.sh

# 4. 打开中文调试菜单
bash debug_menu.sh
```

> 若在 WSL 原生目录担心容器生成文件的属主为 `root`，第 2 步可改为：  
> `docker run --rm -it --user $(id -u):$(id -g) -v "$PWD":/work -w /work scratchv-env:22.04 bash`

### Windows 笔记本

- 直接双击 [START_DOCKER.bat](./START_DOCKER.bat) 进入官方容器；
- 或直接双击 [DEBUG_MENU.bat](./DEBUG_MENU.bat) 打开中文调试菜单（选 `8` 会自动调用 Docker 跑官方编译器复核）。

---

## 第 3 步：针对现场数据排查或调优（全中文菜单）

拿到现场的 `.bin` 数据或发现某个点分数偏低/报错时，按菜单数字操作：

- **先放文件**：把现场给的 `input.bin` / `expected.bin` 放进 **`data/`** 目录（见 [data/README.txt](./data/README.txt)）。
- **按 `1`**：输入 `data/文件名`（或直接输入文件名），自动测出 **主力版 (`out/`)** 和 **备用版 (`bak_r6/out/`)** 谁更快、精度对不对。
- **按 `2`**：如果赛题只给了数字维度，直接填数字测分。
- **按 `3`**：自动把 Conv2D 全引擎 / SpGEMM 全路径跑一遍排名，看是不是门限切错了。
- **改完参数后**：
  1. 照 [OFFLINE_DEBUG.md](./OFFLINE_DEBUG.md) 第二节的排查表只改 `src/` 里对应那 1–2 个数字（如 Conv2D 禁用 Winograd、SpGEMM 改 `ROWA_SCAN_THRESH` 或门限）。
  2. **按 `6`**：一键重新生成 `.s` 并自动体检（确认 `<= 262,144B`）。
  3. **按 `8`**：用官方 `clang + lld --no-relax + qemu-riscv32` 复核无报错、无越界（`ABI + 6×256B` 保护带）后，再上传 `out/` 里新生成的 `.s` 提交。

---

## 现场 3 条防踩坑提醒

1. **上传文件别选错**：平时提交直接选 `out/*.s` 或 `bak_r6/out/*.s` 就行；如果不小心用了菜单 `7` 覆盖，原版会自动存在 `out/*.s.stage2.bak`，可输入 `restore 题名` 还原。
2. **Conv2D 若某点报 WA（精度超标）**：大概率是极端权重触发了 Winograd 误差——按 [OFFLINE_DEBUG.md](./OFFLINE_DEBUG.md) 里的方法把 `src/gen_conv2d.py` 的 `li a5, 128` 和 `li a5, 32` 改成 `99999`，按菜单 `6` → `8` 重新生成校验后提交即可立刻 AC。
3. **每次修改完先看 `4` 和 `8`**：确认体积没超 `262,144B`、官方编译器实跑 PASS 再交。

---

## U 盘拷贝前 1 分钟自检

重新插拔一次 U 盘，确认以下关键文件齐全且大小正确：

| 文件 | 预期大小 | 说明 |
| :--- | :---: | :--- |
| `scratchv-env-22.04-docker.tar.gz` | `305,274,627B` | 官方离线 Docker 镜像包 |
| `out/fwht.s` / `conv2d.s` / `spgemm.s` | `174,990B` / `258,553B` / `55,619B` | 主力版（Stage 2 专项） |
| `bak_r6/out/fwht.s` / `conv2d.s` / `spgemm.s` | `205,568B` / `260,810B` / `67,596B` | 备用保底版（Round 6） |
| `README.md` / `OFFLINE_DEBUG.md` / `HANDOFF.md` | — | 现场文档 |
