@echo off
chcp 65001 >nul
rem Tells PowerPoint, for this Windows user only, where the add-in's description lies.
reg add "HKCU\Software\Microsoft\Office\16.0\WEF\Developer" /v "{GUID}" /t REG_SZ /d "%~dp0addin\manifest.xml" /f >nul
if errorlevel 1 (echo 등록하지 못했습니다. 위의 오류를 확인해 주세요.) else (echo 애드인을 등록했습니다. PowerPoint를 모두 닫은 뒤 발표 파일을 열어 주세요.)
pause
