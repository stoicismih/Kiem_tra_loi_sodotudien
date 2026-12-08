@echo off
chcp 65001 >nul
cd /d "%~dp0"
py -m pip install pyinstaller || goto loi
py -m PyInstaller --onefile --clean --name SoatSoDoDien --add-data "index.html;." app.py || goto loi
echo Xong. File nam o dist\SoatSoDoDien.exe
pause
exit /b
:loi
echo Co loi. Hay chup man hinh nay gui Min.
pause
