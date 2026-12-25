#!/usr/bin/env bash
# Ferramentas pessoais de desenvolvimento e apps do dia a dia (opcional).
# Não é obrigatório para o funcionamento visual das dotfiles.
set -euo pipefail
if (( EUID == 0 )); then
    echo 'Execute ./install-extra.sh sem sudo; o script solicita sudo quando necessário.' >&2
    exit 1
fi

assume_yes=0
for arg in "$@"; do
    case "$arg" in
        -y|--yes)
            (( assume_yes == 0 )) || { echo 'Uso: ./install-extra.sh [--yes]' >&2; exit 1; }
            assume_yes=1
            ;;
        *)
            echo 'Uso: ./install-extra.sh [--yes]' >&2
            exit 1
            ;;
    esac
done

[[ -r /etc/os-release ]] || { echo 'Não foi possível ler /etc/os-release.' >&2; exit 1; }
# shellcheck source=/dev/null
source /etc/os-release
family=" ${ID:-} ${ID_LIKE:-} "
run=(sudo)
case "$family" in
    *" arch "*|*" endeavouros "*|*" manjaro "*|*" garuda "*)
        command -v pacman >/dev/null
        dev_pkgs=(
            clang gdb nodejs npm pyright typescript typescript-language-server
            lua-language-server neovim ripgrep fd tree-sitter-cli tmux zellij lazygit git-cliff github-cli
            btop tldr duf meld podman rclone unzip rustup rust-analyzer tk sqlitebrowser
            jre-openjdk pacman-contrib otf-monaspace
        )
        app_pkgs=(
            spotify-launcher obsidian bitwarden
            thunderbird thunderbird-i18n-pt-br chromium clamav
        )
        pacman_flags=(--needed)
        (( assume_yes )) && pacman_flags+=(--noconfirm)
        "${run[@]}" pacman -Syu "${pacman_flags[@]}" "${dev_pkgs[@]}" "${app_pkgs[@]}"
        ;;
    *" fedora "*)
        if [[ -e /run/ostree-booted ]]; then
            echo 'Fedora Atomic detectado: este instalador atende Fedora tradicional com DNF.' >&2
            exit 1
        fi
        command -v dnf >/dev/null
        dnf_flags=()
        (( assume_yes )) && dnf_flags+=(-y)
        "${run[@]}" dnf install "${dnf_flags[@]}" clang clang-tools-extra gdb nodejs npm make gcc-c++ neovim ripgrep fd-find tmux gh btop tldr duf meld podman rclone unzip rustup rust-analyzer python3-tkinter sqlitebrowser java-latest-openjdk thunderbird chromium clamav
        echo 'Aviso: no Fedora, instale separadamente TypeScript/Pyright/lua-language-server, Lazygit, git-cliff, Zellij, otf-monaspace, Bitwarden, Obsidian e Spotify caso utilize.'
        ;;
    *) echo "Distribuição não suportada: ${ID:-desconhecida}. Use Fedora ou família Arch." >&2; exit 1 ;;
esac
echo 'Ferramentas extras do dia a dia instaladas.'
