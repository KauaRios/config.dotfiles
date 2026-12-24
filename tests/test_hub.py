"""Testa o Hub unificado no Rofi (`hub.py`), seletor de shader (`shader.py`) e tema `hub.rasi`."""
import importlib.util
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]


def _load(name):
    spec = importlib.util.spec_from_file_location(name, ROOT / 'hypr/scripts' / f'{name}.py')
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


hub = _load('hub')
shader = _load('shader')


class HubTests(unittest.TestCase):
    def test_hub_theme_parses(self):
        if not shutil.which('rofi'):
            self.skipTest('Instale rofi para verificar o tema.')
        theme = ROOT / 'rofi/hub.rasi'
        subprocess.run(['rofi', '-no-config', '-theme', str(theme), '-dump-theme'],
                       check=True, capture_output=True, timeout=10)

    def test_submodules_list_and_format_status(self):
        fake_wp = type('FakeWP', (), {'current_summary': staticmethod(lambda: ('anime.jpg', '#ff55aa')),
                                      'pick_and_apply_wallpaper': staticmethod(lambda: True),
                                      'pick_and_apply_color': staticmethod(lambda: True)})()
        fake_wb = type('FakeWB', (), {'current_template': staticmethod(lambda: 'sora'),
                                      'pick_and_apply': staticmethod(lambda: True)})()
        fake_sh = type('FakeSH', (), {'current_shader': staticmethod(lambda: 'beam'),
                                      'pick_and_apply': staticmethod(lambda: True)})()

        modules = hub.build_submodules(wallpaper=fake_wp, waybar=fake_wb, shader=fake_sh)
        self.assertEqual([m.id for m in modules], ['wallpaper', 'color', 'waybar', 'shader'])
        lines = hub.format_entries(modules)
        self.assertIn('[anime.jpg]', lines[0])
        self.assertIn('[#FF55AA]', lines[1])
        self.assertIn('[sora]', lines[2])
        self.assertIn('[beam]', lines[3])

    def test_escape_in_submodule_returns_to_hub_and_apply_closes(self):
        calls = []
        submodules = (
            hub.Submodule('waybar', 'Modelo da Waybar', lambda: 'sora', lambda: (calls.append('wb'), False)[1]),
            hub.Submodule('shader', 'Shader do Kitty', lambda: 'raio', lambda: (calls.append('sh'), True)[1]),
        )
        # 1a escolha: waybar -> retorna False (Esc no submenu, volta ao Hub)
        # 2a escolha: shader -> retorna True (aplicado, fecha direto)
        with patch.object(hub, 'choose_submodule', side_effect=[submodules[0], submodules[1]]):
            applied = hub.run_hub(submodules)
        self.assertTrue(applied)
        self.assertEqual(calls, ['wb', 'sh'])

    def test_escape_in_hub_exits_cleanly(self):
        submodules = (hub.Submodule('shader', 'Shader', lambda: 'raio', lambda: True),)
        with patch.object(hub, 'choose_submodule', return_value=None):
            self.assertFalse(hub.run_hub(submodules))

    def test_direct_module_dispatch(self):
        submodules = (
            hub.Submodule('wallpaper', 'Wallpaper', lambda: 'x', lambda: False),
            hub.Submodule('shader', 'Shader', lambda: 'beam', lambda: True),
        )
        self.assertTrue(hub.run_hub(submodules, selected_module='shader'))
        with self.assertRaises(ValueError):
            hub.run_hub(submodules, selected_module='invalido')

    def test_shader_apply_and_read_roundtrip(self):
        with tempfile.TemporaryDirectory() as d:
            cfg = Path(d)
            with patch.object(shader, 'CONFIG', cfg):
                self.assertEqual(shader.current_shader(), 'raio')
                for name in ('beam', 'blur', 'cometa', 'off', 'raio'):
                    shader.apply_shader(name, reload_kitty=False)
                    self.assertEqual(shader.current_shader(), name)
                    self.assertTrue((cfg / 'kitty/shader.conf').is_file())
                with self.assertRaises(ValueError):
                    shader.apply_shader('inexistente', reload_kitty=False)

    def test_shader_rofi_cancel_and_selection(self):
        with tempfile.TemporaryDirectory() as d:
            cfg = Path(d)
            with patch.object(shader, 'CONFIG', cfg):
                with patch.object(shader.sp, 'run', return_value=subprocess.CompletedProcess([], 1, '', '')):
                    self.assertFalse(shader.pick_and_apply())
                with patch.object(shader.sp, 'run', side_effect=[
                    subprocess.CompletedProcess([], 0, '1\n', ''),
                    subprocess.CompletedProcess([], 1, '', ''),  # kitty não está aberto
                ]):
                    self.assertTrue(shader.pick_and_apply())
                self.assertEqual(shader.current_shader(), 'beam')
