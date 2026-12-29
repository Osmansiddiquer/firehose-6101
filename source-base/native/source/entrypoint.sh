#!/bin/sh
set -eu
data="${FIREHOSE_DATA_PATH:-/data}"
mkdir -p "$data"
if [ "$(id -u)" = 0 ]; then
  chown 10001:10001 "$data"
  chmod 700 "$data"
  exec setpriv --reuid=10001 --regid=10001 --clear-groups --no-new-privs \
    gunicorn --workers 1 --bind "0.0.0.0:${PORT:-8080}" --timeout 30 app:application
fi
exec gunicorn --workers 1 --bind "0.0.0.0:${PORT:-8080}" --timeout 30 app:application
