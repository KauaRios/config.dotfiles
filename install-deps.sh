#!/usr/bin/env bash
set -euo pipefail
if (( EUID == 0 )); then
    echo 'Execute ./install-deps.sh sem sudo; o script solicita sudo quando necessário.' >&2
    exit 1
fi
root=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd -P)
[[ -r /etc/os-release ]] || { echo 'Não foi possível ler /etc/os-release.' >&2; exit 1; }
# shellcheck source=/dev/null
source /etc/os-release
family=" ${ID:-} ${ID_LIKE:-} "
common=(power-profiles-daemon hyprland waybar kitty dolphin mako swaybg hyprlock grim slurp wl-clipboard brightnessctl playerctl wireplumber pavucontrol xdg-desktop-portal-hyprland xdg-desktop-portal-gtk hyprpolkitagent wofi qt6ct gsettings-desktop-schemas matugen cava fastfetch fish)
rofi_pkg=rofi
run=(sudo)
case "$family" in
    *" arch "*|*" endeavouros "*|*" manjaro "*|*" garuda "*)
        command -v pacman >/dev/null
        "${run[@]}" pacman -Syu --needed "${common[@]}" "$rofi_pkg" shader-slang starship pipewire pipewire-pulse ttf-dejavu noto-fonts noto-fonts-cjk noto-fonts-emoji noto-fonts-extra python-gobject python-cairo librsvg lua libnotify procps-ng python git base-devel
        if ! bash "$root/scripts/install-zen-arch.sh"; then
            echo 'Aviso: Zen Browser não foi instalado agora; continuando a verificação do sistema.' >&2
        fi
        ;;
    *" fedora "*)
        if [[ -e /run/ostree-booted ]]; then
            echo 'Fedora Atomic detectado: este instalador atende Fedora tradicional com DNF.' >&2
            exit 1
        fi
        command -v dnf >/dev/null
        echo 'Fedora: habilitando o repositório comunitário COPR nett00n/hyprland.'
        echo 'O DNF pedirá confirmação antes de habilitar e instalar.'
        "${run[@]}" dnf install 'dnf-command(copr)'
        "${run[@]}" dnf copr enable nett00n/hyprland
        # Fedora pode fornecer o launcher Wayland em um pacote separado.
        if dnf -q list --available rofi-wayland >/dev/null 2>&1 || rpm -q rofi-wayland >/dev/null 2>&1; then
            rofi_pkg=rofi-wayland
        fi
        "${run[@]}" dnf install "${common[@]}" "$rofi_pkg" pipewire pipewire-pulseaudio dejavu-sans-mono-fonts google-noto-sans-fonts google-noto-sans-cjk-fonts google-noto-emoji-color-fonts python3-gobject librsvg2 lua libnotify procps-ng python3 git
        if ! command -v slangc >/dev/null 2>&1; then
            echo 'Aviso: instale shader-slang (slangc) para usar o shader de cursor do Kitty.'
        fi
        if ! command -v starship >/dev/null 2>&1; then
            echo 'Aviso: instale starship separadamente para usar o prompt dinâmico (https://starship.rs).'
        fi
        ;;
    *) echo "Distribuição não suportada: ${ID:-desconhecida}. Use Fedora ou família Arch." >&2; exit 1 ;;
esac
version=$(Hyprland --version)
printf '%s\n' "$version"
number=
if [[ $version =~ ([0-9]+\.[0-9]+\.[0-9]+) ]]; then number=${BASH_REMATCH[1]}; fi
if [[ -z $number || $(printf '%s\n' 0.55.0 "$number" | sort -V | head -n1) != 0.55.0 ]]; then
    echo 'Estas dotfiles exigem Hyprland >= 0.55. Confira a versão do repositório.' >&2
    exit 1
fi
echo 'Dependências instaladas. Execute ./install.sh sem sudo e escolha Hyprland na tela de login.'

# Define o Fish como shell padrão se ainda não estiver configurado.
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

# Fora do Arch, a receita PKGBUILD não se aplica.
if ! command -v zen-browser >/dev/null; then
    echo 'Instale Zen Browser separadamente e disponibilize o comando zen-browser.'
    echo 'Guia: https://docs.zen-browser.app/guides/install-linux'
fi
