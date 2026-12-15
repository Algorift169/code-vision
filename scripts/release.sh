#!/usr/bin/env bash

set -Eeuo pipefail

# ==========================================
# CodeVision Release Builder
# ==========================================

APP_NAME="CodeVision"
IMAGE_NAME="codevision"
VERSION="${1:-1.0.0}"
ARCHIVE_NAME="CodeVision-v${VERSION}-linux-amd64.tar.gz"
OUTER_ARCHIVE_NAME="CodeVision-v${VERSION}.tar.gz"

SCRIPTS_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ROOT_DIR="$(cd "${SCRIPTS_DIR}/.." && pwd)"
RELEASE_ROOT="${ROOT_DIR}/releases"
RELEASE_DIR="${RELEASE_ROOT}/CodeVision-v${VERSION}"

DOCKER_ARCHIVE="${ROOT_DIR}/codevision-latest.tar.gz"

echo
echo "=========================================="
echo "       CODEVISION RELEASE BUILDER"
echo "=========================================="
echo
echo "Application : ${APP_NAME}"
echo "Version     : ${VERSION}"
echo "Image       : ${IMAGE_NAME}"
echo

# ------------------------------------------
# Validate dependencies
# ------------------------------------------

DOCKER_VALUE="${DOCKER:-docker}"
read -r -a DOCKER_CMD <<< "${DOCKER_VALUE}"

if [[ "${DOCKER_VALUE}" == "docker" ]] && ! docker info >/dev/null 2>&1; then
    if command -v sudo >/dev/null 2>&1; then
        echo "[INFO] Docker daemon requires elevated access; using sudo docker."
        DOCKER_CMD=(sudo docker)
    else
        echo "[ERROR] Cannot access the Docker daemon." >&2
        echo "Run: sudo usermod -aG docker \"$USER\"" >&2
        exit 1
    fi
fi

for cmd in docker gzip sha256sum tar; do
    if ! command -v "$cmd" >/dev/null 2>&1; then
        echo "[ERROR] Missing dependency: $cmd"
        exit 1
    fi
done

# ------------------------------------------
# Validate Docker image
# ------------------------------------------

echo "[INFO] Building portable Linux/amd64 Docker image..."
"${DOCKER_CMD[@]}" build --platform linux/amd64 -t "${IMAGE_NAME}:latest" "${ROOT_DIR}"

image_arch="$("${DOCKER_CMD[@]}" image inspect "${IMAGE_NAME}:latest" --format '{{.Architecture}}')"
if [[ "${image_arch}" != "amd64" ]]; then
    echo "[ERROR] Expected linux/amd64 image, got ${image_arch:-unknown}." >&2
    exit 1
fi

# ------------------------------------------
# Create clean release directory
# ------------------------------------------

mkdir -p "$RELEASE_ROOT"

if [[ -e "$RELEASE_DIR" ]]; then
    echo "[ERROR] Release directory already exists:"
    echo "$RELEASE_DIR"
    echo "Refusing to overwrite an existing release."
    exit 1
fi

mkdir -p "$RELEASE_DIR"

cleanup() {
    if [[ -d "$RELEASE_DIR" ]]; then
        rm -rf -- "$RELEASE_DIR"
    fi
}

trap cleanup ERR
trap 'cleanup; exit 130' INT
trap 'cleanup; exit 143' TERM

# ------------------------------------------
# Export Docker image
# ------------------------------------------

echo "[1/5] Exporting Docker image..."

"${DOCKER_CMD[@]}" image tag "${IMAGE_NAME}:latest" "${IMAGE_NAME}:${VERSION}"

"${DOCKER_CMD[@]}" image save "${IMAGE_NAME}:${VERSION}" |
    gzip -c > "${RELEASE_DIR}/${ARCHIVE_NAME}"

# Validate archive
gzip -t "${RELEASE_DIR}/${ARCHIVE_NAME}"

# ------------------------------------------
# Copy release documentation
# ------------------------------------------

echo "[2/5] Copying documentation..."

for file in README.md LICENSE; do
    if [[ -f "${ROOT_DIR}/${file}" ]]; then
        cp "${ROOT_DIR}/${file}" "$RELEASE_DIR/"
    else
        echo "[WARNING] Missing ${file}"
    fi
done

if [[ -f "${ROOT_DIR}/docs/distribution.md" ]]; then
    cp "${ROOT_DIR}/docs/distribution.md" \
       "$RELEASE_DIR/INSTALL.md"
fi

if [[ -f "${ROOT_DIR}/CHANGELOG.md" ]]; then
    cp "${ROOT_DIR}/CHANGELOG.md" "$RELEASE_DIR/"
else
    cat > "${RELEASE_DIR}/CHANGELOG.md" <<EOF
# CodeVision v${VERSION}

Initial release.
EOF
fi

# ------------------------------------------
# Generate SHA256 checksum
# ------------------------------------------

echo "[3/5] Generating checksum..."

cd "$RELEASE_DIR"

sha256sum "$ARCHIVE_NAME" > SHA256SUMS

# ------------------------------------------
# Generate release metadata
# ------------------------------------------

echo "[4/5] Generating release information..."

cat > RELEASE.txt <<EOF
${APP_NAME} v${VERSION}
Docker Distribution

Docker image: ${IMAGE_NAME}:${VERSION}

Archive:
${ARCHIVE_NAME}

Architecture:
Linux AMD64

Verify:
sha256sum -c SHA256SUMS

Import:
gunzip -c ${ARCHIVE_NAME} | docker load

Run:
docker run --rm ${IMAGE_NAME}:${VERSION}
EOF

cat > "$RELEASE_DIR/load.sh" <<'EOF'
#!/usr/bin/env bash
set -euo pipefail
script_dir="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
archive="$(find "$script_dir" -maxdepth 1 -name 'CodeVision-v*-linux-amd64.tar.gz' -print -quit)"
if [[ -z "$archive" ]]; then
    echo "CodeVision Docker archive not found." >&2
    exit 1
fi
gzip -dc "$archive" | docker load
EOF
chmod 755 "$RELEASE_DIR/load.sh"

cat > "$RELEASE_DIR/run-linux.sh" <<'EOF'
#!/usr/bin/env bash
set -euo pipefail
script_dir="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
image="${CODEVISION_IMAGE:-}"
if [[ -z "$image" && -f "$script_dir/RELEASE.txt" ]]; then
    image="$(sed -n 's/^Docker image:[[:space:]]*//p' "$script_dir/RELEASE.txt" | head -n 1)"
fi
image="${image:-codevision:latest}"
project="${1:-$PWD}"
project="$(cd "$project" && pwd)"
DISPLAY_ARGS=(-e "DISPLAY=${DISPLAY:-}" -v /tmp/.X11-unix:/tmp/.X11-unix:rw)
WAYLAND_ARGS=()
if [[ -n "${WAYLAND_DISPLAY:-}" && -n "${XDG_RUNTIME_DIR:-}" ]]; then
    WAYLAND_ARGS=(-e "WAYLAND_DISPLAY=${WAYLAND_DISPLAY}" -e "XDG_RUNTIME_DIR=/tmp/runtime" -e GDK_BACKEND=wayland -v "${XDG_RUNTIME_DIR}/${WAYLAND_DISPLAY}:/tmp/runtime/${WAYLAND_DISPLAY}:rw")
fi
if [[ -n "${WAYLAND_DISPLAY:-}" ]]; then
    docker run --rm "${WAYLAND_ARGS[@]}" -v "$project:/workspace/project:rw" "$image" /workspace/project
else
    docker run --rm "${DISPLAY_ARGS[@]}" -e GDK_BACKEND=x11 -v "$project:/workspace/project:rw" "$image" /workspace/project
fi
EOF
chmod 755 "$RELEASE_DIR/run-linux.sh"

cp "${ROOT_DIR}/scripts/install-release.sh" "$RELEASE_DIR/install.sh"
chmod 755 "$RELEASE_DIR/install.sh"

# ------------------------------------------
# Generate final package
# ------------------------------------------

echo "[5/5] Creating release package..."

cd "$RELEASE_ROOT"

OUTER_ARCHIVE="$RELEASE_ROOT/$OUTER_ARCHIVE_NAME"
tar -czf "$OUTER_ARCHIVE" "CodeVision-v${VERSION}"

# Validate final package
gzip -t "$OUTER_ARCHIVE"
tar -tzf "$OUTER_ARCHIVE" >/dev/null

sha256sum "$OUTER_ARCHIVE" > "${OUTER_ARCHIVE}.sha256"

# Remove temporary release directory
rm -rf "$RELEASE_DIR"

trap - ERR

echo
echo "=========================================="
echo "       RELEASE CREATED SUCCESSFULLY"
echo "=========================================="
echo
echo "Release : $OUTER_ARCHIVE"
echo "Size    : $(du -h "$OUTER_ARCHIVE" | cut -f1)"
echo
echo "Checksum:"
cd "$RELEASE_ROOT"
sha256sum "${ARCHIVE_NAME}" 2>/dev/null || true
echo
