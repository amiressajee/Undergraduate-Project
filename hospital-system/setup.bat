@echo off
echo =======================================
echo  MediConnect Hospital System - Setup
echo =======================================

REM Copy env file
if not exist .env (
    copy .env.example .env
    echo Created .env file - please edit database credentials
)

REM Install dependencies
echo Installing Python dependencies...
pip install -r requirements.txt

echo.
echo =======================================
echo  Setup complete!
echo  Next steps:
echo  1. Edit .env and set your MySQL password
echo  2. Create the database: mysql -u root -p
echo     CREATE DATABASE hospital_system;
echo  3. Run: python run.py
echo  4. Open: http://127.0.0.1:5000
echo =======================================
pause
