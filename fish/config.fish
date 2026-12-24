# Configuração do Fish shell.
fish_add_path "$HOME/.local/bin"

if status is-interactive
    set -g fish_greeting
    fish_vi_key_bindings
    bind -M insert -m default ctrl-c backward-char repaint-mode
    if command -q starship
        starship init fish | source
    end
end

# Troca ao vivo do shader de cursor do Kitty (sem sujar o git status).
function shader --description "Trocar o shader de cursor do Kitty"
    set -l config_home (set -q XDG_CONFIG_HOME; and echo $XDG_CONFIG_HOME; or echo "$HOME/.config")
    set -l shader_file "$config_home/kitty/shader.conf"
    set -l choice $argv[1]

    if test -z "$choice"
        set -l current "raio (padrão)"
        if test -f "$shader_file"
            if string match -qr '^cursor_trail\s+0$' < "$shader_file"
                set current "off"
            else if string match -qr 'cursor-beam-matugen' < "$shader_file"
                set current "beam"
            else if string match -qr 'cursor-blur-matugen' < "$shader_file"
                set current "blur"
            else if string match -qr 'cursor-trail-wallpaper' < "$shader_file"
                set current "cometa"
            else if string match -qr 'cursor-lightning-matugen' < "$shader_file"
                set current "raio"
            end
        end
        echo "Shader ativo: $current"
        echo "Uso: shader <raio|beam|blur|cometa|off>"
        return 0
    end

    set -l lines
    switch $choice
        case raio
            set lines "cursor_trail 1" "custom_shaders cursor-lightning-matugen"
        case beam
            set lines "cursor_trail 1" "custom_shaders cursor-beam-matugen"
        case blur
            set lines "cursor_trail 1" "custom_shaders cursor-blur-matugen"
        case cometa
            set lines "cursor_trail 1" "custom_shaders cursor-trail-wallpaper"
        case off
            set lines "cursor_trail 0"
        case '*'
            echo "Shader desconhecido: $choice" >&2
            echo "Opções: raio, beam, blur, cometa, off" >&2
            return 1
    end

    mkdir -p (dirname "$shader_file")
    printf '%s\n' $lines > "$shader_file"
    pkill -USR1 -u (id -u) -x kitty 2>/dev/null; or true
    echo "Kitty shader: $choice"
end

complete -c shader -f
complete -c shader -n __fish_use_subcommand -a raio -d "Raio elétrico (Matugen)"
complete -c shader -n __fish_use_subcommand -a beam -d "Feixe / sabre de luz (Matugen)"
complete -c shader -n __fish_use_subcommand -a blur -d "Motion blur suave (Matugen)"
complete -c shader -n __fish_use_subcommand -a cometa -d "Cometa neon (Matugen)"
complete -c shader -n __fish_use_subcommand -a off -d "Desativar rastro do cursor"
