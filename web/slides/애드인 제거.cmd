@echo off
chcp 65001 >nul
reg delete "HKCU\Software\Microsoft\Office\16.0\WEF\Developer" /v "{GUID}" /f >nul 2>nul
if errorlevel 1 (echo 등록된 애드인이 없습니다.) else (echo 애드인 등록을 지웠습니다.)
pause
