# syntax=docker/dockerfile:1
# Rocket Web image.
#
# Rocket: runtime on Wolfi (cgr.dev/chainguard/wolfi-base), a minimal glibc
# distribution rebuilt continuously, instead of Debian. Only the packages the
# application uses at runtime are installed (python, bash, ffmpeg); compilers,
# git, curl, perl and X11 libraries stay out of the final image.
#
# Rocket: no AI model is downloaded at build or at start. The image runs with
# OFFLINE_MODE=true; models (embedding, reranking, Whisper) are installed only by
# the administrator, by hand. See docs/modelos-offline.md.
#
# use build args in the docker build command with --build-arg="BUILDARG=true"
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
# Rocket: the image runs as a non-root user by default (upstream default was 0).
ARG UID=1000
ARG GID=1000

# Rocket: pandoc is not packaged by Wolfi. The official static release is pinned
# and verified by SHA-256 (https://github.com/jgm/pandoc/releases).
ARG PANDOC_VERSION=3.14
ARG PANDOC_SHA256_AMD64=c5f4720cdefb3f7bdc5d07202ef579feef0d1370773c873804dd8fdaa8c4f1b8
ARG PANDOC_SHA256_ARM64=c692f3d78a415741bbbac4cdbbbe26fa7edca1f43d2301b982fbf4009cc8cf7f

ARG WOLFI_BASE=cgr.dev/chainguard/wolfi-base:latest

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

######## pandoc (static binary, checksum verified) ########
FROM ${WOLFI_BASE} AS pandoc
ARG TARGETARCH
ARG PANDOC_VERSION
ARG PANDOC_SHA256_AMD64
ARG PANDOC_SHA256_ARM64
RUN apk add --no-cache curl && \
    case "${TARGETARCH:-amd64}" in \
      amd64) sum="$PANDOC_SHA256_AMD64" ;; \
      arm64) sum="$PANDOC_SHA256_ARM64" ;; \
      *) echo "unsupported arch: $TARGETARCH" >&2; exit 1 ;; \
    esac && \
    curl -fsSL -o /tmp/pandoc.tgz \
      "https://github.com/jgm/pandoc/releases/download/${PANDOC_VERSION}/pandoc-${PANDOC_VERSION}-linux-${TARGETARCH:-amd64}.tar.gz" && \
    echo "$sum  /tmp/pandoc.tgz" | sha256sum -c - && \
    tar -xzf /tmp/pandoc.tgz -C /tmp && \
    mkdir -p /usr/local/bin && \
    install -m 0755 "/tmp/pandoc-${PANDOC_VERSION}/bin/pandoc" /usr/local/bin/pandoc

######## Python dependencies (build only) ########
FROM ${WOLFI_BASE} AS pydeps
ARG USE_CUDA
ARG USE_CUDA_VER
ARG USE_TIKTOKEN_ENCODING_NAME

RUN apk add --no-cache python-3.14 python-3.14-dev build-base glibc-dev

ENV VIRTUAL_ENV=/opt/venv \
    PATH=/opt/venv/bin:$PATH
COPY ./backend/requirements.txt /tmp/requirements.txt

RUN python3.14 -m venv /opt/venv && \
    /opt/venv/bin/pip install --no-cache-dir --upgrade pip setuptools wheel uv && \
    if [ "$USE_CUDA" = "true" ]; then \
      uv pip install --python /opt/venv/bin/python --no-cache torch torchvision torchaudio --index-url "https://download.pytorch.org/whl/$USE_CUDA_VER"; \
    else \
      uv pip install --python /opt/venv/bin/python --no-cache torch torchvision torchaudio --index-url https://download.pytorch.org/whl/cpu; \
    fi && \
    uv pip install --python /opt/venv/bin/python --no-cache -r /tmp/requirements.txt && \
    # Tokenizer file for the optional token text splitter (no AI model).
    mkdir -p /opt/tiktoken && \
    TIKTOKEN_CACHE_DIR=/opt/tiktoken /opt/venv/bin/python -c "import tiktoken; tiktoken.get_encoding('${USE_TIKTOKEN_ENCODING_NAME}')" && \
    # Rocket: pip and uv are build-time tools only; keep them out of the runtime image.
    /opt/venv/bin/pip uninstall -y pip uv && \
    rm -f /opt/venv/bin/uv /opt/venv/bin/uvx && \
    find /opt/venv -name '__pycache__' -type d -prune -exec rm -rf {} +

######## WebUI backend (runtime) ########
FROM ${WOLFI_BASE} AS base

# Use args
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

# Runtime packages only: python, bash (start.sh) and ffmpeg (audio conversion).
RUN apk add --no-cache python-3.14 bash ffmpeg libstdc++ libgomp && \
    if [ "$UID" -ne 0 ]; then \
      if [ "$GID" -ne 0 ]; then addgroup -g "$GID" app; fi; \
      adduser -u "$UID" -G app -h /app -D -H app; \
    fi

## Basis ##
ENV ENV=prod \
    PORT=8080 \
    VIRTUAL_ENV=/opt/venv \
    PATH=/opt/venv/bin:$PATH \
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

#### Other models #########################################################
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

#### Other models ##########################################################

WORKDIR /app/backend

COPY --from=pydeps /opt/venv /opt/venv
COPY --from=pydeps /opt/tiktoken /opt/tiktoken
COPY --from=pandoc /usr/local/bin/pandoc /usr/local/bin/pandoc

# copy built frontend files
COPY --chown=$UID:$GID --from=build /app/build /app/build
COPY --chown=$UID:$GID --from=build /app/CHANGELOG.md /app/CHANGELOG.md
COPY --chown=$UID:$GID --from=build /app/package.json /app/package.json

# Rocket: license and notice (BSD-3-Clause attribution) at a documented path
COPY --chown=$UID:$GID --from=build /app/LICENSE /usr/share/doc/rocket-web/LICENSE
COPY --chown=$UID:$GID --from=build /app/NOTICE /usr/share/doc/rocket-web/NOTICE

# copy backend files
COPY --chown=$UID:$GID ./backend .

ENV HOME=/app
RUN mkdir -p /app/backend/data && chown $UID:$GID /app && chown -R $UID:$GID /app/backend/data

EXPOSE 8080

# Rocket: healthcheck with the bundled Python (no curl/jq in the image).
HEALTHCHECK CMD python -c "import json,os,sys,urllib.request as u; r=u.urlopen('http://localhost:%s/health' % os.environ.get('PORT','8080'), timeout=5); sys.exit(0 if json.load(r).get('status') is True else 1)" || exit 1

USER $UID:$GID

ARG BUILD_HASH
ENV WEBUI_BUILD_VERSION=${BUILD_HASH}
ENV DOCKER=true

CMD [ "bash", "start.sh"]
