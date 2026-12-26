"""Testes isolados do perfil i3wm (X11 + Core): não altera ~/.config real."""
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
I3_DIR = ROOT / 'i3'


class I3Tests(unittest.TestCase):
    def test_i3_config_syntax(self):
        if not shutil.which('i3'):
            self.skipTest('Instale i3-wm para validar i3/config.')
        result = subprocess.run(
            ['i3', '-C', '-c', str(I3_DIR / 'config')],
            capture_output=True, text=True, timeout=10,
        )
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_i3_scripts_bash_syntax(self):
        for rel in ('i3/install.sh', 'i3/install-deps.sh', 'i3/scripts/monitores.sh'):
            with self.subTest(script=rel):
                result = subprocess.run(
                    ['bash', '-n', str(ROOT / rel)],
                    capture_output=True, text=True, timeout=10,
                )
                self.assertEqual(result.returncode, 0, result.stderr)

    def test_i3_deps_excludes_hyprland_and_wayland_only_tools(self):
        deps_text = (I3_DIR / 'install-deps.sh').read_text(encoding='utf-8')
        for required in ('i3-wm', 'i3status', 'dmenu', 'xorg-xinput', 'feh', 'maim', 'xclip', 'arandr', 'network-manager-applet', 'kitty', 'fish', 'tmux'):
            self.assertIn(required, deps_text)
        # Garante que nenhuma dependência exclusiva do Hyprland/Wayland foi puxada nas listas de pacotes.
        code_lines = '\n'.join(
            line for line in deps_text.splitlines()
            if not line.lstrip().startswith('#')
        )
        for forbidden in ('hyprland', 'waybar', 'wl-clipboard', 'matugen', 'swaybg', 'grim', 'slurp', 'mako', 'wofi', 'cava'):
            self.assertNotIn(forbidden, code_lines)

    def test_i3_install_dry_run_and_sparse_layout(self):
        with tempfile.TemporaryDirectory(prefix='dotfiles i3 test ') as tmp:
            base = Path(tmp)
            home = base / 'home'
            config = home / '.config'
            config.mkdir(parents=True)
            repo = base / 'projects/config.dotfiles'
            repo.mkdir(parents=True)

            # Simula exatamente o sparse-checkout enxuto: só i3 + Core (sem hypr/waybar/wallpapers/icons).
            shutil.copytree(I3_DIR, repo / 'i3')
            shutil.copy2(ROOT / 'install-core.sh', repo / 'install-core.sh')
            for folder in ('kitty', 'fastfetch', 'tmux'):
                (repo / folder).mkdir()
            (repo / 'starship').mkdir()
            (repo / 'starship/starship.toml').write_text('palette = "wallpaper"\n')
            (repo / 'fish').mkdir()
            (repo / 'fish/config.fish').write_text('fish_add_path "$HOME/.local/bin"\n')
            (repo / 'lazygit').mkdir()
            (repo / 'lazygit/config.yml').write_text('customCommands: []\n')

            # Pré-popula configs antigas para validar backup e atualização de cursor GTK3.
            (config / 'i3').mkdir()
            (config / 'i3/config').write_text('# old i3 config\n')
            (config / 'gtk-3.0').mkdir()
            (config / 'gtk-3.0/settings.ini').write_text(
                '[Settings]\ngtk-theme-name=Breeze\ngtk-cursor-theme-name=breeze_cursors\n'
            )

            # Evita chamar o gsettings real do usuário no ambiente de teste.
            fake_bin = base / 'bin'
            fake_bin.mkdir()
            fake_gsettings = fake_bin / 'gsettings'
            fake_gsettings.write_text('#!/bin/sh\nexit 0\n')
            fake_gsettings.chmod(0o755)

            env = dict(
                os.environ,
                HOME=str(home),
                XDG_CONFIG_HOME=str(config),
                PATH=f'{fake_bin}:{os.environ["PATH"]}',
            )

            dry = subprocess.run(
                ['bash', str(repo / 'i3/install.sh'), '--dry-run'],
                env=env, capture_output=True, text=True, timeout=10,
            )
            self.assertEqual(dry.returncode, 0, dry.stdout + dry.stderr)
            self.assertFalse((config / 'i3/config').is_symlink())
            self.assertFalse((home / '.icons/default/index.theme').exists())

            run = subprocess.run(
                ['bash', str(repo / 'i3/install.sh')],
                env=env, capture_output=True, text=True, timeout=10,
            )
            self.assertEqual(run.returncode, 0, run.stdout + run.stderr)
            self.assertTrue((config / 'i3/config').is_symlink())
            self.assertEqual((config / 'i3/config').resolve(), repo / 'i3/config')
            self.assertTrue((config / 'i3/scripts').is_symlink())
            self.assertEqual((config / 'i3/scripts').resolve(), repo / 'i3/scripts')
            for folder in ('kitty', 'fastfetch', 'tmux'):
                self.assertTrue((config / folder).is_symlink(), folder)
            self.assertTrue((config / 'starship.toml').is_symlink())
            self.assertTrue((config / 'fish/config.fish').is_symlink())
            self.assertTrue((config / 'lazygit/config.yml').is_symlink())

            # Backup preservou o config antigo e o cursor foi unificado para Adwaita.
            backups = list(config.glob('dot-backup.*'))
            self.assertEqual(len(backups), 1)
            self.assertEqual((backups[0] / 'i3/config').read_text(), '# old i3 config\n')
            self.assertIn('Inherits=Adwaita', (home / '.icons/default/index.theme').read_text())
            gtk3_text = (config / 'gtk-3.0/settings.ini').read_text()
            self.assertIn('gtk-theme-name=Breeze', gtk3_text)
            self.assertIn('gtk-cursor-theme-name=Adwaita', gtk3_text)
            self.assertIn('gtk-cursor-theme-size=24', gtk3_text)

            # Idempotência: segunda execução não cria novo backup.
            run2 = subprocess.run(
                ['bash', str(repo / 'i3/install.sh')],
                env=env, capture_output=True, text=True, timeout=10,
            )
            self.assertEqual(run2.returncode, 0, run2.stdout + run2.stderr)
            self.assertEqual(len(list(config.glob('dot-backup.*'))), 1)


if __name__ == '__main__':
    unittest.main()
