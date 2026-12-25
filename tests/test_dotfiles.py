"""Testes locais: nenhum pacote é instalado e a .config real não é utilizada."""
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
FOLDERS = ('hypr', 'waybar', 'rofi', 'wofi', 'mako', 'wallpapers', 'qt6ct', 'kitty', 'fastfetch', 'tmux')
CORE_FOLDERS = ('kitty', 'fastfetch', 'tmux', 'wallpapers')
DESKTOP_ONLY_FOLDERS = ('hypr', 'waybar', 'rofi', 'wofi', 'mako', 'qt6ct')


class ConfigTests(unittest.TestCase):
    def test_waybar_css_parses(self):
        try:
            import gi
            gi.require_version('Gtk', '3.0')
            from gi.repository import Gtk
        except (ImportError, ValueError):
            self.skipTest('Instale PyGObject e GTK 3 para verificar o CSS da Waybar.')
        Gtk.CssProvider().load_from_path(str(ROOT / 'waybar/style.css'))

    def test_empty_xdg_config_uses_home(self):
        lua = shutil.which('lua')
        if not lua:
            self.skipTest('Instale lua para verificar os caminhos.')
        harness = '''
require = function() end
io.open = function(path)
    assert(path == os.getenv("HOME") .. "/.config/hypr/local.lua", path)
end
dofile(arg[1])
assert(package.path:find(os.getenv("HOME") .. "/.config/hypr/?.lua;", 1, true) == 1)
'''
        subprocess.run([lua, '-', str(ROOT / 'hypr/hyprland.lua')],
                       input=harness, text=True, capture_output=True, check=True,
                       env=dict(os.environ, HOME='/tmp/dotfiles-test-home', XDG_CONFIG_HOME=''),
                       timeout=10)

    def test_autostart_waits_for_hyprland_start(self):
        lua = shutil.which('lua')
        if not lua:
            self.skipTest('Instale lua para verificar o evento de inicialização.')
        harness = '''
local callback
local commands = {}
hl = {
    on = function(event, fn)
        assert(event == "hyprland.start")
        callback = fn
    end,
    exec_cmd = function(command) table.insert(commands, command) end,
}
dofile(arg[1])
assert(#commands == 0, "Aplicativos iniciados antes do evento")
assert(callback, "Evento de inicialização ausente")
callback()
local bar, wallpaper = false, false
for _, command in ipairs(commands) do
    bar = bar or command == "waybar"
    wallpaper = wallpaper or command:find("wallpaper.py", 1, true) ~= nil
    if command:match("^pgrep ") then print(command) end
end
assert(bar and wallpaper, "Barra ou wallpaper ausente")
'''
        result = subprocess.run([lua, '-', str(ROOT / 'hypr/lua/autostart.lua')],
                                input=harness, text=True, capture_output=True, check=True, timeout=10)
        self.assertTrue(result.stdout.strip(), 'Verificação do mako ausente')
        # Simula um usuário diferente: não depende de UID exportado pelo shell.
        shell = '''
id() { printf '12345\\n'; }
pgrep() { [ "$1" = -u ] && [ "$2" = 12345 ] && [ "$3" = -x ] && [ "$4" = mako ]; }
mako() { exit 99; }
'''
        subprocess.run(['/bin/sh', '-c', shell + result.stdout],
                       check=True, capture_output=True, timeout=10)

    def test_rofi_theme_parses(self):
        if not shutil.which('rofi'):
            self.skipTest('Instale rofi para verificar o tema.')
        with tempfile.TemporaryDirectory() as folder:
            cfg = Path(folder) / 'config'
            rofi_dir = cfg / 'rofi'
            rofi_dir.mkdir(parents=True)
            for src in (ROOT / 'rofi').iterdir():
                if src.is_file():
                    shutil.copy2(src, rofi_dir / src.name)
            (rofi_dir / 'header-image.rasi').write_text('/* teste */\n')
            env = {**os.environ, 'HOME': folder, 'XDG_CONFIG_HOME': str(cfg)}
            subprocess.run(['rofi', '-dump-theme', '-config', str(rofi_dir / 'config.rasi')],
                           env=env, check=True, capture_output=True, timeout=10)

    def test_starship_config_parses(self):
        if not shutil.which('starship'):
            self.skipTest('Instale starship para verificar a configuração.')
        env = {**os.environ, 'STARSHIP_CONFIG': str(ROOT / 'starship/starship.toml')}
        result = subprocess.run(['starship', 'print-config'], env=env,
                                capture_output=True, text=True, timeout=10)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertNotIn('[WARN]', result.stderr)

    def test_kitty_config_parses(self):
        if not shutil.which('kitty'):
            self.skipTest('Instale kitty para verificar a configuração.')
        with tempfile.TemporaryDirectory() as folder:
            cfg = Path(folder) / 'kitty'
            cfg.mkdir()
            shutil.copy2(ROOT / 'kitty/kitty.conf', cfg / 'kitty.conf')
            shutil.copy2(ROOT / 'kitty/colors.conf', cfg / 'colors.conf')
            (cfg / 'shader.conf').write_text('cursor_trail 0\n')
            script = (
                f'from kitty.config import load_config; '
                f'opts = load_config({str(cfg / "kitty.conf")!r}); '
                'assert opts.custom_shaders == (), opts.custom_shaders; '
                'assert opts.cursor_trail == 0'
            )
            subprocess.run(['kitty', '+runpy', script], check=True, capture_output=True, text=True, timeout=10)

    def test_tmux_copy_script_syntax(self):
        subprocess.run(['sh', '-n', str(ROOT / 'tmux/copy.sh')], check=True, capture_output=True)

    def test_bash_syntax(self):
        for script in ROOT.rglob('*.sh'):
            if '.git' not in script.parts:
                with self.subTest(script=script.relative_to(ROOT)):
                    subprocess.run(['bash', '-n', str(script)], check=True, capture_output=True)

    def test_fish_syntax(self):
        fish = shutil.which('fish')
        if not fish:
            self.skipTest('Instale fish para verificar a sintaxe Fish.')
        subprocess.run([fish, '-n', str(ROOT / 'fish/config.fish')], check=True, capture_output=True)

    def test_lazygit_config_parses(self):
        try:
            import yaml
        except ImportError:
            self.skipTest('Instale PyYAML para verificar a configuração do Lazygit.')
        data = yaml.safe_load((ROOT / 'lazygit/config.yml').read_text())
        self.assertIsInstance(data, dict)
        for cmd in data.get('customCommands', []):
            self.assertIsInstance(cmd, dict)
            for field in ('key', 'context', 'command'):
                self.assertIn(field, cmd)
            for prompt in cmd.get('prompts', []):
                self.assertIsInstance(prompt, dict)
                self.assertIn('type', prompt)
                self.assertIn('key', prompt)

    def test_tmux_config_parses(self):
        tmux = shutil.which('tmux')
        if not tmux:
            self.skipTest('Instale tmux para verificar a configuração do tmux.')
        with tempfile.TemporaryDirectory(prefix='tmux-test-') as temp:
            socket = Path(temp) / 'socket'
            try:
                result = subprocess.run(
                    [tmux, '-S', str(socket), '-f', str(ROOT / 'tmux/tmux.conf'),
                     'new-session', '-d', ';',
                     'source-file', str(ROOT / 'tmux/colors.conf'), ';',
                     'kill-server'],
                    capture_output=True, text=True, timeout=10,
                )
            finally:
                subprocess.run([tmux, '-S', str(socket), 'kill-server'],
                               capture_output=True, timeout=5)
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            self.assertEqual(result.stderr.strip(), '')

    def test_waybar_modules_have_configuration(self):
        config = json.loads((ROOT / 'waybar/config').read_text())
        for side in ('left', 'center', 'right'):
            for module in config[f'modules-{side}']:
                self.assertIn(module, config)

    def test_lua_module_references_exist(self):
        for script in (ROOT / 'hypr').rglob('*.lua'):
            for name in re.findall(r'require\("(lua\.[^"]+)"\)', script.read_text()):
                self.assertTrue((ROOT / 'hypr' / (name.replace('.', '/') + '.lua')).is_file(), name)

    def test_lua_syntax(self):
        compiler = next((shutil.which(name) for name in ('luac', 'luac5.4', 'luac5.5')
                         if shutil.which(name)), None)
        if not compiler:
            self.skipTest('Instale lua (luac) para verificar a sintaxe Lua.')
        for script in (ROOT / 'hypr').rglob('*.lua'):
            with self.subTest(script=script.relative_to(ROOT)):
                subprocess.run([compiler, '-p', str(script)], check=True, capture_output=True)


class HyprlandSessionTests(unittest.TestCase):
    def test_configerrors(self):
        if not os.environ.get('HYPRLAND_INSTANCE_SIGNATURE') or not shutil.which('hyprctl'):
            self.skipTest('Sessão Hyprland ou hyprctl indisponível.')
        result = subprocess.run(['hyprctl', 'configerrors'], capture_output=True, text=True, timeout=10)
        if result.returncode:
            self.skipTest('Não foi possível acessar a sessão Hyprland: ' +
                          (result.stderr.strip() or result.stdout.strip() or 'erro desconhecido'))
        self.assertIn(result.stdout.strip().lower(), ('ok', ''), result.stdout)


@unittest.skipIf(os.geteuid() == 0, 'Execute sem sudo: o instalador rejeita root.')
class InstallTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix='dotfiles test ')
        self.addCleanup(self.temp.cleanup)
        self.base = Path(self.temp.name)
        self.config = self.base / 'home/.config'
        self.config.mkdir(parents=True)
        # Copiar permite testar nome/caminho arbitrário e mover a origem sem tocar no repo.
        self.repo = self.base / 'projects/config.dotfiles'
        self.repo.mkdir(parents=True)
        shutil.copy2(ROOT / 'install.sh', self.repo / 'install.sh')
        for folder in FOLDERS:
            (self.repo / folder).mkdir()
        (self.repo / 'icons/Kitty').mkdir(parents=True)
        (self.repo / 'starship').mkdir()
        (self.repo / 'starship/starship.toml').write_text('palette = "wallpaper"\n')
        (self.repo / 'fish').mkdir()
        (self.repo / 'fish/config.fish').write_text('fish_add_path "$HOME/.local/bin"\n')
        (self.repo / 'lazygit').mkdir()
        (self.repo / 'lazygit/config.yml').write_text('customCommands: []\n')
        self.data = self.base / 'home/.local/share'
        self.env = dict(os.environ, HOME=str(self.config.parent),
                        XDG_CONFIG_HOME=str(self.config),
                        XDG_DATA_HOME=str(self.data))

    def install(self, *args, ok=True):
        result = subprocess.run(['bash', str(self.repo / 'install.sh'), *args],
                                env=self.env, capture_output=True, text=True, timeout=10)
        self.assertEqual(result.returncode == 0, ok, result.stdout + result.stderr)
        return result

    def test_links_and_kde_preserved(self):
        kde = self.config / 'kdeglobals'
        kde.write_bytes(b'[General]\nColorScheme=BreezeDark\n')
        self.install()
        self.assertEqual(kde.read_bytes(), b'[General]\nColorScheme=BreezeDark\n')
        self.assertFalse(self.config.is_symlink())
        for folder in FOLDERS:
            self.assertTrue((self.config / folder).is_symlink())
            self.assertEqual((self.config / folder).resolve(), self.repo / folder)
        self.assertTrue((self.data / 'icons/Kitty').is_symlink())
        self.assertEqual((self.data / 'icons/Kitty').resolve(), self.repo / 'icons/Kitty')
        self.assertTrue((self.config / 'starship.toml').is_symlink())
        self.assertEqual((self.config / 'starship.toml').resolve(), self.repo / 'starship/starship.toml')
        self.assertTrue((self.config / 'fish/config.fish').is_symlink())
        self.assertEqual((self.config / 'fish/config.fish').resolve(), self.repo / 'fish/config.fish')
        self.assertFalse((self.config / 'fish').is_symlink())
        self.assertTrue((self.config / 'lazygit/config.yml').is_symlink())
        self.assertEqual((self.config / 'lazygit/config.yml').resolve(), self.repo / 'lazygit/config.yml')
        self.assertFalse((self.config / 'lazygit').is_symlink())
        self.assertTrue((self.repo / 'rofi/header-image.rasi').is_file())
        self.assertTrue((self.repo / 'kitty/shader.conf').is_file())

    def test_existing_config_backed_up(self):
        (self.config / 'hypr').mkdir()
        (self.config / 'hypr/old.conf').write_text('keep me')
        (self.config / 'fish').mkdir()
        (self.config / 'fish/config.fish').write_text('old fish')
        (self.config / 'fish/fish_variables').write_text('keep vars')
        (self.config / 'lazygit').mkdir()
        (self.config / 'lazygit/config.yml').write_text('old lazygit')
        (self.config / 'lazygit/state.yml').write_text('keep state')
        self.install()
        backups = list(self.config.glob('dot-backup.*'))
        self.assertEqual(len(backups), 1)
        self.assertEqual((backups[0] / 'hypr/old.conf').read_text(), 'keep me')
        self.assertEqual((backups[0] / 'fish/config.fish').read_text(), 'old fish')
        self.assertEqual((self.config / 'fish/fish_variables').read_text(), 'keep vars')
        self.assertEqual((backups[0] / 'lazygit/config.yml').read_text(), 'old lazygit')
        self.assertEqual((self.config / 'lazygit/state.yml').read_text(), 'keep state')

    def test_second_install_keeps_same_links_without_backup(self):
        self.install()
        before = {f: (self.config / f).lstat().st_ino for f in FOLDERS}
        before_lg = (self.config / 'lazygit/config.yml').lstat().st_ino
        self.install()
        self.assertEqual(before, {f: (self.config / f).lstat().st_ino for f in FOLDERS})
        self.assertEqual(before_lg, (self.config / 'lazygit/config.yml').lstat().st_ino)
        self.assertEqual(list(self.config.glob('dot-backup.*')), [])

    def test_dry_run_does_not_change_existing_config(self):
        (self.config / 'hypr').mkdir()
        (self.config / 'hypr/old.conf').write_text('keep')
        self.install('--dry-run')
        self.assertFalse((self.config / 'hypr').is_symlink())
        self.assertEqual((self.config / 'hypr/old.conf').read_text(), 'keep')
        self.assertEqual(sorted(x.name for x in self.config.iterdir()), ['hypr'])
        self.assertFalse((self.repo / 'rofi/header-image.rasi').exists())
        self.assertFalse((self.repo / 'kitty/shader.conf').exists())

    def test_dry_run_does_not_create_config(self):
        self.config.rmdir()
        self.install('--dry-run')
        self.assertFalse(self.config.exists())

    def test_broken_symlink_is_backed_up(self):
        missing = self.base / 'missing'
        (self.config / 'hypr').symlink_to(missing)
        self.install()
        backup = next(self.config.glob('dot-backup.*/hypr'))
        self.assertTrue(backup.is_symlink())
        self.assertEqual(backup.readlink(), missing)
        self.assertEqual((self.config / 'hypr').resolve(), self.repo / 'hypr')

    def test_moving_repo_then_reinstall_updates_links(self):
        self.install()
        moved = self.base / 'renamed dots'
        self.repo.rename(moved)
        self.repo = moved
        self.install()
        for folder in FOLDERS:
            self.assertEqual((self.config / folder).resolve(), moved / folder)
        self.assertEqual((self.config / 'lazygit/config.yml').resolve(), moved / 'lazygit/config.yml')

    def test_invalid_argument_does_not_write(self):
        self.install('--invalid', ok=False)
        self.assertEqual(list(self.config.iterdir()), [])

    def test_extra_arguments_do_not_write(self):
        for args in (('--dry-run', '--invalid'), ('', '--invalid'), ('',)):
            with self.subTest(args=args):
                self.install(*args, ok=False)
                self.assertEqual(list(self.config.iterdir()), [])

    def test_relative_config_is_rejected(self):
        self.env['XDG_CONFIG_HOME'] = 'relative'
        self.install(ok=False)
        self.assertEqual(list(self.config.iterdir()), [])

    def test_repo_inside_destination_is_rejected(self):
        self.env['XDG_CONFIG_HOME'] = str(self.repo.parent)
        self.install(ok=False)
        self.assertTrue((self.repo / 'hypr').is_dir())
        self.assertFalse((self.repo / 'hypr').is_symlink())

    def test_missing_source_stops_before_writing(self):
        (self.repo / 'rofi').rmdir()
        self.install(ok=False)
        self.assertEqual(list(self.config.iterdir()), [])


@unittest.skipIf(os.geteuid() == 0, 'Execute sem sudo: o instalador rejeita root.')
class InstallCoreTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix='dotfiles core test ')
        self.addCleanup(self.temp.cleanup)
        self.base = Path(self.temp.name)
        self.config = self.base / 'home/.config'
        self.config.mkdir(parents=True)
        self.data = self.base / 'home/.local/share'
        self.repo = self.base / 'projects/config.dotfiles'
        self.repo.mkdir(parents=True)
        shutil.copy2(ROOT / 'install-core.sh', self.repo / 'install-core.sh')
        shutil.copy2(ROOT / 'install-extra.sh', self.repo / 'install-extra.sh')
        for folder in FOLDERS:
            (self.repo / folder).mkdir()
        (self.repo / 'icons/Kitty').mkdir(parents=True)
        (self.repo / 'starship').mkdir()
        (self.repo / 'starship/starship.toml').write_text('palette = "wallpaper"\n')
        (self.repo / 'fish').mkdir()
        (self.repo / 'fish/config.fish').write_text('fish_add_path "$HOME/.local/bin"\n')
        (self.repo / 'lazygit').mkdir()
        (self.repo / 'lazygit/config.yml').write_text('customCommands: []\n')
        self.env = dict(os.environ, HOME=str(self.config.parent),
                        XDG_CONFIG_HOME=str(self.config),
                        XDG_DATA_HOME=str(self.data))

    def install_core(self, *args, ok=True):
        result = subprocess.run(['bash', str(self.repo / 'install-core.sh'), *args],
                                env=self.env, capture_output=True, text=True, timeout=10)
        self.assertEqual(result.returncode == 0, ok, result.stdout + result.stderr)
        return result

    def test_links_only_links_core_and_skips_hyprland_and_icons(self):
        kde = self.config / 'kdeglobals'
        kde.write_bytes(b'[General]\nColorScheme=BreezeDark\n')
        result = self.install_core('--links-only')
        self.assertEqual(kde.read_bytes(), b'[General]\nColorScheme=BreezeDark\n')
        for folder in CORE_FOLDERS:
            self.assertTrue((self.config / folder).is_symlink(), folder)
            self.assertEqual((self.config / folder).resolve(), self.repo / folder)
        for folder in DESKTOP_ONLY_FOLDERS:
            self.assertFalse((self.config / folder).exists(), folder)
            self.assertFalse((self.config / folder).is_symlink(), folder)
        self.assertFalse((self.data / 'icons/Kitty').exists())
        self.assertTrue((self.config / 'starship.toml').is_symlink())
        self.assertEqual((self.config / 'starship.toml').resolve(), self.repo / 'starship/starship.toml')
        self.assertTrue((self.config / 'fish/config.fish').is_symlink())
        self.assertEqual((self.config / 'fish/config.fish').resolve(), self.repo / 'fish/config.fish')
        self.assertFalse((self.config / 'fish').is_symlink())
        self.assertTrue((self.config / 'lazygit/config.yml').is_symlink())
        self.assertEqual((self.config / 'lazygit/config.yml').resolve(), self.repo / 'lazygit/config.yml')
        self.assertFalse((self.config / 'lazygit').is_symlink())
        self.assertFalse((self.repo / 'rofi/header-image.rasi').exists())
        self.assertTrue((self.repo / 'kitty/shader.conf').is_file())
        self.assertIn(str(self.config / 'wallpapers'), result.stdout)
        self.assertIn('manualmente', result.stdout)
        self.assertIn('config.nvim', result.stdout)

    def test_links_only_omits_nvim_note_when_nvim_exists(self):
        (self.config / 'nvim').mkdir()
        result = self.install_core('--links-only')
        self.assertNotIn('config.nvim', result.stdout)

    def test_links_only_works_without_desktop_folders_in_repo(self):
        for folder in DESKTOP_ONLY_FOLDERS:
            (self.repo / folder).rmdir()
        self.install_core('--links-only')
        for folder in CORE_FOLDERS:
            self.assertTrue((self.config / folder).is_symlink())

    def test_links_only_works_without_wallpapers_in_repo(self):
        for folder in (*DESKTOP_ONLY_FOLDERS, 'wallpapers'):
            (self.repo / folder).rmdir()
        result = self.install_core('--links-only')
        for folder in ('kitty', 'fastfetch', 'tmux'):
            self.assertTrue((self.config / folder).is_symlink(), folder)
        self.assertFalse((self.config / 'wallpapers').exists())
        self.assertFalse((self.config / 'wallpapers').is_symlink())
        self.assertIn('ausente neste clone', result.stdout)

    def test_links_only_backs_up_existing_and_is_idempotent(self):
        (self.config / 'kitty').mkdir()
        (self.config / 'kitty/old.conf').write_text('keep me')
        (self.config / 'fish').mkdir()
        (self.config / 'fish/config.fish').write_text('old fish')
        (self.config / 'fish/fish_variables').write_text('keep vars')
        (self.config / 'lazygit').mkdir()
        (self.config / 'lazygit/config.yml').write_text('old lazygit')
        (self.config / 'lazygit/state.yml').write_text('keep state')
        self.install_core('--links-only')
        backups = list(self.config.glob('dot-backup.*'))
        self.assertEqual(len(backups), 1)
        self.assertEqual((backups[0] / 'kitty/old.conf').read_text(), 'keep me')
        self.assertEqual((backups[0] / 'fish/config.fish').read_text(), 'old fish')
        self.assertEqual((self.config / 'fish/fish_variables').read_text(), 'keep vars')
        self.assertEqual((backups[0] / 'lazygit/config.yml').read_text(), 'old lazygit')
        self.assertEqual((self.config / 'lazygit/state.yml').read_text(), 'keep state')

        before = {f: (self.config / f).lstat().st_ino for f in CORE_FOLDERS}
        self.install_core('--links-only')
        self.assertEqual(before, {f: (self.config / f).lstat().st_ino for f in CORE_FOLDERS})
        self.assertEqual(len(list(self.config.glob('dot-backup.*'))), 1)

    def test_dry_run_full_plan_does_not_write(self):
        (self.config / 'kitty').mkdir()
        (self.config / 'kitty/old.conf').write_text('keep')
        result = self.install_core('--dry-run')
        self.assertIn('Instalação Core (sem Hyprland)', result.stdout)
        self.assertIn('install-extra.sh', result.stdout)
        self.assertIn('wallpapers', result.stdout)
        self.assertFalse((self.config / 'kitty').is_symlink())
        self.assertEqual((self.config / 'kitty/old.conf').read_text(), 'keep')
        self.assertEqual(sorted(x.name for x in self.config.iterdir()), ['kitty'])

    def test_help_and_flag_validation(self):
        help_res = self.install_core('--help')
        self.assertIn('--links-only', help_res.stdout)
        self.assertEqual(list(self.config.iterdir()), [])
        for bad_args in (('--invalid',), ('--dry-run', '--dry-run'), ('--links-only', '--links-only'), ('--yes', '-y')):
            with self.subTest(args=bad_args):
                self.install_core(*bad_args, ok=False)
                self.assertEqual(list(self.config.iterdir()), [])

    def test_path_and_source_guards(self):
        self.env['XDG_CONFIG_HOME'] = 'relative'
        self.install_core('--links-only', ok=False)

        self.env['XDG_CONFIG_HOME'] = str(self.repo.parent)
        self.install_core('--links-only', ok=False)

        self.env['XDG_CONFIG_HOME'] = str(self.config)
        (self.repo / 'install-extra.sh').unlink()
        self.install_core('--dry-run', ok=False)
        self.install_core('--links-only')

        shutil.rmtree(self.repo / 'kitty')
        self.install_core('--links-only', ok=False)

    def test_core_and_extra_package_lists_include_essentials(self):
        core_text = (ROOT / 'install-core.sh').read_text(encoding='utf-8')
        extra_text = (ROOT / 'install-extra.sh').read_text(encoding='utf-8')
        self.assertIn('wl-clipboard', core_text)
        for pkg in ('ripgrep', 'fd', 'fd-find', 'gdb', 'rclone', 'unzip', 'otf-monaspace'):
            self.assertIn(pkg, extra_text)

    def test_full_core_yes_links_before_extra_and_handles_chsh_failure(self):
        """Com --yes, cria os links antes de install-extra.sh, propaga confirmações e tolera falha do chsh."""
        bin_dir = self.base / 'bin'
        bin_dir.mkdir()
        log_file = self.base / 'calls.log'
        (self.repo / 'install-extra.sh').write_text(
            '#!/usr/bin/env bash\n'
            'set -euo pipefail\n'
            'test -L "$XDG_CONFIG_HOME/kitty"\n'
            'echo "extra:$*" >> "$TEST_LOG"\n'
        )
        (self.repo / 'install-extra.sh').chmod(0o755)
        fake_sudo = bin_dir / 'sudo'
        fake_sudo.write_text(
            '#!/usr/bin/env bash\n'
            'echo "sudo:$*" >> "$TEST_LOG"\n'
            'if [[ $1 = chsh ]]; then exit 1; fi\n'
            'exit 0\n'
        )
        fake_sudo.chmod(0o755)
        for cmd in ('pacman', 'dnf', 'fish', 'slangc'):
            p = bin_dir / cmd
            p.write_text('#!/bin/sh\nexit 0\n')
            p.chmod(0o755)
        (bin_dir / 'grep').write_text('#!/bin/sh\nexit 0\n')
        (bin_dir / 'grep').chmod(0o755)
        (bin_dir / 'getent').write_text('#!/bin/sh\necho "user:x:1000:1000::/home/user:/bin/bash"\n')
        (bin_dir / 'getent').chmod(0o755)
        if not Path('/etc/os-release').is_file():
            self.skipTest('/etc/os-release ausente')
        os_text = Path('/etc/os-release').read_text()
        if not any(tag in f' {os_text} ' for tag in ('arch', 'endeavouros', 'manjaro', 'garuda', 'fedora')):
            self.skipTest('Teste de fluxo completo requer /etc/os-release Arch ou Fedora')
        env = {**self.env, 'PATH': f'{bin_dir}:{os.environ["PATH"]}', 'TEST_LOG': str(log_file)}
        result = subprocess.run(['bash', str(self.repo / 'install-core.sh'), '--yes'],
                                env=env, capture_output=True, text=True, timeout=10)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        for folder in CORE_FOLDERS:
            self.assertTrue((self.config / folder).is_symlink(), folder)
        self.assertTrue((self.repo / 'kitty/shader.conf').is_file())
        logged = log_file.read_text()
        self.assertIn('extra:--yes', logged)
        self.assertTrue('--noconfirm' in logged or '-y' in logged)
        self.assertIn('sudo:chsh -s ', logged)
        self.assertIn('Aviso: não foi possível definir Fish automaticamente', result.stderr)


class ScreenshotTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix='screenshot test ')
        self.addCleanup(self.temp.cleanup)
        self.base = Path(self.temp.name)
        self.clipboard = self.base / 'clipboard'
        self.clipboard.write_text('previous')
        self.bin = self.base / 'bin'
        self.bin.mkdir()
        self.captures = self.base / 'captures'
        self.captures.mkdir()
        # Doubles substituem as três ferramentas: não capturam tela nem acessam clipboard.
        commands = {
            'slurp': '[[ $TEST_MODE != cancel ]] || exit 1\n[[ $TEST_MODE != empty ]] || exit 0\necho "0,0 100x100"',
            'grim': '[[ $TEST_MODE != fail ]] || exit 1\n[[ $1 = -g && $2 = "0,0 100x100" ]]\nprintf PNG > "$3"',
            'wl-copy': '[[ $TEST_MODE != copy-fail ]] || exit 1\n[[ $1 = --type && $2 = image/png ]]\ncat > "$TEST_CLIPBOARD"',
        }
        for name, body in commands.items():
            script = self.bin / name
            script.write_text('#!/bin/bash\nset -eu\n' + body + '\n')
            script.chmod(0o755)

    def capture(self, mode):
        env = dict(os.environ, PATH=str(self.bin) + ':' + os.environ['PATH'],
                   TMPDIR=str(self.captures), TEST_MODE=mode, TEST_CLIPBOARD=str(self.clipboard))
        return subprocess.run(['bash', str(ROOT / 'hypr/scripts/screenshot.sh')],
                              env=env, capture_output=True, timeout=10)

    def test_cancellation_preserves_clipboard(self):
        self.assertEqual(self.capture('cancel').returncode, 0)
        self.assertEqual(self.clipboard.read_text(), 'previous')
        self.assertEqual(list(self.captures.iterdir()), [])

    def test_empty_selection_preserves_clipboard(self):
        self.assertEqual(self.capture('empty').returncode, 0)
        self.assertEqual(self.clipboard.read_text(), 'previous')

    def test_capture_failure_preserves_clipboard_and_cleans_file(self):
        self.assertNotEqual(self.capture('fail').returncode, 0)
        self.assertEqual(self.clipboard.read_text(), 'previous')
        self.assertEqual(list(self.captures.iterdir()), [])

    def test_success_copies_image_and_cleans_file(self):
        self.assertEqual(self.capture('success').returncode, 0)
        self.assertEqual(self.clipboard.read_text(), 'PNG')
        self.assertEqual(list(self.captures.iterdir()), [])

    def test_clipboard_failure_cleans_capture_and_reports_error(self):
        self.assertNotEqual(self.capture('copy-fail').returncode, 0)
        self.assertEqual(self.clipboard.read_text(), 'previous')
        self.assertEqual(list(self.captures.iterdir()), [])


if __name__ == '__main__':
    unittest.main()
