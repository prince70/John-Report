@echo off
REM ============================================================
REM  供计划任务调用：触发后端接口生成报表
REM  由「配置定时任务.bat」创建的定时任务调用，请勿删除
REM  也可手动双击运行，效果等同于点页面上的【重新生成数据】
REM ============================================================

REM force=true：绕过 10 分钟冷却期，确保每天真正重跑
REM -m 600：exe 约需 2-3 分钟，超时设 10 分钟留足余量
curl -s -m 600 -X POST "http://127.0.0.1:8092/api/processReportException/run?force=true" >nul 2>&1

REM 兜底：若本机没有 curl.exe，改用 PowerShell 发起请求
if errorlevel 1 (
    powershell -NoProfile -Command "try { Invoke-RestMethod -Uri 'http://127.0.0.1:8092/api/processReportException/run?force=true' -TimeoutSec 600 | Out-Null } catch { exit 1 }"
)

exit /b %errorlevel%