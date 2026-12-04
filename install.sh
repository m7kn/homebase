#!/usr/bin/env bash
set -euo pipefail

REPO="${HOMEBASE_REPO:-<OWNER>/homebase}"
BINARY_NAME="homebase"
ASSET_NAME="homebase-linux-x86_64"
CHECKSUM_NAME="${ASSET_NAME}.sha256"

INSTALL_DIR="${HOME}/.local/bin"
VERSION=""
USE_LOCAL=false
UNINSTALL=false

print_usage() {
    cat <<EOF
Usage: $(basename "$0") [OPTIONS]

Install or uninstall ${BINARY_NAME} on Linux (x86_64).

Options:
  --version <tag>   Install a specific release tag (e.g. v0.2.0)
  --system          Install system-wide to /usr/local/bin (requires sudo/root)
  --local           Install ./${ASSET_NAME} from the current directory
  --uninstall       Remove installed ${BINARY_NAME} binary
  -h, --help        Show this help message
EOF
}

log_info() {
    printf '\033[1;36m==>\033[0m %s\n' "$1"
}

log_warn() {
    printf '\033[1;33mWarning:\033[0m %s\n' "$1"
}

log_error() {
    printf '\033[1;31mError:\033[0m %s\n' "$1" >&2
}

while [[ $# -gt 0 ]]; do
    case "$1" in
        --version)
            VERSION="${2:-}"
            if [[ -z "$VERSION" ]]; then
                log_error "--version requires a tag argument (e.g. v0.2.0)."
                exit 1
            fi
            shift 2
            ;;
        --system)
            INSTALL_DIR="/usr/local/bin"
            shift
            ;;
        --local)
            USE_LOCAL=true
            shift
            ;;
        --uninstall)
            UNINSTALL=true
            shift
            ;;
        -h|--help)
            print_usage
            exit 0
            ;;
        *)
            log_error "Unknown option: $1"
            print_usage
            exit 1
            ;;
    esac
done

TARGET_PATH="${INSTALL_DIR}/${BINARY_NAME}"

if [[ "$UNINSTALL" == true ]]; then
    if [[ -f "$TARGET_PATH" ]]; then
        if [[ -w "$INSTALL_DIR" ]]; then
            rm -f "$TARGET_PATH"
        else
            sudo rm -f "$TARGET_PATH"
        fi
        log_info "Removed ${TARGET_PATH}."
    else
        log_warn "${TARGET_PATH} is not installed."
    fi
    exit 0
fi

# Verify OS and CPU architecture
OS="$(uname -s)"
ARCH="$(uname -m)"

if [[ "$OS" != "Linux" ]]; then
    log_error "Unsupported operating system: ${OS}. Only Linux is supported."
    exit 1
fi

if [[ "$ARCH" != "x86_64" ]]; then
    log_error "Unsupported architecture: ${ARCH}. Prebuilt binaries are only available for x86_64."
    exit 1
fi

TMP_DIR="$(mktemp -d)"
trap 'rm -rf "$TMP_DIR"' EXIT

if [[ "$USE_LOCAL" == true ]]; then
    if [[ ! -f "./${ASSET_NAME}" ]]; then
        log_error "Local binary ./${ASSET_NAME} not found."
        exit 1
    fi
    log_info "Using local binary ./${ASSET_NAME}..."
    cp "./${ASSET_NAME}" "${TMP_DIR}/${ASSET_NAME}"
    if [[ -f "./${CHECKSUM_NAME}" ]]; then
        cp "./${CHECKSUM_NAME}" "${TMP_DIR}/${CHECKSUM_NAME}"
        (cd "$TMP_DIR" && sha256sum -c "$CHECKSUM_NAME")
    fi
else
    if ! command -v curl >/dev/null 2>&1; then
        log_error "'curl' is required to download release assets."
        exit 1
    fi

    if [[ -z "$VERSION" ]]; then
        log_info "Fetching latest release tag from GitHub (${REPO})..."
        RELEASE_JSON="$(curl -fsSL "https://api.github.com/repos/${REPO}/releases")"
        VERSION="$(printf '%s\n' "$RELEASE_JSON" | grep -m1 '"tag_name":' | cut -d '"' -f 4)"
        if [[ -z "$VERSION" ]]; then
            log_error "Could not determine release version from GitHub API."
            exit 1
        fi
    fi

    BASE_URL="https://github.com/${REPO}/releases/download/${VERSION}"
    log_info "Downloading ${BINARY_NAME} (${VERSION})..."
    curl -fL --progress-bar "${BASE_URL}/${ASSET_NAME}" -o "${TMP_DIR}/${ASSET_NAME}"

    if curl -fsSL "${BASE_URL}/${CHECKSUM_NAME}" -o "${TMP_DIR}/${CHECKSUM_NAME}" 2>/dev/null; then
        log_info "Verifying SHA-256 checksum..."
        (cd "$TMP_DIR" && sha256sum -c "$CHECKSUM_NAME")
    else
        log_warn "Checksum file not found for ${VERSION}; skipping verification."
    fi
fi

log_info "Installing to ${TARGET_PATH}..."
if mkdir -p "$INSTALL_DIR" 2>/dev/null && [[ -w "$INSTALL_DIR" ]]; then
    install -Dm755 "${TMP_DIR}/${ASSET_NAME}" "$TARGET_PATH"
else
    sudo install -Dm755 "${TMP_DIR}/${ASSET_NAME}" "$TARGET_PATH"
fi

# Check recommended runtime utilities
MISSING_TOOLS=()
for tool in lsblk findmnt ip lspci lsusb udisksctl systemctl; do
    if ! command -v "$tool" >/dev/null 2>&1; then
        MISSING_TOOLS+=("$tool")
    fi
done

if [[ ${#MISSING_TOOLS[@]} -gt 0 ]]; then
    log_warn "Optional system utilities not found in PATH: ${MISSING_TOOLS[*]}"
    echo "         Some views or drive actions may show limited information."
fi

# Warn if install directory is missing from PATH
case ":${PATH}:" in
    *":${INSTALL_DIR}:"*) ;;
    *)
        log_warn "${INSTALL_DIR} is not in your PATH."
        echo "         Add this line to your shell profile (~/.bashrc or ~/.zshrc):"
        echo "         export PATH=\"${INSTALL_DIR}:\$PATH\""
        ;;
esac

log_info "Installation complete! Run '${BINARY_NAME}' to start."