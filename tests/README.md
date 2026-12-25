# Testes das dotfiles

Execute como usuário normal. A biblioteca `unittest` do Python é suficiente para o executor; cada teste informa as ferramentas externas necessárias quando elas faltam.

```bash
python3 tests/run.py
python3 tests/run.py --gui --strict
```

O primeiro comando executa a suíte local e informa os testes gráficos como ignorados. `--gui` habilita a integração gráfica, que exige uma sessão Wayland acessível. `--strict` retorna erro também para testes ignorados ou falhas esperadas. Para saída detalhada, use `python3 -B -m unittest discover -s tests -v`; para habilitar gráficos nessa forma, defina `DOTFILES_TEST_GUI=1`.

## O que cada arquivo verifica

| Arquivo | Cobertura | Limites e dependências |
| --- | --- | --- |
| `run.py` | Descobre os testes, agrupa resultados em português, informa falhas, testes ignorados, duração e código de saída. Oferece `--gui` e `--strict`. | É o executor, não um teste. |
| `test_runner.py` | Executa o executor em diretórios temporários com suítes artificiais: sucesso, teste ignorado, dependência ausente na classe, subtestes com falha, erro de importação e sucesso inesperado. Confere relatórios e códigos de saída. | Não executa os outros testes recursivamente. |
| `test_dotfiles.py` — `ConfigTests` | Sintaxe Bash/Lua/Fish/YAML/`tmux`, validação de `starship`/`kitty`/`copy.sh`, referências dos módulos Lua, configuração dos módulos Waybar, CSS pelo GTK, tema Rofi isolado, fallback de XDG vazio e momento de inicialização dos aplicativos. | Bash, Lua, Fish, YAML, `tmux`, `starship`, `kitty`, GTK 3/PyGObject e Rofi para seus validadores. As simulações de Lua não substituem a API real. |
| `test_dotfiles.py` — `InstallTests` | Links e backups, preservação do KDE, reinstalação, mudança do caminho do repo, dry-run, symlink quebrado e rejeição de argumentos/caminhos inválidos ou origens ausentes. | Copia o instalador para diretórios temporários. Não altera a `.config` real nem instala pacotes. Requer execução sem root. |
| `test_dotfiles.py` — `InstallCoreTests` | `install-core.sh` (`--links-only`, `--dry-run`, `--help`, validação de flags/caminhos/origens), preservação de KDE/estado local, aviso de wallpapers e `config.nvim`, garantindo exclusão de pastas Hyprland e `icons/`. | Copia `install-core.sh` e `install-extra.sh` para pastas temporárias; não executa `pacman`/`dnf` nem altera a `.config` real. |
| `test_dotfiles.py` — `ScreenshotTests` | Captura cancelada/vazia, falha do capturador, sucesso e falha do clipboard; preservação do conteúdo anterior e limpeza dos temporários. Confere argumentos de região e MIME. | Usa substitutos de `slurp`, `grim` e `wl-copy`; não captura a tela real. |
| `test_dotfiles.py` — `HyprlandSessionTests` | Consulta `hyprctl configerrors` na sessão ativa. | Somente leitura. Não comprova que a sessão carregou este checkout; é ignorado quando a sessão está inacessível. |
| `test_cheatsheets.py` | Descrições das binds, expansão dos workspaces 1–10, bind de mouse e comando do Super+H para a ajuda Lua no Kitty. | Usa Lua com objetos `hl` simulados; não abre o terminal. |
| `test_volume.py` | Argumentos de aumento/redução/mudo, limite de volume, porcentagem da notificação, estado mudo, argumentos inválidos e propagação de falhas de áudio. | Substitui `wpctl` e `notify-send`; não altera o áudio. |
| `test_hyprland_api.py` | O Hyprland instalado aceita a configuração base e rejeita uma opção inexistente e uma chamada Lua inválida. | Usa `--verify-config` sem iniciar o compositor, com HOME/XDG temporários e sem `local.lua` pessoal. |
| `test_graphical.py` | Janela GTK recebe foco; dispatchers alternam flutuação/fullscreen e movem janela/foco para o workspace 2. A Waybar real cria uma layer e reserva espaço no topo com o config/CSS do repo. Uma folha CSS inválida é rejeitada na inicialização real. | Opt-in, com Hyprland, hyprctl, Waybar, dbus-run-session e GTK 3/PyGObject. Requer acesso ao compositor Wayland pai. |

## Como a integração gráfica é isolada

Cada teste gráfico cria uma sessão Hyprland dentro de uma janela da sessão Wayland existente, usando renderização por software, `AQ_DRM_DEVICES=/dev/null`, HOME/XDG temporários e um barramento D-Bus próprio. A prontidão exige IPC funcional e monitores com backend `wayland`. As chamadas `hyprctl` sempre usam o socket e a assinatura da instância temporária.

A cópia da configuração carrega os módulos do repositório, exceto `autostart`, `monitors` e `workspaces`: o teste desabilita serviços pessoais e substitui o perfil físico por uma saída aninhada. `local.lua` não é copiado e animações são desativadas para tornar as verificações de estado determinísticas. A Waybar usa o config/CSS reais, mas o teste não clica nos módulos que executam comandos.

Os subprocessos são encerrados pelos grupos criados pelo teste, sem `pkill` global. Os diretórios temporários são removidos ao final, inclusive após falhas. Há limites de tempo para inicialização, IPC e encerramento. Se uma dependência ou sessão pai estiver ausente, os testes são ignorados; falhas depois da tentativa de inicialização são erros, não aprovação.

## O que ainda precisa de conferência manual

- Aparência agradável, legibilidade e comparação com `reference.png`; não há comparação automatizada de screenshots.
- Teclas físicas, combinações de modificadores e cliques: os testes atuais chamam os dispatchers via IPC.
- Conteúdo e atualização de cada módulo da Waybar, serviços de rede/energia e menus abertos por clique.
- Autostart real, múltiplos monitores físicos, escala, GPU, suspensão e retomada.

Validação feita com Hyprland 0.57.1. Para executar sem o sandbox que bloqueia o socket Wayland, use um terminal normal da sua sessão. Isso abre e fecha algumas janelas de teste; não execute como root.

## Testes do seletor de modelos da Waybar

`test_waybar_templates.py` testa funções de `hypr/scripts/waybar.py`. Cada teste que copia arquivos usa uma pasta temporária; as respostas do Rofi são simuladas.

| Teste | Situação e resultado conferido |
| --- | --- |
| `test_cancel` | O Rofi retorna código 1 (cancelamento); `escolher_template` retorna `None`. Não executa a main inteira. |
| `test_unknown_selection` | O seletor responde `../bad`, fora dos modelos oferecidos; a função lança `ValueError`. |
| `test_copy_preserves_palette_and_original_backup` | Aplica um modelo duas vezes, verifica que `colors.css` permanece igual e que o CSS de origem continua disponível. Aplica o backup e confirma que o CSS original volta, comprovando que o segundo uso não sobrescreveu esse backup. |
| `test_invalid_json_does_not_modify_destination` | O modelo contém JSON inválido; a função rejeita e o destino continua vazio. |

Esses quatro testes não comprovam aparência, abertura real do Rofi, recarga por SIGUSR2, recuperação de falhas de disco, execução simultânea nem validade de todos os modelos. Também não verificam todos os conteúdos copiados: o teste do backup confere explicitamente o CSS, não a igualdade do JSON restaurado.

Outras verificações relacionadas à Waybar:

- `test_dotfiles.py` confere o JSON/módulos e o CSS GTK da configuração ativa no repositório.
- `test_cheatsheets.py` confere que Super+W aponta para `hub.py` (substituindo `Super+Shift+W` e `Super+Shift+R`), usando simulação Lua; não pressiona a tecla.
- `test_hub.py` testa a listagem e navegação dos submódulos em `hub.py`, leitura/escrita atômica de `kitty/shader.conf` em `shader.py` e parsing do tema `rofi/hub.rasi`.
- `test_graphical.py`, habilitado com `--gui`, testa a layer/espaço reservado pela barra e rejeição de CSS inválido em sessão isolada. Não executa a troca de modelos pelo seletor.

Para rodar somente os quatro testes do seletor, mostrando a descrição de cada um:

```bash
python3 -B -m unittest discover -s tests -p test_waybar_templates.py -v
```

O teste `test_optional_assets_are_copied_without_changing_palette` verifica que recursos locais (ícones/CSS auxiliar) acompanham a cópia do modelo e que a paleta ativa continua intacta. Ele não verifica renderização do SVG.

## Galeria de wallpapers

Em `test_wallpaper.py`:
- `test_gallery_sends_thumbnail_paths_and_keeps_index_selection`: confere os campos icon com caminhos absolutos, nomes com espaços, subpastas com nomes repetidos e seleção pelo índice correto.
- `test_gallery_ignores_control_characters_in_names`: verifica que nomes com separadores de linha/campo não entram no protocolo do Rofi.
- `test_gallery_theme_parses`: executa o parser do Rofi real no tema exclusivo, sem abrir o menu.

Os testes de cancelamento existentes continuam ativos. Nenhum desses testes garante a renderização visual das miniaturas; é necessário conferir Super+W na sessão Wayland.

### Instalação do Zen com revisão do AUR

`test_zen_install.py` simula git, pacman e makepkg em pastas temporárias. Verifica recusa/Enter, fim da entrada, aprovação exata com exibição prévia dos arquivos, limpeza da pasta temporária e pacote já instalado. Não acessa a rede nem compila ou instala software real.

O grupo de wallpaper também verifica o cabeçalho do launcher: troca do link da imagem com nomes especiais, caminho absoluto no Rasi gerado e atualização em apply sem nova paleta. Esses testes usam diretórios temporários e simulam swaybg/reloads; não comprovam a renderização gráfica.

Fastfetch: `test_fastfetch.py` gera duas paletas em uma pasta temporária, confere cores HEX/ANSI e preservação da imagem, e valida a configuração no Fastfetch instalado sem logo gráfico. Os testes do instalador também cobrem os links de Kitty e Fastfetch.

`test_graphite_sora.py`: valida JSON, referências de módulos/grupos, links da paleta compartilhada e CSS GTK dos dois modelos. Testa o espectro de 20 bandas do Graphite com silêncio, pico e entradas inválidas, sem acessar o áudio ou iniciar a Waybar. Não mede fidelidade visual.

A cobertura de Sora também copia o template para uma pasta temporária, preserva a paleta, renderiza os SVG com librsvg e valida o CSS com os ícones no destino. Requer Gtk/PyGObject e Rsvg; sem essas bibliotecas, essa verificação é ignorada. Não compara screenshots.

`test_sora_controls.py`: simula playerctl ausente/sem mídia/timeout, confere escape de markup nos títulos e testa cancelamento/seleção do menu da sessão sem bloquear, suspender ou desligar o sistema.

`test_pacman.py`: copia o modelo para uma pasta temporária e valida CSS/SVG, preservação da paleta e presença de mídia/temperatura. Executa o adaptador com um CAVA falso que confere o arquivo de configuração e emite silêncio/som/quadros inválidos; confere as 12 barras espelhadas e a queda suave até o silêncio. Não captura áudio da sessão nem avalia a aparência na tela.

Ronin: as verificações existentes de templates também validam seu JSON, módulos, link de cores e CSS GTK. O teste do Fastfetch agora verifica o logo textual Ronin e os blocos SYSTEM/SOFTWARE/HARDWARE com duas paletas. Não compara a máscara com screenshots.
