#!/usr/bin/env python3
"""Seletor e gerenciador do shader de cursor do Kitty (~/.config/kitty/shader.conf)."""
import argparse
import os
from pathlib import Path
import re
import subprocess as sp
import tempfile

CONFIG = Path(os.environ.get('XDG_CONFIG_HOME') or Path.home() / '.config')

SHADERS = {
    'raio': ('Raio elétrico', ('cursor_trail 1', 'custom_shaders cursor-lightning-matugen')),
    'beam': ('Feixe / sabre de luz', ('cursor_trail 1', 'custom_shaders cursor-beam-matugen')),
    'blur': ('Motion blur suave', ('cursor_trail 1', 'custom_shaders cursor-blur-matugen')),
    'cometa': ('Cometa neon', ('cursor_trail 1', 'custom_shaders cursor-trail-wallpaper')),
    'off': ('Desativar rastro', ('cursor_trail 0',)),
}

_PATTERNS = (
    ('off', re.compile(r'(?m)^\s*cursor_trail\s+0\s*$')),
    ('beam', re.compile(r'cursor-beam-matugen')),
    ('blur', re.compile(r'cursor-blur-matugen')),
    ('cometa', re.compile(r'cursor-trail-wallpaper')),
    ('raio', re.compile(r'cursor-lightning-matugen')),
)


def current_shader(shader_file=None):
    """Retorna o identificador do shader ativo no Kitty (padrão: 'raio')."""
    path = shader_file or (CONFIG / 'kitty/shader.conf')
    if not path.is_file():
        return 'raio'
    text = path.read_text()
    for name, pattern in _PATTERNS:
        if pattern.search(text):
            return name
    return 'raio'


def apply_shader(choice, reload_kitty=True):
    """Grava kitty/shader.conf atomicamente e recarrega o Kitty via SIGUSR1."""
    if choice not in SHADERS:
        raise ValueError('Shader desconhecido: ' + str(choice))
    shader_file = CONFIG / 'kitty/shader.conf'
    shader_file.parent.mkdir(parents=True, exist_ok=True)
    content = '\n'.join(SHADERS[choice][1]) + '\n'
    with tempfile.NamedTemporaryFile(mode='w', dir=shader_file.parent, delete=False) as f:
        f.write(content)
        temp = f.name
    os.replace(temp, shader_file)

    if reload_kitty:
        result = sp.run(['pkill', '-USR1', '-u', str(os.getuid()), '-x', 'kitty'], capture_output=True, text=True)
        if result.returncode not in (0, 1):
            result.check_returncode()


def choose_shader():
    """Abre o seletor Rofi listando os shaders e retorna o nome escolhido ou None."""
    active = current_shader()
    keys = list(SHADERS)
    entries = []
    for key in keys:
        label = SHADERS[key][0]
        badge = '  [ativo]' if key == active else ''
        entries.append(f'{key} — {label}{badge}')

    command = ['rofi', '-no-config', '-dmenu', '-sync', '-i', '-no-custom', '-format', 'i',
               '-p', 'Shader do Kitty']
    theme = CONFIG / 'rofi/hub.rasi'
    if theme.is_file():
        command.extend(['-theme', str(theme)])

    result = sp.run(command, input='\n'.join(entries), text=True, capture_output=True)
    if result.returncode == 1:
        return None
    result.check_returncode()
    index = int(result.stdout.strip())
    if not 0 <= index < len(keys):
        raise ValueError('Seleção de shader inválida')
    return keys[index]


def pick_and_apply():
    """Abre o seletor de shader; retorna True se aplicou ou False se cancelado."""
    choice = choose_shader()
    if choice is None:
        return False
    apply_shader(choice)
    return True


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('choice', nargs='?', choices=list(SHADERS))
    args = parser.parse_args()
    if args.choice:
        apply_shader(args.choice)
        print('Kitty shader:', args.choice)
    else:
        pick_and_apply()


if __name__ == '__main__':
    try:
        main()
    except (OSError, ValueError, sp.SubprocessError) as error:
        raise SystemExit('Erro ao trocar shader: ' + str(error))
