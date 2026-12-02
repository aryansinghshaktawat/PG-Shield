#!/bin/sh
set -e

cat << 'EOF' > "$PGDATA/pg_hba.conf"
# ==============================================================================
# PG-Shield Hardened Host-Based Authentication (pg_hba.conf)
# ==============================================================================
# Local Unix socket access for container maintenance & encrypted backups
local   all             postgres                                trust
local   all             all                                     scram-sha-256

# Explicitly REJECT all unencrypted TCP connections (IPv4 & IPv6)
hostnossl all           all             0.0.0.0/0               reject
hostnossl all           all             ::/0                    reject

# Enforce mandatory TLS + SCRAM-SHA-256 for all network connections
hostssl all             all             0.0.0.0/0               scram-sha-256
hostssl all             all             ::/0                    scram-sha-256
EOF

chmod 600 "$PGDATA/pg_hba.conf"
