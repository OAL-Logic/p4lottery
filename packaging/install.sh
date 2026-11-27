#!/usr/bin/env bash
# Cross-platform installer for the standalone p4lottery CLI (Linux & macOS).
#
# Usage:
#   curl -fsSL https://raw.githubusercontent.com/OAL-Logic/prediction-engine-lottery/main/packaging/install.sh | bash
#
# Environment overrides:
#   P4LOTTERY_REPO         GitHub owner/repo (default: OAL-Logic/prediction-engine-lottery)
#   P4LOTTERY_VERSION      Release tag or "latest" (default: latest)
#   P4LOTTERY_INSTALL_DIR  Install directory (default: $HOME/.local/share/p4lottery)
#   P4LOTTERY_BIN_DIR      Symlink bin directory (default: $HOME/.local/bin)
#   P4LOTTERY_BASE_URL     Override download base URL (for mirrors or offline/local testing)
#
# Flags:
#   --uninstall            Remove p4lottery installation and symlinks
#   --version <tag>        Install a specific release tag (overrides P4LOTTERY_VERSION)
#   -h, --help             Show this help message

set -euo pipefail

DEFAULT_REPO="OAL-Logic/prediction-engine-lottery"
REPO="${P4LOTTERY_REPO:-$DEFAULT_REPO}"
VERSION="${P4LOTTERY_VERSION:-latest}"
INSTALL_DIR="${P4LOTTERY_INSTALL_DIR:-${HOME}/.local/share/p4lottery}"
BIN_DIR="${P4LOTTERY_BIN_DIR:-${HOME}/.local/bin}"
BASE_URL="${P4LOTTERY_BASE_URL:-}"
UNINSTALL=0

TMP_DIR=""
STAGE_DIR=""

cleanup() {
    if [ -n "${TMP_DIR}" ] && [ -d "${TMP_DIR}" ]; then
        rm -rf "${TMP_DIR}"
    fi
    if [ -n "${STAGE_DIR}" ] && [ -d "${STAGE_DIR}" ]; then
        rm -rf "${STAGE_DIR}"
    fi
}
trap cleanup EXIT

log() {
    printf '[p4lottery] %s\n' "$*"
}

warn() {
    printf '[p4lottery] WARNING: %s\n' "$*" >&2
}

die() {
    printf '[p4lottery] ERROR: %s\n' "$*" >&2
    exit 1
}

usage() {
    cat <<'EOF'
p4lottery standalone CLI installer (Linux / macOS)

Usage:
  install.sh [OPTIONS]

Options:
  --uninstall         Remove p4lottery installation and symlinks
  --version <tag>     Install a specific release tag (default: latest)
  -h, --help          Show this help message

Environment variables:
  P4LOTTERY_REPO         GitHub owner/repo (default: OAL-Logic/prediction-engine-lottery)
  P4LOTTERY_VERSION      Release tag or "latest" (default: latest)
  P4LOTTERY_INSTALL_DIR  Installation directory (default: $HOME/.local/share/p4lottery)
  P4LOTTERY_BIN_DIR      Symlink directory (default: $HOME/.local/bin)
  P4LOTTERY_BASE_URL     Custom base URL for downloads (e.g., local HTTP server or mirror)
EOF
}

parse_args() {
    while [ "$#" -gt 0 ]; do
        case "$1" in
            --uninstall)
                UNINSTALL=1
                shift
                ;;
            --version)
                [ "$#" -ge 2 ] || die "--version requires a value"
                VERSION="$2"
                shift 2
                ;;
            -h|--help)
                usage
                exit 0
                ;;
            *)
                die "Unknown argument: $1 (use --help for usage)"
                ;;
        esac
    done
}

detect_asset_name() {
    local raw_os raw_arch os arch
    raw_os="$(uname -s)"
    raw_arch="$(uname -m)"

    case "${raw_os}" in
        Linux)
            os="linux"
            ;;
        Darwin)
            os="macos"
            ;;
        *)
            die "Unsupported operating system: ${raw_os}. Supported: Linux, Darwin (macOS)."
            ;;
    esac

    case "${raw_arch}" in
        x86_64|amd64)
            arch="x86_64"
            ;;
        arm64|aarch64)
            arch="arm64"
            ;;
        *)
            die "Unsupported architecture: ${raw_arch}. Supported: x86_64, arm64."
            ;;
    esac

    case "${os}-${arch}" in
        linux-x86_64)
            printf 'p4lottery-linux-x86_64.tar.gz\n'
            ;;
        macos-arm64)
            printf 'p4lottery-macos-arm64.tar.gz\n'
            ;;
        macos-x86_64)
            printf 'p4lottery-macos-x86_64.tar.gz\n'
            ;;
        *)
            die "No prebuilt release asset for ${os}/${arch}. Supported targets: linux/x86_64, macos/arm64, macos/x86_64."
            ;;
    esac
}

download_file() {
    local url="$1"
    local dest="$2"

    if command -v curl >/dev/null 2>&1; then
        curl -fsSL --retry 3 --connect-timeout 15 -o "${dest}" "${url}" \
            || die "Failed to download ${url}"
    elif command -v wget >/dev/null 2>&1; then
        wget -q -O "${dest}" "${url}" \
            || die "Failed to download ${url}"
    else
        die "Neither 'curl' nor 'wget' is available. Please install curl and retry."
    fi
}

compute_sha256() {
    local file_path="$1"

    if command -v sha256sum >/dev/null 2>&1; then
        sha256sum "${file_path}" | awk '{print tolower($1)}'
    elif command -v shasum >/dev/null 2>&1; then
        shasum -a 256 "${file_path}" | awk '{print tolower($1)}'
    else
        die "Neither 'sha256sum' nor 'shasum' is available to verify download integrity."
    fi
}

verify_checksum() {
    local archive_path="$1"
    local checksums_path="$2"
    local asset_name="$3"
    local expected actual

    expected="$(awk -v target="${asset_name}" '
        {
            hash = tolower($1)
            file = $2
            sub(/^\*/, "", file)
            if (file == target) {
                print hash
                exit
            }
        }
    ' "${checksums_path}")"

    if [ -z "${expected}" ]; then
        die "Checksum entry for '${asset_name}' not found in SHA256SUMS.txt"
    fi

    actual="$(compute_sha256 "${archive_path}")"

    if [ "${expected}" != "${actual}" ]; then
        die "SHA256 checksum mismatch for ${asset_name}! Expected: ${expected}, Got: ${actual}"
    fi

    log "SHA256 checksum verified (${actual})."
}

do_uninstall() {
    local removed=0
    local primary_link="${BIN_DIR}/p4lottery"
    local alias_link="${BIN_DIR}/lottery"
    local target_bin="${INSTALL_DIR}/p4lottery"

    if [ -L "${primary_link}" ] || [ -e "${primary_link}" ]; then
        if [ -L "${primary_link}" ]; then
            rm -f "${primary_link}"
            log "Removed symlink: ${primary_link}"
            removed=1
        else
            warn "Skipping ${primary_link}: not a symlink (remove manually if desired)."
        fi
    fi

    if [ -L "${alias_link}" ]; then
        local alias_target
        alias_target="$(readlink "${alias_link}" || true)"
        if [ "${alias_target}" = "${target_bin}" ] || [ "${alias_target}" = "${primary_link}" ]; then
            rm -f "${alias_link}"
            log "Removed alias symlink: ${alias_link}"
            removed=1
        else
            warn "Skipping ${alias_link}: points to '${alias_target}', not p4lottery."
        fi
    fi

    if [ -d "${INSTALL_DIR}" ]; then
        rm -rf "${INSTALL_DIR}"
        log "Removed installation directory: ${INSTALL_DIR}"
        removed=1
    fi

    if [ "${removed}" -eq 0 ]; then
        log "Nothing to uninstall (p4lottery was not found in ${INSTALL_DIR} or ${BIN_DIR})."
    else
        log "p4lottery has been uninstalled."
    fi
}

install_symlinks() {
    local target_bin="${INSTALL_DIR}/p4lottery"
    local primary_link="${BIN_DIR}/p4lottery"
    local alias_link="${BIN_DIR}/lottery"

    mkdir -p "${BIN_DIR}"
    ln -sfn "${target_bin}" "${primary_link}"
    log "Linked ${primary_link} -> ${target_bin}"

    if [ ! -e "${alias_link}" ] && [ ! -L "${alias_link}" ]; then
        ln -sfn "${target_bin}" "${alias_link}"
        log "Linked alias ${alias_link} -> ${target_bin}"
    elif [ -L "${alias_link}" ]; then
        local existing_target
        existing_target="$(readlink "${alias_link}" || true)"
        if [ "${existing_target}" = "${target_bin}" ] || [ "${existing_target}" = "${primary_link}" ]; then
            ln -sfn "${target_bin}" "${alias_link}"
            log "Updated alias ${alias_link} -> ${target_bin}"
        else
            warn "Not creating '${alias_link}' alias because an existing symlink points to '${existing_target}'."
        fi
    else
        warn "Not creating '${alias_link}' alias because a non-symlink file already exists there."
    fi
}

print_path_hint_if_needed() {
    case ":${PATH:-}:" in
        *":${BIN_DIR}:"*)
            ;;
        *)
            printf '\n'
            log "NOTE: ${BIN_DIR} is not currently in your PATH."
            printf '  Add it to your shell profile (~/.bashrc, ~/.zshrc, etc.):\n'
            printf '    export PATH="%s:$PATH"\n' "${BIN_DIR}"
            printf '\n'
            ;;
    esac
}

do_install() {
    local asset_name download_base archive_url checksums_url
    local archive_path checksums_path install_parent backup_dir

    asset_name="$(detect_asset_name)"

    if [ -n "${BASE_URL}" ]; then
        download_base="${BASE_URL%/}"
    elif [ "${VERSION}" = "latest" ]; then
        download_base="https://github.com/${REPO}/releases/latest/download"
    else
        download_base="https://github.com/${REPO}/releases/download/${VERSION}"
    fi

    archive_url="${download_base}/${asset_name}"
    checksums_url="${download_base}/SHA256SUMS.txt"

    TMP_DIR="$(mktemp -d)"
    archive_path="${TMP_DIR}/${asset_name}"
    checksums_path="${TMP_DIR}/SHA256SUMS.txt"

    log "Downloading ${asset_name} from ${download_base}..."
    download_file "${archive_url}" "${archive_path}"
    download_file "${checksums_url}" "${checksums_path}"

    verify_checksum "${archive_path}" "${checksums_path}" "${asset_name}"

    install_parent="$(dirname "${INSTALL_DIR}")"
    mkdir -p "${install_parent}"
    STAGE_DIR="$(mktemp -d "${install_parent}/.p4lottery-install.XXXXXX")"

    log "Extracting archive..."
    tar -xzf "${archive_path}" -C "${STAGE_DIR}" \
        || die "Failed to extract ${asset_name}"

    if [ ! -f "${STAGE_DIR}/p4lottery/p4lottery" ]; then
        die "Unexpected archive layout: expected 'p4lottery/p4lottery' inside ${asset_name}"
    fi
    chmod +x "${STAGE_DIR}/p4lottery/p4lottery"

    # Atomically swap the staged directory into INSTALL_DIR on the same filesystem.
    backup_dir=""
    if [ -e "${INSTALL_DIR}" ]; then
        backup_dir="${install_parent}/.p4lottery-backup.$$"
        rm -rf "${backup_dir}"
        mv "${INSTALL_DIR}" "${backup_dir}"
    fi

    if ! mv "${STAGE_DIR}/p4lottery" "${INSTALL_DIR}"; then
        if [ -n "${backup_dir}" ] && [ -e "${backup_dir}" ]; then
            mv "${backup_dir}" "${INSTALL_DIR}" || true
        fi
        die "Failed to move extracted files into ${INSTALL_DIR}"
    fi

    if [ -n "${backup_dir}" ] && [ -e "${backup_dir}" ]; then
        rm -rf "${backup_dir}"
    fi

    install_symlinks

    log "Verifying installed binary..."
    if ! "${BIN_DIR}/p4lottery" --help >/dev/null 2>&1; then
        die "Verification failed: '${BIN_DIR}/p4lottery --help' exited with a non-zero status."
    fi

    print_path_hint_if_needed
    log "Successfully installed p4lottery to ${INSTALL_DIR}"
    log "Run 'p4lottery --help' to get started."
}

main() {
    parse_args "$@"
    if [ "${UNINSTALL}" -eq 1 ]; then
        do_uninstall
    else
        do_install
    fi
}

main "$@"
