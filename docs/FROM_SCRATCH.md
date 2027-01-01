# FuraxOS — « from scratch » (décision : partir du Linux simple)

> Décision utilisateur : **pas de Debian, pas d'Alpine** — on part du **Linux simple** :
> noyau + un minimum d'outils, et on construit le reste nous-mêmes.
> Approche type *Linux From Scratch*, mais automatisée et orientée VPS.

## 0. Ce que « Linux simple » veut dire ici

```
1 noyau (linux 6.x)  +  1 boîte à outils (busybox)  +  notre couche osctl
```

| Brique | Choix | Taille | Pourquoi |
|---|---|---|---|
| Noyau | linux 6.12 (LTS 6.12/6.6) | ~6 Mo (bzImage) | on choisit chaque pilote |
| Userland | **busybox** (statique, musl ou glibc) | ~1 Mo | 400 commandes en 1 binaire (sh, init, mount, ip, httpd…) |
| Init | `/etc/init.d/rcS` + `osctl boot` | ~2 Ko | lisible, 1 fichier, pas de systemd |
| Notre couche | `osctl` (POSIX sh) | ~10 Ko | config + update A/B + status |
| Librairie C | musl (statique) | ~0,6 Mo | binaires autonomes, pas de dépendances |

Cible : **image de base < 15 Mo**, boot **< 1,5 s**, RAM **< 15 Mo**.

## 1. Contreparties (honnêteté)

- **Aucun paquet prêt** : ce qu'on n'a pas compilé n'existe pas. Il faut notre propre format de
  paquets (`*.fpkg` = tar.zst + manifeste + signature).
- **Pas de glibc** → tout ce qui est binaire précompilé (Docker, Node officiel, Python wheel) ne
  tourne pas. Solution : `osctl compat` = conteneur/chroot glibc optionnel, ou on compile les
  paquets avec musl.
- **Pas de systemd** → on écrit nos 5-6 scripts de service (busybox `runsv`-style maison).
- Écosystème = ce qu'on construit. C'est le prix de « contrôlable ». On compense avec la
  compatibilité binaire/containers en option.

## 2. Ce qu'on construit dans l'ordre

### Étape 1 — Le noyau (v0.1)
- source `linux-6.12.x` (tarball kernel.org)
- config **tinyconfig** + uniquement ce qu'il faut pour un VPS x86_64 :
  `64BIT`, `TTY`, `SERIAL_8250`, `SERIAL_8250_CONSOLE`, `BLK_DEV_INITRD`, `RD_GZIP`,
  `DEVTMPFS`, `DEVTMPFS_MOUNT`, `PROC_FS`, `SYSFS`, `TMPFS`, `EXT4_FS`,
  `VIRTIO_PCI`, `VIRTIO_BLK`, `VIRTIO_NET`, `NET`, `INET`, `E1000` (VM)
- sortie : `arch/x86/boot/bzImage`

### Étape 2 — Le userland (v0.1)
- `busybox` static, `make defconfig` + `CONFIG_STATIC=y`
- initramfs : `/init` → monte proc/sys/dev, lance `/etc/init.d/rcS`
- `/bin/*` = liens vers busybox (sh, ls, cat, mount, ip, vi, wget, httpd, …)
- `/etc/system.yaml` embarqué (mini config par défaut)

### Étape 3 — La couche osctl (v0.1)
- `osctl boot` : monte les systèmes de fichiers, hostname, réseau dhcp (`ip`), lance sshd si clé
- `osctl status [--json]` : état de la machine
- `osctl apply` : converge la config (users, clés, firewall nft, services)
- format de paquet `.fpkg` + `osctl pkg add/remove/list`

### Étape 4 — Images A/B (v0.2)
- `/slots/A`, `/slots/B`, `/system -> slots/<actif>`
- `osctl update` : télécharge `.tar.zst`, vérifie sha256, écrit dans le slot libre, reboot
- init : lit `state.json`, `tries`, boot-ok automatique à 60 s
- rollback auto si `tries == 0`

### Étape 5 — Test réel (v0.2)
- QEMU (TCG, pas de KVM ici) : `qemu-system-x86_64 -kernel bzImage -initrd initramfs.cpio.gz -append console=ttyS0`
- critère : boot < 1,5 s, `osctl status --json` répond, réseau DHCP monté

## 3. Où on compile (contrainte box)

Cette machine n'a pas de gcc/make ni de root (et 128 Mo libres) → **le build se fait sur Kaggle**
(kernel CPU avec internet activé) qui écrit `bzImage` + `initramfs.cpio.gz` en artefacts.

Commande locale pour vérifier le paquet : `tar tzf`, `sha256sum`, et lecture des tailles.

## 4. Ordre de travail immédiat

1. ✅ docs (ce fichier)
2. ⏳ kernel Kaggle `furaxos-build` : télécharge les sources, applique la config, compile kernel + busybox,
   fabrique l'initramfs → artefacts `bzImage`, `initramfs.cpio.gz`, `build.log`
3. ⏳ tests statiques (`ls -lh`, `tar tzf`, présence de `/init`, `/bin/sh`, `osctl`)
4. ⏳ démarrer le test QEMU (si dispo) → sinon doc de test pour ton PC
