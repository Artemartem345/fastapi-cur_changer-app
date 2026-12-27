#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
case "${1:-all}" in
  critical|major) cmd=(python -m pytest -p no:cacheprovider -q --tb=short -m "$1");;
  all) cmd=(sh -ec 'export COVERAGE_FILE=/tmp/.coverage
    python -m coverage run --branch --source=app -m pytest -p no:cacheprovider -q --tb=short
    python -m coverage report -m');;
  *) echo "bash scripts/qa.sh critical|major|all"; exit 2;;
esac
dc=(docker compose -p "kross-qa-$$" -f compose.test.yaml)
trap '"${dc[@]}" down --rmi local' EXIT
"${dc[@]}" run --build --rm -T tests "${cmd[@]}"
