#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"

echo "=== ScratchV杯 WSL / Docker 环境初始化与自检 ==="
PY_BIN="$(command -v python3 || command -v python)"
echo "[1/4] Python: $("$PY_BIN" --version 2>&1)"

if command -v gcc >/dev/null 2>&1; then
  echo "[2/4] 编译 Linux 版仿真器 rv32sim/sim ..."
  gcc -O2 rv32sim/sim.c -lm -o rv32sim/sim
  echo "      已生成 rv32sim/sim"
else
  echo "[2/4] [警告] 未找到 gcc，请确认已在 scratchv-env:22.04 容器内运行本脚本"
fi

if command -v clang >/dev/null 2>&1; then
  echo "      clang: $(clang --version | head -n 1)"
fi
if command -v qemu-riscv32 >/dev/null 2>&1; then
  echo "      qemu-riscv32: $(qemu-riscv32 --version | head -n 1)"
fi

echo "[3/4] 运行静态合规审计与官方样本校验 ..."
"$PY_BIN" offline_tool.py audit
"$PY_BIN" offline_tool.py run-bin auto samples/fwht-input.bin samples/fwht-expected.bin
"$PY_BIN" offline_tool.py run-bin auto samples/conv2d-input.bin samples/conv2d-expected.bin
"$PY_BIN" offline_tool.py run-bin auto samples/spgemm-input.bin samples/spgemm-expected.bin

if command -v clang >/dev/null 2>&1 && command -v qemu-riscv32 >/dev/null 2>&1; then
  echo "[4/4] 运行官方 clang/lld/qemu-riscv32 全量复核 ..."
  "$PY_BIN" offline_tool.py verify-official
else
  echo "[4/4] [跳过] 未检测到 clang 或 qemu-riscv32，跳过官方工具链复核"
fi
echo "=== 自检全部通过！之后可运行: bash debug_menu.sh ==="
