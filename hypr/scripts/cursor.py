#!/usr/bin/env python3
"""Gerador de tema Xcursor dinâmico sincronizado com a paleta do Matugen.

Gera cursores vetoriais autorais (SVG -> Cairo/Rsvg -> binário Xcur em Python puro)
em ${XDG_DATA_HOME:-~/.local/share}/icons/Matugen-Cursor sem depender de temas
externos e sem sujar o repositório Git ao trocar de wallpaper.
"""
import argparse
import json
import os
from pathlib import Path
import shutil
import struct
import tempfile

SIZES = (24, 32, 48)
VIEWBOX = 256.0
THEME_NAME = 'Matugen-Cursor'
XCURSOR_IMAGE_TYPE = 0xFFFD0002
XCURSOR_IMAGE_VERSION = 1

DEFAULT_COLORS = {
    'surface': '#12131a',
    'on_surface': '#f4f4f8',
    'primary': '#363ff7',
    'secondary': '#bfc2f8',
}


def load_palette():
    state_home = Path(os.environ.get('XDG_STATE_HOME') or Path.home() / '.local/state')
    selection = state_home / 'dotfiles-wallpaper/selection.json'
    colors = dict(DEFAULT_COLORS)
    if selection.is_file():
        try:
            data = json.loads(selection.read_text())
            saved = data.get('colors') or {}
            for key in colors:
                val = saved.get(key)
                if isinstance(val, str) and len(val) == 7 and val.startswith('#'):
                    colors[key] = val
        except (OSError, ValueError, TypeError):
            pass
    return colors


def _load_renderer():
    import cairo
    import gi
    gi.require_version('Rsvg', '2.0')
    from gi.repository import Rsvg
    return cairo, Rsvg


def render_svg_to_argb(svg_str, size, cairo_mod, rsvg_mod):
    handle = rsvg_mod.Handle.new_from_data(svg_str.encode('utf-8'))
    surf = cairo_mod.ImageSurface(cairo_mod.FORMAT_ARGB32, size, size)
    ctx = cairo_mod.Context(surf)
    ctx.set_operator(cairo_mod.OPERATOR_CLEAR)
    ctx.paint()
    ctx.set_operator(cairo_mod.OPERATOR_OVER)
    vp = rsvg_mod.Rectangle()
    vp.x = 0.0
    vp.y = 0.0
    vp.width = float(size)
    vp.height = float(size)
    handle.render_document(ctx, vp)
    surf.flush()
    stride = surf.get_stride()
    raw = bytes(surf.get_data())
    if stride == size * 4:
        return raw
    out = bytearray()
    for y in range(size):
        start = y * stride
        out.extend(raw[start:start + size * 4])
    return bytes(out)


def write_xcur(path, frames_by_size):
    """Escreve arquivo binário Xcur válido (pixels ARGB32 pré-multiplicados)."""
    ntoc = len(frames_by_size)
    header_size = 16
    toc_size = ntoc * 12
    pos = header_size + toc_size
    toc = bytearray()
    chunks = bytearray()
    for size, xhot, yhot, delay, pixels in frames_by_size:
        toc.extend(struct.pack('<III', XCURSOR_IMAGE_TYPE, size, pos))
        chunk_hdr = struct.pack(
            '<9I',
            36,
            XCURSOR_IMAGE_TYPE,
            size,
            XCURSOR_IMAGE_VERSION,
            size,
            size,
            xhot,
            yhot,
            delay,
        )
        chunks.extend(chunk_hdr)
        chunks.extend(pixels)
        pos += 36 + len(pixels)
    header = struct.pack('<4sIII', b'Xcur', header_size, 0x00010000, ntoc)
    path.write_bytes(header + toc + chunks)


def _svg_wrap(body, shadow=True):
    defs = ''
    filt = ''
    if shadow:
        defs = (
            '<defs>'
            '<filter id="ds" x="-22%" y="-22%" width="148%" height="148%">'
            '<feDropShadow dx="0" dy="5" stdDeviation="5.5" flood-color="#000000" flood-opacity="0.52"/>'
            '</filter>'
            '</defs>'
        )
        filt = ' filter="url(#ds)"'
    return (
        '<svg xmlns="http://www.w3.org/2000/svg" width="256" height="256" viewBox="0 0 256 256">'
        f'{defs}<g{filt}>{body}</g></svg>'
    )


def _arrow_path(fill, stroke, sw=16):
    # Seta moderna arredondada com leve brilho interno para contraste em fundos claros e escuros.
    d = (
        'M 42 26 '
        'L 42 196 '
        'Q 42 209 53 202 '
        'L 94 169 '
        'L 122 227 '
        'Q 127 237 138 232 '
        'L 151 225 '
        'Q 161 220 156 209 '
        'L 129 153 '
        'L 184 149 '
        'Q 197 148 188 138 '
        'L 55 20 '
        'Q 42 11 42 26 Z'
    )
    sheen = (
        '<path d="M 55 44 L 55 178 L 89 151" '
        'fill="none" stroke="#ffffff" stroke-opacity="0.55" stroke-width="6" '
        'stroke-linecap="round" stroke-linejoin="round"/>'
    )
    return (
        f'<path d="{d}" fill="{fill}" stroke="{stroke}" stroke-width="{sw}" '
        f'stroke-linejoin="round" stroke-linecap="round"/>{sheen}'
    )


def build_svgs(colors):
    fill = '#f6f7fb'
    accent = colors.get('primary', DEFAULT_COLORS['primary'])
    dark = colors.get('surface', DEFAULT_COLORS['surface'])
    soft = colors.get('secondary', DEFAULT_COLORS['secondary'])

    svgs = {}

    # 1. Ponteiro padrão
    svgs['default'] = ((42, 26), [_svg_wrap(_arrow_path(fill, accent, sw=16))])

    # 2. Mãozinha de link (curva suave no indicador e polegar proporcional)
    hand = (
        f'<path d="M 102 34 '
        f'C 102 20 126 20 126 34 '
        f'L 126 105 '
        f'C 132 94 152 95 152 109 '
        f'L 152 117 '
        f'C 159 107 178 109 178 123 '
        f'L 178 131 '
        f'C 185 122 202 126 202 141 '
        f'L 202 178 '
        f'C 202 214 176 232 140 232 '
        f'L 116 232 '
        f'C 88 232 72 212 62 188 '
        f'L 42 148 '
        f'C 35 134 52 120 65 132 '
        f'L 84 150 '
        f'Q 97 142 102 120 Z" '
        f'fill="{fill}" stroke="{accent}" stroke-width="15" '
        f'stroke-linejoin="round" stroke-linecap="round"/>'
        f'<line x1="126" y1="112" x2="126" y2="148" stroke="{accent}" stroke-width="9.5" stroke-linecap="round"/>'
        f'<line x1="152" y1="120" x2="152" y2="152" stroke="{accent}" stroke-width="9.5" stroke-linecap="round"/>'
        f'<line x1="178" y1="132" x2="178" y2="158" stroke="{accent}" stroke-width="9.5" stroke-linecap="round"/>'
    )
    svgs['pointer'] = ((114, 32), [_svg_wrap(hand)])

    # 3. Texto (I-beam elegante e estreito para não tampar letras vizinhas)
    ibeam = (
        f'<path d="M 98 34 L 158 34 M 98 222 L 158 222 M 128 34 L 128 222" '
        f'fill="none" stroke="{accent}" stroke-width="32" stroke-linecap="round"/>'
        f'<path d="M 98 34 L 158 34 M 98 222 L 158 222 M 128 34 L 128 222" '
        f'fill="none" stroke="{fill}" stroke-width="13" stroke-linecap="round"/>'
    )
    svgs['text'] = ((128, 128), [_svg_wrap(ibeam)])

    # 4. Crosshair (mira de precisão para screenshots/desenho)
    cross = (
        f'<path d="M 128 26 L 128 96 M 128 160 L 128 230 M 26 128 L 96 128 M 160 128 L 230 128" '
        f'fill="none" stroke="{accent}" stroke-width="28" stroke-linecap="round"/>'
        f'<path d="M 128 26 L 128 96 M 128 160 L 128 230 M 26 128 L 96 128 M 160 128 L 230 128" '
        f'fill="none" stroke="{fill}" stroke-width="11" stroke-linecap="round"/>'
        f'<circle cx="128" cy="128" r="13" fill="{accent}" stroke="{fill}" stroke-width="6"/>'
    )
    svgs['crosshair'] = ((128, 128), [_svg_wrap(cross)])

    # 5. Cell (planilhas)
    cell = (
        f'<path d="M 128 42 L 128 214 M 42 128 L 214 128" '
        f'fill="none" stroke="{accent}" stroke-width="50" stroke-linecap="round"/>'
        f'<path d="M 128 42 L 128 214 M 42 128 L 214 128" '
        f'fill="none" stroke="{fill}" stroke-width="22" stroke-linecap="round"/>'
    )
    svgs['cell'] = ((128, 128), [_svg_wrap(cell)])

    # 6. Setas duplas de redimensionamento
    def dbl_arrow(deg):
        body = (
            f'<g transform="rotate({deg} 128 128)">'
            f'<path d="M 32 128 L 88 78 L 88 106 L 168 106 L 168 78 L 224 128 '
            f'L 168 178 L 168 150 L 88 150 L 88 178 Z" '
            f'fill="{fill}" stroke="{accent}" stroke-width="15" stroke-linejoin="round"/>'
            f'</g>'
        )
        return _svg_wrap(body)

    svgs['ew-resize'] = ((128, 128), [dbl_arrow(0)])
    svgs['ns-resize'] = ((128, 128), [dbl_arrow(90)])
    svgs['nwse-resize'] = ((128, 128), [dbl_arrow(45)])
    svgs['nesw-resize'] = ((128, 128), [dbl_arrow(-45)])

    # 7. Divisores de coluna/linha
    def split_arrow(deg):
        body = (
            f'<g transform="rotate({deg} 128 128)">'
            f'<line x1="128" y1="42" x2="128" y2="214" stroke="{accent}" stroke-width="30" stroke-linecap="round"/>'
            f'<line x1="128" y1="42" x2="128" y2="214" stroke="{fill}" stroke-width="11" stroke-linecap="round"/>'
            f'<path d="M 28 128 L 84 84 L 84 172 Z M 228 128 L 172 84 L 172 172 Z" '
            f'fill="{fill}" stroke="{accent}" stroke-width="14" stroke-linejoin="round"/>'
            f'</g>'
        )
        return _svg_wrap(body)

    svgs['col-resize'] = ((128, 128), [split_arrow(0)])
    svgs['row-resize'] = ((128, 128), [split_arrow(90)])

    # 8. Mover / all-scroll
    move = (
        f'<path d="M 128 24 L 168 68 L 146 68 L 146 110 L 188 110 L 188 88 L 232 128 '
        f'L 188 168 L 188 146 L 146 146 L 146 188 L 168 188 L 128 232 '
        f'L 88 188 L 110 188 L 110 146 L 68 146 L 68 168 L 24 128 '
        f'L 68 88 L 68 110 L 110 110 L 110 68 L 88 68 Z" '
        f'fill="{fill}" stroke="{accent}" stroke-width="14" stroke-linejoin="round"/>'
        f'<circle cx="128" cy="128" r="14" fill="{accent}"/>'
    )
    svgs['move'] = ((128, 128), [_svg_wrap(move)])

    # 9. Grab e Grabbing
    grab = (
        f'<path d="M 78 122 L 78 66 C 78 52 98 52 98 66 L 98 112 '
        f'L 104 112 L 104 52 C 104 38 126 38 126 52 L 126 112 '
        f'L 132 112 L 132 56 C 132 42 154 42 154 56 L 154 114 '
        f'L 160 114 L 160 72 C 160 58 182 58 182 72 L 182 164 '
        f'C 182 206 158 226 124 226 L 108 226 C 80 226 62 204 54 176 '
        f'L 42 134 C 38 118 58 110 68 124 Z" '
        f'fill="{fill}" stroke="{accent}" stroke-width="14" stroke-linejoin="round"/>'
    )
    svgs['grab'] = ((128, 128), [_svg_wrap(grab)])

    grabbing = (
        f'<path d="M 66 132 C 66 106 86 96 100 104 C 106 94 128 94 134 104 '
        f'C 142 94 162 96 168 108 C 180 104 194 114 194 134 L 194 172 '
        f'C 194 208 168 226 132 226 L 112 226 C 84 226 66 206 66 176 Z" '
        f'fill="{fill}" stroke="{accent}" stroke-width="15" stroke-linejoin="round"/>'
        f'<line x1="100" y1="106" x2="100" y2="146" stroke="{accent}" stroke-width="9.5" stroke-linecap="round"/>'
        f'<line x1="134" y1="106" x2="134" y2="146" stroke="{accent}" stroke-width="9.5" stroke-linecap="round"/>'
        f'<line x1="166" y1="112" x2="166" y2="148" stroke="{accent}" stroke-width="9.5" stroke-linecap="round"/>'
    )
    svgs['grabbing'] = ((128, 128), [_svg_wrap(grabbing)])

    # 10. Proibido
    not_allowed = (
        f'<circle cx="128" cy="128" r="84" fill="{dark}" stroke="#ff3b5c" stroke-width="24"/>'
        f'<line x1="72" y1="72" x2="184" y2="184" stroke="#ff3b5c" stroke-width="24" stroke-linecap="round"/>'
        f'<circle cx="128" cy="128" r="84" fill="none" stroke="{fill}" stroke-width="6.5"/>'
    )
    svgs['not-allowed'] = ((128, 128), [_svg_wrap(not_allowed)])

    # 11. Seta com selo (help, copy, context-menu)
    def with_badge(badge_svg):
        body = (
            f'<g transform="scale(0.84) translate(-6, -4)">{_arrow_path(fill, accent, sw=18)}</g>'
            f'{badge_svg}'
        )
        return _svg_wrap(body)

    help_badge = (
        f'<circle cx="192" cy="192" r="46" fill="{accent}" stroke="{fill}" stroke-width="11"/>'
        f'<text x="192" y="213" text-anchor="middle" font-family="sans-serif" '
        f'font-weight="900" font-size="62" fill="{fill}">?</text>'
    )
    svgs['help'] = ((32, 20), [with_badge(help_badge)])

    copy_badge = (
        f'<circle cx="192" cy="192" r="46" fill="{accent}" stroke="{fill}" stroke-width="11"/>'
        f'<path d="M 192 168 L 192 216 M 168 192 L 216 192" stroke="{fill}" stroke-width="15" stroke-linecap="round"/>'
    )
    svgs['copy'] = ((32, 20), [with_badge(copy_badge)])

    menu_badge = (
        f'<rect x="148" y="150" width="88" height="84" rx="18" fill="{accent}" stroke="{fill}" stroke-width="11"/>'
        f'<path d="M 170 176 L 214 176 M 170 192 L 214 192 M 170 208 L 200 208" '
        f'stroke="{fill}" stroke-width="10.5" stroke-linecap="round"/>'
    )
    svgs['context-menu'] = ((32, 20), [with_badge(menu_badge)])

    # 12. Zoom
    def zoom(sign):
        plus = (
            f'<line x1="112" y1="84" x2="112" y2="140" stroke="{accent}" stroke-width="17" stroke-linecap="round"/>'
            if sign == '+' else ''
        )
        body = (
            f'<line x1="162" y1="162" x2="220" y2="220" stroke="{accent}" stroke-width="32" stroke-linecap="round"/>'
            f'<line x1="162" y1="162" x2="220" y2="220" stroke="{fill}" stroke-width="13" stroke-linecap="round"/>'
            f'<circle cx="112" cy="112" r="72" fill="{fill}" stroke="{accent}" stroke-width="17"/>'
            f'<line x1="84" y1="112" x2="140" y2="112" stroke="{accent}" stroke-width="17" stroke-linecap="round"/>'
            f'{plus}'
        )
        return _svg_wrap(body)

    svgs['zoom-in'] = ((112, 112), [zoom('+')])
    svgs['zoom-out'] = ((112, 112), [zoom('-')])

    # 13. Animação de carregamento (16 frames, anel neon sincronizado com Matugen)
    wait_frames = []
    progress_frames = []
    n_frames = 16
    for i in range(n_frames):
        ang = (360.0 / n_frames) * i
        spinner = (
            f'<circle cx="128" cy="128" r="82" fill="{dark}" stroke="{fill}" stroke-width="12" stroke-opacity="0.28"/>'
            f'<g transform="rotate({ang:.1f} 128 128)">'
            f'<path d="M 128 46 A 82 82 0 0 1 210 128" fill="none" stroke="{accent}" stroke-width="26" stroke-linecap="round"/>'
            f'<path d="M 128 46 A 82 82 0 0 1 186 70" fill="none" stroke="{fill}" stroke-width="11" stroke-linecap="round"/>'
            f'<path d="M 128 210 A 82 82 0 0 1 46 128" fill="none" stroke="{soft}" stroke-width="15" stroke-linecap="round" stroke-opacity="0.75"/>'
            f'</g>'
        )
        wait_frames.append(_svg_wrap(spinner))

        mini_spin = (
            f'<g transform="translate(132, 132) scale(0.46)">'
            f'<circle cx="128" cy="128" r="86" fill="{dark}" stroke="{fill}" stroke-width="16" stroke-opacity="0.35"/>'
            f'<g transform="rotate({ang:.1f} 128 128)">'
            f'<path d="M 128 42 A 86 86 0 0 1 214 128" fill="none" stroke="{accent}" stroke-width="34" stroke-linecap="round"/>'
            f'<path d="M 128 42 A 86 86 0 0 1 188 68" fill="none" stroke="{fill}" stroke-width="13" stroke-linecap="round"/>'
            f'</g></g>'
        )
        progress_frames.append(with_badge(mini_spin))

    svgs['wait'] = ((128, 128), wait_frames)
    svgs['progress'] = ((32, 20), progress_frames)

    return svgs


ALIASES = {
    'default': ['left_ptr', 'arrow', 'top_left_arrow', 'right_ptr'],
    'pointer': [
        'hand', 'hand1', 'hand2', 'pointing_hand', 'link', 'alias', 'dnd-link',
        '9d800788f1b08800ae810202380a0822', 'e29285e634086352946a0e7090d73106',
    ],
    'text': ['xterm', 'ibeam', 'vertical-text'],
    'crosshair': ['cross', 'tcross', 'cross_reverse', 'diamond_cross'],
    'cell': ['plus'],
    'wait': ['watch', 'clock'],
    'progress': [
        'left_ptr_watch', 'half-busy',
        '08e8e1c95fe2fc01f976f1e063a24ccd', '3ecb610c1bf2410f44200f48c40d3599',
    ],
    'ew-resize': [
        'sb_h_double_arrow', 'size_hor', 'h_double_arrow', 'left_side', 'right_side',
        'e-resize', 'w-resize', '028006030e0e7ebffc7f7070c0600140',
    ],
    'ns-resize': [
        'sb_v_double_arrow', 'size_ver', 'v_double_arrow', 'top_side', 'bottom_side',
        'n-resize', 's-resize', '00008160000006810000408080010102',
    ],
    'nwse-resize': [
        'size_fdiag', 'bd_double_arrow', 'top_left_corner', 'bottom_right_corner',
        'nw-resize', 'se-resize', 'c7088f0f3e6c8088236ef8e1e3e70000',
    ],
    'nesw-resize': [
        'size_bdiag', 'fd_double_arrow', 'top_right_corner', 'bottom_left_corner',
        'ne-resize', 'sw-resize', 'fcf1c3c7cd4491d801f1e1c78f100000',
    ],
    'col-resize': ['split_h'],
    'row-resize': ['split_v'],
    'move': ['all-scroll', 'fleur', 'size_all', 'dnd-move'],
    'grab': ['openhand', '5aca4d189052212118709018842178c0'],
    'grabbing': ['closedhand', 'dnd-none', '9081237383d90e509aa00f00170e968f'],
    'not-allowed': [
        'crossed_circle', 'forbidden', 'no-drop', 'circle', 'pirate',
        '03b6e0fcb3499374a867c041f52298f0',
    ],
    'help': ['question_arrow', 'whats_this', 'left_ptr_help', 'd9ce0ab605698f320427677b458ad60b'],
    'copy': ['dnd-copy', '1081e37283d90000800003c07f3ef6bf', '6407b0e94181790501fd1e167b474872'],
}


def generate_cursor_theme(colors=None, out_dir=None, theme_name=THEME_NAME):
    """Gera o tema Xcursor completo de forma atômica na pasta de ícones do usuário."""
    palette = dict(DEFAULT_COLORS)
    if colors:
        for key in palette:
            val = colors.get(key)
            if isinstance(val, str) and len(val) == 7 and val.startswith('#'):
                palette[key] = val

    if out_dir is None:
        data_home = Path(os.environ.get('XDG_DATA_HOME') or Path.home() / '.local/share')
        out_dir = data_home / 'icons' / theme_name
    out_dir = Path(out_dir)
    out_dir.parent.mkdir(parents=True, exist_ok=True)

    cairo_mod, rsvg_mod = _load_renderer()
    svgs = build_svgs(palette)

    staging = Path(tempfile.mkdtemp(prefix='.matugen-cursor-', dir=out_dir.parent))
    try:
        cursors_dir = staging / 'cursors'
        cursors_dir.mkdir(parents=True, exist_ok=True)
        for name, ((hx, hy), frames) in svgs.items():
            entries = []
            delay = 50 if len(frames) > 1 else 0
            for sz in SIZES:
                xhot = max(0, min(sz - 1, round(hx * sz / VIEWBOX)))
                yhot = max(0, min(sz - 1, round(hy * sz / VIEWBOX)))
                for svg in frames:
                    px = render_svg_to_argb(svg, sz, cairo_mod, rsvg_mod)
                    entries.append((sz, xhot, yhot, delay, px))
            write_xcur(cursors_dir / name, entries)
            for alias in ALIASES.get(name, []):
                link = cursors_dir / alias
                if not link.exists() and not link.is_symlink():
                    link.symlink_to(name)

        (staging / 'index.theme').write_text(
            f'[Icon Theme]\nName={theme_name}\n'
            f'Comment=Dynamic Matugen Cursor ({palette["primary"]})\n'
            'Inherits=hicolor\n'
        )
        (staging / 'cursor.theme').write_text(
            f'[Icon Theme]\nName={theme_name}\nInherits={theme_name}\n'
        )

        backup = None
        if out_dir.exists() or out_dir.is_symlink():
            backup = Path(tempfile.mkdtemp(prefix='.matugen-cursor-old-', dir=out_dir.parent))
            old_target = backup / 'old'
            os.replace(out_dir, old_target)
        try:
            os.replace(staging, out_dir)
        except Exception:
            if backup is not None and (backup / 'old').exists():
                os.replace(backup / 'old', out_dir)
            raise
        finally:
            if backup is not None and backup.exists():
                shutil.rmtree(backup, ignore_errors=True)
    except Exception:
        if staging.exists():
            shutil.rmtree(staging, ignore_errors=True)
        raise
    return out_dir


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, help='Diretório de saída do tema de cursor')
    parser.add_argument('--name', default=THEME_NAME, help='Nome do tema de cursor')
    args = parser.parse_args()
    out = generate_cursor_theme(load_palette(), out_dir=args.output, theme_name=args.name)
    print('Cursor atualizado:', out)


if __name__ == '__main__':
    main()
