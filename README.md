n8n + Python Worker (Run Python Scripts via HTTP Request Node)

This project allows you to run Python scripts inside Docker from n8n v2 workflows using an HTTP Request node.
This is the recommended, production-safe replacement for Execute Command in n8n v2.

Architecture (High Level)
n8n Workflow
   ↓
HTTP Request Node
   ↓
Python Worker (FastAPI + Docker)
   ↓
Python Script Executes
   ↓
stdout (JSON) returned to n8n


n8n → orchestration only

Worker → Python execution environment

n8n does not run Python internally.

Requirements

Docker Desktop

Docker Compose

Git (for collaboration)

Project Structure
.
├─ docker-compose.yml
├─ n8n_data/              # Runtime data (DO NOT COMMIT)
└─ worker/
   ├─ Dockerfile
   ├─ requirements.txt
   ├─ app.py              # FastAPI worker service
   └─ scripts/
      └─ example.py       # Python scripts live here

Initial Setup
Build and start everything
docker compose up --build

Open n8n
http://localhost:5678

Installing Python Libraries

Edit:

worker/requirements.txt


Example:

fastapi
uvicorn
numpy
opencv-python
matplotlib


After any change, rebuild the worker:

docker compose down
docker compose build --no-cache worker
docker compose up

Writing a Python Script

Create scripts in:

worker/scripts/

Example: worker/scripts/example.py
import json
import sys

raw = sys.stdin.read().strip()
data = json.loads(raw) if raw else {}

result = {
    "ok": True,
    "input": data,
    "double": data.get("x", 0) * 2
}

print(json.dumps(result))

Rules (Important)

Always print JSON to stdout

Use stderr for logs if needed

Exit code 0 means success

Running a Python Script from n8n
1. Create a Workflow

Add:

Manual Trigger

HTTP Request node

2. HTTP Request Node Configuration

Method

POST


URL

http://worker:8000/run


Body Content Type

JSON


Body

{
  "cmd": "python /scripts/example.py",
  "stdin": "{\"x\": 21}"
}

Parsing Python Output in n8n (Recommended)

Add a Code node after the HTTP Request node:

const stdout = $json.stdout.trim();
return [{ json: JSON.parse(stdout) }];


Downstream nodes will now receive structured data:

{
  "ok": true,
  "input": { "x": 21 },
  "double": 42
}

Confirming the Script Ran

Check the HTTP Request node output:

exit_code: 0 → script executed

stdout contains JSON → script ran successfully

stderr empty → no errors

Example:

{
  "stdout": "{\"ok\":true,\"double\":42}",
  "stderr": "",
  "exit_code": 0
}

Common Errors & Fixes
ModuleNotFoundError

You forgot to rebuild the worker after editing requirements.txt.

Fix:

docker compose build --no-cache worker
docker compose up

Unexpected end of JSON input

Your Python script did not print valid JSON.

Fix:

Ensure print(json.dumps(...)) runs

Remove extra print() calls

Python Runner Warning in n8n
Python runner unavailable: Python 3 is missing from this system


This is expected and can be ignored.
n8n v2 does not run Python internally — your worker is the correct solution.

Collaboration

Commit everything except n8n_data/

Share the repo

Teammates run:

docker compose up --build

Summary

Python runs inside Docker

n8n triggers scripts via HTTP

Scripts live in worker/scripts

Output must be JSON

Fully supported in n8n v2

Clean replacement for Execute Command