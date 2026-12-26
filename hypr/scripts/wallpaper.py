#!/usr/bin/env python3
"""Escolha explícita de wallpaper e paleta escura; sem troca aleatória."""
import argparse
import colorsys
import fcntl
import importlib.util
import json
import os
from pathlib import Path
import re
import shutil
import subprocess as sp
import tempfile

CONFIG = Path(os.environ.get('XDG_CONFIG_HOME') or Path.home() / '.config')
DATA = Path(os.environ.get('XDG_DATA_HOME') or Path.home() / '.local/share')
STATE = Path(os.environ.get('XDG_STATE_HOME') or Path.home() / '.local/state') / 'dotfiles-wallpaper'
CURSOR_THEME = 'Matugen-Cursor'
CURSOR_SIZE = 24
DYNAMIC_CURSOR = False
DEFAULT = 'anime-girl-white-hair-background-hd-wallpaper-uhdpaper.com-763@5@t.jpg'
FALLBACK_COLOR = '#cbd5e1'


def run(*args, **kwargs):
    return sp.run(args, check=True, text=True, **kwargs)


def vivid_primary(source_hex):
    """Mantém a matiz e a saturação reais do wallpaper sem lavar vermelho para salmão."""
    r, g, b = (int(source_hex[i:i + 2], 16) / 255 for i in (1, 3, 5))
    h, s, v = colorsys.rgb_to_hsv(r, g, b)
    if s < 0.25:
        r2, g2, b2 = colorsys.hsv_to_rgb(h, s, max(v, 0.80))
    else:
        s2 = min(0.94, max(s, 0.72) if s >= 0.45 else s * 1.15)
        v2 = min(0.96, max(v, 0.85))
        r2, g2, b2 = colorsys.hsv_to_rgb(h, s2, v2)
        # Garante contraste perceptivo mínimo em tons frios escuros (ex.: azul puro).
        while (0.2126 * r2 + 0.7152 * g2 + 0.0722 * b2) < 0.28 and s2 > 0.50:
            s2 = max(0.50, s2 - 0.04)
            v2 = min(1.0, v2 + 0.03)
            r2, g2, b2 = colorsys.hsv_to_rgb(h, s2, v2)
    return format_hex(r2, g2, b2)


def source_colors(image):
    """Lista as cores reais extraídas do wallpaper na ordem de relevância do Matugen."""
    try:
        result = run(
            'matugen', 'image', str(image), '--show-source-colors', '--dry-run',
            '--fallback-color', FALLBACK_COLOR,
            capture_output=True,
        )
    except sp.CalledProcessError as error:
        raise RuntimeError('Matugen: ' + (error.stderr or error.stdout or str(error)).strip()) from error
    candidates = []
    seen = set()
    for index, line in enumerate(result.stdout.splitlines()):
        hex_color = line.strip().lower()
        if not re.fullmatch(r'#[0-9a-f]{6}', hex_color):
            continue
        if hex_color in seen:
            continue
        seen.add(hex_color)
        candidates.append((index, hex_color))
    if not candidates:
        raise ValueError('Nenhuma cor encontrada para ' + str(image))
    return candidates


def palette(image, source_index=0):
    try:
        result = run(
            'matugen', 'image', str(image), '--dry-run', '--json', 'hex',
            '-m', 'dark', '-t', 'scheme-fidelity', '--source-color-index', str(source_index),
            '--fallback-color', FALLBACK_COLOR,
            capture_output=True,
        )
    except sp.CalledProcessError as error:
        raise RuntimeError('Matugen: ' + (error.stderr or error.stdout or str(error)).strip()) from error
    data = json.loads(result.stdout)['colors']
    keys = ('surface', 'on_surface', 'primary', 'secondary', 'outline')
    colors = {}
    for key in keys:
        value = data['dark'][key] if 'dark' in data else data[key]['dark']
        colors[key] = value['color'] if isinstance(value, dict) else value
        if not re.fullmatch(r'#[0-9a-fA-F]{6}', colors[key]):
            raise ValueError('Cor inválida: ' + key)
    source = (data['dark'].get('source_color') if 'dark' in data
              else (data.get('source_color') or {}).get('dark'))
    if isinstance(source, dict):
        source = source.get('color')
    if isinstance(source, str) and re.fullmatch(r'#[0-9a-fA-F]{6}', source):
        colors['primary'] = vivid_primary(source)
    return {key: colors[key] for key in keys}


def choose(folder):
    images = []
    for path in folder.rglob('*'):
        if not path.is_file() or path.suffix.lower() not in ('.png', '.jpg', '.jpeg', '.webp'):
            continue
        # Esses caracteres separam linhas/campos no protocolo de entrada do Rofi.
        if any(char in str(path) for char in ('\n', '\r', '\x1f')):
            continue
        images.append(path)
    images = sorted(images)
    if not images:
        raise ValueError('Nenhuma imagem na pasta ' + str(folder))
    # thumbnail:// solicita o gerador de miniaturas do sistema, com cache do Rofi.
    entries = []
    for image in images:
        name = str(image.relative_to(folder))
        entries.append(name + '\0icon\x1fthumbnail://' + str(image.resolve()))
    theme = CONFIG / 'rofi/wallpapers.rasi'
    # A lista inteira deve estar pronta antes de abrir a galeria.
    result = sp.run(
        ['rofi', '-no-config', '-dmenu', '-sync', '-i', '-no-custom', '-format', 'i',
         '-show-icons', '-theme', str(theme)],
        input='\n'.join(entries), text=True, capture_output=True,
    )
    if result.stderr:
        print(result.stderr.strip())
    if result.returncode == 1:
        return None
    result.check_returncode()
    index = int(result.stdout.strip())
    if not 0 <= index < len(images):
        raise ValueError('Seleção inválida')
    return images[index].resolve()


def choose_color(candidates):
    """Abre um seletor compacto no Rofi com quadrados das cores reais do wallpaper."""
    theme = CONFIG / 'rofi/accent-picker.rasi'
    columns = max(1, min(len(candidates), 4))
    width = columns * 156 + 48
    with tempfile.TemporaryDirectory(prefix='accent-picker-') as temporary:
        entries = []
        for pos, (source_index, source_hex) in enumerate(candidates):
            preview = vivid_primary(source_hex)
            swatch = Path(temporary) / f'color-{pos}.svg'
            swatch.write_text(
                '<svg xmlns="http://www.w3.org/2000/svg" width="128" height="128" viewBox="0 0 128 128">'
                f'<rect x="4" y="4" width="120" height="120" rx="18" fill="{preview}" '
                'stroke="#ffffff" stroke-opacity="0.22" stroke-width="2"/>'
                '</svg>\n'
            )
            label = f'{pos + 1} · {preview.upper()}'
            entries.append(label + '\0icon\x1f' + str(swatch))
        result = sp.run(
            ['rofi', '-no-config', '-dmenu', '-sync', '-i', '-no-custom', '-format', 'i',
             '-show-icons', '-theme', str(theme),
             '-theme-str', f'window {{ width: {width}px; }} listview {{ columns: {columns}; }}'],
            input='\n'.join(entries), text=True, capture_output=True,
        )
    if result.stderr:
        print(result.stderr.strip())
    if result.returncode == 1:
        return None
    result.check_returncode()
    choice = int(result.stdout.strip())
    if not 0 <= choice < len(candidates):
        raise ValueError('Seleção de cor inválida')
    return candidates[choice][0]


def atomic(path, text):
    if path.is_symlink():
        path = path.resolve()
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(mode='w', dir=path.parent, delete=False) as f:
        f.write(text)
        temp = f.name
    os.replace(temp, path)



def update_rofi_wallpaper(image):
    """Link estável para o cabeçalho do Rofi, sem copiar a imagem."""
    folder = CONFIG / 'rofi'
    folder.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='.wallpaper-', dir=folder) as temporary:
        link = Path(temporary) / 'image'
        link.symlink_to(image.resolve())
        os.replace(link, folder / 'current-wallpaper')
    path = json.dumps(str((folder / 'current-wallpaper').absolute()), ensure_ascii=False)
    atomic(folder / 'header-image.rasi', 'header { background-image: url(' + path + ', width); }\n')


def format_rgba(r, g, b):
    return f'{r:.4f}, {g:.4f}, {b:.4f}, 1.0'


def comet_palette(value):
    """Deriva núcleo, corpo vibrante e glow saturado a partir da cor do wallpaper."""
    r, g, b = (int(value[i:i + 2], 16) / 255 for i in (1, 3, 5))
    h, s, v = colorsys.rgb_to_hsv(r, g, b)
    if s < 0.04:
        return (
            format_rgba(1.0, 1.0, 1.0),
            format_rgba(0.85, 0.85, 0.90),
            format_rgba(0.65, 0.65, 0.75),
        )
    core = colorsys.hsv_to_rgb(h, min(0.25, s), 1.0)
    vivid = colorsys.hsv_to_rgb(h, min(1.0, max(s * 2.2, 0.83)), max(v, 0.96))
    glow = colorsys.hsv_to_rgb(h, min(1.0, max(s * 2.6, 0.92)), 0.85)
    return format_rgba(*core), format_rgba(*vivid), format_rgba(*glow)


def format_hex(r, g, b):
    return f'#{round(r * 255):02x}{round(g * 255):02x}{round(b * 255):02x}'


def starship_tones(colors):
    """Deriva tons médios/escuros harmônicos com contraste garantido para o Starship."""
    def tone(hex_color, sat_scale, sat_min, sat_max, value):
        r, g, b = (int(hex_color[i:i + 2], 16) / 255 for i in (1, 3, 5))
        h, s, _ = colorsys.rgb_to_hsv(r, g, b)
        s = s if s < 0.04 else min(sat_max, max(s * sat_scale, sat_min))
        return format_hex(*colorsys.hsv_to_rgb(h, s, value))

    return {
        'starship_dir': tone(colors['primary'], 1.4, 0.36, 0.55, 0.36),
        'starship_git': tone(colors['secondary'], 1.3, 0.28, 0.45, 0.29),
        'starship_lang': tone(colors['primary'], 1.1, 0.22, 0.36, 0.21),
        'starship_env': tone(colors['secondary'], 1.0, 0.16, 0.28, 0.16),
    }


def apply_colors(colors):
    """Preenche os templates com a paleta e grava nas configurações ativas."""
    template_dir = Path(__file__).resolve().parent / 'theme-templates'
    targets = [
        ('waybar.css', 'waybar/colors.css'),
        ('rofi.rasi', 'rofi/colors.rasi'),
        ('mako.conf', 'mako/config'),
        ('hypr.lua', 'hypr/lua/colors.lua'),
        ('fastfetch.jsonc', 'fastfetch/config.jsonc'),
        ('kitty-colors.conf', 'kitty/colors.conf'),
        ('kitty-cursor-trail.pipeline', 'kitty/shaders/cursor-trail-wallpaper.pipeline'),
        ('kitty-cursor-lightning.pipeline', 'kitty/shaders/cursor-lightning-matugen.pipeline'),
        ('kitty-cursor-beam.pipeline', 'kitty/shaders/cursor-beam-matugen.pipeline'),
        ('starship.toml', 'starship.toml'),
        ('tmux-colors.conf', 'tmux/colors.conf'),
    ]
    extra = starship_tones(colors)
    for source, dest in targets:
        text = (template_dir / source).read_text()
        for key, value in colors.items():
            text = text.replace('@' + key + '@', value).replace('@' + key + '_rgb@', value[1:])
            ansi = ';'.join(str(int(value[i:i + 2], 16)) for i in (1, 3, 5))
            rgba = ', '.join(f'{int(value[i:i + 2], 16) / 255:.4f}' for i in (1, 3, 5)) + ', 1.0'
            core_rgba, vivid_rgba, glow_rgba = comet_palette(value)
            core_vec3 = core_rgba.removesuffix(', 1.0')
            vivid_vec3 = vivid_rgba.removesuffix(', 1.0')
            glow_vec3 = glow_rgba.removesuffix(', 1.0')
            text = (
                text.replace('@' + key + '_ansi@', ansi)
                .replace('@' + key + '_rgba@', rgba)
                .replace('@' + key + '_core_rgba@', core_rgba)
                .replace('@' + key + '_vivid_rgba@', vivid_rgba)
                .replace('@' + key + '_glow_rgba@', glow_rgba)
                .replace('@' + key + '_core_vec3@', core_vec3)
                .replace('@' + key + '_vivid_vec3@', vivid_vec3)
                .replace('@' + key + '_glow_vec3@', glow_vec3)
            )
        for key, value in extra.items():
            text = text.replace('@' + key + '@', value)
        atomic(CONFIG / dest, text)


def update_cursor(colors):
    """Regenera o tema Xcursor dinâmico fora do repositório Git (XDG_DATA_HOME/icons)."""
    cursor_script = Path(__file__).resolve().parent / 'cursor.py'
    if not cursor_script.is_file():
        return
    try:
        spec = importlib.util.spec_from_file_location('dotfiles_cursor', cursor_script)
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        mod.generate_cursor_theme(colors, out_dir=DATA / 'icons' / CURSOR_THEME, theme_name=CURSOR_THEME)
    except (ImportError, ValueError, OSError) as error:
        print('Cursor dinâmico pendente:', error)


def reload_services():
    for command in [('hyprctl', 'reload'), ('pkill', '-USR2', '-u', str(os.getuid()), '-x', 'waybar'), ('pkill', '-USR1', '-u', str(os.getuid()), '-x', 'kitty'), ('makoctl', 'reload')]:
        result = sp.run(command, capture_output=True, text=True)
        if result.returncode:
            print('Recarregamento pendente:', ' '.join(command), result.stderr.strip())
    if DYNAMIC_CURSOR and (DATA / 'icons' / CURSOR_THEME / 'index.theme').is_file():
        if shutil.which('hyprctl'):
            # Alternar temporariamente limpa o cache em memória quando o nome do tema é o mesmo.
            sp.run(['hyprctl', 'setcursor', 'Adwaita', str(CURSOR_SIZE)], capture_output=True, text=True)
            result = sp.run(['hyprctl', 'setcursor', CURSOR_THEME, str(CURSOR_SIZE)], capture_output=True, text=True)
            if result.returncode:
                print('Recarregamento pendente: hyprctl setcursor', result.stderr.strip())
        if shutil.which('gsettings'):
            sp.run(
                ['gsettings', 'set', 'org.gnome.desktop.interface', 'cursor-theme', 'Adwaita'],
                capture_output=True, text=True,
            )
            result = sp.run(
                ['gsettings', 'set', 'org.gnome.desktop.interface', 'cursor-theme', CURSOR_THEME],
                capture_output=True, text=True,
            )
            if result.returncode:
                print('Recarregamento pendente: gsettings cursor-theme', result.stderr.strip())
    tmux_colors = CONFIG / 'tmux/colors.conf'
    if shutil.which('tmux') and tmux_colors.is_file():
        result = sp.run(['tmux', 'source-file', str(tmux_colors)], capture_output=True, text=True)
        if result.returncode and 'no server running' not in result.stderr.lower():
            print('Recarregamento pendente: tmux source-file', result.stderr.strip())


def apply_palette(image, colors):
    """Aplica apenas a nova paleta ao wallpaper já ativo, sem reiniciar o swaybg."""
    if not image.is_file():
        raise ValueError('Imagem não encontrada: ' + str(image))
    if colors:
        apply_colors(colors)
        if DYNAMIC_CURSOR:
            update_cursor(colors)
    atomic(STATE / 'selection.json', json.dumps({'image': str(image), 'colors': colors}))
    reload_services()


def apply(image, colors):
    if not image.is_file():
        raise ValueError('Imagem não encontrada: ' + str(image))
    # Valida a inicialização antes de encerrar instâncias anteriores.
    old = sp.run(['pgrep', '-u', str(os.getuid()), '-x', 'swaybg'], capture_output=True, text=True)
    process = sp.Popen(['swaybg', '-i', str(image), '-m', 'fill'], start_new_session=True,
                       stdout=sp.DEVNULL, stderr=sp.DEVNULL)
    try:
        process.wait(timeout=0.4)
        raise RuntimeError('swaybg encerrou antes de aplicar a imagem')
    except sp.TimeoutExpired:
        pass
    for pid in old.stdout.split():
        try:
            os.kill(int(pid), 15)
        except ProcessLookupError:
            pass
    if colors:
        apply_colors(colors)
        if DYNAMIC_CURSOR:
            update_cursor(colors)
    update_rofi_wallpaper(image)
    atomic(STATE / 'selection.json', json.dumps({'image': str(image), 'colors': colors}))
    reload_services()


def current_image():
    saved = STATE / 'selection.json'
    data = json.loads(saved.read_text()) if saved.exists() else {}
    image = Path(data.get('image', CONFIG / 'wallpapers' / DEFAULT))
    if not image.is_file():
        image = CONFIG / 'wallpapers' / DEFAULT
    return image, data


def current_summary():
    """Retorna (nome_arquivo, hex_primario_ou_None) da seleção salva."""
    image, data = current_image()
    colors = data.get('colors') if isinstance(data, dict) else None
    primary = colors.get('primary') if isinstance(colors, dict) else None
    return image.name, primary


def pick_and_apply_wallpaper(image_arg=None):
    """Seleciona (ou usa --image) e aplica wallpaper + paleta; False se cancelado."""
    image = image_arg.expanduser().resolve() if image_arg else choose(CONFIG / 'wallpapers')
    if image is None:
        return False
    if not image.is_file():
        raise ValueError('Imagem não encontrada: ' + str(image))
    apply(image, palette(image))
    return True


def pick_and_apply_color(image_arg=None):
    """Seleciona outra cor de destaque do wallpaper atual; False se cancelado."""
    image = image_arg.expanduser().resolve() if image_arg else current_image()[0]
    if not image.is_file():
        raise ValueError('Imagem não encontrada: ' + str(image))
    candidates = source_colors(image)
    chosen = choose_color(candidates)
    if chosen is None:
        return False
    apply_palette(image, palette(image, source_index=chosen))
    return True


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--restore', action='store_true')
    parser.add_argument('--pick-color', action='store_true')
    parser.add_argument('--image', type=Path)
    args = parser.parse_args()
    STATE.mkdir(parents=True, exist_ok=True)
    with (STATE / 'lock').open('w') as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            return
        if args.restore:
            image, data = current_image()
            saved_colors = data.get('colors')
            if DYNAMIC_CURSOR and not saved_colors and not (DATA / 'icons' / CURSOR_THEME / 'index.theme').is_file():
                update_cursor(None)
            apply(image, saved_colors)
        elif args.pick_color:
            pick_and_apply_color(args.image)
        else:
            pick_and_apply_wallpaper(args.image)


if __name__ == '__main__':
    try:
        main()
    except (OSError, ValueError, KeyError, RuntimeError, sp.SubprocessError) as error:
        print('Wallpaper:', error)
        sp.run(['notify-send', 'Wallpaper', str(error)], check=False)
        raise SystemExit(1)
