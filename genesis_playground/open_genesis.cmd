@echo off
pushd "%~dp0"
wsl.exe -d Ubuntu-22.04 -- bash run_cpu.sh viewer
if errorlevel 1 pause
popd
