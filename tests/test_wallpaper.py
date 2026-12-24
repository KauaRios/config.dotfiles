import importlib.util
import json
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

spec = importlib.util.spec_from_file_location('wallpaper', Path(__file__).resolve().parents[1] / 'hypr/scripts/wallpaper.py')
w = importlib.util.module_from_spec(spec)
spec.loader.exec_module(w)

class WallpaperTests(unittest.TestCase):
    def test_cancel_does_not_select_image(self):
        with tempfile.TemporaryDirectory() as d:
            Path(d, 'girl.jpg').touch()
            with patch.object(w.sp, 'run', return_value=subprocess.CompletedProcess([], 1, '', '')):
                self.assertIsNone(w.choose(Path(d)))

    def test_selection_preserves_spaces(self):
        with tempfile.TemporaryDirectory() as d:
            image = Path(d, 'anime girl.jpg')
            image.touch()
            with patch.object(w.sp, 'run', return_value=subprocess.CompletedProcess([], 0, '0\n', '')):
                self.assertEqual(w.choose(Path(d)), image)

    def test_invalid_color_rejected(self):
        colors = dict.fromkeys(('surface', 'on_surface', 'primary', 'secondary', 'outline'), '#123456')
        colors['primary'] = 'invalid'
        with patch.object(w, 'run', return_value=subprocess.CompletedProcess([], 0, json.dumps({'colors': {'dark': colors}}), '')):
            with self.assertRaises(ValueError):
                w.palette(Path('test.jpg'))

    def test_generation_failure_prevents_apply(self):
        with tempfile.TemporaryDirectory() as d:
            image = Path(d, 'image.jpg'); image.touch()
            with patch.object(w, 'STATE', Path(d)), patch('sys.argv', ['wallpaper', '--image', str(image)]), patch.object(w, 'palette', side_effect=ValueError('failed')), patch.object(w, 'apply') as apply:
                with self.assertRaises(ValueError):
                    w.main()
                apply.assert_not_called()

    def test_restore_does_not_require_matugen(self):
        with tempfile.TemporaryDirectory() as d:
            image = Path(d, 'image.jpg'); image.touch()
            Path(d, 'selection.json').write_text(json.dumps({'image': str(image), 'colors': None}))
            with patch.object(w, 'STATE', Path(d)), patch.object(w, 'DATA', Path(d) / 'data'), \
                 patch('sys.argv', ['wallpaper', '--restore']), patch.object(w, 'palette') as palette, \
                 patch.object(w, 'apply') as apply, patch.object(w, 'update_cursor'):
                w.main()
                palette.assert_not_called()
                apply.assert_called_once_with(image, None)

    def test_real_matugen_without_terminal(self):
        import shutil
        if not shutil.which('matugen'):
            self.skipTest('Matugen não instalado')
        root = Path(__file__).resolve().parents[1]
        images = list((root / 'wallpapers').glob('*.jpg')) + list((root / 'wallpapers').glob('*.jpeg'))
        self.assertTrue(images)
        for image in images:
            with self.subTest(image=image.name):
                colors = w.palette(image)
                self.assertEqual(set(colors), {'surface', 'on_surface', 'primary', 'secondary', 'outline'})
                for color in colors.values():
                    self.assertRegex(color, r'^#[0-9a-fA-F]{6}$')

    def test_matugen_error_preserves_diagnostic(self):
        with patch.object(w, 'run', side_effect=subprocess.CalledProcessError(1, 'matugen', stderr='source color missing')):
            with self.assertRaisesRegex(RuntimeError, 'source color missing'):
                w.palette(Path('test.jpg'))

    def test_current_json_format(self):
        colors = {key: {'dark': {'color': '#123456'}} for key in ('surface', 'on_surface', 'primary', 'secondary', 'outline')}
        with patch.object(w, 'run', return_value=subprocess.CompletedProcess([], 0, json.dumps({'colors': colors}), '')):
            self.assertEqual(w.palette(Path('test.jpg'))['primary'], '#123456')

    def test_vivid_primary_preserves_deep_red_and_keeps_neutrals_subtle(self):
        """Vermelho forte continua vermelho vivo (não salmão/laranja) e cinzas não viram neon."""
        red = w.vivid_primary('#b2000e')
        r, g, b = (int(red[i:i + 2], 16) for i in (1, 3, 5))
        self.assertGreater(r, 200)
        self.assertLess(g, 60)
        self.assertLess(b, 70)
        neutral = w.vivid_primary('#262b31')
        nr, ng, nb = (int(neutral[i:i + 2], 16) for i in (1, 3, 5))
        self.assertLess(max(nr, ng, nb) - min(nr, ng, nb), 60)

    def test_gallery_sends_thumbnail_paths_and_keeps_index_selection(self):
        """Miniaturas usam caminho absoluto; nomes repetidos em subpastas continuam distintos."""
        with tempfile.TemporaryDirectory(prefix='gallery test ') as d:
            folder = Path(d)
            (folder / 'a').mkdir(); (folder / 'b').mkdir()
            first = folder / 'a/foto bonita.jpg'; second = folder / 'b/foto bonita.jpg'
            first.touch(); second.touch()
            with patch.object(w.sp, 'run', return_value=subprocess.CompletedProcess([], 0, '1\n', '')) as run:
                self.assertEqual(w.choose(folder), second.resolve())
            command = run.call_args.args[0]
            self.assertIn('-show-icons', command)
            self.assertIn('-sync', command)
            self.assertIn(str(w.CONFIG / 'rofi/wallpapers.rasi'), command)
            self.assertEqual(run.call_args.kwargs['input'],
                             'a/foto bonita.jpg\0icon\x1fthumbnail://' + str(first.resolve()) + '\n' +
                             'b/foto bonita.jpg\0icon\x1fthumbnail://' + str(second.resolve()))

    def test_gallery_ignores_control_characters_in_names(self):
        """Nomes não podem injetar outra linha ou campo no protocolo do Rofi."""
        with tempfile.TemporaryDirectory() as d:
            folder = Path(d)
            good = folder / 'safe.jpg'; good.touch()
            (folder / 'bad\x1fname.jpg').touch()
            (folder / 'bad\nname.jpg').touch()
            with patch.object(w.sp, 'run', return_value=subprocess.CompletedProcess([], 0, '0\n', '')) as run:
                self.assertEqual(w.choose(folder), good.resolve())
            self.assertEqual(run.call_args.kwargs['input'], 'safe.jpg\0icon\x1fthumbnail://' + str(good.resolve()))

    def test_gallery_theme_parses(self):
        """O Rofi real valida o tema; não abre a galeria nem comprova renderização das imagens."""
        import shutil
        if not shutil.which('rofi'):
            self.skipTest('Rofi não instalado')
        theme = Path(__file__).resolve().parents[1] / 'rofi/wallpapers.rasi'
        subprocess.run(['rofi', '-no-config', '-theme', str(theme), '-dump-theme'],
                       check=True, capture_output=True, text=True, timeout=10)

    def test_rofi_header_tracks_selected_image_without_copy(self):
        """O link acompanha a troca, inclusive nomes especiais, sem copiar imagens."""
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            first = root / 'imagem "azul".jpg'; first.write_bytes(b'first')
            second = root / 'outra imagem.jpg'; second.write_bytes(b'second')
            with patch.object(w, 'CONFIG', root / 'config'):
                w.update_rofi_wallpaper(first)
                link = w.CONFIG / 'rofi/current-wallpaper'
                self.assertTrue(link.is_symlink())
                self.assertEqual(link.resolve(), first)
                w.update_rofi_wallpaper(second)
                self.assertEqual(link.resolve(), second)
                self.assertEqual(first.read_bytes(), b'first')
                header = (w.CONFIG / 'rofi/header-image.rasi').read_text()
                self.assertIn(json.dumps(str(link), ensure_ascii=False), header)
                self.assertFalse(list(link.parent.glob('.wallpaper-*')))

    def test_apply_updates_header_even_without_new_palette(self):
        """Restauração sem Matugen também atualiza o cabeçalho do launcher."""
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            image = root / 'wallpaper.jpg'; image.touch()
            with patch.object(w, 'CONFIG', root / 'config'), patch.object(w, 'STATE', root / 'state'), \
                 patch.object(w.sp, 'run', return_value=subprocess.CompletedProcess([], 0, '', '')), \
                 patch.object(w.sp, 'Popen') as spawn:
                spawn.return_value.wait.side_effect = subprocess.TimeoutExpired('swaybg', 0.4)
                w.apply(image, None)
                self.assertEqual((w.CONFIG / 'rofi/current-wallpaper').resolve(), image)
                self.assertEqual(json.loads((w.STATE / 'selection.json').read_text())['image'], str(image))

    def test_apply_colors_updates_kitty_cursor_and_pipeline(self):
        """A paleta atualiza o cursor e o pipeline de cometa do Kitty com cores saturadas válidas."""
        import shutil
        colors = {
            'surface': '#141318',
            'on_surface': '#e2e2e9',
            'primary': '#cebdfe',
            'secondary': '#cbc3dc',
            'outline': '#938f99',
        }
        with tempfile.TemporaryDirectory() as d:
            config = Path(d) / 'config'
            with patch.object(w, 'CONFIG', config):
                w.apply_colors(colors)
            kitty_colors = (config / 'kitty/colors.conf').read_text()
            self.assertIn('cursor #cebdfe', kitty_colors)
            self.assertIn('cursor_text_color #141318', kitty_colors)
            self.assertIn('cursor_trail_color #cebdfe', kitty_colors)
            pipeline = (config / 'kitty/shaders/cursor-trail-wallpaper.pipeline').read_text()
            self.assertNotIn('@', pipeline)
            self.assertIn('var float4 CORE_COLOR = float4(', pipeline)
            self.assertIn('var float4 TRAIL_COLOR = float4(', pipeline)
            self.assertIn('var float4 GLOW_COLOR = float4(', pipeline)
            self.assertIn('shaders cursor-comet', pipeline)
            lightning = (config / 'kitty/shaders/cursor-lightning-matugen.pipeline').read_text()
            self.assertNotIn('@', lightning)
            self.assertIn('var float3 BOLT_COLOR = float3(', lightning)
            self.assertIn('var float3 GLOW_COLOR = float3(', lightning)
            self.assertIn('shaders cursor-trail-lightning', lightning)
            beam = (config / 'kitty/shaders/cursor-beam-matugen.pipeline').read_text()
            self.assertNotIn('@', beam)
            self.assertIn('var float4 CORE_COLOR = float4(', beam)
            self.assertIn('var float4 TRAIL_COLOR = float4(', beam)
            self.assertIn('var float4 GLOW_COLOR = float4(', beam)
            self.assertIn('shaders cursor-beam', beam)
            # Garante que uma cor pastel (#cebdfe) ganha saturação real no rastro (canal mínimo cai bem abaixo de 0.74).
            _, vivid_rgba, glow_rgba = w.comet_palette('#cebdfe')
            vivid_channels = [float(x) for x in vivid_rgba.split(', ')[:3]]
            glow_channels = [float(x) for x in glow_rgba.split(', ')[:3]]
            self.assertLess(min(vivid_channels), 0.30)
            self.assertLess(min(glow_channels), 0.15)
            if shutil.which('kitty'):
                blur_path = Path(__file__).resolve().parents[1] / 'kitty/shaders/cursor-blur-matugen.pipeline'
                script = (
                    'from pathlib import Path\n'
                    'from kitty.shaders.slang import parse_pipeline_definition\n'
                    f'lines = Path({str(config / "kitty/shaders/cursor-trail-wallpaper.pipeline")!r}).read_text().splitlines()\n'
                    'p = parse_pipeline_definition(lines, "cursor-trail-wallpaper")\n'
                    'assert p["groups"][0]["shaders"] == ("cursor-comet",)\n'
                    f'll = Path({str(config / "kitty/shaders/cursor-lightning-matugen.pipeline")!r}).read_text().splitlines()\n'
                    'lp = parse_pipeline_definition(ll, "cursor-lightning-matugen")\n'
                    'assert lp["groups"][0]["shaders"] == ("cursor-trail-lightning",)\n'
                    f'bl = Path({str(config / "kitty/shaders/cursor-beam-matugen.pipeline")!r}).read_text().splitlines()\n'
                    'bp = parse_pipeline_definition(bl, "cursor-beam-matugen")\n'
                    'assert bp["groups"][0]["shaders"] == ("cursor-beam",)\n'
                    f'ml = Path({str(blur_path)!r}).read_text().splitlines()\n'
                    'mp = parse_pipeline_definition(ml, "cursor-blur-matugen")\n'
                    'assert mp["groups"][0]["shaders"] == ("cursor-trail-motion-blur",)\n'
                )
                subprocess.run(['kitty', '+runpy', script], check=True, capture_output=True, text=True, timeout=10)

    def test_apply_colors_updates_starship_toml_and_preserves_symlink(self):
        """A paleta gera starship.toml válido, preserva symlink e passa no Starship real."""
        import os
        import re
        import shutil
        import tomllib
        colors = {
            'surface': '#141318',
            'on_surface': '#e5e1e9',
            'primary': '#cebdfe',
            'secondary': '#cbc3dc',
            'outline': '#938f99',
        }
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            config = root / 'config'
            config.mkdir()
            target = root / 'repo/starship/starship.toml'
            target.parent.mkdir(parents=True)
            target.write_text('old\n')
            link = config / 'starship.toml'
            link.symlink_to(target)
            with patch.object(w, 'CONFIG', config):
                w.apply_colors(colors)
            self.assertTrue(link.is_symlink())
            self.assertEqual(link.resolve(), target)
            content = target.read_text()
            self.assertNotIn('@starship_', content)
            self.assertNotIn('@primary@', content)
            parsed = tomllib.loads(content)
            self.assertEqual(parsed['palette'], 'wallpaper')
            palette = parsed['palettes']['wallpaper']
            self.assertEqual(palette['color_accent'], '#cebdfe')
            self.assertEqual(palette['color_fg_dark'], '#141318')
            for name, hex_val in palette.items():
                self.assertRegex(hex_val, r'^#[0-9a-fA-F]{6}$', name)
            if shutil.which('starship'):
                env = dict(os.environ, STARSHIP_CONFIG=str(target))
                result = subprocess.run(['starship', 'print-config'], env=env,
                                        capture_output=True, text=True, timeout=10)
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertNotIn('[WARN]', result.stderr)

    def test_apply_colors_updates_tmux_colors_and_preserves_symlink(self):
        """A paleta gera tmux/colors.conf válido, preserva symlink e substitui todos os tokens."""
        colors = {
            'surface': '#141318',
            'on_surface': '#e5e1e9',
            'primary': '#cebdfe',
            'secondary': '#cbc3dc',
            'outline': '#938f99',
        }
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            config = root / 'config'
            config.mkdir()
            target_dir = root / 'repo/tmux'
            target_dir.mkdir(parents=True)
            target = target_dir / 'colors.conf'
            target.write_text('# old\n')
            link = config / 'tmux'
            link.symlink_to(target_dir)
            with patch.object(w, 'CONFIG', config):
                w.apply_colors(colors)
            self.assertTrue(link.is_symlink())
            self.assertEqual(link.resolve(), target_dir)
            content = target.read_text()
            self.assertNotIn('@primary@', content)
            self.assertNotIn('@starship_', content)
            self.assertIn('set -g @thm_primary "#cebdfe"', content)
            self.assertIn('set -g status-style "bg=default,fg=#e5e1e9"', content)

    def test_source_colors_parses_and_deduplicates_preserving_indices(self):
        """Extrai cores candidatas mantendo o índice real do Matugen."""
        output = '#5bd225\n#1eaacd\n#5bd225\ninvalid\n#2e5b4c\n'
        with patch.object(w, 'run', return_value=subprocess.CompletedProcess([], 0, output, '')):
            self.assertEqual(w.source_colors(Path('test.jpg')), [(0, '#5bd225'), (1, '#1eaacd'), (4, '#2e5b4c')])

    def test_choose_color_returns_source_index_and_handles_cancel(self):
        """O seletor gera SVGs temporários, envia ao Rofi e respeita cancelamento."""
        candidates = [(0, '#5bd225'), (2, '#d13f2a')]
        seen_svgs = []
        def fake_run(cmd, **kwargs):
            for line in kwargs['input'].splitlines():
                icon = Path(line.split('\x1f', 1)[1])
                self.assertTrue(icon.is_file())
                self.assertIn('<svg', icon.read_text())
                seen_svgs.append(icon)
            return subprocess.CompletedProcess(cmd, 0, '1\n', '')
        with patch.object(w.sp, 'run', side_effect=fake_run) as run:
            self.assertEqual(w.choose_color(candidates), 2)
        self.assertIn(str(w.CONFIG / 'rofi/accent-picker.rasi'), run.call_args.args[0])
        for svg in seen_svgs:
            self.assertFalse(svg.exists())
        with patch.object(w.sp, 'run', return_value=subprocess.CompletedProcess([], 1, '', '')):
            self.assertIsNone(w.choose_color(candidates))

    def test_pick_color_updates_palette_without_restarting_swaybg(self):
        """--pick-color atualiza a paleta do wallpaper atual sem reiniciar swaybg e cancela limpo."""
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            image = root / 'wall.jpg'; image.touch()
            state = root / 'state'; state.mkdir()
            (state / 'selection.json').write_text(json.dumps({'image': str(image), 'colors': None}))
            new_colors = {'surface': '#101010', 'on_surface': '#eeeeee', 'primary': '#d9412c', 'secondary': '#ffb4a7', 'outline': '#888888'}
            with patch.object(w, 'STATE', state), patch.object(w, 'CONFIG', root / 'config'), \
                 patch('sys.argv', ['wallpaper', '--pick-color']), \
                 patch.object(w, 'source_colors', return_value=[(0, '#5f539a'), (1, '#d13f2a')]), \
                 patch.object(w, 'choose_color', return_value=1), \
                 patch.object(w, 'palette', return_value=new_colors) as pal, \
                 patch.object(w, 'apply_colors') as apply_c, \
                 patch.object(w, 'update_cursor') as update_cur, \
                 patch.object(w, 'reload_services') as reload_s, \
                 patch.object(w.sp, 'Popen') as spawn:
                w.main()
                pal.assert_called_once_with(image, source_index=1)
                apply_c.assert_called_once_with(new_colors)
                update_cur.assert_called_once_with(new_colors)
                reload_s.assert_called_once()
                spawn.assert_not_called()
                self.assertEqual(json.loads((state / 'selection.json').read_text())['colors'], new_colors)
            with patch.object(w, 'STATE', state), patch('sys.argv', ['wallpaper', '--pick-color']), \
                 patch.object(w, 'source_colors', return_value=[(0, '#5f539a')]), \
                 patch.object(w, 'choose_color', return_value=None), \
                 patch.object(w, 'apply_palette') as apply_p:
                w.main()
                apply_p.assert_not_called()

    def test_update_cursor_generates_valid_xcursor_theme(self):
        """Gera tema Xcursor dinâmico válido fora do repo Git, com animações e aliases."""
        import struct
        try:
            import cairo  # noqa: F401
            import gi
            gi.require_version('Rsvg', '2.0')
            from gi.repository import Rsvg  # noqa: F401
        except (ImportError, ValueError):
            self.skipTest('Instale pycairo, PyGObject e librsvg para testar o gerador de cursor.')
        colors = {
            'surface': '#12131a',
            'on_surface': '#f4f4f8',
            'primary': '#363ff7',
            'secondary': '#bfc2f8',
            'outline': '#908f9f',
        }
        with tempfile.TemporaryDirectory() as d:
            data_dir = Path(d) / 'data'
            with patch.object(w, 'DATA', data_dir):
                w.update_cursor(colors)
            theme_dir = data_dir / 'icons' / w.CURSOR_THEME
            self.assertIn('#363ff7', (theme_dir / 'index.theme').read_text())
            self.assertIn(w.CURSOR_THEME, (theme_dir / 'cursor.theme').read_text())
            default_raw = (theme_dir / 'cursors/default').read_bytes()
            self.assertEqual(default_raw[:4], b'Xcur')
            hdr_size, _, ntoc = struct.unpack_from('<III', default_raw, 4)
            self.assertEqual(hdr_size, 16)
            self.assertEqual(ntoc, 3)  # 24, 32, 48
            wait_raw = (theme_dir / 'cursors/wait').read_bytes()
            self.assertEqual(wait_raw[:4], b'Xcur')
            _, _, wait_ntoc = struct.unpack_from('<III', wait_raw, 4)
            self.assertEqual(wait_ntoc, 48)  # 16 frames x 3 tamanhos
            self.assertTrue((theme_dir / 'cursors/left_ptr').is_symlink())
            self.assertEqual((theme_dir / 'cursors/left_ptr').readlink(), Path('default'))
            self.assertTrue((theme_dir / 'cursors/hand2').is_symlink())
            self.assertFalse(list((data_dir / 'icons').glob('.matugen-cursor-*')))

    def test_accent_picker_theme_parses(self):
        """O Rofi real valida o tema do seletor de cor."""
        import shutil
        if not shutil.which('rofi'):
            self.skipTest('Rofi não instalado')
        theme = Path(__file__).resolve().parents[1] / 'rofi/accent-picker.rasi'
        subprocess.run(['rofi', '-no-config', '-theme', str(theme), '-dump-theme'],
                       check=True, capture_output=True, text=True, timeout=10)
