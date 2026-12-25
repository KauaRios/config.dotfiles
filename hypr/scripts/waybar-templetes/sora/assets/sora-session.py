#!/usr/bin/env python3
"""Menu explícito: clicar no ícone de energia não desliga o computador."""
import os
from pathlib import Path
import subprocess

ACTIONS = {'Bloquear': ['hyprlock'], 'Suspender': ['systemctl', 'suspend'],
           'Reiniciar': ['systemctl', 'reboot'], 'Desligar': ['systemctl', 'poweroff']}


def main():
    config = Path(os.environ.get('XDG_CONFIG_HOME') or Path.home() / '.config')
    command = ['rofi', '-no-config', '-dmenu', '-i', '-no-custom', '-p', 'Sessão']
    theme = config / 'rofi/hub.rasi'
    if theme.is_file():
        command.extend(['-theme', str(theme)])
    result = subprocess.run(command, input='\n'.join(ACTIONS), text=True, capture_output=True)
    if result.returncode != 0:
        return
    action = ACTIONS.get(result.stdout.strip())
    if action:
        subprocess.run(action, check=True)


if __name__ == '__main__':
    main()
