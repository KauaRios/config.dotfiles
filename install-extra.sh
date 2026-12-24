#!/usr/bin/env bash
# Ferramentas pessoais de desenvolvimento e apps do dia a dia (opcional).
# Não é obrigatório para o funcionamento visual das dotfiles.
set -euo pipefail
if (( EUID == 0 )); then
    echo 'Execute ./install-extra.sh sem sudo; o script solicita sudo quando necessário.' >&2
    exit 1
fi
source /etc/os-release
family=" ${ID:-} ${ID_LIKE:-} "
run=(sudo)
case "$family" in
    *" arch "*|*" endeavouros "*|*" manjaro "*|*" garuda "*)
        command -v pacman >/dev/null
        dev_pkgs=(
            clang nodejs npm pyright typescript typescript-language-server
            lua-language-server neovim tree-sitter-cli tmux zellij lazygit git-cliff github-cli
            btop tldr duf meld podman rustup rust-analyzer tk sqlitebrowser
            jre-openjdk pacman-contrib otf-monaspace
        )
        app_pkgs=(
            spotify-launcher obsidian bitwarden
            thunderbird thunderbird-i18n-pt-br chromium clamav
        )
        "${run[@]}" pacman -Syu --needed "${dev_pkgs[@]}" "${app_pkgs[@]}"
        ;;
    *" fedora "*)
        if [[ -e /run/ostree-booted ]]; then
            echo 'Fedora Atomic detectado: este instalador atende Fedora tradicional com DNF.' >&2
            exit 1
        fi
        command -v dnf >/dev/null
        "${run[@]}" dnf install clang clang-tools-extra nodejs npm make gcc-c++ neovim tmux gh btop tldr duf meld podman rustup rust-analyzer python3-tkinter sqlitebrowser java-latest-openjdk thunderbird chromium clamav
        echo 'Aviso: no Fedora, instale separadamente os LSPs TypeScript/Pyright, Lazygit, git-cliff, Zellij, Bitwarden, Obsidian e Spotify caso utilize.'
        ;;
    *) echo "Distribuição não suportada: ${ID:-desconhecida}. Use Fedora ou família Arch." >&2; exit 1 ;;
esac
echo 'Ferramentas extras do dia a dia instaladas.'
