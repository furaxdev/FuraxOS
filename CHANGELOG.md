# FuraxOS — versions

Une version = **plusieurs fonctionnalités livrées ensemble**.
Les retouches cosmétiques (prompt, alias, textes) ne créent pas de version.

## 0.1 — premier boot
- noyau Linux 6.12 (config tinyconfig + : série 8250, initrd, devtmpfs, ext4, virtio, net)
- busybox statique (musl) + initramfs + `/init` → `rcS` + shell de secours
- console série, boot vérifié en QEMU

## 0.2 — système installable
- rootfs sur disque ext2, `/system` → slot actif
- slots **A/B**, compteur d'essais, `osctl boot-ok`, **rollback automatique**
- **ISO hybride BIOS + UEFI** (isolinux + GRUB EFI, MBR isohybride + GPT)
- `osctl update` / `rollback` / `slot`

## 0.3 — réseau et pare-feu
- DHCP (udhcpc), DNS (`/etc/resolv.conf`), HTTP, IPv6, conntrack
- **nftables** statique (binaire maison) : table `inet osctl`, policy drop + ports déclarés
- SSH dropbear (clés hôte persistantes dans `/data`)

## 0.4 — configuration déclarative et diagnostic
- `/etc/system.yaml` (ou `/data/system.yaml` injectée au 1er boot)
- **`osctl apply`** / `diff` : hostname, users + clés SSH, ssh (root interdit, `-w`), firewall
- **`osctl doctor`** (9 contrôles) + sysctls durcis par défaut
- `osctl status --json`, idempotence de `apply` vérifiée en VM

## 0.5 — paquets (version courante)
- format **`.fpkg`** (tar.gz : `meta.json` + `files.tar.gz`, sha256, deps) + `osctl pkg`
- **`fpkg`** façon apt : `update`, `upgrade`, `install`, `remove`, `search`, `show`, `list`,
  `mkrepo`, `clean` ; dépôts `deb <url>` dans `/etc/fpkg/sources.list`
- **`fpkg convert`** : `.deb` et Arch (`.pkg.tar.xz/gz/zst`) → `.fpkg` (+ `zstd` statique)
- **`fpkg compat`** : couche glibc Debian (libc6 + libgcc-s1) → les binaires Debian convertis
  s'exécutent (test VM : `hello` → *Hello, world!*)
- UI `fpkg` (couleurs, plan de paquets, bilan)
- shell : prompt coloré 1 ligne, alias `ll/la/l/..`, ligne d'état au login

## 0.6 — services déclarés (version courante)
- `services:` dans `system.yaml` : `name`, `exec` (commande), `restart: always|no`
- `osctl apply` démarre les services déclarés (^ log `/var/log/<nom>.log`, pid `/var/run/<pid>.pid`),
  arrête ceux retirés de la config ; idempotent (0 changement si déjà lancé)
- boucle de surveillance dans `rcS` (`osctl services --ensure` toutes les 5 s) : relance un service mort
- `osctl services` (état/pid/commande), `--restart <nom>`, `--stop <nom>`
- fix : `conf_dump` ne mange plus les guillemets des valeurs qui en contiennent (`exec: sh -c '…'`)
- test VM : `build/test-services.sh` (démarrage par apply, HTTP 8080, kill -9 -> relance, apply idempotent)

## 0.7 — sécurité : FuraxOS Pro + antivirus (version courante)
- **`osctl pro enable|disable|status`** : profil « Pro » → 11 sysctls durcis de plus
  (kptr_restrict=2, dmesg_restrict, ptrace_scope=1, rp_filter, syncookies, redirections/source-route
  coupées, protected_hardlinks/symlinks, accept_ra IPv6), écrits dans `/etc/sysctl.d/99-pro.conf`
- **`osctl av`** : antivirus
  - `scan [dirs]` : hash sha256 vs `/var/lib/osctl/av/signatures.txt` + heuristiques
    (EICAR, `| sh`, `/dev/tcp/`, `base64 -d | sh`, `nc -e`) → **quarantaine**
    (`/var/lib/osctl/av/quarantine/<sha256>.quar`, chmod 000) + journal `/var/lib/osctl/av/log`
  - `status`, `update [url|fichier]`, `quarantine [list|clear|restore]`, `watch` (boucle 10 s)
  - `rcS` lance un scan de surveillance en tâche de fond (`/var/log/av.log`)
- test VM : `build/test-pro-av.sh` (pro enable + kptr=2, EICAR + |sh détectés/quarantaine, rescan propre)

## 0.8 — backups + moniteur (version courante)
- **`backups:`** dans `system.yaml` : `name`, `path` (dossier), `dest`, `every` (30m/1h/1d), `keep`
  - `osctl backup run [nom]` : `tar -czf dest/<nom>-<stamp>.tar.gz`, **rétention** (supprime les plus anciens)
  - `osctl backup tick` (appelé par `rcS` toutes les 60 s) : ne lance que si l'intervalle est écoulé
  - `osctl backup list` : NOM / SOURCE / DEST / EVERY / KEEP
- **`monitor:`** dans `system.yaml` : `disk_min_pct`, `mem_min_mb`
  - `osctl monitor` : disque racine (df), RAM disponible (`MemAvailable`), services déclarés non actifs
  - `rcS` : `osctl monitor` toutes les 60 s → `/var/log/monitor.log`, `backup tick` → `/var/log/backup.log`
- test VM : `build/test-backup.sh` (run, rétention keep=3, contenu de l'archive, monitor OK, tick sans relance)
