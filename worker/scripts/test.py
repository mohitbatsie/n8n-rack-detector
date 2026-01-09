import sys
import json

raw = sys.stdin.read().strip()

if raw:
    data = json.loads(raw)
else:
    data = {}

result = {
    "ok": True,
    "received": data
}

print(json.dumps(result))
