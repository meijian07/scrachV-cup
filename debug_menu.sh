#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"

if [ ! -f rv32sim/sim ]; then
  if command -v gcc >/dev/null 2>&1; then
    echo "[初始化] 检测到未编译 Linux 版仿真器，正在编译 rv32sim/sim ..."
    gcc -O2 rv32sim/sim.c -lm -o rv32sim/sim
  else
    echo "[提示] 未找到 gcc，无法自动编译 rv32sim/sim；请先在容器内执行: gcc -O2 rv32sim/sim.c -lm -o rv32sim/sim"
  fi
fi

PY_BIN="$(command -v python3 || command -v python)"
exec "$PY_BIN" offline_tool.py interactive
