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
