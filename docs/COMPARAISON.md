# FuraxOS — comparaison : quel OS pour un VPS ?

> Objectif : trouver ce qui fait un **bon OS de VPS** (simple, rapide, contrôlable),
> comparer les grandes options à Debian/Ubuntu, puis en tirer la spec de notre distro.

## 1. Les critères qui comptent vraiment (VPS)

| # | Critère | Pourquoi ça compte sur un VPS |
|---|---------|-------------------------------|
| 1 | **Empreinte disque** | disques VPS souvent 20–40 Go, snapshots/backups facturés au Go |
| 2 | **RAM au repos** | un VPS 512 Mo–1 Go ne peut pas se permettre 300 Mo de services inutiles |
| 3 | **Temps de boot** | redémarrage après update/kernel = coupure ; plus court = mieux |
| 4 | **Mises à jour atomiques + rollback** | `apt upgrade` qui casse à 3 h du matin sans retour arrière = nuit blanche |
| 5 | **Config déclarative** | 1 fichier décrit l'état voulu → reproductible, versionnable, pas de « config drift » |
| 6 | **Sécurité par défaut** | pas de root SSH, clés seulement, firewall actif, MAJ auto, surface minimale |
| 7 | **Contrôle à distance** | CLI + API JSON (pas besoin de se connecter en SSH pour savoir si ça va) |
| 8 | **Écosystème / compatibilité** | 90 % des tutos sont Debian/Ubuntu → si un paquet manque, ça bloque |
| 9 | **Gestionnaire de paquets** | vitesse, fraîcheur, taille des dépôts |
| 10 | **Simplicité** | un dev solo doit comprendre l'OS en 10 minutes |

## 2. Tableau comparatif

| Distro | Base | Taille installée | RAM au repos | Boot | Paquets / MAJ | Atomique + rollback | Config déclarative | Contrôle distant | Écosystème |
|---|---|---|---|---|---|---|---|---|---|
| **Debian 12** | — | ~1,2–1,6 Go | ~60–120 Mo | 5–10 s | apt/dpkg, ~59 000 paquets | ❌ (dpkg non atomique) | ❌ (fichiers à la main) | SSH | ⭐⭐⭐⭐⭐ |
| **Ubuntu Server 24.04** | Debian | ~1,6–2 Go | ~100–180 Mo | 8–12 s | apt + snap | ❌ (snap partiel) | partiel (cloud-init) | SSH | ⭐⭐⭐⭐⭐ |
| **Alpine 3.20** | — | **~50–80 Mo** | **~25–40 Mo** | **1–2 s** | apk, ~1 000 paquets (main) | ❌ par défaut (mode diskless = immuable) | ❌ | SSH | ⭐⭐⭐ (musl) |
| **Fedora CoreOS** | Fedora | ~900 Mo–1 Go | ~150 Mo | 6–10 s | rpm-ostree (image) | ✅ (ostree, A/B, auto-rollback) | ✅ (Ignition/Butane) | SSH + ignition | ⭐⭐ (conteneurs) |
| **Flatcar** | Gentoo | ~700 Mo | ~120 Mo | 5–8 s | image A/B | ✅ | ✅ (cloud-init/Ignition) | SSH | ⭐⭐ |
| **Talos Linux** | — | ~100 Mo | ~200 Mo (avec k8s) | 10–30 s | image A/B | ✅ | ✅ (machine config) | ✅ API gRPC only | ⭐ (k8s seulement) |
| **NixOS** | — | ~1 Go | ~100 Mo | 6–10 s | nix (immutable store) | ✅ (générations, rollback) | ✅✅ (tout est déclaratif) | SSH | ⭐⭐⭐ mais courbe dure |
| **Rocky / Alma** | RHEL | ~1,5 Go | ~120 Mo | 8–12 s | dnf, ~15 000 | ❌ | partiel | SSH | ⭐⭐⭐⭐ (entreprise) |
| **Arch** | — | ~800 Mo | ~50 Mo | 3–5 s | pacman, rolling | ❌ | ❌ | SSH | ⭐⭐ (bleeding edge = risque) |

## 3. Ce que fait Debian/Ubuntu (et où ça blesse)

**Points forts**
- écosystème énorme : tout est packagé, tous les tutos marchent
- 5 ans de support LTS (Ubuntu), 3-5 ans (Debian), backports de sécurité rapides
- systemd → conventions connues (units, timers, journald)

**Faiblesses structurelles**
1. **`apt upgrade` n'est pas transactionnel** : si un paquet casse au milieu, il faut réparer à la main. Pas de « boot d'avant ».
2. **Montée de version majeure manuelle** : Debian 12 → 13 = changer `sources.list`, `dist-upgrade`, gérer les paquets orphelins. Risque de casse.
3. **Config drift** : après 2 ans, l'état réel ne correspond plus à rien de versionné.
4. **Poids** : 200+ paquets par défaut, services qu'on n'utilise jamais (exim, rpcbind, …), image de base de 1,5 Go.
5. **Sécurité par défaut moyenne** : root par mot de passe possible, pas de firewall actif, pas de clés SSH obligatoires, mises à jour automatiques à configurer soi-même.
6. **Ubuntu en plus** : snap (lent, montages loop, auto-update opaque), cloud-init (lourd, orienté cloud), télémétrie.

## 4. Ce que font les « nouveaux » et pourquoi ils gagnent la partie VPS

**Fedora CoreOS / Flatcar**
- image **immuable** + 2 slots (A/B) : mise à jour = télécharger la nouvelle image, redémarrer, si le boot échoue → retour au slot précédent automatiquement.
- **Ignition** : un fichier déclaratif au premier boot (utilisateurs, clés SSH, unités systemd, fichiers).
- Mais : orienté **conteneurs**, pas de `apt install` classique, écosystème réduit, lourd (~1 Go).

**Talos**
- l'OS n'a **pas de shell** : tout passe par une **API gRPC** (config машина + `talosctl`). Immuable, A/B, zéro SSH.
- Mais : c'est un OS pour **Kubernetes uniquement**, pas pour un petit VPS qui fait tourner un site + une DB.

**NixOS**
- le plus proche de l'idéal théorique : tout est déclaratif, chaque changement crée une « génération » → rollback instantané.
- Mais : langage Nix à apprendre, 90 % des tutos ne marchent pas, debugging pénible.

**Alpine**
- imbattable sur la taille (50 Mo), la RAM (30 Mo) et le boot (1–2 s).
- **apk** très rapide ; OpenRC lisible (un fichier = un service).
- Défaut : **musl** (pas glibc) → certains binaires précompilés ne tournent pas ; peu de paquets hors `main` ; pas d'atomique par défaut (mais le mode `diskless` d'Alpine est quasi immuable : tout vit en RAM + un APK overlay).

## 5. Verdict : la recette d'un OS de VPS « meilleur »

On combine **la légèreté d'Alpine**, **l'atomicité de CoreOS**, **la déclarativité de NixOS**, **et la simplicité d'un seul outil** :

1. **Base Alpine** (50 Mo, boot 1,5 s, apk) → on garde la vitesse.
2. **A/B + image immuable** : `/system` en lecture seule, deux slots, rollback auto si le boot échoue ; données sur volume séparé.
3. **Un seul fichier de config** (`/etc/system.yaml`) : hostname, users, clés SSH, ports/firewall, conteneurs/services, sauvegardes, mises à jour auto.
4. **Un seul binaire/CLI** : `osctl apply` (converge l'état), `osctl status` (JSON), `osctl update`, `osctl rollback`, `osctl key add`.
5. **Sécurité par défaut** : pas de root par mot de passe, SSH clés seulement, firewall deny-incoming sauf 22/80/443, MAJ auto + reboot fenêtré, sysctl durcis.
6. **Contrôle à distance** : `osctl status --json` + un petit endpoint HTTP (optionnel) pour surveiller sans SSH.
7. **Compat glibc à la demande** : `osctl compat on` installe un runtime glibc isolé (ou on lance ces apps en conteneur) → on garde l'écosystème sans payer la lourdeur.

> Objectif chiffré : rootfs **< 150 Mo**, RAM au repos **< 40 Mo**, boot **< 3 s**,
> **mise à jour = 1 commande + rollback instantané**, config dans **1 fichier**.


## 6. Décision finale (après débat popularité)

Debian/Ubuntu sont ~400× plus populaires qu'Alpine → l'écosystème est le vrai critère d'adoption.
Donc **FuraxOS = base Debian 12 minbase slimée (~200–300 Mo) + notre couche** (A/B atomique,
config déclarative, `osctl` CLI, sécurité par défaut, MAJ auto). On garde le meilleur de Debian
(paquets, tutos, glibc) et on corrige ses deux vrais défauts : pas d'atomicité, config éparpillée.
Alpine reste le plan « mini » pour VPS ultra-légers (option, pas la base).
