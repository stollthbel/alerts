#!/usr/bin/env bash
# Send a sample TradingView-style payload at a running relay to test end-to-end.
#
#   Usage:  SHARED_SECRET=... ./scripts/send_test_payload.sh [url] [sample.json]
#   Default url:    http://localhost:8080/tv
#   Default sample: samples/tv_payload.sample.json
#
# The shared secret is injected at send time so it never lives in the sample file.
set -euo pipefail

URL="${1:-http://localhost:8080/tv}"
SAMPLE="${2:-samples/tv_payload.sample.json}"
SECRET="${SHARED_SECRET:-CHANGE_ME}"

BODY="$(SECRET="$SECRET" python3 -c '
import json, os, sys
d = json.load(open(sys.argv[1]))
d["secret"] = os.environ["SECRET"]
print(json.dumps(d))
' "$SAMPLE")"

echo "POST $URL"
curl -sS -X POST "$URL" \
  -H "Content-Type: application/json" \
  -d "$BODY" \
  -w '\nHTTP %{http_code}\n'
