#!/bin/sh
set -e

CERT_DIR="/var/lib/postgresql/certs"
LOG_DIR="/var/log/postgresql"

mkdir -p "$CERT_DIR" "$LOG_DIR"

if [ ! -f "$CERT_DIR/server.key" ] || [ ! -f "$CERT_DIR/server.crt" ]; then
  openssl req -new -x509 -days 365 -nodes -text     -out "$CERT_DIR/server.crt"     -keyout "$CERT_DIR/server.key"     -subj "/CN=pg-shield.local/O=PG-Shield Lab"
fi

chown -R postgres:postgres "$CERT_DIR" "$LOG_DIR"
chmod 700 "$CERT_DIR"
chmod 600 "$CERT_DIR/server.key"
chmod 644 "$CERT_DIR/server.crt"
chmod 777 "$LOG_DIR"

exec docker-entrypoint.sh "$@"
