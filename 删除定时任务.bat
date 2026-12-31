@echo off
chcp 936 >nul
REM ============================================================
REM  删除「每天 7:30 自动执行报表 exe」的计划任务
REM  用法：右键本文件，选「以管理员身份运行」
REM ============================================================
set "TASK_NAME=JohnReport_Daily_Refresh"

schtasks /Query /TN "%TASK_NAME%" >nul 2>&1
if errorlevel 1 goto not_found

echo 即将删除计划任务 %TASK_NAME%
schtasks /Delete /TN "%TASK_NAME%" /F
if errorlevel 1 goto del_failed

echo.
echo [成功] 计划任务已删除
echo.
pause
exit /b 0

:not_found
echo [提示] 没有找到计划任务 %TASK_NAME%
echo        可能从未创建，或已被删除
echo.
pause
exit /b 0

:del_failed
echo.
echo [失败] 删除失败，请以管理员身份运行本脚本
echo        操作 右键本文件 然后选 以管理员身份运行
echo.
pause
exit /b 1
