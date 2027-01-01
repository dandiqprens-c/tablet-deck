@echo off
cd /d "%~dp0"
py -m pip install -r requirements.txt pyinstaller || goto hata
py -m PyInstaller --noconfirm --onefile --noconsole --hidden-import pystray._win32 --collect-all customtkinter --collect-all uiautomation --name TabletDeck deck_modern.pyw || goto hata
echo Hazir: dist\TabletDeck.exe
pause
exit /b 0
:hata
echo Derleme basarisiz.
pause
