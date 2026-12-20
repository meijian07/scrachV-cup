赛场测试数据放置目录 (data/)
================================

使用方法：
1. 把现场拿到的测试文件（例如 input.bin、expected.bin）直接复制进本目录。
2. 在调试菜单（DEBUG_MENU.bat 或容器内 bash debug_menu.sh）选 1 或 3 时，
   直接输入文件名（如 input.bin）或 data/input.bin 即可自动找到。

说明：
- Docker 容器默认只挂载了 scratchv-cup/ 文件夹，直接粘贴容器外的路径
  （如 C:\Users\...\Desktop\input.bin 或 /mnt/c/.../input.bin）在容器内无法读取，
  除非文件就位于 scratchv-cup/ 文件夹内。
- 把文件放到本目录最省心，Windows 和 Docker 容器里都能直接识别。
