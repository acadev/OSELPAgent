# Run from the repository root. Python 3.11+ is required. No model is needed.
$ErrorActionPreference = 'Stop'
python -m oselp --db data/demo.sqlite3 demo
python -m oselp --db data/demo.sqlite3 serve --port 8765
