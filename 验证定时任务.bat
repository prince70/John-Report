@echo off
chcp 936 >nul
setlocal enabledelayedexpansion
REM ============================================================
REM  验证「每天 7:30 自动执行报表 exe」计划任务是否配置正确
REM  用法：双击运行即可，不需要管理员权限
REM  本脚本只做检查，不会改动任何东西；最后可选触发一次测试
REM ============================================================

set "TASK_NAME=JohnReport_Daily_Refresh"
set "PORT=8092"
set "ROOT=%~dp0"
set "TRIGGER_BAT=%ROOT%定时触发报表.bat"

echo.
echo ============================================================
echo   计划任务检查: %TASK_NAME%
echo   当前目录: %ROOT%
echo ============================================================
echo.

REM ========== 检查 1: 计划任务是否存在 ==========
set "TASK_OK=0"
schtasks /Query /TN "%TASK_NAME%" >nul 2>&1
if errorlevel 1 goto show_missing

echo   [1] 计划任务 .... 已存在
set "TASK_OK=1"
goto check_script

:show_missing
echo   [1] 计划任务 .... 未找到

:check_script
REM ========== 检查 2: 触发脚本是否存在 ==========
if exist "%TRIGGER_BAT%" goto script_ok
echo   [2] 触发脚本 .... 缺失，定时任务到点会失败
goto check_service

:script_ok
echo   [2] 触发脚本 .... 存在

:check_service
REM ========== 检查 3: 后端服务是否在跑 ==========
netstat -ano | findstr "LISTENING" | findstr /R ":%PORT% " >nul 2>&1
if errorlevel 1 goto svc_down
echo   [3] 后端服务 .... 运行中，端口 %PORT%
goto check_output

:svc_down
echo   [3] 后端服务 .... 未运行，端口 %PORT% 无监听
echo                     服务没起来时定时任务到点会失败
echo                     请先双击 隐藏启动.vbs

:check_output
REM ========== 检查 4: output 里最新的报表文件 ==========
set "LATEST="
for /f "delims=" %%f in ('dir /b /o-d "%ROOT%fastAPI\ProcessReporting\output\*.xlsx" 2^>nul') do if not defined LATEST set "LATEST=%%f"
if not defined LATEST goto out_empty

forfiles /P "%ROOT%fastAPI\ProcessReporting\output" /M "%LATEST%" /C "cmd /c echo   [4] 最新报表 .... @fname  (@fdate @ftime)"
goto verdict

:out_empty
echo   [4] 最新报表 .... output 目录暂无 xlsx

:verdict
echo.
echo ============================================================

if "%TASK_OK%"=="0" goto advice

echo   结论: 任务已存在，请核对下面的关键信息
echo   ------------------------------------------------------------
echo   要运行的命令 / Execute
echo      必须是当前目录下的 定时触发报表.bat
echo      若指向 D:\Web\report_John 等旧目录，说明任务是把代码
echo      迁移到当前目录之前创建的，到点会静默失败，需删掉重建
echo.
echo   下次运行时间
echo      应为某一天的 07:30
echo.
echo   上次结果 / LastResult
echo      0        成功执行过
echo      267009   正在运行
echo      其他数值 失败（如 2147942401 表示未找到文件）
echo   ------------------------------------------------------------
echo.
goto detail

:advice
echo   结论: 定时任务还没配置。
echo.
echo   配置步骤:
echo     1. 先确认服务在跑，双击 隐藏启动.vbs
echo     2. 右键 配置定时任务.bat ，选 以管理员身份运行
echo     3. 再运行本脚本复查
echo.
echo   也可手动创建，管理员 CMD 里执行下面这条:
echo   schtasks /Create /TN "%TASK_NAME%" /TR "\"%TRIGGER_BAT%\"" /SC DAILY /ST 07:30 /F
echo.

:detail
REM ========== 结构化状态: PowerShell ==========
echo   --- 结构化信息 ---
powershell -NoProfile -Command "$ErrorActionPreference='SilentlyContinue'; $t=Get-ScheduledTask -TaskName '%TASK_NAME%'; if($t){ $i=$t|Get-ScheduledTaskInfo; Write-Output ('State      : '+$t.State); Write-Output ('Execute    : '+$t.Actions[0].Execute); Write-Output ('Arguments  : '+$t.Actions[0].Arguments); Write-Output ('NextRun    : '+$i.NextRunTime); Write-Output ('LastRun    : '+$i.LastRunTime); Write-Output ('LastResult : '+$i.LastTaskResult) } else { Write-Output 'PowerShell 未读到该任务' }"

echo.
echo   --- schtasks 原始输出 ---
schtasks /Query /TN "%TASK_NAME%" /V /FO LIST 2>nul

echo.
echo ============================================================
echo   图形界面查看:
echo     Win + R 输入 taskschd.msc 回车
echo     展开 任务计划程序库 ，在中间列表找 %TASK_NAME%
echo     双击可看 触发器 / 操作 / 历史记录 三个页签
echo ============================================================
echo.

if "%TASK_OK%"=="0" goto done

set /p DO_TEST=是否立即手动触发一次测试? 会真的重跑 exe，约 2-3 分钟 (Y=测试): 
if /i not "!DO_TEST!"=="Y" goto done

echo.
echo 正在下发触发...
schtasks /Run /TN "%TASK_NAME%"
echo.
echo 已下发。等 2-3 分钟后重新运行本脚本，看最新报表的修改时间是否更新。
echo 若失败，查看后端日志: notepad "%ROOT%logs\backend.log"

:done
echo.
pause