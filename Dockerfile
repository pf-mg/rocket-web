# syntax=docker/dockerfile:1
# Rocket Web image.
#
# Rocket: base images are official only.
#   - build stage:   node:24-alpine (Docker Official Image)
#   - python stages: dhi.io/python (Docker Hardened Images, published by Docker,
#     free, Apache-2.0). Pull requires `docker login dhi.io` with a Docker ID.
# The runtime image has no shell, no package manager, no compilers and no
# ffmpeg program: audio is handled by PyAV (see utils/rocket_audio.py).
#
# Rocket: no AI model is downloaded at build or at start. The image runs with
# OFFLINE_MODE=true; models (embedding, reranking, Whisper) are installed only by
# the administrator, by hand. See docs/modelos-offline.md.
ARG USE_CUDA=false
# Tested with cu117 for CUDA 11 and cu121 for CUDA 12 (default)
ARG USE_CUDA_VER=cu121
# Name of the local embedding model the administrator may install by hand.
# Nothing is downloaded: without the model files, document search needs an
# embedding engine configured in Admin > Settings > Documents.
ARG USE_EMBEDDING_MODEL=sentence-transformers/all-MiniLM-L6-v2
ARG USE_RERANKING_MODEL=""

# Tiktoken encoding (a tokenizer file, not an AI model), baked read-only into the image.
ARG USE_TIKTOKEN_ENCODING_NAME="cl100k_base"

ARG BUILD_HASH=dev-build
# Rocket: version metadata only. Never pass secrets through build args.
ARG ROCKET_WEB_VERSION=dev
ARG BASE_VERSION=0.6.5
# Rocket: the image runs as a non-root user (uid/gid 1000, matching the data volume).
ARG UID=1000
ARG GID=1000

# Rocket: pandoc (document conversion) is not in the base image. The official
# static release is pinned and verified by SHA-256 (https://github.com/jgm/pandoc/releases).
ARG PANDOC_VERSION=3.14
ARG PANDOC_SHA256_AMD64=c5f4720cdefb3f7bdc5d07202ef579feef0d1370773c873804dd8fdaa8c4f1b8
ARG PANDOC_SHA256_ARM64=c692f3d78a415741bbbac4cdbbbe26fa7edca1f43d2301b982fbf4009cc8cf7f

ARG PYTHON_DEV=dhi.io/python:3.14-dev
ARG PYTHON_RUNTIME=dhi.io/python:3.14

######## WebUI frontend ########
FROM --platform=$BUILDPLATFORM node:24-alpine AS build
ARG BUILD_HASH

WORKDIR /app

COPY package.json package-lock.json ./
# Rocket: skip the CUDA binary download of onnxruntime-node (release asset returns 404; not used by the web build).
ENV ONNXRUNTIME_NODE_INSTALL_CUDA=skip
RUN npm ci

COPY . .
ENV APP_BUILD_HASH=${BUILD_HASH}
RUN npm run build

######## Runtime base, referenced by name (COPY --from cannot expand ARGs) ########
FROM ${PYTHON_RUNTIME} AS runtime-base

######## Python dependencies, pandoc and runtime files (build only) ########
FROM ${PYTHON_DEV} AS pydeps
ARG TARGETARCH
ARG USE_CUDA
ARG USE_CUDA_VER
ARG USE_TIKTOKEN_ENCODING_NAME
ARG PANDOC_VERSION
ARG PANDOC_SHA256_AMD64
ARG PANDOC_SHA256_ARM64
ARG UID
ARG GID
ARG PYTHON_RUNTIME

# Compilers only for wheels built from source; they never reach the runtime image.
RUN apt-get update && \
    apt-get install -y --no-install-recommends build-essential && \
    rm -rf /var/lib/apt/lists/*

COPY ./backend/requirements.txt /tmp/requirements.txt
RUN python3 -m venv /opt/venv && \
    /opt/venv/bin/pip install --no-cache-dir --upgrade pip setuptools wheel uv && \
    if [ "$USE_CUDA" = "true" ]; then \
      /opt/venv/bin/uv pip install --python /opt/venv/bin/python --no-cache torch torchvision torchaudio --index-url "https://download.pytorch.org/whl/$USE_CUDA_VER"; \
    else \
      /opt/venv/bin/uv pip install --python /opt/venv/bin/python --no-cache torch torchvision torchaudio --index-url https://download.pytorch.org/whl/cpu; \
    fi && \
    /opt/venv/bin/uv pip install --python /opt/venv/bin/python --no-cache -r /tmp/requirements.txt && \
    # Tokenizer file for the optional token text splitter (no AI model).
    mkdir -p /opt/tiktoken && \
    TIKTOKEN_CACHE_DIR=/opt/tiktoken /opt/venv/bin/python -c "import tiktoken; tiktoken.get_encoding('${USE_TIKTOKEN_ENCODING_NAME}')" && \
    # Rocket: pip and uv are build-time tools only; keep them out of the runtime image.
    /opt/venv/bin/pip uninstall -y pip uv && \
    rm -f /opt/venv/bin/uv /opt/venv/bin/uvx && \
    find /opt/venv -name '__pycache__' -type d -prune -exec rm -rf {} +

# pandoc: official static binary, checksum verified (no curl needed).
RUN arch="${TARGETARCH:-amd64}" && \
    case "$arch" in amd64) sum="$PANDOC_SHA256_AMD64" ;; arm64) sum="$PANDOC_SHA256_ARM64" ;; *) echo "unsupported arch: $arch" >&2; exit 1 ;; esac && \
    python3 - "$PANDOC_VERSION" "$arch" "$sum" <<'PY'
import hashlib, sys, tarfile, urllib.request
ver, arch, want = sys.argv[1:4]
url = f"https://github.com/jgm/pandoc/releases/download/{ver}/pandoc-{ver}-linux-{arch}.tar.gz"
data = urllib.request.urlopen(url, timeout=120).read()
got = hashlib.sha256(data).hexdigest()
if got != want:
    sys.exit(f"pandoc checksum mismatch: {got} != {want}")
open("/tmp/pandoc.tgz", "wb").write(data)
with tarfile.open("/tmp/pandoc.tgz") as t:
    m = t.getmember(f"pandoc-{ver}/bin/pandoc")
    m.name = "pandoc"
    t.extract(m, "/opt/pandoc", filter="data")
PY

# Runtime user (uid/gid 1000) and the writable /app tree, prepared here because
# the runtime image has no shell.
COPY --from=runtime-base /etc/passwd /tmp/rt/passwd
COPY --from=runtime-base /etc/group /tmp/rt/group
RUN echo "app:x:${UID}:${GID}:app:/app:/sbin/nologin" >> /tmp/rt/passwd && \
    echo "app:x:${GID}:" >> /tmp/rt/group && \
    mkdir -p /tmp/rt/app/backend/data && chown -R ${UID}:${GID} /tmp/rt/app && \
    chmod 0755 /opt/pandoc/pandoc

######## WebUI backend (runtime) ########
FROM runtime-base AS base

ARG USE_CUDA
ARG USE_CUDA_VER
ARG USE_EMBEDDING_MODEL
ARG USE_RERANKING_MODEL
ARG USE_TIKTOKEN_ENCODING_NAME
ARG UID
ARG GID
ARG ROCKET_WEB_VERSION
ARG BASE_VERSION

# Rocket: image metadata (version labels only, no secrets)
LABEL rocket.version="${ROCKET_WEB_VERSION}" \
    rocket.base-version="${BASE_VERSION}"

## Basis ##
ENV ENV=prod \
    PORT=8080 \
    HOME=/app \
    VIRTUAL_ENV=/opt/venv \
    PATH=/opt/venv/bin:/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin \
    # pass build args to the build
    USE_CUDA_DOCKER=${USE_CUDA} \
    USE_CUDA_DOCKER_VER=${USE_CUDA_VER} \
    USE_EMBEDDING_MODEL_DOCKER=${USE_EMBEDDING_MODEL} \
    USE_RERANKING_MODEL_DOCKER=${USE_RERANKING_MODEL}

## Basis URL Config ##
ENV OPENAI_API_BASE_URL=""

## API Key and Security Config ##
ENV OPENAI_API_KEY="" \
    WEBUI_SECRET_KEY="" \
    SCARF_NO_ANALYTICS=true \
    DO_NOT_TRACK=true \
    ANONYMIZED_TELEMETRY=false

## Rocket: no automatic model downloads (manual, by the administrator only) ##
ENV OFFLINE_MODE=true \
    HF_HUB_OFFLINE=1 \
    TRANSFORMERS_OFFLINE=1 \
    HF_HUB_DISABLE_TELEMETRY=1 \
    RAG_EMBEDDING_MODEL_AUTO_UPDATE=false \
    RAG_RERANKING_MODEL_AUTO_UPDATE=false \
    WHISPER_MODEL_AUTO_UPDATE=false

## whisper STT model settings (installed by hand; see docs/modelos-offline.md) ##
ENV WHISPER_MODEL="base" \
    WHISPER_MODEL_DIR="/app/backend/data/cache/whisper/models"

## RAG Embedding model settings (installed by hand; see docs/modelos-offline.md) ##
ENV RAG_EMBEDDING_MODEL="$USE_EMBEDDING_MODEL_DOCKER" \
    RAG_RERANKING_MODEL="$USE_RERANKING_MODEL_DOCKER" \
    SENTENCE_TRANSFORMERS_HOME="/app/backend/data/cache/embedding/models"

## Tiktoken settings (tokenizer baked read-only into the image) ##
ENV TIKTOKEN_ENCODING_NAME="${USE_TIKTOKEN_ENCODING_NAME}" \
    TIKTOKEN_CACHE_DIR="/opt/tiktoken"

## Hugging Face cache (only what the administrator installs) ##
ENV HF_HOME="/app/backend/data/cache/embedding/models"

COPY --from=pydeps /tmp/rt/passwd /etc/passwd
COPY --from=pydeps /tmp/rt/group /etc/group
COPY --from=pydeps --chown=${UID}:${GID} /tmp/rt/app /app
COPY --from=pydeps /opt/venv /opt/venv
COPY --from=pydeps /opt/tiktoken /opt/tiktoken
COPY --from=pydeps /opt/pandoc/pandoc /usr/local/bin/pandoc

WORKDIR /app/backend

# copy built frontend files
COPY --chown=${UID}:${GID} --from=build /app/build /app/build
COPY --chown=${UID}:${GID} --from=build /app/CHANGELOG.md /app/CHANGELOG.md
COPY --chown=${UID}:${GID} --from=build /app/package.json /app/package.json

# Rocket: license and notice (BSD-3-Clause attribution) at a documented path
COPY --from=build /app/LICENSE /usr/share/doc/rocket-web/LICENSE
COPY --from=build /app/NOTICE /usr/share/doc/rocket-web/NOTICE

# copy backend files
COPY --chown=${UID}:${GID} ./backend .

EXPOSE 8080

# Rocket: healthcheck with the bundled Python (no shell, curl or jq in the image).
HEALTHCHECK CMD ["python3", "-c", "import json,os,sys,urllib.request as u; r=u.urlopen('http://localhost:%s/health' % os.environ.get('PORT','8080'), timeout=5); sys.exit(0 if json.load(r).get('status') is True else 1)"]

USER ${UID}:${GID}

ARG BUILD_HASH
ENV WEBUI_BUILD_VERSION=${BUILD_HASH}
ENV DOCKER=true

CMD ["python3", "start.py"]
