#!/usr/bin/env bash
# Instala os links simbólicos do perfil i3wm (X11), aplica os links do Core
# e padroniza o cursor Adwaita (24 px) para X11 + GTK (Zen Browser).
set -euo pipefail

if (( EUID == 0 )); then
    echo 'Execute ./i3/install.sh como usuário normal, sem sudo.' >&2
    exit 1
fi

i3_root=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd -P)
root=$(cd -- "$i3_root/.." && pwd -P)
config=${XDG_CONFIG_HOME:-$HOME/.config}
[[ $config = /* ]] || { echo 'XDG_CONFIG_HOME precisa ser absoluto.' >&2; exit 1; }
config=$(realpath -m -- "$config")

case "$root/" in "$config/"*)
    echo 'Mantenha o repositório fora da pasta de destino .config.' >&2
    exit 1
esac

dry_run=0
usage() {
    cat <<'EOF'
Uso: ./i3/install.sh [--dry-run]

Cria symlinks seguros do perfil i3 (~/.config/i3/config e ~/.config/i3/scripts),
executa ../install-core.sh --links-only (kitty + shaders, fish, starship, tmux,
fastfetch, lazygit) e unifica o cursor padrão Adwaita (X11 + GTK/Zen Browser).
EOF
}

for arg in "$@"; do
    case "$arg" in
        --dry-run)
            (( dry_run == 0 )) || { usage >&2; exit 1; }
            dry_run=1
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

[[ -f $i3_root/config ]] || { echo "Arquivo ausente: $i3_root/config" >&2; exit 1; }
[[ -d $i3_root/scripts ]] || { echo "Pasta ausente: $i3_root/scripts" >&2; exit 1; }
[[ -f $root/install-core.sh ]] || { echo "Script ausente: $root/install-core.sh" >&2; exit 1; }

backup=

link_item() {
    local src=$1 dst=$2 label=$3 rel=$4
    if [[ -L $dst && $(readlink -f -- "$dst") = "$src" ]]; then
        echo "Já instalado: $label"
        return 0
    fi
    if (( dry_run )); then
        echo "Link: $dst -> $src (backup se existir)"
        return 0
    fi
    mkdir -p -- "$(dirname -- "$dst")"
    if [[ -e $dst || -L $dst ]]; then
        if [[ -z $backup ]]; then
            mkdir -p -- "$config"
            backup=$(mktemp -d "$config/dot-backup.XXXXXXXX")
        fi
        mkdir -p -- "$(dirname -- "$backup/$rel")"
        mv -- "$dst" "$backup/$rel"
        echo "Backup: $backup/$rel"
    fi
    ln -s -- "$src" "$dst"
    echo "Instalado: $label"
}

sync_adwaita_cursor() {
    local xcursor_file="$HOME/.icons/default/index.theme"
    local gtk3_file="$config/gtk-3.0/settings.ini"
    local desired_xcursor=$'[Icon Theme]\nInherits=Adwaita\n'

    if (( dry_run )); then
        echo "Cursor: configuraria $xcursor_file (Inherits=Adwaita) e cursor-theme=Adwaita em $gtk3_file"
        return 0
    fi

    mkdir -p -- "$(dirname -- "$xcursor_file")"
    if [[ ! -f $xcursor_file ]] || [[ $(cat "$xcursor_file") != "$(printf '%s' "$desired_xcursor")" ]]; then
        if [[ -e $xcursor_file || -L $xcursor_file ]]; then
            if [[ -z $backup ]]; then
                mkdir -p -- "$config"
                backup=$(mktemp -d "$config/dot-backup.XXXXXXXX")
            fi
            mkdir -p -- "$backup/icons-default"
            mv -- "$xcursor_file" "$backup/icons-default/index.theme"
            echo "Backup: $backup/icons-default/index.theme"
        fi
        printf '%s' "$desired_xcursor" > "$xcursor_file"
        echo 'Cursor X11 unificado: Adwaita (~/.icons/default/index.theme)'
    else
        echo 'Cursor X11 já unificado: Adwaita'
    fi

    mkdir -p -- "$(dirname -- "$gtk3_file")"
    if [[ -f $gtk3_file ]]; then
        if grep -q '^gtk-cursor-theme-name=' "$gtk3_file"; then
            if ! grep -qx 'gtk-cursor-theme-name=Adwaita' "$gtk3_file"; then
                sed -i 's/^gtk-cursor-theme-name=.*/gtk-cursor-theme-name=Adwaita/' "$gtk3_file"
                echo "Cursor GTK3 atualizado para Adwaita: $gtk3_file"
            fi
        else
            printf '\ngtk-cursor-theme-name=Adwaita\n' >> "$gtk3_file"
            echo "Cursor GTK3 definido como Adwaita: $gtk3_file"
        fi
        if grep -q '^gtk-cursor-theme-size=' "$gtk3_file"; then
            sed -i 's/^gtk-cursor-theme-size=.*/gtk-cursor-theme-size=24/' "$gtk3_file"
        else
            printf 'gtk-cursor-theme-size=24\n' >> "$gtk3_file"
        fi
    else
        printf '[Settings]\ngtk-application-prefer-dark-theme=true\ngtk-cursor-theme-name=Adwaita\ngtk-cursor-theme-size=24\n' > "$gtk3_file"
        echo "Cursor GTK3 criado (Adwaita): $gtk3_file"
    fi

    if command -v gsettings >/dev/null 2>&1; then
        gsettings set org.gnome.desktop.interface cursor-theme Adwaita 2>/dev/null || true
        gsettings set org.gnome.desktop.interface cursor-size 24 2>/dev/null || true
    fi
}

link_item "$i3_root/config" "$config/i3/config" 'i3/config' 'i3/config'
link_item "$i3_root/scripts" "$config/i3/scripts" 'i3/scripts' 'i3/scripts'
sync_adwaita_cursor

core_args=(--links-only)
(( dry_run )) && core_args+=(--dry-run)
bash "$root/install-core.sh" "${core_args[@]}"

echo
echo 'Perfil i3 instalado. Saia da sessão e escolha i3 na tela de login (ou aperte Super+Shift+r se já estiver no i3).'
if [[ -f $root/scripts/install-zen-arch.sh ]] && ! command -v zen-browser >/dev/null 2>&1; then
    echo 'Opcional (Arch): para instalar o Zen Browser, execute ./scripts/install-zen-arch.sh'
fi
