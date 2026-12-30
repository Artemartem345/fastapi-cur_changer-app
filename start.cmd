@echo off
setlocal
cd /d "%~dp0"

set COMPOSE_IGNORE_ORPHANS=1

docker info >nul 2>&1 || goto fail

docker compose -f compose.lite.yaml up --build -d --wait || goto fail

docker compose -f compose.demo.yaml stop ui validator kafka || goto fail

for /f %%A in ('docker compose -f compose.lite.yaml port app 8000') do (
  start "" "http://%%A/"
  exit /b 0
)

:fail
echo Check Docker Desktop, Linux containers and port 8001.
pause
exit /b 1
