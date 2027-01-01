# FuraxOS Pro — comment ça marche

Comme Ubuntu Pro : une **clé** (token) débloque le profil de durcissement renforcé
et les outils de sécurité avancés (« Pro »).

## Obtenir une clé

Deux façons (site `https://furaxos.dev/pro`) :

- **Free Personal Token** — gratuit, perso, jusqu'à **5 machines**, n'expire pas
- **FuraxOS Pro** — payant (par machine/an), illimité

## Attacher la clé

```sh
sudo osctl pro attach FX1-XXXX-XXXX-XXXX
```

La clé est vérifiée **hors ligne** (format + checksum), puis stockée dans
`/etc/osctl/pro.conf` avec le durcissement appliqué :

- 11 sysctls durcis (kptr_restrict=2, dmesg_restrict, ptrace_scope=1, rp_filter,
  syncookies, redirections/source-route coupés, protected_hardlinks/symlinks, accept_ra=0)
  → écrits dans `/etc/sysctl.d/99-pro.conf` et appliqués immédiatement
- activé au boot tant que la clé est attachée

```sh
osctl pro status     # FuraxOS Pro : attaché — clé FX1-****-****-4EEB
sudo osctl pro detach  # retire la clé + /etc/sysctl.d/99-pro.conf
```

Sans clé : `osctl pro attach` affiche simplement la marche à suivre
(« FuraxOS Pro demande une clé. … https://furaxos.dev/pro »).

## Format de clé

`FX1-XXXX-XXXX-CCCC` — `CCCC` = 4 premiers hex (majuscules) du `sha256("FX1-XXXX-XXXX")`.
Le générateur côté éditeur/site est `tools/fxpro-keygen.sh` (privé) :

```sh
sh tools/fxpro-keygen.sh -n 5     # 5 clés
```
