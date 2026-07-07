@echo off
cd /d "C:\Users\mk-ki\Workspace\MedievalWarfare-x64-winportable"
echo y | "C:\Users\mk-ki\Workspace\MedievalWarfare-x64-winportable\OpenRA.Utility.exe" mw --update-mod ExplicitSequenceFilenames --apply --skip-maps
echo.
echo Exit code: %ERRORLEVEL%
