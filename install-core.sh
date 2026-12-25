#!/usr/bin/env bash
# Instalador único do ambiente Core (sem Hyprland):
# instala dependências essenciais, cria os symlinks do Core e instala extras pessoais (install-extra.sh).
set -euo pipefail

if (( EUID == 0 )); then
    echo 'Execute ./install-core.sh sem sudo; o script solicita sudo quando necessário.' >&2
    exit 1
fi

root=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd -P)
config=${XDG_CONFIG_HOME:-$HOME/.config}
[[ $config = /* ]] || { echo 'XDG_CONFIG_HOME precisa ser absoluto.' >&2; exit 1; }
config=$(realpath -m -- "$config")

case "$root/" in "$config/"*)
    echo 'Mantenha o repositório fora da pasta de destino .config.' >&2
    exit 1
esac

dry_run=0
links_only=0
assume_yes=0

usage() {
    cat <<'EOF'
Uso: ./install-core.sh [--links-only] [--dry-run] [--yes]

Sem flags:
  Exibe o resumo e instala de uma vez (no Arch ou Fedora tradicional):
  1. Dependências essenciais do Core (kitty, fish, tmux, fastfetch, wl-clipboard, procps-ng, fontes, git/python; no Arch também starship e shader-slang)
  2. Symlinks do Core em $XDG_CONFIG_HOME (kitty, fastfetch, tmux, starship.toml, fish/config.fish, lazygit/config.yml e wallpapers se presente)
  3. Ferramentas extras e apps pessoais (./install-extra.sh: neovim, clang, gdb, ripgrep, fd, gh, LSPs, podman; no Arch também lazygit e otf-monaspace)

Opções:
  --links-only  Cria apenas os symlinks do Core (ideal para Debian/Ubuntu após instalar pacotes)
  --dry-run     Mostra o que seria instalado e linkado sem alterar o sistema
  -y, --yes     Confirma automaticamente os prompts (passa --noconfirm / -y aos gerenciadores)
  -h, --help    Exibe esta ajuda
EOF
}

for arg in "$@"; do
    case "$arg" in
        --dry-run)
            (( dry_run == 0 )) || { usage >&2; exit 1; }
            dry_run=1
            ;;
        --links-only)
            (( links_only == 0 )) || { usage >&2; exit 1; }
            links_only=1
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

core_folders=(kitty fastfetch tmux)
for name in "${core_folders[@]}"; do
    [[ -d $root/$name ]] || { echo "Pasta de origem ausente: $root/$name" >&2; exit 1; }
done
has_wallpapers=0
if [[ -d $root/wallpapers ]]; then
    has_wallpapers=1
fi
[[ -f $root/starship/starship.toml ]] || { echo "Arquivo ausente: $root/starship/starship.toml" >&2; exit 1; }
[[ -f $root/fish/config.fish ]] || { echo "Arquivo ausente: $root/fish/config.fish" >&2; exit 1; }
[[ -f $root/lazygit/config.yml ]] || { echo "Arquivo ausente: $root/lazygit/config.yml" >&2; exit 1; }

if (( links_only == 0 )); then
    [[ -f $root/install-extra.sh ]] || { echo "Script ausente: $root/install-extra.sh" >&2; exit 1; }
fi

print_plan() {
    local wallpaper_note='wallpapers (opcional: presente, será linkada)'
    if (( has_wallpapers == 0 )); then
        wallpaper_note='wallpapers ausente neste clone (pulada)'
    fi
    cat <<EOF
=== Instalação Core (sem Hyprland) ===
Este script vai executar tudo de uma vez:
  1. Dependências essenciais do Core: kitty, fish, tmux, fastfetch, wl-clipboard, procps-ng, fontes e git/python (no Arch também starship e shader-slang)
  2. Links simbólicos em $config: kitty, fastfetch, tmux, starship.toml, fish/config.fish, lazygit/config.yml ($wallpaper_note)
     (sem hypr, waybar, rofi, wofi, mako, qt6ct ou temas de cursor)
  3. Extras e apps pessoais (via install-extra.sh): neovim, clang, gdb, ripgrep, fd, gh, podman, LSPs e apps (no Fedora, starship/slangc/lazygit/otf-monaspace têm aviso à parte)
EOF
}

install_core_packages() {
    if [[ ! -r /etc/os-release ]]; then
        echo 'Não foi possível identificar a distribuição (/etc/os-release ausente).' >&2
        echo 'Use ./install-core.sh --links-only após instalar os pacotes manualmente (veja README.md).' >&2
        exit 1
    fi
    # shellcheck source=/dev/null
    source /etc/os-release
    local family=" ${ID:-} ${ID_LIKE:-} "
    local run=(sudo)

    case "$family" in
        *" arch "*|*" endeavouros "*|*" manjaro "*|*" garuda "*)
            command -v pacman >/dev/null || { echo 'pacman não encontrado.' >&2; exit 1; }
            local arch_pkgs=(
                kitty fastfetch fish tmux starship shader-slang wl-clipboard procps-ng
                ttf-dejavu noto-fonts noto-fonts-cjk noto-fonts-emoji noto-fonts-extra
                python git base-devel
            )
            local pacman_flags=(--needed)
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
            local fedora_pkgs=(
                kitty fastfetch fish tmux wl-clipboard procps-ng
                dejavu-sans-mono-fonts google-noto-sans-fonts google-noto-sans-cjk-fonts google-noto-emoji-color-fonts
                python3 git
            )
            local dnf_flags=()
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
            echo "Distribuição não suportada para pacotes automáticos: ${ID:-desconhecida}." >&2
            echo 'Instale os pacotes manualmente conforme o README.md e execute: ./install-core.sh --links-only' >&2
            exit 1
            ;;
    esac
}

set_default_fish() {
    local fish_bin current_shell target_user
    if (( dry_run )); then
        echo '[dry-run] Verificaria/definiria Fish como shell padrão (chsh -s).'
        return 0
    fi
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
}

ensure_shader_conf() {
    local shader_file="$root/kitty/shader.conf"
    if [[ -e $shader_file ]]; then
        return 0
    fi
    if (( dry_run )); then
        echo "[dry-run] Inicializaria $shader_file conforme disponibilidade de slangc."
        return 0
    fi
    if command -v slangc >/dev/null 2>&1; then
        printf 'cursor_trail 1\ncustom_shaders cursor-lightning-matugen\n' > "$shader_file"
    else
        printf 'cursor_trail 0\n' > "$shader_file"
    fi
}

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

if (( links_only == 0 )); then
    print_plan
    if (( dry_run == 0 && assume_yes == 0 )); then
        read -r -p 'Deseja continuar e instalar dependências + links do Core + extras? [s/N] ' reply
        case "$reply" in
            [sSyY]|[sS][iI][mM]|[yY][eE][sS]) ;;
            *) echo 'Instalação cancelada.'; exit 0 ;;
        esac
    fi
    install_core_packages
fi

ensure_shader_conf

for name in "${core_folders[@]}"; do
    link_item "$root/$name" "$config/$name" "$name" "$name"
done
if (( has_wallpapers )); then
    link_item "$root/wallpapers" "$config/wallpapers" 'wallpapers' 'wallpapers'
fi
link_item "$root/starship/starship.toml" "$config/starship.toml" 'starship.toml' 'starship.toml'
link_item "$root/fish/config.fish" "$config/fish/config.fish" 'fish/config.fish' 'fish/config.fish'
link_item "$root/lazygit/config.yml" "$config/lazygit/config.yml" 'lazygit/config.yml' 'lazygit/config.yml'

if (( links_only == 0 )); then
    extra_args=()
    (( assume_yes )) && extra_args+=(--yes)
    if (( dry_run )); then
        echo "[dry-run] bash $root/install-extra.sh ${extra_args[*]}"
    else
        bash "$root/install-extra.sh" "${extra_args[@]}"
    fi
    set_default_fish
fi

echo
if (( has_wallpapers )); then
    echo "Wallpapers disponíveis em: $config/wallpapers"
    echo 'Aviso: fora do Hyprland (ex.: GNOME ou KDE), aplique o papel de parede manualmente nas configurações do sistema.'
else
    echo 'Nota: pasta wallpapers/ ausente neste clone (ex.: sparse-checkout); nenhum link de wallpapers foi criado.'
fi
if [[ ! -e $config/nvim ]]; then
    echo "Nota: suas configurações do Neovim ficam no repositório separado config.nvim (clone em $config/nvim se ainda não instalou)."
fi
