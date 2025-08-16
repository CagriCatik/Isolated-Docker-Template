# Isolated-Docker

Minimal, realistic example showing how to run a Flask app inside Docker with **no internet access** during build and runtime.

This project demonstrates:

- Secure and reproducible offline builds with a wheelhouse.
- How to run containers with `--network=none` for complete network isolation.
- Validation of offline status with a custom script.
- Step by step setup for Windows PowerShell, Bash (Linux/macOS).
- Troubleshooting and common error workarounds.
- Architectural diagrams for build and runtime phases.
- Why running containers without internet access can be critical.

---

## Why offline containers matter

Running Docker containers without internet connectivity has several benefits:

1. **Security**  
   - Reduces attack surface by preventing outbound or inbound traffic.  
   - Blocks malware from exfiltrating data.  
   - Stronger isolation if a container is compromised.

2. **Compliance**  
   - Meets regulatory requirements in finance, healthcare, and defense.  
   - Prevents unverified data transfers.  
   - Simplifies audits and reproducibility guarantees.

3. **Reproducibility & Stability**  
   - Ensures deterministic builds by using pre-fetched wheels.  
   - Prevents hidden dependency updates from breaking builds.  
   - Removes reliance on external repositories.

4. **Dependency Control**  
   - Only approved packages are installed.  
   - Avoids supply-chain risks from untrusted registries.  

5. **Air-gapped Environments**  
   - Suitable for critical infrastructure where internet is prohibited.  
   - Validates applications can function fully offline.  

---

## Sequence Diagram

```mermaid
sequenceDiagram
  autonumber
  participant Dev as Developer
  participant Eng as Docker Engine
  participant Bld as Build stage [network none]
  participant Img as Image offline flask app
  participant Run as Container [network none]
  participant Cli as Host client

  rect rgb(255,248,225)
    Dev->>Eng: docker build --network=none -t offline-flask-app .
    Eng->>Bld: start from python:3.12-slim
    Dev->>Bld: COPY requirements.txt and wheelhouse
    Bld->>Bld: pip install --no-index --find-links=/wheelhouse
    Note right of Bld: No egress, wheels only
    Dev->>Bld: COPY app and offline_check.py
    Bld-->>Eng: produce image offline-flask-app
    Eng-->>Dev: build complete
  end

  rect rgb(232,245,233)
    Dev->>Eng: docker run --network=none -p 8000:8000 offline-flask-app
    Eng->>Run: start container with loopback only
    Run->>Run: python -m app.main listen on 8000
    Cli->>Run: GET /
    Run-->>Cli: Hello Offline World
  end

  rect rgb(243,229,245)
    Dev->>Eng: docker run --network=none offline-flask-app python /app/offline_check.py
    Run->>Run: check default route
    Run->>Run: check TCP to 1.1.1.1:80
    Run->>Run: check UDP to 1.1.1.1:53
    Run->>Run: check DNS resolution
    Run-->>Dev: Offline validation PASS
  end

```

## Flowchart

```mermaid
flowchart TB
  %% ========= Styles =========
  classDef host fill:#e3f2fd,stroke:#1e88e5,stroke-width:2px,color:#0d47a1
  classDef build fill:#fff8e1,stroke:#f57c00,stroke-width:2px,color:#e65100
  classDef image fill:#e8f5e9,stroke:#2e7d32,stroke-width:2px,color:#1b5e20
  classDef runtime fill:#f3e5f5,stroke:#6a1b9a,stroke-width:2px,color:#4a148c
  classDef check fill:#ffebee,stroke:#c62828,stroke-width:2px,color:#b71c1c

  %% ========= Host =========
  subgraph H[Host Machine]
    host_cli["CLI\nPowerShell or Bash"]
    host_src["Source code\napp, requirements.txt,\nDockerfile, offline_check.py"]
    host_wheels["Wheelhouse\nLinux wheels cp312"]
  end

  %% ========= Build =========
  subgraph B[Docker Build - network=none]
    build_from["FROM python:3.12-slim"]
    build_pip["pip install\n--no-index --find-links=/wheelhouse"]
    build_copy["COPY app and offline_check.py"]
  end

  %% ========= Image =========
  subgraph I[Image offline-flask-app]
    image_app["Flask app\napp.main listens on 8000"]
    image_expose["EXPOSE 8000"]
  end

  %% ========= Runtime =========
  subgraph R[Docker Run - network=none]
    run_net["Container networking\nloopback only, no default route"]
    run_srv["Flask server\n0.0.0.0:8000"]
    run_check["offline_check.py\nchecks route, TCP, UDP, DNS"]
  end

  %% ========= Flows =========
  host_cli -->|docker build --network=none| build_from
  host_src -->|COPY requirements.txt| build_from
  host_wheels -->|COPY wheelhouse| build_from

  build_from --> build_pip
  build_pip --> build_copy
  build_copy --> image_app
  image_app --> image_expose

  image_app -->|docker run --network=none -p 8000:8000| run_net
  run_net --> run_srv

  host_cli -->|curl http://localhost:8000| run_srv
  run_srv -->|Hello Offline World| host_cli

  run_check --> run_net

  %% ========= Classes =========
  class host_cli,host_src,host_wheels host
  class build_from,build_pip,build_copy build
  class image_app,image_expose image
  class run_net,run_srv runtime
  class run_check check

```

---

## Overview

- Base image: `python:3.12-slim`
- Flask app serves on port `8000`.
- Build uses `--network=none` with an offline wheelhouse.
- Runtime uses `--network none` to prevent external connectivity.
- `offline_check.py` validates offline conditions inside the container.

[Note] This setup targets offline network egress. It does not address non-network data flows. Port 8000 is exposed for host-to-container access via Docker port publishing, which does not grant the container internet access.

---

## Project layout

```bash

isolated-docker-test/
├── app/
│   ├── __init__.py
│   └── main.py
├── requirements.txt
├── offline_check.py
├── Dockerfile
└── README.md

```

---

## Prerequisites

- Docker Desktop with BuildKit support.
- Internet access on the host to prefetch Python wheels once.
- Windows PowerShell 5+ or PowerShell 7+ (for Windows users), or Bash (Linux/macOS).

---

## Quick start (Windows PowerShell, recommended)

1) Enable BuildKit for this session:

```powershell
$env:DOCKER_BUILDKIT=1
````

1. Prepare a Linux-compatible wheelhouse using a temporary Linux container:

```powershell
# From the project root
Remove-Item -Recurse -Force wheelhouse -ErrorAction Ignore
New-Item -ItemType Directory -Path wheelhouse | Out-Null

# Use a helper Linux container to download correct wheels for CPython 3.12
docker run --rm `
  -v ${PWD}:/src `
  -w /src `
  python:3.12 `
  bash -lc "python -m pip install --upgrade pip && python -m pip download --only-binary=:all: --dest wheelhouse -r requirements.txt"
```

2. Build the image with no network:

```powershell
docker build --network=none -t offline-flask-app .
```

3. Run with no network and publish port 8000:

```powershell
docker run --rm -p 8000:8000 --network none offline-flask-app
```

4. Validate offline status:

```powershell
docker run --rm --network none offline-flask-app python /app/offline_check.py
```

Expected output includes PASS for all checks and exit code 0.

---

## Alternative: Prepare wheelhouse on host without Docker (PowerShell)

If you prefer to download wheels on the host using pip with explicit platform tags:

```powershell
Remove-Item -Recurse -Force wheelhouse -ErrorAction Ignore
New-Item -ItemType Directory -Path wheelhouse | Out-Null

python -m pip install --upgrade pip

# Manylinux 2.28 wheels for CPython 3.12, x86_64
python -m pip download `
  --only-binary=:all: `
  --dest wheelhouse `
  --platform manylinux_2_28_x86_64 `
  --implementation cp `
  --python-version 3.12 `
  --abi cp312 `
  -r requirements.txt

# Fallback pass for projects still on manylinux2014
python -m pip download `
  --only-binary=:all: `
  --dest wheelhouse `
  --platform manylinux2014_x86_64 `
  --implementation cp `
  --python-version 3.12 `
  --abi cp312 `
  Flask==3.0.3 Jinja2 Werkzeug Click MarkupSafe Itsdangerous Blinker
```

Verify wheels:

```powershell
Get-ChildItem wheelhouse | Select-String -Pattern "flask-3\.0\.3.*(manylinux_2_28|manylinux2014).*\.whl"
Get-ChildItem wheelhouse | Select-String -Pattern "markupsafe-2\..*cp312.*(manylinux_2_28|manylinux2014).*\.whl"
```

Then build and run as shown above.

---

## Linux/macOS (Bash)

Helper container method:

```bash
export DOCKER_BUILDKIT=1

rm -rf wheelhouse
mkdir -p wheelhouse

docker run --rm \
  -v "$PWD:/src" \
  -w /src \
  python:3.12 \
  bash -lc "python -m pip install --upgrade pip && python -m pip download --only-binary=:all: --dest wheelhouse -r requirements.txt"

docker build --network=none -t offline-flask-app .
docker run --rm -p 8000:8000 --network none offline-flask-app
docker run --rm --network none offline-flask-app python /app/offline_check.py
```

Host pip with explicit platform (Intel x86_64):

```bash
python -m pip install --upgrade pip
rm -rf wheelhouse
mkdir -p wheelhouse

python -m pip download \
  --only-binary=:all: \
  --dest wheelhouse \
  --platform manylinux_2_28_x86_64 \
  --implementation cp \
  --python-version 3.12 \
  --abi cp312 \
  -r requirements.txt

python -m pip download \
  --only-binary=:all: \
  --dest wheelhouse \
  --platform manylinux2014_x86_64 \
  --implementation cp \
  --python-version 3.12 \
  --abi cp312 \
  Flask==3.0.3 Jinja2 Werkzeug Click MarkupSafe Itsdangerous Blinker
```

Apple Silicon (aarch64) note:

```bash
# If your Docker engine uses linux/arm64
python -m pip download \
  --only-binary=:all: \
  --dest wheelhouse \
  --platform manylinux_2_28_aarch64 \
  --implementation cp \
  --python-version 3.12 \
  --abi cp312 \
  -r requirements.txt
```

---

## Build, run, and test

Build:

```powershell
$env:DOCKER_BUILDKIT=1
docker build --network=none -t offline-flask-app .
```

Run app:

```powershell
docker run --rm -p 8000:8000 --network none offline-flask-app
```

Test app from host:

```powershell
curl http://127.0.0.1:8000/
# Hello, Offline World!
```

Validate offline status:

```powershell
docker run --rm --network none offline-flask-app python /app/offline_check.py
```

Expected sample:

```bash
[PASS] No default route: No default route
[PASS] TCP to 1.1.1.1:80 blocked: TCP blocked to 1.1.1.1:80 (OSError)
[PASS] UDP to 1.1.1.1:53 blocked: UDP blocked to 1.1.1.1:53 (OSError)
[PASS] DNS resolution fails: DNS resolution failed (gaierror)
Offline validation: PASS
```

Exit code 0 indicates offline.

---

## Common errors and workarounds

1. PowerShell does not accept inline env assignment

```bash
DOCKER_BUILDKIT=1 docker build ...
```

Fix:

```powershell
$env:DOCKER_BUILDKIT=1
docker build ...
```

Alternatively:

```powershell
cmd /c "set DOCKER_BUILDKIT=1 && docker build ..."
```

2. Error: DOCKER_BUILDKIT expects boolean value parsing "1 "
   Cause: trailing space after the 1 in cmd one-liner.
   Fix: remove the trailing space or use PowerShell syntax:

```powershell
$env:DOCKER_BUILDKIT=1
```

3. ERROR: No matching distribution found for MarkupSafe>=2.0
   Cause: wheelhouse has wrong platform (Windows wheels) or missing dependency wheels.
   Fix: recreate wheelhouse with Linux manylinux wheels using the helper container, or use pip download with explicit `--platform ...` as shown above. Verify you have a `markupsafe-2.x-...-cp312-...-manylinux...whl`.

4. ERROR: No matching distribution found for Flask==3.0.3
   Cause: missing Flask wheel for the target platform in wheelhouse.
   Fix: ensure `flask-3.0.3-...-manylinux...whl` is present. Use the helper container method to download.

5. Pip tries to build from sdist
   Symptoms: attempts to compile or errors about build tools when offline.
   Fix: always pass `--only-binary=:all:` when downloading wheels, and ensure wheelhouse contains wheels for all transitive dependencies.

6. Docker build still tries to reach the network
   Cause: missing wheels; pip has no index and cannot fetch. Build will fail by design, which is correct for offline guarantees.
   Fix: ensure wheelhouse is complete before building.

7. Architecture mismatch
   If Docker Desktop runs a different architecture (for example, linux/arm64 on Apple Silicon), wheels must match that platform. Use the `--platform manylinux_2_28_aarch64` variant or the helper container method running on the same Docker engine.

---

## How offline is enforced

- Build time: `docker build --network=none` and `pip install --no-index --find-links=/wheelhouse` prevent outbound network access and index use.
- Runtime: `docker run --network none` removes network interfaces except loopback. `offline_check.py` verifies there is no default route, TCP connect to 1.1.1.1:80 fails, UDP to 1.1.1.1:53 fails, and DNS resolution fails.

Prevents outbound network access during build and run via `--network=none`.

---

## File references

- `Dockerfile`: uses `python:3.12-slim`, copies `wheelhouse/`, installs with `--no-index`, exposes `8000`, runs `python -m app.main`.
- `app/main.py`: serves "Hello, Offline World!" at `/` on port 8000.
- `offline_check.py`: prints PASS/FAIL for routing, TCP, UDP, and DNS checks and uses exit code to indicate offline status.

---

## Clean up

Stop containers:

```powershell
docker ps
docker stop <container-id>
```

Remove the image:

```powershell
docker rmi offline-flask-app
```

Remove wheelhouse:

```powershell
Remove-Item -Recurse -Force wheelhouse
```
