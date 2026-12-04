@echo off
setlocal

if not exist .venv (
    python -m venv .venv
)

call .venv\Scripts\activate
python -m pip install --upgrade pip
pip install -r requirements.txt
pip install pyinstaller

pyinstaller --noconfirm --windowed --name "CIEBPVisionPlayer" --add-data "imagens;imagens" main.py

echo.
echo Build concluido. Executavel em dist\CIEBPVisionPlayer\
pause
