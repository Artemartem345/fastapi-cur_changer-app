@echo off
cd /d "%~dp0"
docker compose -f compose.demo.yaml stop || pause
