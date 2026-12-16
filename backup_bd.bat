@echo off
rem Backup cu comenzi INSERT pentru tabelele aplicatiei horecaapp (cele din models.py).
rem Rulare: backup_bd.bat  ->  backup\inserturi_AAAAMMZZ_HHMMSS.sql
rem Restaurare (dupa migrate): psql -U matei -d bd -f backup\inserturi_....sql

setlocal
set PG_BIN=C:\Program Files\PostgreSQL\18\bin
set PGHOST=localhost
set PGPORT=5432
set PGUSER=matei
set PGPASSWORD=1234
set BAZA=bd
set SCHEMA=django

for /f %%t in ('powershell -NoProfile -Command "Get-Date -Format yyyyMMdd_HHmmss"') do set MOMENT=%%t

if not exist "%~dp0backup" mkdir "%~dp0backup"
set FISIER=%~dp0backup\inserturi_%MOMENT%.sql

rem --data-only: doar datele, fara CREATE TABLE (tabelele le face migrate)
rem --column-inserts: cate un INSERT cu numele coloanelor pentru fiecare rand
rem pg_dump scrie tabelele in ordinea cheilor straine, deci fisierul se poate rula direct
"%PG_BIN%\pg_dump.exe" --dbname=%BAZA% --schema=%SCHEMA% --table="%SCHEMA%.horecaapp_*" ^
    --data-only --column-inserts --no-owner --no-privileges ^
    --encoding=UTF8 --file="%FISIER%"

if errorlevel 1 (
    echo Backup-ul a esuat.
    exit /b 1
)

for /f %%n in ('%SystemRoot%\System32\find.exe /c "INSERT INTO" ^< "%FISIER%"') do set NR=%%n
echo Backup salvat in %FISIER% (%NR% comenzi INSERT).
endlocal
