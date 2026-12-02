#!/bin/sh
set -e
echo "[PG-Shield] Resetting demo roles and baseline target..."
curl -s -X POST http://localhost:8080/api/reset-demo
echo ""
echo "[PG-Shield] Reset complete. Ready for next live demonstration."
