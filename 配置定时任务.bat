@echo off
chcp 936 >nul
setlocal enabledelayedexpansion
REM ============================================================
REM  配置「每天 7:30 自动执行报表 exe」的 Windows 计划任务
REM  用法：右键本文件，选「以管理员身份运行」
REM  卸载：运行同目录下的「删除定时任务.bat」
REM  依赖：同目录下的「定时触发报表.bat」（计划任务实际调用它）
REM
REM  实现说明：全程使用 goto 扁平结构，不用 if ( ) 括号块。
REM  括号块内含全角冒号、管道等字符时 cmd 解析会报错
REM  （典型报错「此时不应有 :。」），扁平结构可规避。
REM ============================================================

set "TASK_NAME=JohnReport_Daily_Refresh"
set "TRIGGER_BAT=%~dp0定时触发报表.bat"
set "PORT=8092"

echo.
echo ============================================================
echo  正在创建计划任务 %TASK_NAME%
echo  执行时间 每天 07:30
echo  动作 调用「定时触发报表.bat」触发报表生成
echo ============================================================
echo.

if not exist "%TRIGGER_BAT%" goto missing_trigger
echo [OK] 触发脚本存在
goto check_service

:missing_trigger
echo [失败] 找不到「定时触发报表.bat」
echo        请确认本脚本与该文件位于同一目录
echo.
pause
exit /b 1

:check_service
netstat -ano | findstr "LISTENING" | findstr /R ":%PORT% " >nul 2>&1
if errorlevel 1 goto svc_down
echo [OK] 后端服务运行中，端口 %PORT%
goto create_task

:svc_down
echo [警告] 检测到 %PORT% 端口没有服务在监听
echo        定时任务到点会调用后端接口，服务没起来就会失败
echo        建议先双击「隐藏启动.vbs」启动服务
echo.
set /p CONTINUE=仍要继续创建吗 输入 Y 继续，其他键取消
if /i not "!CONTINUE!"=="Y" goto end
echo.

:create_task
schtasks /Query /TN "%TASK_NAME%" >nul 2>&1
if errorlevel 1 goto do_create
echo [提示] 已存在同名任务，先删除旧任务...
schtasks /Delete /TN "%TASK_NAME%" /F >nul

:do_create
REM /TR 直接指向 bat 文件，避免在命令行里嵌套引号导致命令损坏
schtasks /Create /TN "%TASK_NAME%" /TR "\"%TRIGGER_BAT%\"" /SC DAILY /ST 07:30 /F
if errorlevel 1 goto create_failed

echo.
echo [成功] 计划任务已创建
echo.
echo ------------------------------------------------------------
echo  后续管理
echo    查看任务  schtasks /Query /TN "%TASK_NAME%" /V
echo    立即测试  schtasks /Run /TN "%TASK_NAME%"
echo    手动删除  schtasks /Delete /TN "%TASK_NAME%" /F
echo    或运行本目录下的「删除定时任务.bat」
echo    图形界面  Win + R 输入 taskschd.msc
echo ------------------------------------------------------------
echo.
goto ask_test

:create_failed
echo.
echo [失败] 创建计划任务失败
echo        请以管理员身份重新运行本脚本
echo        操作 右键本文件 然后选 以管理员身份运行
echo.
pause
exit /b 1

:ask_test
set /p DO_TEST=是否立即测试一次 输入 Y 测试，会真的重跑 exe 约 2-3 分钟
if /i not "!DO_TEST!"=="Y" goto end

echo.
echo ------------------------------------------------------------
echo  正在触发一次测试，exe 约需 2-3 分钟，请勿关闭本窗口
echo ------------------------------------------------------------
schtasks /Run /TN "%TASK_NAME%"
echo.
echo 等待执行结果，每 15 秒检查一次状态...
timeout /t 10 /nobreak >nul

set "DONE=0"
set "N=0"
:poll_loop
if "!DONE!"=="1" goto poll_exit
set /a N+=1
if !N! gtr 16 goto poll_exit
curl -s -m 10 "http://127.0.0.1:%PORT%/api/processReportException/run-status" > "%TEMP%\jr_st.json" 2>nul
type "%TEMP%\jr_st.json" 2>nul | findstr /C:"false" >nul 2>&1
if not errorlevel 1 goto poll_done
echo   第 !N! 次检查 仍在生成中...
timeout /t 15 /nobreak >nul
goto poll_loop

:poll_done
set "DONE=1"
echo [完成] exe 已执行结束

:poll_exit
if "!DONE!"=="0" echo [提示] 等待超时，请稍后手动查看 output 目录确认结果

echo.
echo output 目录下的报表文件，按时间倒序
dir /b /o-d "%~dp0fastAPI\ProcessReporting\output\*.xlsx" 2>nul
echo.
echo 如需查看后端日志 notepad "%~dp0logs\backend.log"

:end
echo.
pause
