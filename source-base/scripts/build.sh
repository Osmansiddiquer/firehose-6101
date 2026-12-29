#!/usr/bin/env bash
set -euo pipefail
test -s course.json || python3 scripts/import_course.py
mkdir -p dist/.openai dist/server dist/drizzle
cp .openai/hosting.json dist/.openai/hosting.json
cp drizzle/*.sql dist/drizzle/
python3 scripts/bundle.py
node --check dist/server/index.js
node --test test/backend.test.mjs
