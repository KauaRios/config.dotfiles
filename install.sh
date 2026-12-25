#!/usr/bin/env bash
set -euo pipefail
[[ $EUID != 0 ]] || { echo 'Execute como usuário normal, sem sudo.' >&2; exit 1; }
root=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd -P)
config=${XDG_CONFIG_HOME:-$HOME/.config}
[[ $config = /* ]] || { echo 'XDG_CONFIG_HOME precisa ser absoluto.' >&2; exit 1; }
data=${XDG_DATA_HOME:-$HOME/.local/share}
[[ $data = /* ]] || { echo 'XDG_DATA_HOME precisa ser absoluto.' >&2; exit 1; }
# Evita mover a própria origem para o backup e criar um link circular.
config=$(realpath -m -- "$config")
data=$(realpath -m -- "$data")
case "$root/" in "$config/"*)
    echo 'Mantenha o repositório fora da pasta de destino .config.' >&2
    exit 1
esac
case "$root/" in "$data/"*)
    echo 'Mantenha o repositório fora da pasta de destino de dados.' >&2
    exit 1
esac
mode=
if (( $# == 1 )) && [[ $1 = --dry-run ]]; then
    mode=--dry-run
elif (( $# != 0 )); then
    echo 'Uso: ./install.sh [--dry-run]' >&2
    exit 1
fi
folders=(hypr waybar rofi wofi mako wallpapers qt6ct kitty fastfetch tmux)
for name in "${folders[@]}"; do [[ -d $root/$name ]] || exit 1; done
[[ -d $root/icons ]] || exit 1
[[ -f $root/starship/starship.toml ]] || exit 1
[[ -f $root/fish/config.fish ]] || exit 1
[[ -f $root/lazygit/config.yml ]] || exit 1
backup=
for name in "${folders[@]}"; do
    src=$root/$name; dst=$config/$name
    if [[ -L $dst && $(readlink -f -- "$dst") = "$src" ]]; then
        echo "Já instalado: $name"; continue
    fi
    if [[ $mode = --dry-run ]]; then echo "Link: $dst -> $src (backup se existir)"; continue; fi
    mkdir -p -- "$config"
    if [[ -e $dst || -L $dst ]]; then
        if [[ -z $backup ]]; then backup=$(mktemp -d "$config/dot-backup.XXXXXXXX"); fi
        mv -- "$dst" "$backup/$name"
        echo "Backup: $backup/$name"
    fi
    ln -s -- "$src" "$dst"
    echo "Instalado: $name"
done
shopt -s nullglob
for src in "$root/icons"/*/; do
    src=${src%/}
    [[ -d $src && ! -L $src ]] || continue
    theme=$(basename -- "$src")
    dst=$data/icons/$theme
    if [[ -L $dst && $(readlink -f -- "$dst") = "$src" ]]; then
        echo "Já instalado: icons/$theme"; continue
    fi
    if [[ $mode = --dry-run ]]; then echo "Link: $dst -> $src (backup se existir)"; continue; fi
    mkdir -p -- "$data/icons"
    if [[ -e $dst || -L $dst ]]; then
        if [[ -z $backup ]]; then mkdir -p -- "$config"; backup=$(mktemp -d "$config/dot-backup.XXXXXXXX"); fi
        mkdir -p -- "$backup/icons"
        mv -- "$dst" "$backup/icons/$theme"
        echo "Backup: $backup/icons/$theme"
    fi
    ln -s -- "$src" "$dst"
    echo "Instalado: icons/$theme"
done
src=$root/starship/starship.toml; dst=$config/starship.toml
if [[ -L $dst && $(readlink -f -- "$dst") = "$src" ]]; then
    echo 'Já instalado: starship.toml'
elif [[ $mode = --dry-run ]]; then
    echo "Link: $dst -> $src (backup se existir)"
else
    mkdir -p -- "$config"
    if [[ -e $dst || -L $dst ]]; then
        if [[ -z $backup ]]; then backup=$(mktemp -d "$config/dot-backup.XXXXXXXX"); fi
        mv -- "$dst" "$backup/starship.toml"
        echo "Backup: $backup/starship.toml"
    fi
    ln -s -- "$src" "$dst"
    echo 'Instalado: starship.toml'
fi
src=$root/fish/config.fish; dst=$config/fish/config.fish
if [[ -L $dst && $(readlink -f -- "$dst") = "$src" ]]; then
    echo 'Já instalado: fish/config.fish'
elif [[ $mode = --dry-run ]]; then
    echo "Link: $dst -> $src (backup se existir)"
else
    mkdir -p -- "$config/fish"
    if [[ -e $dst || -L $dst ]]; then
        if [[ -z $backup ]]; then mkdir -p -- "$config"; backup=$(mktemp -d "$config/dot-backup.XXXXXXXX"); fi
        mkdir -p -- "$backup/fish"
        mv -- "$dst" "$backup/fish/config.fish"
        echo "Backup: $backup/fish/config.fish"
    fi
    ln -s -- "$src" "$dst"
    echo 'Instalado: fish/config.fish'
fi
src=$root/lazygit/config.yml; dst=$config/lazygit/config.yml
if [[ -L $dst && $(readlink -f -- "$dst") = "$src" ]]; then
    echo 'Já instalado: lazygit/config.yml'
elif [[ $mode = --dry-run ]]; then
    echo "Link: $dst -> $src (backup se existir)"
else
    mkdir -p -- "$config/lazygit"
    if [[ -e $dst || -L $dst ]]; then
        if [[ -z $backup ]]; then mkdir -p -- "$config"; backup=$(mktemp -d "$config/dot-backup.XXXXXXXX"); fi
        mkdir -p -- "$backup/lazygit"
        mv -- "$dst" "$backup/lazygit/config.yml"
        echo "Backup: $backup/lazygit/config.yml"
    fi
    ln -s -- "$src" "$dst"
    echo 'Instalado: lazygit/config.yml'
fi
if [[ $mode != --dry-run ]]; then
    if [[ ! -e $root/rofi/header-image.rasi ]]; then
        printf '/* Cabeçalho padrão antes da seleção de wallpaper. */\n' > "$root/rofi/header-image.rasi"
    fi
    if [[ ! -e $root/kitty/shader.conf ]]; then
        if command -v slangc >/dev/null 2>&1; then
            printf 'cursor_trail 1\ncustom_shaders cursor-lightning-matugen\n' > "$root/kitty/shader.conf"
        else
            printf 'cursor_trail 0\n' > "$root/kitty/shader.conf"
        fi
    fi
fi
