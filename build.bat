@echo off
echo Installing dependencies...
pip install -r requirements.txt
echo.
echo Building executable...
pyinstaller --onefile --console --name TG-Proxy-Rotator --icon=NONE tg_proxy_rotator.py
echo.
echo Done! Executable is in dist\TG-Proxy-Rotator.exe
pause
