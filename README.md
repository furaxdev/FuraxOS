# FuraxOS — releases

FuraxOS est un OS de VPS « simple, rapide, contrôlable » : noyau Linux 6.12, userland minimal
(405 commandes natives), slots A/B atomiques avec rollback, config déclarative en un fichier
(`/etc/system.yaml`) et gestionnaire de paquets `.fpkg`.

> Le **gros du code source est privé** (noyau, rootfs, build, slots A/B…).
> Ce dépôt public contient les **releases**, la doc, les issues, et le **code non critique** :
> le shell (`shell/`) et les commandes (`cmd/osctl`, `cmd/fpkg`).

## Téléchargements

Tout est dans l'onglet [**Releases**](../../releases) :

| fichier | description |
|---|---|
| `furaxos-0.6-x86_64.iso` | ISO hybride BIOS + UEFI (clé USB ou VM) |
| `bzImage` | noyau Linux 6.12 (config FuraxOS) |
| `initramfs.cpio.gz` | ramdisk de boot (sélection des slots A/B) |
| `kernel.config` | configuration du noyau |

## Démarrer en VM

```sh
qemu-system-x86_64 -m 256 -nographic \
  -kernel bzImage -initrd initramfs.cpio.gz \
  -append "console=ttyS0 quiet"
```

## Booter l'ISO

```sh
qemu-system-x86_64 -m 256 -cdrom furaxos-0.6-x86_64.iso
# ou depuis une clé USB (+ Secure Boot désactivé) :
sudo dd if=furaxos-0.6-x86_64.iso of=/dev/sdX bs=4M status=progress
```

## Versions

Voir [`CHANGELOG.md`](CHANGELOG.md) — la version courante est **0.6 « Kepler »**.

## Liens

- Paquets communautaires `.fpkg` : https://github.com/furaxdev/fpkg-repo
- Code source : privé (sur demande)

## Déploiement du site (Render)

Le site (`docs/`) est un site statique déployable sur Render via le blueprint `render.yaml` :

1. render.com → **Sign in with GitHub**
2. **New +** → **Blueprint** → choisir le dépôt `furaxdev/FuraxOS` → **Apply**
3. Render crée le service `furaxos` (static, publish path `./docs`) → URL `https://furaxos.onrender.com`

Les routes `/pro`, `/login`, `/signup`, `/dashboard` sont réécrites vers leurs `index.html`.
