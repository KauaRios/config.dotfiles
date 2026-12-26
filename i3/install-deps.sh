#!/usr/bin/env bash
# Dependências enxutas do ambiente i3wm (X11) + Core de terminal.
# Sem Hyprland, Waybar, Rofi, Mako, Matugen ou utilitários exclusivos de Wayland.
set -euo pipefail

if (( EUID == 0 )); then
    echo 'Execute ./i3/install-deps.sh sem sudo; o script solicita sudo quando necessário.' >&2
    exit 1
fi

dry_run=0
assume_yes=0

usage() {
    cat <<'EOF'
Uso: ./i3/install-deps.sh [--dry-run] [--yes]

Instala apenas as dependências essenciais do i3wm (X11) e do Core de terminal
(Arch/EndeavourOS ou Fedora tradicional), sem pacotes do Hyprland/Wayland.

Opções:
  --dry-run   Mostra o comando de instalação sem alterar o sistema
  -y, --yes   Confirma automaticamente os prompts (--noconfirm / -y)
  -h, --help  Exibe esta ajuda
EOF
}

for arg in "$@"; do
    case "$arg" in
        --dry-run)
            (( dry_run == 0 )) || { usage >&2; exit 1; }
            dry_run=1
            ;;
        -y|--yes)
            (( assume_yes == 0 )) || { usage >&2; exit 1; }
            assume_yes=1
            ;;
        -h|--help)
            usage
            exit 0
            ;;
        *)
            usage >&2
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
        command -v pacman >/dev/null || { echo 'pacman não encontrado.' >&2; exit 1; }
        arch_pkgs=(
            # Core de terminal
            kitty fastfetch fish tmux starship shader-slang procps-ng
            ttf-dejavu noto-fonts noto-fonts-cjk noto-fonts-emoji noto-fonts-extra
            python git base-devel
            # i3wm + X11 essenciais
            i3-wm i3status dmenu xorg-server xorg-xrandr xorg-xinput xorg-setxkbmap xorg-xset
            dex arandr feh maim xclip network-manager-applet
            # Áudio, brilho, mídia e portal GTK
            pipewire pipewire-pulse wireplumber pavucontrol
            brightnessctl playerctl xdg-desktop-portal-gtk gsettings-desktop-schemas
        )
        pacman_flags=(--needed)
        (( assume_yes )) && pacman_flags+=(--noconfirm)
        if (( dry_run )); then
            echo "[dry-run] sudo pacman -Syu ${pacman_flags[*]} ${arch_pkgs[*]}"
        else
            "${run[@]}" pacman -Syu "${pacman_flags[@]}" "${arch_pkgs[@]}"
        fi
        ;;
    *" fedora "*)
        if [[ -e /run/ostree-booted ]]; then
            echo 'Fedora Atomic detectado: este instalador atende Fedora tradicional com DNF.' >&2
            exit 1
        fi
        command -v dnf >/dev/null || { echo 'dnf não encontrado.' >&2; exit 1; }
        fedora_pkgs=(
            kitty fastfetch fish tmux procps-ng
            dejavu-sans-mono-fonts google-noto-sans-fonts google-noto-sans-cjk-fonts google-noto-emoji-color-fonts
            python3 git
            xorg-x11-server-Xorg i3 i3status dmenu xrandr xinput setxkbmap xset
            dex-autostart arandr feh maim xclip network-manager-applet nm-connection-editor
            pipewire pipewire-pulseaudio wireplumber pulseaudio-utils pavucontrol
            brightnessctl playerctl xdg-desktop-portal-gtk gsettings-desktop-schemas
        )
        dnf_flags=()
        (( assume_yes )) && dnf_flags+=(-y)
        if (( dry_run )); then
            echo "[dry-run] sudo dnf install ${dnf_flags[*]} ${fedora_pkgs[*]}"
        else
            "${run[@]}" dnf install "${dnf_flags[@]}" "${fedora_pkgs[@]}"
            if ! command -v slangc >/dev/null 2>&1; then
                echo 'Aviso: instale shader-slang (slangc) separadamente para usar o shader de cursor do Kitty.'
            fi
            if ! command -v starship >/dev/null 2>&1; then
                echo 'Aviso: instale starship separadamente para usar o prompt dinâmico (https://starship.rs).'
            fi
        fi
        ;;
    *)
        echo "Distribuição não suportada: ${ID:-desconhecida}. Use família Arch ou Fedora tradicional." >&2
        exit 1
        ;;
esac

if (( dry_run )); then
    echo '[dry-run] Verificaria/definiria Fish como shell padrão (chsh -s).'
else
    if fish_bin=$(command -v fish) && grep -Fxq "$fish_bin" /etc/shells; then
        target_user=${USER:-$(id -un)}
        current_shell=$(getent passwd "$target_user" | cut -d: -f7 || true)
        if [[ $current_shell != "$fish_bin" ]]; then
            echo "Definindo Fish ($fish_bin) como shell padrão..."
            if sudo chsh -s "$fish_bin" "$target_user"; then
                echo 'Shell padrão atualizado para Fish (passará a valer no próximo login).'
            else
                echo "Aviso: não foi possível definir Fish automaticamente; execute 'chsh -s $fish_bin'." >&2
            fi
        fi
    fi
fi

echo 'Dependências do i3 + Core concluídas. Execute ./install-extra.sh (se desejar) e ./i3/install.sh.'
