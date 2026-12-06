@echo off
cd /d "%~dp0"
echo Opening the one-pager and report in your browser...
start "" "docs\project_one_pager.html"
start "" "data\my_report.html"
echo.
echo In each tab:
echo   1. Press Ctrl+P
echo   2. Destination: Save as PDF / Microsoft Print to PDF
echo   3. Paper: A4, Portrait
echo   4. Turn on "Background graphics"
echo   5. Save to Desktop
echo.
pause
