# Dotfiles — Hyprland · Arch / Fedora

![Área de trabalho com Hyprland, Waybar e cores integradas ao wallpaper](assets/visual_desktop.png)

Configurações de **Hyprland (≥ 0.55, 100% Lua)** com escolha manual de wallpaper, paleta escura dinâmica via **Matugen**, **17 modelos de Waybar**, cursor dinâmico autoral (**`Matugen-Cursor`**), **Kitty** com shaders GPU, **Fish + Starship**, **`tmux`**, **Lazygit** e **Fastfetch Ronin** sincronizados com o tema atual.

---

## Galeria

### Central de Aparência unificada — `Super+W`

Hub no Rofi centralizando **Wallpaper**, **Cor de destaque**, **Modelo da Waybar** e **Shader do Kitty** em um único atalho. Veja [WALLPAPER.md](WALLPAPER.md) e [waybar-templetes](hypr/scripts/waybar-templetes/README.md).

![Central de aparência unificada no Rofi (Super+W)](assets/rofi_abas.png)

| Galeria de Wallpapers | Seletor de Cor de Destaque |
| :---: | :---: |
| ![Galeria de wallpapers com miniaturas](assets/rofi_wallpapers.png) | ![Seletor de cor de destaque extraída pelo Matugen](assets/rofi_cores.png) |
| **Modelos da Waybar** | **Shaders do Kitty** |
| ![Seletor de modelos da Waybar no Rofi](assets/rofi_waybars.png) | ![Seletor de shaders GPU do cursor no Kitty](assets/rofi_shaders.png) |

### Launcher de aplicativos (`Super+R`) e Cheatsheet (`Super+H`)

| Launcher Rofi (`Super+R`) | Cheatsheet interativo (`Super+H`) |
| :---: | :---: |
| ![Launcher Rofi com pesquisa, ícones e cabeçalho com o wallpaper atual](assets/launcher_apps.png) | ![Cheatsheet interativo de atalhos do Hyprland no Kitty](assets/teclas_cheatseet.png) |

### Terminal e integração Matugen (Starship, `tmux` e Neovim)

| Prompt Starship (`bracketed-segments`) | `tmux` sincronizado com o wallpaper |
| :---: | :---: |
| ![Prompt Starship em segmentos com colchetes e paleta dinâmica](assets/starship.png) | ![Sessão tmux com barra de status sincronizada ao Matugen](assets/tmux.png) |

![Neovim sincronizado com a paleta do Matugen](assets/integracao_cores_matugen.png)

https://github.com/user-attachments/assets/72c7323c-c612-428e-88da-d66feadd0eb0

---

## Instalação

Suporta **família Arch** (EndeavourOS, Arch, Manjaro, Garuda) e **Fedora tradicional** (Fedora Atomic não é suportado automaticamente). Todos os scripts devem ser executados **sem `sudo`** — a elevação é solicitada apenas quando necessário.

### Somente Core — GNOME, KDE ou outro ambiente (sem Hyprland)

Para instalar tudo de uma vez em outra interface gráfica (ex.: **GNOME**) no **Arch/EndeavourOS** ou **Fedora tradicional**, sem puxar Hyprland, Waybar, Rofi ou Mako:

#### Clone enxuto (recomendado — sem baixar Hyprland, cursores ou assets)

Se você não vai usar Hyprland nessa máquina e quer manter `~/config.dotfiles` minúsculo (sem baixar `hypr/`, `waybar/`, `icons/` nem `assets/`), clone com **partial clone + sparse-checkout**:

```bash
git clone --filter=blob:none --sparse https://github.com/KauaRios/config.dotfiles.git ~/config.dotfiles
cd ~/config.dotfiles
git sparse-checkout set kitty fastfetch tmux starship fish lazygit

# Opcional: inclua também wallpapers (~91 MB) e/ou scripts (instalador do Zen Browser no Arch)
# git sparse-checkout add wallpapers scripts
```

Depois execute o instalador do Core (funciona tanto no clone enxuto quanto no clone completo):

```bash
./install-core.sh --dry-run   # opcional: simula tudo antes de aplicar
./install-core.sh
```

O `install-core.sh` avisa previamente e executa tudo em sequência:
1. Instala as dependências essenciais do Core (`kitty`, `fish`, `tmux`, `fastfetch`, `wl-clipboard`, `procps-ng`, fontes e `git`/`python`; no Arch também `starship` e `shader-slang`).
2. Cria os symlinks do Core em `${XDG_CONFIG_HOME:-~/.config}` para `kitty`, `fastfetch`, `tmux`, `starship.toml`, `fish/config.fish` e `lazygit/config.yml` (inicializando `kitty/shader.conf` conforme a disponibilidade de `slangc`), além de `wallpapers` automaticamente caso a pasta exista no clone.
3. Executa `install-extra.sh` para instalar suas ferramentas de dev e apps pessoais (`neovim`, `clang`, `gdb`, `ripgrep`, `fd`, `gh`, `podman`, LSPs, `otf-monaspace`, `lazygit`, `obsidian`, `bitwarden`, etc.) e define o Fish como shell padrão.
4. Quando `wallpapers/` está presente, sinaliza o caminho `~/.config/wallpapers` para aplicação manual nas configurações do sistema (ex.: Configurações do GNOME).

### Perfil i3wm (X11 + Core, sem Hyprland)

Para instalar o **i3wm** minimalista com o seu Core completo (`kitty` + shaders GPU, `fish`, `starship`, `tmux`, `fastfetch`, `lazygit`), print via `maim` + `xclip` (`Super+i`), sensibilidade do mouse, 2 monitores `1080p@144 Hz` e cursor unificado **`Adwaita`** (X11 + GTK/Zen Browser) — **sem baixar Hyprland, Waybar, Rofi, ícones ou utilitários exclusivos de Wayland**:

```bash
git clone -b dev --filter=blob:none --sparse https://github.com/KauaRios/config.dotfiles.git ~/config.dotfiles
cd ~/config.dotfiles
git sparse-checkout set i3 kitty fastfetch tmux starship fish lazygit scripts
./i3/install-deps.sh && ./install-extra.sh && ./i3/install.sh
```

- **`i3/install-deps.sh`:** instala apenas as dependências do i3/X11 (`i3-wm`, `i3status`, `dmenu`, `xorg-server`, `xorg-xrandr`, `xorg-xinput`, `xorg-setxkbmap`, `dex`, `arandr`, `feh`, `maim`, `xclip`, `network-manager-applet`, áudio/brilho/mídia e portal GTK) + pacotes do Core de terminal e define o Fish como shell padrão.
- **`i3/install.sh`:** cria symlinks seguros de `~/.config/i3/config` e `~/.config/i3/scripts`, padroniza o cursor **`Adwaita`** em `~/.icons/default/index.theme`, GTK3 e `gsettings` (mantendo o mesmo cursor no desktop, Kitty e Zen Browser) e chama `./install-core.sh --links-only` (suporta `--dry-run`).
- *(Opcional no Arch)*: para instalar o Zen Browser, rode `./scripts/install-zen-arch.sh`.

### Outras distribuições Linux (Debian, Ubuntu)

Os instaladores automáticos de pacotes (`install-deps.sh`, `install-extra.sh` e o modo completo do `install-core.sh`) oferecem suporte oficial apenas para **família Arch** e **Fedora tradicional**.

Em outras distribuições Linux (como **Debian / Ubuntu**), instale os pacotes equivalentes manualmente e rode `./install-core.sh --links-only` para criar apenas os symlinks do Core e receber o aviso da pasta de wallpapers (se presente):

- **Debian / Ubuntu (`apt`):** `sudo apt install kitty fish tmux wl-clipboard git fastfetch ripgrep fd-find gdb curl fonts-dejavu fonts-noto fonts-noto-color-emoji` + instale [`starship`](https://starship.rs) e [`lazygit`](https://github.com/jesseduffield/lazygit) (além de `neovim`, `gh` e LSPs que utilizar).
  - **Requisitos:** `custom_shaders` em `kitty/kitty.conf` exige **Kitty ≥ 0.49** (em versões mais antigas do Debian/Ubuntu LTS, comente ou deixe `kitty/shader.conf` com `cursor_trail 0` sem shaders). O atalho de modo Vi do Fish foi mantido compatível com Fish 3.x e 4.x (`\cc`).
- Depois, no diretório `config.dotfiles`:

```bash
./install-core.sh --links-only --dry-run
./install-core.sh --links-only
```

### Instalação completa no Hyprland (dotfiles + ferramentas pessoais + links)

```bash
cd ~/config.dotfiles
./install-deps.sh && ./install-extra.sh && ./install.sh
```

Para instalar apenas as dependências e os links do Hyprland sem os aplicativos extras:

```bash
cd ~/config.dotfiles
./install-deps.sh
./install.sh --dry-run
./install.sh
```

### O que cada script faz

- **`i3/install-deps.sh` e `i3/install.sh`:** instaladores dedicados do perfil **i3wm (X11 + Core)**, reaproveitando `kitty`, `fish`, `starship`, `tmux`, `fastfetch`, `lazygit` e `install-extra.sh` sem puxar dependências de Hyprland/Wayland e unificando o cursor `Adwaita`.
- **`install-core.sh`:** instalador único do modo **Core** (sem Hyprland) que combina dependências essenciais (Arch/Fedora, incluindo `wl-clipboard`), `install-extra.sh` e symlinks de `kitty`, `fastfetch`, `tmux`, `starship.toml`, `fish/config.fish`, `lazygit/config.yml` e `wallpapers` (opcional, linkado se existir no clone) — aceita `--links-only`, `--dry-run` e `--yes`.

- **`install-deps.sh`:** instala apenas as dependências do ambiente gráfico e temas (Hyprland, Waybar, Rofi, Kitty + `shader-slang`, Fish, Starship, Matugen, Cava, Fastfetch, Python 3 + PyGObject/`python-cairo`/`librsvg`, fontes DejaVu/Noto e utilitários Wayland) e define o Fish como shell padrão.
  - No **Arch/EndeavourOS**, instala o `zen-browser-bin` via AUR somente após exibir o `PKGBUILD` completo e exigir confirmação explícita digitando `CONFIO` (sem helper AUR automático).
  - No **Fedora**, habilita o COPR `nett00n/hyprland` mediante confirmação do DNF; instale o Zen Browser separadamente pelo [guia oficial](https://docs.zen-browser.app/guides/install-linux).
- **`install-extra.sh` *(opcional)*:** instala ferramentas pessoais de desenvolvimento (`neovim`, `clang`, `gdb`, `ripgrep`, `fd`, `pyright`, `typescript-language-server`, `rust-analyzer`, `lua-language-server`, `tmux`, `zellij`, `lazygit`, `git-cliff`, `github-cli`, `podman`, `otf-monaspace`, `pacman-contrib`, etc.) e apps do dia a dia (`obsidian`, `bitwarden`, `spotify-launcher`, `thunderbird`, `chromium`, `clamav`). Minha configuração do Neovim fica no repositório separado [config.nvim](https://github.com/KauaRios/config.nvim).
- **`install.sh`:** cria symlinks idempotentes em `${XDG_CONFIG_HOME:-~/.config}` para `hypr`, `waybar`, `rofi`, `wofi`, `mako`, `wallpapers`, `qt6ct`, `kitty`, `fastfetch`, `tmux`, `starship.toml`, `fish/config.fish` e `lazygit/config.yml`, além dos temas em `icons/*` para `${XDG_DATA_HOME:-~/.local/share}/icons`.
  - Preserva arquivos locais do Fish (`fish_variables`), estado local do Lazygit (`state.yml`) e configurações do KDE.
  - Qualquer configuração pré-existente é movida para `~/.config/dot-backup.XXXXXXXX` (nada é apagado). Não mova o diretório `config.dotfiles` após instalar.

Saia da sessão e escolha **Hyprland** na tela de login.

---

## Principais Atalhos

Pressione **`Super+H`** a qualquer momento para abrir o cheatsheet interativo no Kitty (`hypr/scripts/cheat_sheet.lua`).

| Atalho | Ação |
| --- | --- |
| `Super+Q` / `Super+Shift+Q` | Abrir terminal (`kitty`) / terminal flutuante |
| `Super+R` | Launcher de aplicativos (Rofi) |
| `Super+B` / `Super+E` | Abrir Zen Browser / Dolphin |
| `Super+C` / `Super+V` | Fechar janela / alternar modo flutuante |
| `Super+Shift+Space` / `Super+Space` | Alternar tela cheia / alternar foco entre janelas |
| `Super+1…0` / `Super+Shift+1…0` | Ir para workspace 1–10 / mover janela |
| `Super+S` / `Super+Shift+S` | Alternar scratchpad `magic` / enviar janela para lá |
| `Super+W` | Central de aparência — Hub Rofi (Wallpaper, Cor, Waybar e Shader do Kitty) |
| `Super+L` | Reiniciar Waybar |
| `Super+I` | Capturar região da tela para o clipboard |
| `Super+Escape` / `Super+M` | Bloquear tela (`hyprlock`) / encerrar Hyprland |

---

## Arquitetura e Componentes

### Tema dinâmico, Wallpaper e Waybar

- **`hypr/scripts/hub.py`** centraliza no atalho **`Super+W`** os submódulos de aparência no Rofi (`rofi/hub.rasi`), integrando **Wallpaper**, **Cor de destaque**, **Modelo da Waybar** e **Shader do Kitty** (`hypr/scripts/shader.py`).
- **`hypr/scripts/wallpaper.py`** gera a paleta escura via Matugen e atualiza atomicamente Hyprland, Waybar, Rofi (`launcher.rasi` + cabeçalho com o wallpaper atual), Mako, Fastfetch, Kitty (cores + shaders GPU), Starship e `tmux` (e opcionalmente o cursor `Matugen-Cursor` se `DYNAMIC_CURSOR = True`). A última escolha fica em `~/.local/state/dotfiles-wallpaper/selection.json` e é restaurada no login (`--restore`). Detalhes em [WALLPAPER.md](WALLPAPER.md).
- **`hypr/scripts/waybar.py`** alterna entre os **17 modelos** em `hypr/scripts/waybar-templetes/` preservando `colors.css` e mantendo o backup original em `~/.local/state/dotfiles-waybar/original`.
- **`hypr/scripts/shader.py`** e a função `shader` em `fish/config.fish` alternam entre `raio`, `beam`, `blur`, `cometa` e `off` gravando em `kitty/shader.conf` e recarregando o Kitty com `SIGUSR1`.

### Cursor (`Adwaita` padrão + `Matugen-Cursor` opcional)

O cursor padrão da sessão Hyprland é **`Adwaita`** (24 px, padrão nativo do sistema). O gerador dinâmico **`Matugen-Cursor`** (`hypr/scripts/cursor.py`, em Python puro + SVG) continua disponível como opção — basta definir `DYNAMIC_CURSOR = True` em `hypr/scripts/wallpaper.py` e trocar `Adwaita` por `Matugen-Cursor` em `hypr/lua/variables.lua` e `hypr/lua/autostart.lua` se quiser reativá-lo.

- **Zero arquivos binários de terceiros:** todos os 22 cursores (nos tamanhos 24, 32 e 48 px, incluindo animações de carregamento de 16 frames e aliases X11/Wayland) são desenhados por curvas SVG no próprio script, renderizados localmente via `librsvg`/`pycairo` e empacotados no formato binário `Xcur` usando `struct` da biblioteca padrão do Python.
- **Fora do Git:** quando gerado, o tema é salvo de forma atômica em `${XDG_DATA_HOME:-~/.local/share}/icons/Matugen-Cursor`, evitando sujar o `git status` das dotfiles.
- **Alternativas estáticas preservadas:** os temas `Win7Bulid-cursors` e `Kitty` continuam disponíveis em `icons/`. Para gerar o `Matugen-Cursor` manualmente:

```bash
python3 ~/.config/hypr/scripts/cursor.py
```

### Terminal e Utilitários

- **Kitty (`kitty/kitty.conf`):** fonte `Monaspace Argon`, cores dinâmicas e shaders GPU sincronizados com o wallpaper (`cursor-lightning-matugen` ativo e `cursor-trail-wallpaper` disponível).
- **Fish + Starship:** `fish/config.fish` com `fish_vi_key_bindings` e prompt Starship dinâmico.
- **`tmux` (`tmux/tmux.conf`):** paleta sincronizada com o Matugen, janelas iniciando em `1`, menu de atalhos em `Prefixo+m` e Copy Mode estilo Vim integrado ao `wl-copy`.
- **Lazygit (`lazygit/config.yml`):** linkado como arquivo único (mantendo `state.yml` fora do Git), com atalho `Ctrl+g` no painel de Arquivos para commits `--no-gpg-sign`.
- **Fastfetch:** máscara textual Ronin sincronizada com o wallpaper. Veja [fastfetch/README.md](fastfetch/README.md).

### Hyprland (`hypr/lua/`) e Hardware

| Arquivo em `hypr/lua` | Responsabilidade |
| --- | --- |
| `monitors.lua` | Resolução, frequência, posição e monitor inicial do cursor |
| `workspaces.lua` | Associação dos workspaces aos monitores |
| `appearance.lua` | Bordas, cores, espaçamentos, transparência e blur |
| `animations.lua` | Curvas e animações |
| `layouts.lua` | Comportamento dos layouts |
| `input.lua` | Teclado (`us`/`intl`), mouse, touchpad e gestos |
| `misc.lua` | Comportamento geral |
| `window-rules.lua` | Regras específicas de janelas |
| `keybinds.lua` | Atalhos da sessão |
| `programs.lua` | Aplicativos padrão (`kitty`, `dolphin`, `rofi`, `zen-browser`) |
| `variables.lua` | Variáveis de ambiente, cursor e temas GTK/Qt |
| `autostart.lua` | Inicialização no evento `hyprland.start` (`waybar`, `mako`, `hyprpolkitagent`, `wallpaper.py --restore`) |

- **`hypr/local.lua` *(opcional)*:** carregado por último para overrides pessoais de monitores ou hardware sem modificar os arquivos rastreados.
- **Notas de hardware/ambiente:** o perfil padrão assume `eDP-1` (esquerda) e `HDMI-A-1` (direita, principal) em `1920x1080@144` (outros monitores usam detecção automática; confira com `hyprctl monitors all`). Na Waybar, a temperatura da CPU usa `k10temp` (AMD) e o clique de rede abre `kcmshell6 kcm_networkmanagement` (ajuste se usar outro sensor ou gerenciador).

### Aparência dos aplicativos (GTK, Qt e Zen Browser)

- **GTK / Qt6:** GTK usa `Adwaita:dark` (`color-scheme=prefer-dark`) e Qt6 usa `qt6ct` com paleta `darker` apenas na sessão Hyprland (sem sobrescrever `kdeglobals`). Se o Dolphin abrir claro, selecione **Configurações → Esquema de cores → Breeze Dark**.
- **Zen Browser:** para usar Flatpak em vez da instalação nativa, ajuste `zen-browser` para `flatpak run app.zen_browser.zen` em `hypr/lua/programs.lua`, `hypr/lua/variables.lua` e em [hypr/scripts/waybar-templetes/kasumi/config](hypr/scripts/waybar-templetes/kasumi/config). Para associar links HTTP/HTTPS na instalação nativa:

```bash
xdg-mime default zen.desktop x-scheme-handler/http x-scheme-handler/https text/html application/xhtml+xml
```

---

## Testes e Validação

A suíte automatizada roda sem `sudo`, sem instalar pacotes e sem tocar na sua `~/.config` real (valida sintaxe Bash/Lua/Fish/YAML/tmux, CSS da Waybar, Rofi, instalador/backups em diretório temporário, `wallpaper.py`, `cursor.py` e verificação da API real via `Hyprland --verify-config`):

```bash
python3 tests/run.py               # suíte padrão
python3 tests/run.py --strict      # falha também se houver testes ignorados
python3 tests/run.py --gui --strict # testes gráficos em sessão Hyprland isolada
```

Na sessão gráfica ativa, valide também com `hyprctl configerrors`. Consulte [tests/README.md](tests/README.md) para a cobertura completa de cada módulo de teste.

---

## Restaurar Backup

Saia do Hyprland, confira se o destino é um symlink para este repositório (`readlink ~/.config/hypr`), remova apenas o link (`unlink ~/.config/hypr`) e mova de volta a pasta correspondente em `~/.config/dot-backup.XXXXXXXX`. Nunca apague a pasta `~/.config` inteira.

---

## Práticas Pessoais de Setup (opcional)

Os ajustes abaixo fazem parte das minhas práticas pessoais e **não são obrigatórios** para usar estas dotfiles.

### DNS customizado via NetworkManager (`nmcli`)

Para ignorar o DNS automático da rede e configurar Cloudflare (`1.1.1.1`) e Quad9 (`9.9.9.9`) em IPv4 e IPv6 (substitua `"SUA CONEXAO"` pelo nome listado em `nmcli connection show`):

```bash
nmcli connection modify "SUA CONEXAO" ipv4.ignore-auto-dns yes ipv4.dns "1.1.1.1 9.9.9.9"
nmcli connection modify "SUA CONEXAO" ipv6.ignore-auto-dns yes ipv6.dns "2606:4700:4700::1111 2620:fe::fe"
nmcli connection up "SUA CONEXAO"
```

### Limpeza automática do cache do `pacman` (Arch / EndeavourOS)

Para evitar o acúmulo de versões antigas em `/var/cache/pacman/pkg`, ative o timer semanal do `paccache` (`pacman-contrib`):

```bash
sudo systemctl enable --now paccache.timer
```

---

## Créditos

- O tema do seletor de wallpapers (`rofi/wallpapers.rasi`) foi adaptado de [di0gosilva/hyprland-dotfiles](https://github.com/di0gosilva/hyprland-dotfiles), com integração às cores dinâmicas destas dotfiles.
- O prompt do Starship (`starship/starship.toml` e `hypr/scripts/theme-templates/starship.toml`) foi adaptado do preset oficial [`bracketed-segments`](https://starship.rs/presets/bracketed-segments) do projeto [Starship](https://starship.rs) (licença ISC), com paleta dinâmica derivada do wallpaper via Matugen.
- **Cursor dinâmico (`Matugen-Cursor` — `hypr/scripts/cursor.py`):**
  - **Ideia, direção, requisitos de segurança (código 100% auditável sem binários externos) e validação:** [Kauã Rios (`@KauaRios`)](https://github.com/KauaRios).
  - **Design vetorial (SVGs criados do zero) e implementação do gerador `Xcur` em Python:** **Gemini Neon**.
  - **Inspiração visual:** estética minimalista de bordas arredondadas e corpo claro inspirada no projeto open-source [Bibata Cursor](https://github.com/ful1e5/Bibata_Cursor) (de **Kaiz Khatri / `ful1e5`**). Nenhum arquivo binário, pixel ou SVG do Bibata foi copiado — todos os cursores são autorais e gerados localmente.
