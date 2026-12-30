@echo off
chcp 65001 >nul
setlocal enabledelayedexpansion
REM ============================================================
REM  配置「每天 7:30 自动执行报表 exe」的 Windows 计划任务
REM  用法：右键「以管理员身份运行」本脚本
REM  卸载：运行「删除定时任务.bat」
REM ============================================================

set "TASK_NAME=JohnReport_Daily_Refresh"
set "PORT=8092"

echo.
echo ============================================================
echo  正在创建计划任务：%TASK_NAME%
echo  执行时间：每天 07:30
echo  动作：调用后端接口触发报表 exe 生成
echo ============================================================
echo.

REM 先删除同名旧任务，避免重复
schtasks /Query /TN "%TASK_NAME%" >nul 2>&1
if not errorlevel 1 (
    echo [提示] 已存在同名任务，先删除旧任务...
    schtasks /Delete /TN "%TASK_NAME%" /F >nul
)

REM 用 curl 调用后端接口（force=true 绕过冷却期，确保每天真正重跑）
REM --max-time 600：exe 约需 2-3 分钟，留足余量
schtasks /Create ^
  /TN "%TASK_NAME%" ^
  /TR "powershell -NoProfile -Command \"try { Invoke-RestMethod -Uri 'http://127.0.0.1:%PORT%/api/processReportException/run?force=true' -TimeoutSec 600 | Out-Null } catch { exit 1 }\"" ^
  /SC DAILY ^
  /ST 07:30 ^
  /RL LIMITED ^
  /F

if errorlevel 1 (
    echo.
    echo [失败] 创建计划任务失败，请确认以「管理员身份」运行本脚本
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
echo    或删除本目录下的「删除定时任务.bat」
echo ------------------------------------------------------------
echo.
echo [提醒] 服务需处于运行状态，定时任务才能生效
echo        启动：wscript 隐藏启动.vbs
echo.

REM ---- 创建后自动测试：立刻跑一次，验证整条链路 ----
set /p DO_TEST=是否立即测试一次？(Y=测试 / 其他键=跳过): 
if /i not "%DO_TEST%"=="Y" goto end

echo.
echo ------------------------------------------------------------
echo  正在触发一次测试（exe 约需 2-3 分钟，请勿关闭本窗口）...
echo ------------------------------------------------------------
schtasks /Run /TN "%TASK_NAME%"

echo.
echo 已触发，等待 10 秒后开始检查执行状态...
timeout /t 10 /nobreak >nul

REM 轮询后端状态接口，判断 exe 是否跑完
set "DONE=0"
for /L %%i in (1,1,16) do (
    if "!DONE!"=="0" (
        curl -s "http://127.0.0.1:%PORT%/api/processReportException/run-status" > "%TEMP%\jr_st.json" 2>nul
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
echo 当前 output 目录下的报表文件（按时间倒序）：
dir /b /o-d "%~dp0fastAPI\ProcessReporting\output\*.xlsx" 2>nul

echo.
echo 如需查看后端日志：notepad "%~dp0logs\backend.log"

:end
echo.
pause