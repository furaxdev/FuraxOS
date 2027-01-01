# FuraxOS — design (v0, à valider)

> « Le meilleur OS pour un VPS » : simple, rapide, contrôlable.
> Le nom est provisoire (FuraxOS) — change-le si tu veux.

## 1. Objectifs (chiffrés)

| Objectif | Cible | Debian 12 (référence) |
|---|---|---|
| Rootfs installé | **< 150 Mo** | ~1 400 Mo |
| RAM au repos | **< 40 Mo** | 60–120 Mo |
| Boot | **< 3 s** | 5–10 s |
| Mise à jour | **1 commande, atomique** | apt, non atomique |
| Rollback | **instantané** | manuel |
| Config | **1 fichier YAML** | éparpillée |
| Root SSH | **désactivé par défaut** | possible |

## 2. Non-objectifs (v0)

- Pas un OS de bureau, pas de Kubernetes intégré.
- Pas un `apt install` universel : on s'appuie sur `apk` (Alpine) + conteneurs pour le reste.
- Pas de télémétrie, pas de compte en ligne obligatoire.

## 3. Architecture

```
/                     (ext4 ou tmpfs+overlay selon le mode)
├── boot/             kernel + initramfs (hors slots)
├── system -> slots/A  ← rootfs immuable (lecture seule)
├── slots/
│   ├── A/            image système active
│   └── B/            image système précédente / suivante
├── data/             volume persistant (conteneurs, sites, DB, backups)
├── etc/system/
│   ├── system.yaml    LA config déclarative
│   └── state.json    état interne (slot actif, essais, versions)
└── bin/osctl          le CLI (POSIX sh pour la v0, Go statique plus tard)
```

### 3.1 Base : **Debian 12 minimal (debootstrap minbase)**, slimée — décision revue

**Décision (v0.2)** : on garde **Debian** comme base. Raison : Debian/Ubuntu sont ~400× plus
populaires → 59 000 paquets, tous les tutos marchent, `apt install` fonctionne, les binaires
glibc tournent nativement. Aucune distro neuve ne gagne en popularité à zéro : on se pose
**au-dessus** de l'écosystème Debian au lieu de le recréer.

Ce qu'on enlève (c'est là que Debian fournit son surplus) :
- docs/man/info, locales inutiles, `apt` cache, `dpkg` status de paquets (on part de minbase ~150 Mo)
- services par défaut non demandés (exim, rdnssd, rsyslog…), systemd limité aux units nécessaires
- → cible **~200–300 Mo** (vs 1 400 Mo pour une Debian serveur classique)

Ce qu'on ajoute par-dessus : slots A/B immuables, config déclarative, `osctl` CLI, sécurité par défaut.

> Alternative écartée : **Alpine** (50–80 Mo, boot 1,5 s, apk) — plus léger mais musl + 1 000 paquets
> seulement. On la garde en option (« furaxos-mini ») si un jour on vise des VPS 256 Mo.

### 3.2 Mises à jour atomiques (slots A/B)
1. `osctl update` télécharge l'image `furaxos-<version>.tar.zst` (+ sha256) dans `/slots/` libre.
2. Extrait dans le slot **non actif**, vérifie les hashes.
3. Écrit dans l'initramfs : `next=slot`, `tries=1`.
4. `reboot` : l'init regarde `next`, monte le slot, incrémente `tries`.
5. Si le boot va au bout (`osctl boot-ok` ≈ 90 s après le boot), `state.json` marque le slot comme **stable**.
6. Si le compteur `tries` tombe à 0 sans `boot-ok` → retour automatique sur l'autre slot.

### 3.3 Config déclarative — `/etc/system.yaml`

```yaml
hostname: mon-vps
users:
  - name: osctl
    ssh_keys:
      - ssh-ed25519 AAAAC3... osctl@pc
firewall:
  ports: [22, 80, 443]
services:
  - name: site
    kind: container        # container | package
    image: nginx:alpine
    ports: ["80:80"]
    volumes: ["/data/site:/usr/share/nginx/html:ro"]
backups:
  - path: /data
    to: /data/backups
    every: 1d
    keep: 7
updates:
  channel: stable
  auto: true
  window: "03:00-05:00"
```

`osctl apply` converge l'état (idempotent : relancer ne change rien si tout est ok).
`osctl diff` montre ce qui changerait sans rien toucher.

### 3.4 Sécurité par défaut (appliquée dès l'install)
- `PermitRootLogin no`, `PasswordAuthentication no` (clés uniquement)
- `nftables` : deny incoming sauf ports déclarés, allow outgoing
- `sshd` sur un socket + `fail2ban`-like intégré (max 3 essais puis ban 15 min)
- `unattended` mises à jour via `osctl update --cron`
- sysctls durcis (rp_filter, suricata… non : `ip_forward=0`, `kernel.dmesg_restrict=1`, etc.)
- pas de service réseau non demandé (pas de serveur web si tu ne l'as pas mis dans `services:`)

### 3.5 CLI `osctl` (v0)

| Commande | Effet |
|---|---|
| `osctl init` | assistant premier boot (clé SSH, hostname) |
| `osctl apply` | converge la config |
| `osctl diff` | montre les changements sans appliquer |
| `osctl status [--json]` | état machine (CPU/RAM/disque/uptime/slot/version/services) |
| `osctl update` | image A/B |
| `osctl rollback` | revient au slot précédent |
| `osctl service ls|restart <nom>` | services déclarés |
| `osctl key add <clé>` | ajoute une clé SSH |
| `osctl backup run` | sauvegarde à la main |
| `osctl compat on|off` | runtime glibc isolé |

## 4. Roadmap

- **v0.1 (aujourd'hui)** : docs + CLI squelette + parser YAML (POSIX sh/python) + simulateur de config.
- **v0.2** : build du rootfs Alpine + overlay `osctl` → tarball `furaxos-0.2.tar.gz` (~80 Mo).
- **v0.3** : slots A/B + `osctl update`/`rollback` (script d'init + initramfs minimal).
- **v0.4** : `osctl apply` complet (users, ssh, firewall, containers via docker/podman).
- **v0.5** : image disque/cloud-init-like + page de téléchargement.
- **v1.0** : site web, ISO + images VPS (raw/qcow2), tests sur VM (QEMU).

## 5. Risques / honnêteté
- On ne peut pas compiler/booter une image dans cette box (pas de root, pas de KVM, 512 Mo de /tmp) → le build réel devra se faire sur Kaggle/Colab/VPS.
- Alpine = musl : certaines apps (quelques binaires closed-source) demanderont `compat` ou un conteneur.
- Un OS, ça se teste : rien ne vaut un vrai boot en VM (QEMU + OVMF) avant de dire « ça marche ».
