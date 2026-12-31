@echo off
chcp 65001 >nul
echo 正在启动《法律案例管理与类案检索系统》应用端...
echo 启动后请在浏览器访问 http://127.0.0.1:8765
echo 数据库：SQL Server 2022 / LegalCaseDB（Windows 身份验证）
echo.
"C:\Users\张宗正\.workbuddy\binaries\python\envs\default\Scripts\python.exe" "%~dp0app.py"
pause
