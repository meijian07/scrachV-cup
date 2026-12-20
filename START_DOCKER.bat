@echo off
chcp 65001 >nul
cd /d "%~dp0"

docker info >nul 2>&1
if errorlevel 1 (
    echo [错误] Docker 引擎未运行，请先打开 Docker Desktop 并等待左下角变为绿色 Running。
    pause
    exit /b 1
)

docker image inspect scratchv-env:22.04 >nul 2>&1
if errorlevel 1 (
    if exist "scratchv-env-22.04-docker.tar.gz" (
        echo [初始化] 未检测到本地镜像 scratchv-env:22.04，正在从离线包导入...
        docker load -i "scratchv-env-22.04-docker.tar.gz"
        if errorlevel 1 (
            echo [错误] 镜像导入失败。
            pause
            exit /b 1
        )
    ) else (
        echo [错误] 未找到镜像 scratchv-env:22.04，且当前目录下缺少 scratchv-env-22.04-docker.tar.gz。
        pause
        exit /b 1
    )
)

echo [启动] 正在进入 scratchv-env:22.04 容器（当前目录挂载到 /work）...
echo 提示：首次进入请先执行一次  bash setup_linux.sh
echo       之后调出中文菜单可执行  bash debug_menu.sh
docker run --rm -it -v "%cd%:/work" -w /work scratchv-env:22.04 bash
