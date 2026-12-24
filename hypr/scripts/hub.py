#!/usr/bin/env python3
"""Central única no Rofi (Hub) com submódulos de aparência das dotfiles."""
import argparse
from dataclasses import dataclass
import fcntl
import importlib.util
import os
from pathlib import Path
import subprocess as sp
from typing import Callable

CONFIG = Path(os.environ.get('XDG_CONFIG_HOME') or Path.home() / '.config')
STATE = Path(os.environ.get('XDG_STATE_HOME') or Path.home() / '.local/state') / 'dotfiles-hub'
SCRIPTS_DIR = Path(__file__).resolve().parent


@dataclass(frozen=True)
class Submodule:
    id: str
    title: str
    status_fn: Callable[[], str]
    run_fn: Callable[[], bool]


def _load_script(name):
    """Carrega um script irmão em hypr/scripts sem depender de PYTHONPATH."""
    path = SCRIPTS_DIR / f'{name}.py'
    spec = importlib.util.spec_from_file_location(f'dotfiles_hub_{name}', path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _shorten(text, limit=26):
    if len(text) <= limit:
        return text
    return text[:limit - 1] + '…'


def build_submodules(wallpaper=None, waybar=None, shader=None):
    """Constrói a lista ordenada de submódulos plugáveis do Hub."""
    wp = wallpaper or _load_script('wallpaper')
    wb = waybar or _load_script('waybar')
    sh = shader or _load_script('shader')

    def wallpaper_status():
        name, _ = wp.current_summary()
        return _shorten(name)

    def color_status():
        _, primary = wp.current_summary()
        return primary.upper() if primary else 'padrão'

    def waybar_status():
        return wb.current_template() or 'padrão'

    def shader_status():
        return sh.current_shader()

    return (
        Submodule('wallpaper', 'Wallpaper', wallpaper_status, wp.pick_and_apply_wallpaper),
        Submodule('color', 'Cor de destaque', color_status, wp.pick_and_apply_color),
        Submodule('waybar', 'Modelo da Waybar', waybar_status, wb.pick_and_apply),
        Submodule('shader', 'Shader do Kitty', shader_status, sh.pick_and_apply),
    )


def format_entries(submodules):
    width = max(len(item.title) for item in submodules) + 2
    entries = []
    for item in submodules:
        status = item.status_fn()
        entries.append(f'{item.title:<{width}} [{status}]')
    return entries


def choose_submodule(submodules):
    """Abre o Hub no Rofi e retorna o submódulo escolhido ou None no Escape."""
    command = ['rofi', '-no-config', '-dmenu', '-sync', '-i', '-no-custom', '-format', 'i',
               '-p', 'Aparência']
    theme = CONFIG / 'rofi/hub.rasi'
    if theme.is_file():
        command.extend(['-theme', str(theme)])

    result = sp.run(command, input='\n'.join(format_entries(submodules)), text=True, capture_output=True)
    if result.returncode == 1:
        return None
    result.check_returncode()
    index = int(result.stdout.strip())
    if not 0 <= index < len(submodules):
        raise ValueError('Seleção de submódulo inválida')
    return submodules[index]


def run_hub(submodules, selected_module=None):
    """Executa o loop do Hub: Esc no submenu volta ao Hub; aplicar fecha direto."""
    by_id = {item.id: item for item in submodules}
    if selected_module is not None:
        if selected_module not in by_id:
            raise ValueError('Submódulo desconhecido: ' + str(selected_module))
        return bool(by_id[selected_module].run_fn())

    while True:
        chosen = choose_submodule(submodules)
        if chosen is None:
            return False
        if chosen.run_fn():
            return True


def main(argv=None):
    submodules = build_submodules()
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--module', choices=[item.id for item in submodules],
                        help='Abre diretamente um submódulo específico')
    args = parser.parse_args(argv)

    STATE.mkdir(parents=True, exist_ok=True)
    with (STATE / 'lock').open('w') as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            return
        run_hub(submodules, selected_module=args.module)


if __name__ == '__main__':
    try:
        main()
    except (OSError, ValueError, KeyError, RuntimeError, sp.SubprocessError) as error:
        print('Hub:', error)
        sp.run(['notify-send', 'Aparência', str(error)], check=False)
        raise SystemExit(1)
