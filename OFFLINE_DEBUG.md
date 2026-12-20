# ScratchV杯 Stage 2 线下零编程调试速查卡

只要把整个 [scratchv-cup/](file:///C:/Users/meijian/.gemini/antigravity/scratch/scratchv-cup/) 文件夹拷到赛场电脑，全程**不需要懂 Python**，按下面步骤操作即可。

---

## 一、最省事用法：双击启动中文菜单

直接双击文件夹里的 [DEBUG_MENU.bat](file:///C:/Users/meijian/.gemini/antigravity/scratch/scratchv-cup/DEBUG_MENU.bat)（WSL/容器内运行 `bash debug_menu.sh`），按数字 `1–8` 操作：

- **`1`（最常用）**：测现场给的 `input.bin` / `expected.bin`——可先把文件放进 **`scratchv-cup/data/`** 目录后直接输入文件名（也支持拖入文件路径；在容器内会自动映射 `scratchv-cup/` 内的 Windows/WSL 路径），对比 **Stage 2 专项版 (`out\`)** 和 **Round 6 备用版 (`bak_r6\out\`)** 哪个更快，直接告诉你该交哪份。
- **`2`**：如果赛题只公布了数字维度（如 `1 16 16 4 4 5` 或 `128 256 32 0.08 0.15`），选 `2` 填几个数字直接跑分，不用改任何脚本。
- **`3`**：发现某个点慢或精度报错，选 `3` 自动把 **所有备选引擎和路径** 全跑一遍并排名，告诉你是不是门限切错了引擎。
- **`4`**：提交前必点，一键检查 3 份 `.s` 是否超出 `262,144B`、是否有禁用指令/重复标签或数据段。
- **`7`**：查看/安全切换 Stage 2 与 Round 6（切换前会自动把原 `out/*.s` 备份为 `*.stage2.bak`，支持 `restore <题名>` 一键还原）。
- **`8`**：用官方同款 `clang + lld --no-relax + qemu-riscv32` 复核全部 6 份汇编的编译、ABI 寄存器和 `6×256B` 保护带（Windows 下自动调用 `scratchv-env:22.04` 容器运行）。

---

## 二、常见应急场景 1 分钟排查表

| 现场报错 / 现象 | 最可能原因 | 1 分钟解决动作 |
| :--- | :--- | :--- |
| **开赛先拿保底分** | 直接提交现成产物 | 上传 [out/fwht.s](file:///C:/Users/meijian/.gemini/antigravity/scratch/scratchv-cup/out/fwht.s)、[out/conv2d.s](file:///C:/Users/meijian/.gemini/antigravity/scratch/scratchv-cup/out/conv2d.s)、[out/spgemm.s](file:///C:/Users/meijian/.gemini/antigravity/scratch/scratchv-cup/out/spgemm.s)（均已通过全部 48 例本地验证与合规审计） |
| **Conv2D 大通道点分数偏低** | 现场题目偏大通道（类似一阶段） | 先跑菜单 `1` 或 `3` 对比；若 `bak_r6` 更快，直接上传 [bak_r6/out/conv2d.s](file:///C:/Users/meijian/.gemini/antigravity/scratch/scratchv-cup/bak_r6/out/conv2d.s) 做 AB 对比（OJ 取历史最高分） |
| **Conv2D 报 WA（精度超标）** | Winograd `F(4x4,3x3)` 在极大权重差下误差略超 `1e-4` | 跑菜单 `3` 确认 `ws_k3` 或 `direct` PASS；若需要禁用 `wino4x4_k3`，打开 [gen_conv2d.py](file:///C:/Users/meijian/.gemini/antigravity/scratch/scratchv-cup/src/gen_conv2d.py) 搜索 `.L_k3_dispatch:`，把 `li a5, 128` 改成 `li a5, 99999`、`li a5, 32` 改成 `li a5, 99999`，然后跑菜单 `6` 重新生成并体检 |
| **超 `262,144B` 提交限制** | 改了配置或加了新内核 | `out\conv2d.s` 当前为 `258,553B`（距上限余 `3,591B`）。若手改膨胀超限，切忌在 `direct_emit.py` 新增 `unroll_k=True`，先跑 `python offline_tool.py audit` 查余量 |
| **SpGEMM 某点不够快** | 稀疏度变化导致跨行/路径选择偏差 | 跑菜单 `3` 直接对比 `Path 1` / `Path 2A` / `Path 2B`（敏感区间时自动扫 `ROWA_SCAN_THRESH ∈ {6,7,8,9}`）。要改阈值时，打开 [gen_spgemm.py](file:///C:/Users/meijian/.gemini/antigravity/scratch/scratchv-cup/src/gen_spgemm.py) 只改第 `31` 行的 `ROWA_SCAN_THRESH = 7`、第 `399/402` 行的 `7*K`/`3*K` 或第 `437` 行的 `5*K`，再跑菜单 `6` |
| **现场电脑是 Linux / macOS / WSL / Docker** | `.exe` 不能在非 Windows 运行 | 本目录已内置官方离线镜像包 [scratchv-env-22.04-docker.tar.gz](file:///C:/Users/meijian/.gemini/antigravity/scratch/scratchv-cup/scratchv-env-22.04-docker.tar.gz)（`305,274,627B`）和 Linux 版 `rv32sim/sim`。Windows 下直接双击 [START_DOCKER.bat](file:///C:/Users/meijian/.gemini/antigravity/scratch/scratchv-cup/START_DOCKER.bat)（自动按需 `docker load` 并进入容器）；在 WSL / Linux 下执行 `docker load -i scratchv-env-22.04-docker.tar.gz` 后运行 `docker run --rm -it -v "$PWD":/work -w /work scratchv-env:22.04 bash`（如在 WSL 原生目录担心文件属主为 root，可加 `--user $(id -u):$(id -g)`），进入后直接 `bash debug_menu.sh` 即可 |

---

## 三、PowerShell / 终端单行命令参考（复制即用）

```powershell
cd C:\Users\meijian\.gemini\antigravity\scratch\scratchv-cup

# 1. 提交前合规与 256KB 体积体检
python offline_tool.py audit

# 2. 测现场给的 .bin 数据（支持 auto 自动识别题型）
python offline_tool.py run-bin auto 拖入input.bin路径 拖入expected.bin路径

# 3. 不改文件，直接测任意指定维度
python offline_tool.py test-shape fwht 16384
python offline_tool.py test-shape conv2d 1 16 16 4 4 5
python offline_tool.py test-shape spgemm 128 256 32 0.08 0.15

# 4. 自动对比 Conv2D 全引擎 / SpGEMM 全路径并排名
python offline_tool.py probe-engines conv2d 1 16 16 4 8 3
python offline_tool.py probe-engines spgemm 128 256 32 0.08 0.15

# 5. 改完 src\ 里的数字旋钮后：一键重新生成 + 自动体检
python offline_tool.py rebuild conv2d

# 6. 用官方 clang+lld+qemu-riscv32 复核 6 份汇编（ABI + 保护带）
python offline_tool.py verify-official
```
