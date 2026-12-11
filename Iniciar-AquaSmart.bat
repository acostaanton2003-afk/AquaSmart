@echo off
setlocal
chcp 65001 >nul
title AquaSmart - Demo local
set "PYTHONUTF8=1"
set "ACTION=start"
if /i "%~1"=="install" set "ACTION=install"
if /i "%~1"=="check" set "ACTION=check"
pushd "%~dp0"
if errorlevel 1 goto path_error
py -3.13 -c "import sys" >nul 2>&1
if not errorlevel 1 (
    py -3.13 "backend\tools\demo_launcher.py" %ACTION%
    goto finished
)
python -c "import sys; sys.exit(0 if sys.version_info[:2] == (3, 13) else 1)" >nul 2>&1
if not errorlevel 1 (
    python "backend\tools\demo_launcher.py" %ACTION%
    goto finished
)
echo No se encontro Python 3.13. Instala Python 3.13 con su lanzador py y vuelve a intentar.
goto finished
:path_error
echo No se pudo abrir la carpeta del proyecto. Extrae o clona el repositorio en una carpeta local.
echo Presiona una tecla para continuar.
pause >nul
exit /b 1
:finished
set "LAUNCH_EXIT=%ERRORLEVEL%"
popd
echo.
echo Presiona una tecla para continuar.
pause >nul
exit /b %LAUNCH_EXIT%
