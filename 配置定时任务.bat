@echo off
chcp 65001 >nul
setlocal enabledelayedexpansion
REM ============================================================
REM  配置「每天 7:30 自动执行报表 exe」的 Windows 计划任务
REM  用法：右键「以管理员身份运行」本脚本
REM  卸载：运行「删除定时任务.bat」
REM  依赖：同目录下的「定时触发报表.bat」（计划任务实际调用它）
REM ============================================================

set "TASK_NAME=JohnReport_Daily_Refresh"
set "TRIGGER_BAT=%~dp0定时触发报表.bat"
set "PORT=8092"

echo.
echo ============================================================
echo  正在创建计划任务：%TASK_NAME%
echo  执行时间：每天 07:30
echo  动作：调用「定时触发报表.bat」触发报表生成
echo ============================================================
echo.

REM ---- 前置检查：触发脚本是否存在 ----
if not exist "%TRIGGER_BAT%" (
    echo [失败] 找不到「定时触发报表.bat」
    echo        请确认本脚本与该文件位于同一目录
    echo.
    pause
    exit /b 1
)

REM ---- 前置检查：服务是否在跑（不在跑则任务调用会失败）----
netstat -ano | findstr "LISTENING" | findstr /R ":%PORT% " >nul 2>&1
if errorlevel 1 (
    echo [警告] 检测到 %PORT% 端口没有服务在监听
    echo        定时任务需要服务处于运行状态才能生效
    echo        请先执行：wscript 隐藏启动.vbs
    echo.
    set /p CONTINUE=仍要继续创建吗？(Y=继续 / 其他键=取消): 
    if /i not "!CONTINUE!"=="Y" goto end
    echo.
)

REM ---- 清理同名旧任务 ----
schtasks /Query /TN "%TASK_NAME%" >nul 2>&1
if not errorlevel 1 (
    echo [提示] 已存在同名任务，先删除旧任务...
    schtasks /Delete /TN "%TASK_NAME%" /F >nul
)

REM ---- 创建计划任务 ----
REM 注意：/TR 直接指向 bat 文件，避免在命令行里嵌套引号导致命令损坏
schtasks /Create /TN "%TASK_NAME%" /TR "\"%TRIGGER_BAT%\"" /SC DAILY /ST 07:30 /F

if errorlevel 1 (
    echo.
    echo [失败] 创建计划任务失败
    echo        请以「管理员身份」重新运行本脚本（右键 -^> 以管理员身份运行）
    echo.
    pause
    exit /b 1
)

echo.
echo [成功] 计划任务已创建
echo.
echo ------------------------------------------------------------
echo  后续管理：
echo    查看任务：  schtasks /Query /TN "%TASK_NAME%" /V
echo    立即测试：  schtasks /Run /TN "%TASK_NAME%"
echo    手动删除：  schtasks /Delete /TN "%TASK_NAME%" /F
echo    或运行本目录下的「删除定时任务.bat」
echo ------------------------------------------------------------
echo.
echo [提醒] 服务需处于运行状态，定时任务才能生效
echo        启动：wscript 隐藏启动.vbs
echo.

REM ---- 创建后自动测试：立刻跑一次，验证整条链路 ----
set /p DO_TEST=是否立即测试一次？(Y=测试 / 其他键=跳过): 
if /i not "!DO_TEST!"=="Y" goto end

echo.
echo ------------------------------------------------------------
echo  正在触发一次测试（exe 约需 2-3 分钟，请勿关闭本窗口）...
echo ------------------------------------------------------------
schtasks /Run /TN "%TASK_NAME%"

echo.
echo 等待执行结果，每 15 秒检查一次状态...
timeout /t 10 /nobreak >nul

set "DONE=0"
for /L %%i in (1,1,16) do (
    if "!DONE!"=="0" (
        curl -s -m 10 "http://127.0.0.1:%PORT%/api/processReportException/run-status" > "%TEMP%\jr_st.json" 2>nul
        findstr /C:"\"running\": false" "%TEMP%\jr_st.json" >nul 2>&1
        if not errorlevel 1 (
            set "DONE=1"
            echo [完成] exe 已执行结束
        ) else (
            echo   第 %%i 次检查：仍在生成中...
            timeout /t 15 /nobreak >nul
        )
    )
)
if "!DONE!"=="0" echo [提示] 等待超时，请稍后手动查看 output 目录确认结果

echo.
echo output 目录下的报表文件（按时间倒序）：
dir /b /o-d "%~dp0fastAPI\ProcessReporting\output\*.xlsx" 2>nul

echo.
echo 如需查看后端日志：notepad "%~dp0logs\backend.log"

:end
echo.
pause