@echo off
setlocal
chcp 65001 >nul
cd /d "%~dp0"
set "MASTER=SHREDDER_BLENDER_MASTER_RGB_LOSSLESS.mp4"
set "EXPECTED=72300d2e3cab52e58857ad8fad1f819108e8a8e158adb30fc16e827b0bda7b67"
if exist "%MASTER%" goto CHECK_EXISTING
if not exist "SHREDDER_RGB_MASTER.part001" goto MISSING
if not exist "SHREDDER_RGB_MASTER.part002" goto MISSING
if exist "%MASTER%.partial" goto PARTIAL_EXISTS
echo Dang ghep hai phan. Can khoang 1,1 GB dung luong trong.
copy /b "SHREDDER_RGB_MASTER.part001"+"SHREDDER_RGB_MASTER.part002" "%MASTER%.partial" >nul
if errorlevel 1 goto FAILED
echo Dang kiem tra SHA-256 cua toan bo video...
certutil -hashfile "%MASTER%.partial" SHA256 | findstr /i /c:"%EXPECTED%" >nul
if errorlevel 1 goto FAILED
if exist "%MASTER%" goto DEST_APPEARED
move /-Y "%MASTER%.partial" "%MASTER%" >nul
if errorlevel 1 goto FAILED
echo THANH CONG. Master RGB duoc ghep chinh xac, khong nen lai.
echo File: %MASTER%
pause
exit /b 0
:CHECK_EXISTING
certutil -hashfile "%MASTER%" SHA256 | findstr /i /c:"%EXPECTED%" >nul
if errorlevel 1 goto REFUSE_OVERWRITE
echo Master da ton tai va SHA-256 chinh xac. Khong ghi de.
pause
exit /b 0
:REFUSE_OVERWRITE
echo File master da ton tai nhung hash khac. Khong ghi de.
echo Hay chuyen file do sang thu muc khac roi thu lai.
pause
exit /b 1
:MISSING
echo Thieu part001 hoac part002. Tai ca hai phan vao cung thu muc voi file BAT.
pause
exit /b 1
:PARTIAL_EXISTS
echo File .partial da ton tai. Kiem tra va doi ten file do truoc khi chay lai.
pause
exit /b 1
:DEST_APPEARED
echo File dich vua xuat hien. Khong ghi de. File .partial da duoc kiem tra.
pause
exit /b 1
:FAILED
echo Gheplai that bai hoac SHA-256 khong trung khop. Master goc khong bi ghi de.
echo Hay kiem tra dung luong trong va tai lai part bi loi.
pause
exit /b 1
