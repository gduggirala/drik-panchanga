# Execution Steps

This document provides a clear sequence to start the Drik Panchanga application.

## Option 1: Run API with Docker (recommended)

1. Open terminal in project root:

```bash
cd /Users/gduggirala/projects/drik-panchanga
```

2. (Optional) Stop old container if running:

```bash
docker ps
docker stop distracted_chatterjee 2>/dev/null || true
docker rm distracted_chatterjee 2>/dev/null || true
docker stop drik-panchanga-api 2>/dev/null || true
docker rm drik-panchanga-api 2>/dev/null || true
```

3. Build latest image:

```bash
docker build -t drik-panchanga-api:latest .
```

4. Run container:

```bash
docker run -d --name drik-panchanga-api -p 8000:8000 drik-panchanga-api:latest
```

5. Verify server is up:

```bash
docker ps
curl -sS http://127.0.0.1:8000/
```

6. Open API docs:

```text
http://127.0.0.1:8000/docs
```

7. View logs if needed:

```bash
docker logs -f drik-panchanga-api
```

## Option 2: Run API locally (without Docker)

1. Open terminal in project root:

```bash
cd /Users/gduggirala/projects/drik-panchanga
```

2. Install API dependencies:

```bash
python3 -m pip install -r api/requirements.txt
```

3. Start FastAPI server:

```bash
python3 -m uvicorn api.main:app --host 127.0.0.1 --port 8000
```

4. Verify:

```bash
curl -sS http://127.0.0.1:8000/
```

## Troubleshooting: `pydantic_core` architecture mismatch on macOS

If you see an error like:
`ImportError ... pydantic_core ... incompatible architecture (have 'arm64', need 'x86_64')`

your Python runtime architecture and installed wheel architecture do not match.

1. Check current architecture:

```bash
arch
python3 -c "import platform; print(platform.machine())"
```

Both values should match (`arm64`/`arm64` or `x86_64`/`x86_64`).

2. Recreate a clean virtual environment in the same terminal session:

```bash
cd /Users/gduggirala/projects/drik-panchanga
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -U pip setuptools wheel
python -m pip install --no-cache-dir -r api/requirements.txt
```

3. Start the server from that environment:

```bash
python -m uvicorn api.main:app --host 127.0.0.1 --port 8000
```

Note: On Apple Silicon, if your terminal runs under Rosetta (`x86_64`), use a native terminal (`arm64`) or keep all installs and runtime consistently `x86_64`.

## Stop Commands

- Stop Docker container:

```bash
docker stop drik-panchanga-api
```

- Stop local uvicorn process (if running in background):

```bash
pkill -f "uvicorn api.main:app"
```
