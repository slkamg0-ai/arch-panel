@echo off
rem 과제 폴더를 이 파일 위에 끌어다 놓으면 패널 PDF를 만들어요.
if "%~1"=="" (
  echo 과제 폴더를 이 파일 위에 끌어다 놓아 주세요.
  pause
  exit /b 1
)
where py >nul 2>nul
if %errorlevel%==0 (
  py -3 "%~dp0make_panel.py" "%~1"
) else (
  python "%~dp0make_panel.py" "%~1"
)
pause
