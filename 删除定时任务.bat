@echo off
chcp 65001 >nul
REM 删除「每天 7:30 自动执行报表 exe」的计划任务
set "TASK_NAME=JohnReport_Daily_Refresh"

schtasks /Query /TN "%TASK_NAME%" >nul 2>&1
if errorlevel 1 (
    echo [提示] 没有找到计划任务：%TASK_NAME%
    echo        可能从未创建，或已被删除
    pause
    exit /b 0
)

echo 即将删除计划任务：%TASK_NAME%
schtasks /Delete /TN "%TASK_NAME%" /F

if errorlevel 1 (
    echo.
    echo [失败] 删除失败，请以「管理员身份」运行本脚本
    pause
    exit /b 1
)

echo.
echo [成功] 计划任务已删除
pause