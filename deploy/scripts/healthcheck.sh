#!/bin/bash

set -e

HOST="${1:-localhost}"
PORT="${2:-8000}"
TIMEOUT="${3:-30}"

echo "=== Health Check ==="
echo "Host: $HOST"
echo "Port: $PORT"
echo "Timeout: $TIMEOUT seconds"

start_time=$(date +%s)
end_time=$((start_time + TIMEOUT))

while [ $(date +%s) -lt $end_time ]; do
    if curl -s -f http://${HOST}:${PORT}/health > /dev/null; then
        echo "✅ Service is healthy"
        exit 0
    fi
    echo "⏳ Waiting for service to be ready..."
    sleep 2
done

echo "❌ Service is not healthy after ${TIMEOUT} seconds"
exit 1
