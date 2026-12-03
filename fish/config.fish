# Configuração do Fish shell.
fish_add_path "$HOME/.local/bin"

if status is-interactive
    set -g fish_greeting
    if command -q starship
        starship init fish | source
    end
end
