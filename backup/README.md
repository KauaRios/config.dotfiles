# Guia de Snapshots e Backup (Arch Linux · Btrfs · GRUB)

Este guia documenta a estratégia de proteção do sistema usada neste setup, dividida em **duas camadas**:

1. **Snapshots Btrfs (`snapper` + `snap-pac` + `grub-btrfs`):** protegem o sistema (`/@`) contra atualizações quebradas no Arch e aparecem direto no menu do **GRUB**.
   - **Não** protegem contra perda física do SSD.
   - **Não** incluem `/home` (`/@home`), então documentos, projetos e configs pessoais continuam intactos ao voltar o sistema.
2. **Backup fora do PC (`git` + `rclone` + `tar`/`gpg`):** protege seus dados pessoais em `/home/user` caso o SSD falhe ou seja formatado.

---

## Parte 1 — Snapshots automáticas antes de cada atualização

### Pré-requisitos
* Particionamento Btrfs separando sistema e home (ex.: subvolumes `@`, `@home`, `@cache`, `@log`).
* Bootloader **GRUB**.

Para conferir os subvolumes atuais:
```bash
sudo btrfs subvolume list /
```

### 1. Instalar os pacotes oficiais
```bash
sudo pacman -S snapper snap-pac grub-btrfs inotify-tools
```
* **`snapper`**: cria, lista e limpa snapshots Btrfs.
* **`snap-pac`**: hooks do `pacman` que criam snapshots **`pre`** e **`post`** automaticamente em toda instalação/atualização/remoção (`pacman` e `yay`).
* **`grub-btrfs` + `inotify-tools`**: monitora novas snapshots e atualiza as opções de boot no GRUB automaticamente.

### 2. Criar a configuração do Snapper para a raiz (`/`)
```bash
sudo snapper -c root create-config /
```
Isso cria `/etc/snapper/configs/root` e o subvolume `/.snapshots`.

### 3. Configurar para criar **apenas** nas atualizações (sem timeline horária)
Edite `/etc/snapper/configs/root`:
```bash
sudo nvim /etc/snapper/configs/root
```
Ajuste as opções abaixo para evitar snapshots de hora em hora e limitar o histórico automático:
```ini
TIMELINE_CREATE="no"
NUMBER_LIMIT="10"
NUMBER_LIMIT_IMPORTANT="5"
```
*(Opcional: adicione seu usuário em `ALLOW_USERS="user"` para poder listar snapshots sem `sudo`.)*

### 4. Ativar limpeza automática e integração com o GRUB
```bash
sudo systemctl disable --now snapper-timeline.timer
sudo systemctl enable --now snapper-cleanup.timer
sudo systemctl enable --now grub-btrfsd.service
sudo grub-mkconfig -o /boot/grub/grub.cfg
```

### 5. Tirar uma snapshot base do estado atual
```bash
sudo snapper -c root create --description "Estado atual base"
```
Snapshots manuais sem `--cleanup-algorithm` não são removidas pelo `snapper-cleanup.timer`, servindo como ponto de referência fixo.

### Comandos úteis e verificação
```bash
# Listar todas as snapshots da raiz
sudo snapper -c root list

# Verificar se TIMELINE_CREATE e limites estão corretos
sudo grep -E 'TIMELINE_CREATE|NUMBER_LIMIT' /etc/snapper/configs/root

# Verificar se o daemon do GRUB está rodando
systemctl status grub-btrfsd.service --no-pager

# Apagar manualmente uma snapshot pelo ID
sudo snapper -c root delete <ID>
```

### Como recuperar se uma atualização quebrar o sistema
1. Reinicie o computador.
2. No menu do **GRUB**, entre em **Arch Linux snapshots**.
3. Escolha a snapshot **`pre`** anterior à atualização problematica (ou a snapshot `"Estado atual base"`).

---

