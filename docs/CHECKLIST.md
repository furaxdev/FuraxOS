# FuraxOS — liste complète de ce qu'il faut mettre (OS VPS, de zéro)

> **Numérotation** : voir `docs/CHANGELOG.md` — version courante **0.5** (une version = plusieurs fonctionnalités).
> Les sections « v0.13 … v0.16 » ci-dessous sont d'anciens repères de travail, regroupés dans 0.5.


> « Le meilleur OS pour un VPS » = **natif** (noyau Linux + userland compilé par nous),
> **simple**, **rapide**, **contrôlable**. Rien de Debian, rien d'Alpine : tout ce qui
> tourne a été choisi et compilé par nous.
>
> Légende : `[v0.1]` premier boot · `[v0.2]` utilisable · `[v0.3+]` au-dessus

---

## 1. Noyau (linux 6.12 LTS, config tinyconfig +)

**Indispensable `[v0.1]`**
- [x] x86_64, `PRINTK`, `TTY`, `SERIAL_8250` + `SERIAL_8250_CONSOLE` (console série = seul accès si SSH tombe)
- [x] `BLK_DEV_INITRD` + `RD_GZIP` (initramfs)
- [x] `DEVTMPFS` + `DEVTMPFS_MOUNT` (périphériques automatiques)
- [x] `PROC_FS`, `SYSFS`, `TMPFS` (le minimum vital)
- [x] `BINFMT_ELF` + `BINFMT_SCRIPT` (binaires + scripts `#!/bin/sh`)
- [x] `EXT4_FS` (+ `EXT4_USE_FOR_EXT2`), `BLOCK`, `PCI`
- [x] `VIRTIO_PCI`, `VIRTIO_BLK`, `VIRTIO_NET` (VPS KVM), `E1000` (VM)
- [x] `UNIX`, `NET`, `INET` (sockets)

> Vérifié sur `out/kernel.config` (gcc-14 Debian 14.4.0, `build/build-local.sh`) :
> toutes les options v0.1 sont `=y`, `bzImage` 2,4 Mo, boot QEMU TCG OK.
>
> **Noyau v0.2 compilé et vérifié en VM** (`out/kernel.config`, bzImage 3,0 Mo) :
> les options ci-dessous sont `=y` dans le noyau et testées au boot (check initramfs
> jetable : `/proc/config.gz` lisible, `tcp_congestion_control = bbr`,
> `net.ipv4.tcp_available_congestion_control` liste bbr, `/proc/cgroups` présent,
> dm-crypt + wireguard + nftables dans la config active). MODULES=n (tout monolithique).

**Réseau & VPS `[v0.2]`**
- [x] `VIRTIO_NET`, `VIRTIO_CONSOLE`, `VIRTIO_BALLOON`
- [x] `NETFILTER` + `NF_TABLES` + `NF_TABLES_INET/IPV4/IPV6` (`NFT_CT`, `NFT_NAT`, `NFT_MASQ`, `NFT_REJECT`) → firewall
- [x] `NET_SCHED` + `NET_SCH_FQ_CODEL` (qdisc fq_codel — latence) — `NET_CLS` non activé
- [x] `INET_DIAG`/`PACKET`/`UNIX_DIAG` (ss, tcpdump)
- [x] `TCP_CONG_BBR` (débit sur liens lossy) + `DEFAULT_BBR`
- [x] `IPV6`, `BRIDGE`, `VETH`, `TUN` (conteneurs, VPN)
- [x] `WIREGUARD` (VPN intégré, pas de paquet en plus)
- [x] `OVERLAY_FS` (conteneurs)
- [x] `CRYPTO_*` (aes, sha256, chacha20poly1305, curve25519, cbc, xts, essiv) + `MD`/`BLK_DEV_DM`/`DM_CRYPT` (volumes chiffrés)
- [x] `CGROUPS` + `MEMCG` (limites mémoire des services)

**Sécurité `[v0.2]`**
- [x] `SECURITY` + `SECCOMP` (sandbox par syscalls)
- [x] `SECURITY_YAMA` (+ `SECURITYFS`) — Landlock pas encore activé, pas de SELinux (trop lourd)
- [x] `STRICT_DEVMEM` (+ `DEVMEM`), `HARDENED_USERCOPY`, `STACKPROTECTOR_STRONG`
- [x] `RANDOMIZE_BASE` (KASLR, via `RELOCATABLE`), SMAP/SMEP (inconditionnels sur x86_64)
- [ ] `KEYS` + `MODULE_SIG` (modules signés) — sans objet : `MODULES=n`, noyau monolithique
- [x] `KALLSYMS`, `DEBUG_FS` off en prod

**Perf & support `[v0.3]`**
- [x] `PREEMPT_NONE` (serveur), `HZ_250`, `HIGH_RES_TIMERS`, `NO_HZ_IDLE` (tickless)
- [x] `SMP` + `NR_CPUS=64`, `ACPI` (MADT), `CPU_IDLE`, `CPU_FREQ` (`schedutil` par défaut)
- [x] `HYPERVISOR_GUEST` + `KVM_GUEST` + `PARAVIRT_CLOCK` + `PARAVIRT_SPINLOCKS` (kvm-clock/steal time)
- [x] `RTC_CLASS` + `RTC_DRV_CMOS` + `RTC_HCTOSYS` (horloge juste dès le boot, sans réseau)
- [x] `MAGIC_SYSRQ` + `MAGIC_SYSRQ_SERIAL` (secours admin sur ttyS0), `PRINTK_TIME`
- [ ] `KVM`/`VHOST` si on veut héberger des VM (optionnel)
- [x] `IKCONFIG` + `IKCONFIG_PROC` (config lisible : `/proc/config.gz`)

**Base conteneurs `[v0.5]`** (prérequis podman/runc, `build/test-ns.sh`)
- [x] `NAMESPACES` : `UTS_NS`, `IPC_NS`, `PID_NS`, `NET_NS`, `USER_NS`, `TIME_NS`
- [x] cgroup v2 complet : `CGROUP_FREEZER`, `CGROUP_DEVICE`, `CGROUP_PIDS`, `CGROUP_CPUACCT`,
  `CGROUP_SCHED` (+`FAIR_GROUP_SCHED`, `CFS_BANDWIDTH`), `CPUSETS`, `BLK_CGROUP`
  (+`BLK_CGROUP_IOCOST`, `BLK_CGROUP_IOLATENCY`), `CGROUP_BPF` + `BPF_SYSCALL`/`BPF_JIT`
- [x] `IO_URING` (postgres/nginx/rust), `SYSVIPC`, `POSIX_MQUEUE`, `KEYS`, `USERFAULTFD`
- [x] `SECURITY_LANDLOCK` (LSM actifs : `capability,landlock,yama`)
- [x] `FUSE_FS` (fuse-overlayfs rootless), `MACVLAN`, `IPVLAN`, `NET_CLS_CGROUP`, `BRIDGE_NETFILTER`

> **Noyau v0.4 compilé et vérifié en VM** (`out/kernel.config`, bzImage 3,6 Mo) : boot
> `-smp 4` → « smp: Brought up 1 node, 4 CPUs », ACPI/MADT détecté,
> `rtc_cmos` règle l'horloge système (`2026-12-30T23:11:10 UTC`), dropbear démarré,
> `FuraxOS boot OK`. Avant ce lot le noyau tournait sur **1 seul cœur** (SMP=n) sans
> ACPI ni horloge RTC : tout VPS multi-cœurs était bridé et l'heure fausse au boot.
>
> **Noyau v0.5 compilé et vérifié en VM** (`out/kernel.config`, bzImage 4,1 Mo) :
> avant ce lot `NAMESPACES=n` et cgroup v2 réduit à `MEMCG` → **aucun conteneur
> possible**. Test `build/test-ns.sh` (sortie `out/boot_ns.log`) : `cgroup.controllers =
> cpuset cpu io memory pids`, `memory.max` 64 Mio appliqué, `cpu.max = 50000 100000`,
> `pids.events: max 1` (fork refusé par le noyau), `unshare -n/-u/-p/-i/-r/-m` OK,
> `overlay` monté, `unshare -m + chroot + /proc` → `ctr-ok`, `io_uring_disabled=0`.
> `build/test-ssh.sh` repassé après le changement de config : SSH OK.

**Rootfs disque / ISO / UEFI `[v0.6]`** (prérequis switch_root, ISO hybride, `build/test-disk.sh`)
- [x] `BLK_DEV_LOOP` (images disque), `BLK_DEV_LOOP_MIN_COUNT=8`
- [x] `EXT4` déjà là → image ext2/ext4 montée en loop, écriture + relecture OK
- [x] `SQUASHFS` (+`SQUASHFS_XZ`, `SQUASHFS_ZSTD`), `MISC_FILESYSTEMS` (sinon squashfs invisible)
- [x] `ISO9660_FS` + `JOLIET` + `ZISOFS` (ISO de boot), `VFAT_FS` + `MSDOS_FS` + `NLS_CODEPAGE_437`/`NLS_ISO8859_1`/`NLS_UTF8` (partition EFI)
- [x] `MSDOS_PARTITION` + `EFI_PARTITION` (MBR + GPT)
- [x] `EFI` + `EFI_STUB` + `EFI_MIXED` + `EFIVAR_FS` → bzImage bootable en UEFI (PE32+ en tête)
- [x] `ZRAM` + `ZSMALLOC` + `LZO_COMPRESS`/`CRYPTO_LZO` (swap compressé, 64 Mio testé)
- [x] `TMPFS_XATTR`, `DM_VERITY` (sans `DM_VERITY_VERIFY_ROOTHASH_SIG`)
- [ ] `DM_VERITY_VERIFY_ROOTHASH_SIG` : laissé OFF → il tire `SYSTEM_TRUSTED_KEYRING` →
  `certs/extract-cert` qui exige les headers openssl (absents de la toolchain locale)
- [ ] `VMAP_STACK`/`STRICT_KERNEL_RWX` non revérifiés (défauts tinyconfig)

> **Noyau v0.6 compilé et vérifié en VM** (`out/kernel.config`, bzImage 4,3 Mo) :
> avant ce lot tinyconfig ne savait ni monter une image (`BLK_DEV_LOOP=n`), ni lire
> squashfs/iso9660/vfat, ni voir une table de partitions, ni démarrer en UEFI
> (`EFI_STUB=n`). Test `build/test-disk.sh` (sortie `out/boot_disk.log`) :
> `mke2fs` + `mount -o loop /tmp/disk.img /mnt/disk` → écriture/lecture/umount OK,
> `zram1` 64 Mio → `mkswap` + `swapon` actif dans `/proc/swaps`, `/proc/filesystems`
> liste `squashfs`, `vfat`, `iso9660`. Boot QEMU **avec OVMF** (edk2 2026.11,
> `toolchain/ovmf`, script `build/test-uefi.sh`) : `out/boot_uefi.log` →
> `EFI stub: Loaded initrd from LINUX_EFI_INITRD_MEDIA_GUID`, `efi: EFI v2.7 by
> Debian distribution of EDK II`, `efivars` enregistrés, « FuraxOS boot OK : kernel
> 6.12.0 », dropbear pid 59. `build/test-ns.sh` repassé : conteneurs OK (pas de régression).
> Pièges corrigés au passage : `/tmp` est un tmpfs de 512 Mo (objcopy RSTRIP échouait
> en « No space left on device » → `TMPDIR` sur disque), et l'image disque de `$HOME`
> (6,9 Go) était pleine → toolchain `zig` (488 Mo, inutile depuis gcc-14) supprimée.

**Rootfs disque + A/B + switch_root `[v0.7]`** (`build/build-disk.sh`, `build/test-ab.sh`,
`build/test-ssh-disk.sh`)

- [x] image rootfs de slot (`build/mkrootfs.sh` : busybox + dropbear + `osctl` + `/sbin/init`
  + `/etc/init.d/rcS` + `udhcpc.script`), 2,0 Mo en `.tar.gz`, uid/gid 0
- [x] disque de boot ext2 (`out/disk.img`, 128 Mo) : `/slots/A`, `/slots/B`, `/data`,
  `/osctl/state.json` ; `/bin /sbin /etc /usr` → `/system` → `/slots/<actif>`
- [x] `/init` (initramfs) : monte `/dev/vda`, compte les essais, **rollback auto**
  après 2 boot non confirmés, `ln -sfn /slots/<slot> /mnt/system`, `switch_root`
  (et retombe sur le ramfs si pas de disque : le smoke test v0.1 reste valable)
- [x] `osctl slot | boot-ok | update | rollback` + `status` (slot, essais, image)
- [x] `rcS` disque : hostname, DHCP `udhcpc`, dropbear (clé hôte dans `/data`,
  donc stable entre boots et entre slots), `osctl boot-ok`, hook `/data/boot.sh`

> **v0.7 vérifié en VM** : `build/test-ab.sh` (sortie `out/boot_ab.log`) → boot A (v1)
> → `osctl update v2` (sha256 vérifié) → boot B (v2) → `boot-ok` → `osctl update bad`
> (image dont `/sbin/init` fait `exit 1`) → boot A → `Kernel panic - Attempted to kill
> init!` → boot suivant : `FuraxOS init: slot A n'a pas confirme son boot (2 essais) ->
> rollback vers B` → `slot=B image=v2`, `state.json {"slot":"B","tries":0,"last_ok":"B"}`
> → **TEST A/B OK**. `build/test-ssh-disk.sh` : login dbclient par clé sur le rootfs
> disque OK, clé hôte identique après reboot (sha256 4262efd8…). `build/test-disk.sh`,
> `build/test-ns.sh`, `build/test-ssh.sh` repassés : OK (pas de régression).

**ISO hybride BIOS + UEFI `[v0.8]`** (`build/build-iso.sh`, `build/test-iso.sh`)

- [x] `out/furaxos-0.8-x86_64.iso` (17 Mo) : El Torito BIOS (`isolinux` 6.04) +
      El Torito EFI (`efi.img` FAT16 avec `EFI/BOOT/BOOTX64.EFI` = GRUB standalone
      2.12 `grub-mkimage`), MBR isohybride (`isohdpfx.bin`) + GPT (`-isohybrid-gpt-basdat`)
- [x] outils ISO dans la toolchain (pas de root, pas d'apt) : `build/fetch-debs.py`
      → `toolchain/extra` (`xorriso` 1.5.6, `mtools`, `grub-mkimage`, `isolinux`)
- [x] menu `isolinux.cfg` + `boot/grub/grub.cfg` : `console=ttyS0 panic=-1`, bzImage +
      initramfs ; volume `FURAXOS_0.8`

> **v0.8 vérifié en VM** (`build/test-iso.sh`, sorties `out/boot_iso_*.log`) : boot de
> l'ISO en **CD-ROM BIOS** (`ISOLINUX 6.04 ETCD` → `FuraxOS boot OK`), en **CD-ROM UEFI**
> (OVMF → `GNU GRUB 2.12` → `FuraxOS boot OK`), en **disque BIOS** (MBR isohybride,
> `ISOLINUX 6.04 EHDD` → initramfs sans disque → OK) et en **disque UEFI** (GPT + ESP,
> GRUB → OK). Piège corrigé : `mkdosfs` de busybox produit une FAT16 que l'OVMF d'edk2
> refuse (`UEFI Misc Device: Not Found`) — l'image ESP doit être créée avec `mformat`
> (mtools). Les 4 chemins de boot sont donc validés ; reste l'installateur + tests
> réseau/sécurité (v0.9+).

**Non-goals v0** : audio, DRM/GPU (sauf si IA locale), USB, Bluetooth, imprimantes.

**Config déclarative + sécurité par défaut `[v0.10]`** (`bin/osctl apply|diff`,
`build/test-apply.sh`, sortie `out/test_apply_v010.log`)

- [x] `osctl apply` / `osctl diff` lisent `system.yaml` **sans python** (awk) et convergent :
      hostname, `users` (adduser + `~/.ssh/authorized_keys` par clé), ssh (dropbear `-w`
      root interdit, mots de passe vides/`*` verrouillés à `!`), firewall nftables
      (table `inet osctl`, policy drop, seuls les ports tcp déclarés passent)
- [x] idempotent : 2e et 3e passe → `apply: 0 changement(s)` ; les clés SSH sont
      ajoutées sans doublon (pas d'écrasement des clés ajoutées à la main)
- [x] config injectable : `/data/system.yaml` (disque) → `/etc/system.yaml` au boot
- [x] vérifié en VM : login `osctl@` par clé (uid 1000, hostname `furax-test`) OK,
      `root@` → « No auth methods could be used », mot de passe → refusé,
      port 8080 déclaré → HTTP 200, port 9090 non déclaré → TIMEOUT (paquet droppé),
      dropbear vivant = `/sbin/dropbear -w -p 22 -r …`
- [x] non-régression : `test-ssh.sh`, `test-ssh-disk.sh` (passés en `osctl@`),
      `test-ab.sh` → TEST A/B OK, boot QEMU ramfs/disque OK
- [ ] reste v0.12+ : `services`/`backups`/`updates`/`monitor` dans apply, NAT/redirections,
      fail2ban-like, journal `/var/log/furax.log`

**Diagnostic + durcissement sysctl `[v0.11]`** (`bin/osctl doctor --json`,
`build/test-doctor.sh`, sortie `out/boot_doctor.log`)

- [x] `osctl doctor [--json]` : 9 contrôles locaux sans dépendance (noyau+image, horloge,
      mémoire, disque, config déclarative, pare-feu nftables, ssh dropbear `-w`, sysctls,
      slot A/B) ; `ok|warn|fail` par ligne, `verdict: N ok, N warn, N fail`, code de sortie 1
      dès qu'un `fail` (utilisable en cron/healthcheck), JSON valide pour un agent externe
- [x] durcissement par défaut appliqué par `osctl apply` (idempotent, `diff` le montre) :
      `kernel.dmesg_restrict=1`, `kernel.kptr_restrict=2`, `net.ipv4.tcp_syncookies=1`,
      `net.ipv4.conf.all.rp_filter=1`, `vm.mmap_min_addr=65536` + persistance
      `/etc/sysctl.d/99-system.conf`
- [x] noyau reconstruit avec `CONFIG_SYN_COOKIES=y` (sans lui, pas de sysctl
      `net.ipv4.tcp_syncookies` -> durcissement incomplet) : `bzImage` #21, gcc-14
- [x] vérifié en VM (`out/boot_doctor.log`) : 9 ok / 0 warn / 0 fail, `doctor` rc=0,
      `nft delete table inet osctl` -> doctor `fail` rc=1, `osctl apply` répare -> rc=0
- [x] non-régression : `build/test-apply.sh` rejoué en v0.11 -> idempotence apply#2/#3 OK,
      ssh/nft/ports OK

**Paquets `.fpkg` + `osctl pkg` `[v0.12]`** (`bin/osctl`, `build/test-pkg.sh`,
sortie `out/boot_pkg.log`)

- [x] `osctl pkg pack` / `add` / `remove` / `list [--json]` / `info` en shell busybox pur
      (aucun python, aucun apt) ; base `/var/lib/fpkg/db.json` + un enregistrement par paquet
      dans `/var/lib/fpkg/db/<nom>.json`
- [x] vérifié en VM (`out/boot_pkg.log`, 22 assertions OK) : 3 paquets fabriqués **dans la
      VM**, `sha256` faux → refus, dep manquante (`app` → `libfoo`) → refus, install + binaire
      exécuté (`hello depuis un fpkg (test)`) + `/etc/system-hello.conf` en place, réinstall
      même version = « déjà installé », `list --json` = `["app","hello","libfoo"]`,
      suppression de `libfoo` refusée (`dépendances inverses: app`), `remove` × 3 → fichiers
      supprimés, `/var/lib/fpkg/db` vide, `db.json` = `{"packages":[]}`, `remove` d'un paquet
      absent → rc 1
- [x] bug attrapé au passage : `cp -a` (busybox) refuse de traverser `/usr` → `/system`
      (lien) → l'installation passe par `tar` dans `/`
- [x] noyau rebâti (#23, gcc-14) + initramfs complet refait (`build/build-local.sh`) :
      `out/bzImage` 4,3 Mo, `out/initramfs.cpio.gz` 3,5 Mo (busybox + dropbear + nft + osctl 0.12,
      uid/gid 0) — l'initramfs de `out/` avait été écrasé par une passe `build/build.sh` (sans
      dropbear, osctl 0.10) : remis d'aplomb, boot QEMU TCG OK
- [x] non-régression v0.12 : `build/test-doctor.sh` 9 ok / 0 warn / 0 fail, `build/test-apply.sh`
      idempotence apply#2/#3 + ssh/nft/ports OK

---

## 2. Userland minimal (busybox, musl, statique)

**`[v0.1]` (dans l'initramfs / rootfs)**
- [x] `busybox` statique : sh (ash), ls, cat, cp, mv, rm, mkdir, mount, umount, df, free, ps, kill, top, echo, sleep, date, dmesg, chmod, chown, ln, grep, sed, awk, head, tail, sort, uniq, wc, find, xargs, tar, gzip, gunzip, ip, ifconfig, udhcpc, wget, vi, ash, setsid, cttyhack, bc, nc, telnet
- [x] **liens symboliques** `/bin/*` → busybox (1 binaire = 400 commandes)
- [x] `/sbin/init` = busybox init (ou notre `/init` maison)
- [ ] `musl` (libc) pour les binaires compilés par nous

**À compiler pour nous `[v0.2]`** (paquets `.fpkg` maison)
- [x] `dropbear` 2024.86 statique (1,4 Mo, `build/dropbear.sh`) — clés uniquement
  (mot de passe/PAM/syslog désactivés ; `/etc/shadow` root verrouillé `!`)
  vérifié en VM : boot QEMU + `hostfwd` + login root par clé (`build/test-ssh.sh`)
- [ ] `openssl` (libcrypto pour TLS) ou `libressl`
- [x] `nftables` 1.1.1 userspace statique (`build/nft.sh`, 2,1 Mo, libmnl 1.0.5 +
  libnftnl 1.2.8 + nftables, mini-gmp, sans readline/json/xtables) — testé en VM
- [ ] `curl` (ou garder `wget` de busybox)
- [ ] `dnsmasq` (DHCP/DNS simple) ou `udhcp` de busybox + resolve
- [ ] `chrony` (heure exacte, critique en TLS/logs)
- [ ] `nginx` ou `lighttpd` (serveur web) — optionnel, en conteneur possible aussi
- [ ] `python3` (si on veut des scripts ; sinon tout en sh + binaire Go)
- [ ] `git` (optionnel)
- [ ] `ca-certificates` (racines TLS)

**Choix d'architecture**
- [ ] `/usr` fusionné (usrmerge), `/bin`→`/usr/bin`
- [ ] pas de systemd : `/etc/init.d/rcS` + un superviseur de service maison (`osctl service`)
- [ ] `/etc/system.yaml` embarqué

---

## 3. Init & boot

- [x] `/init` (initramfs) : monte `proc`, `sysfs`, `devtmpfs`, lit la cmdline
- [x] montage du root (`/dev/vda`) et `switch_root` (v0.7 : initramfs -> ext2 disque
  -> `/slots/<A|B>` -> `switch_root /mnt /system/sbin/init`)
- [x] `/etc/init.d/rcS` : hostname (depuis `system.yaml`), réseau **DHCP** (`udhcpc`,
  10.0.2.15/24 + route par défaut vérifiés en VM), clés SSH (dropbear, clés hôte
  persistées dans `/data/etc/dropbear`), `osctl boot-ok`
- [x] `osctl boot-ok` idempotent (relançable : remet `tries` à 0, réécrit `state.json`)
- [ ] logs précoces en RAM (`/dev/kmsg` + `dmesg`)
- [x] **console de secours** si le boot échoue (shell série sur ttyS0)
- [x] initramfs **compilé par nous** (cpio + gzip, uid/gid 0 forcés par
  `build/cpio_uid0.py`), 2,7 Mo avec dropbear (1,6 Mo sans)

---

## 4. Paquets — notre format `.fpkg`

- [x] format `.fpkg` (v0.12) : `tar.gz` = `meta.json` + `files.tar.gz` ; `meta.json` porte
      `name`, `version`, `arch`, `size`, `sha256` (celui de `files.tar.gz`), `deps[]`, `files[]`
      — `.tar.zst` dès que `zstd` sera dans l'image (busybox n'a pas `unzstd`)
- [x] `osctl pkg add <fichier|url> [sha256]` → sha256 vérifié (argument ou `<paquet>.sha256`),
      charge utile re-hachée, deps contrôlées, installation par `tar` dans `/`
      (`/usr /etc /bin /sbin` = liens vers `/system`), enregistrement dans `/var/lib/fpkg/db/<nom>.json`
      + `/var/lib/fpkg/db.json` ; réinstall de la même version = no-op, version différente = mise à jour
- [x] `osctl pkg remove <nom> [--force]` (fichiers supprimés + dossiers vides élagués,
      **refus** si un autre paquet déclare `<nom>` dans ses `deps`), `osctl pkg list [--json]`,
      `osctl pkg info <nom>`
- [x] `osctl pkg pack <dossier> <nom> <version> [dep1,dep2] [sortie.fpkg]` : fabrique le
      paquet depuis un arbre de fichiers (busybox `tar`/`gzip`, aucun outil hôte)
- [ ] signatures (ed25519) des paquets
- [ ] dépôt : `https://furaxos.dev/pkgs/<arch>/index.json` (plus tard)
- [x] gestion des **dépendances** simple : install refusée si une dep manque (ordre imposé),
      désinstallation refusée si un paquet en dépend (pas d'apt, pas de résolveur en boucle)

---

## 5. Mises à jour atomiques A/B (le vrai plus)

- [x] `/slots/A`, `/slots/B`, `/system` → lien vers slot actif (`/bin /sbin /etc /usr`
  sont des liens vers `/system/...`)
- [x] `/data` = volume persistant (sur le même ext2 disque : `/root`, `/var`, `/data`)
- [x] `osctl update <image.tar.gz> [sha256]` : vérifie le sha256, extrait dans le slot
  libre, arme le boot. **Images en `.tar.gz`** (busybox n'a pas `unzstd` ; `.tar.zst`
  à ajouter quand zstd sera dans l'image ou en binaire statique)
- [x] compteur d'essais (`/osctl/state.json` : `slot`, `tries`, `last_ok`, `version`)
- [x] `osctl boot-ok` dans `rcS` (après DHCP + dropbear) → marque le slot bon
- [x] si boot échoue (`tries` épuisé, 2 essais) → **retour automatique** au slot précédent
- [x] `osctl rollback [--reboot]` (retour manuel)
- [ ] signatures des images système

---

## 6. Configuration déclarative — `/etc/system.yaml`

- [x] `hostname` (appliqué par `osctl apply`, v0.10) — `timezone`/`locale` à venir
- [x] `users` (nom, groupe, clés ssh, shell `/bin/sh`) — créés par `osctl apply` (busybox adduser)
- [x] `ssh` (clés obligatoires, **root désactivé** via dropbear `-w`, mdp off)
- [x] `firewall` (ports tcp ouverts ; deny incoming par défaut) — redirections/NAT à venir
- [ ] `network` (dhcp / ip statique / IPv6)
- [ ] `services` (nom, type : `service` ou `container`, image, ports, volumes, env, restart)
- [ ] `backups` (chemin, destination, fréquence, rétention)
- [ ] `updates` (canal, auto, fenêtre horaire `03:00-05:00`, reboot ?)
- [ ] `monitor` (healthchecks, seuils disque/RAM)
- [x] `osctl apply` → converge (idempotent : 2e passe = 0 changement) · `osctl diff` → montre sans appliquer

---

## 7. Sécurité par défaut (rien à configurer)

- [x] clés seulement (`DROPBEAR_SVR_PASSWORD_AUTH 0`, pas de PAM, root `!` dans shadow)
- [x] **root SSH désactivé** (`dropbear -w` : `root@` → « No auth methods could be used ») ;
      accès par un utilisateur non-root déclaré dans `users:` (v0.10)
- [ ] sshd sur **socket** (activation à la demande) ou juste dropbear
- [x] **nftables** : deny incoming sauf ports déclarés (table `inet osctl`, policy drop) ;
      log des nouveaux scanners à venir
- [ ] ban d'IP après X échecs SSH (fail2ban-like maison, 5 lignes de sh)
- [ ] **mises à jour automatiques** de sécurité (fenêtre de nuit) + reboot planifié optionnel
- [x] sysctls durcis (v0.11, `osctl apply` + persistés dans `/etc/sysctl.d/99-system.conf`,
      vérifiés par `osctl doctor`) : `kernel.dmesg_restrict=1`, `kernel.kptr_restrict=2`,
      `net.ipv4.tcp_syncookies=1`, `net.ipv4.conf.all.rp_filter=1`, `vm.mmap_min_addr=65536`
- [ ] `/tmp` en `noexec,nosuid,nodev`, `/var` séparé
- [ ] pas de compte mot de passe par défaut ; pas de service inutile
- [ ] `umask 027` par défaut
- [ ] journal des actions admin (`/var/log/furax.log`)

---

## 8. Contrôle à distance (sans SSH)

- [ ] `osctl status --json` : uptime, CPU, RAM, disque, load, IP, slot, version, services
      (partiel : `status --json` existe depuis v0.1 — manque IP et services)
- [x] `osctl doctor` : diagnostic (v0.11 — noyau/image, horloge, RAM, disque, config,
      pare-feu, ssh, sysctls, slot ; DNS/certificats à ajouter)
- [ ] mini **agent HTTP** (`osctl agent` : port local ou socket unix) → `/status`, `/apply` (token)
- [ ] webhook optionnel (Telegram/Discord ntfy) sur incidents
- [ ] `osctl logs <service>` (tail + filtre)

---

## 9. Services applicatifs (la vraie raison d'un VPS)

- [ ] conteneurs : `podman` statique (rootless) ou `runc` + nos propres scénarios
- [ ] reverse-proxy intégré (Caddy/Nginx) + **TLS auto** (Let's Encrypt) sur un nom de domaine
- [ ] bases : `postgresql` / `sqlite` / `redis` optionnels en `.fpkg`
- [ ] sauvegardes : `restic`-like incremental local ou `tar` + envoi S3
- [ ] sites statiques / app Python / Node (si compat)
- [ ] cron simple (`crond` de busybox)
- [ ] mail (postfix) = NON (jamais dans l'image de base ; container si demandé)

---

## 10. Compatibilité (pour ne pas être seul au monde)

- [ ] `osctl compat on` : déball de `glibc` dans `/opt/furax/glibc` pour lancer des binaires précompilés
- [ ] `osctl compat on --docker` : le vrai Docker si l'utilisateur veut (container glibc)
- [ ] support **systemd units** en lecture pour garder les tutos (traduit en notre superviseur)
- [ ] `apt`/`dpkg` **jamais** installés (pas de dette)

---

## 11. Outillage développeur (dans l'image ou en `.fpkg`)

- [ ] `osctl shell` (accès rapide, shell de secours)
- [ ] `osctl init` (assistant premier boot : clé ssh, hostname, canal, services)
- [ ] `osctl deploy <dossier>` (envoie un site/app sur le VPS depuis ta machine)
- [ ] `osctl key add/remove/list`
- [ ] `osctl firewall allow/deny`
- [ ] `osctl domain set <domaine>` (certificat auto)
- [ ] version `--json` de toutes les commandes (scriptable)

---

## 12. Observabilité & santé

- [ ] `osctl status` + historique dans `/var/lib/fpkg/metrics.jsonl` (rotation 7 jours)
- [ ] alertes seuils (disque 90 %, RAM 95 %, service down) → `osctl alert`
- [ ] logs structurés (ts, service, niveau) dans `/var/log/<service>/`
- [x] `osctl doctor --json` (v0.11 : 9 contrôles, `ok|warn|fail`, rc=1 si `fail`)

---

## 13. Images livrables

- [ ] `furaxos-<ver>-x86_64.tar.zst` (rootfs) pour LXC/chroot/déballage
- [x] `furaxos-<ver>-x86_64.iso` (hybride BIOS/UEFI) pour installer/booter — v0.8, 17 Mo
      (`out/furaxos-0.11-x86_64.iso` reconstruite en v0.11 avec le noyau #21, 18 Mo,
      4 chemins de boot revalidés : `out/test_iso_v011.log`)
- [x] `bzImage` + `initramfs.cpio.gz` (boot direct QEMU) — `out/`, 4,3 Mo (noyau #23) +
      3,5 Mo (busybox + dropbear + nft + osctl 0.12, uid/gid 0)
- [ ] `furaxos-<ver>.img` (raw, pour VPS cloud)
- [x] cloud-config-like : `/data/system.yaml` injecté par le disque, copié dans
      `/etc/system.yaml` au boot puis convergé par `osctl apply` (v0.10)

---

## 14. Tests (sinon on ne sait pas si ça marche)

- [x] boot QEMU TCG (pas de KVM ici) : console ttyS0, vérifier `osctl status --json`
- [x] test A/B : simuler un `update` + rollback (`build/test-ab.sh` : update v2, boot B, boot-ok, image cassée -> rollback auto vers B)
- [x] test `osctl apply` idempotent (`build/test-apply.sh` : 2e/3e passe = 0 changement)
- [x] test ISO hybride : boot legacy + UEFI (`build/test-iso.sh` : CD-ROM BIOS/UEFI +
      cle USB BIOS/UEFI, 4 chemins OK)
- [x] test réseau v0.9 (`build/test-net.sh`, QEMU TCG + virtio-net user-net) : DHCP (udhcpc
      bail 10.0.2.15/24, gw 10.0.2.2, dns 10.0.2.3), ping gw/dns, DNS, HTTP/TCP wget OK ;
      IPv6 link-local + ping6 OK ; conntrack actif (count=0/max=2048)
- [x] test nftables (`build/test-net.sh`, `nft` statique dans l'initramfs) : table inet,
      chain filter input, regles counter (2 paquets ICMP comptés), nat postrouting
      masquerade, set ipv4_addr interval + element, `nft delete table` -> OK
- [x] tests de sécurité (`build/test-apply.sh`, sortie `out/test_apply_v010.log`) :
      login non-root par clé OK (uid 1000, hostname `furax-test`), `root@` refusé
      (« No auth methods could be used »), mot de passe refusé (dropbear sans auth mdp),
      port déclaré 8080 → HTTP 200, port non déclaré 9090 → TIMEOUT (drop nftables)
- [x] test diagnostic v0.11 (`build/test-doctor.sh`, sortie `out/boot_doctor.log`) :
      9 ok / 0 warn / 0 fail, sysctls `dmesg=1 kptr=2 syncookies=1 rp_filter=1 mmap_min=65536`,
      `/etc/sysctl.d/99-system.conf` créé, `nft delete table inet osctl` → doctor `fail` rc=1,
      `osctl apply` répare → rc=0, JSON validé par python json
- [x] test paquets v0.12 (`build/test-pkg.sh`, sortie `out/boot_pkg.log`) : 22 assertions OK
      (pack dans la VM, sha256 faux refusé, dep manquante refusée, install/exécution,
      réinstall idempotente, dep inverse refusée, remove → fichiers + base nettoyés,
      `osctl pkg list --json` validé par python json)

---

## 15. Site & docs (adoption)

- [ ] site `furaxos.dev` (ou furaxlabs) : 3 commandes pour booter, taille/boot en chiffres
- [ ] `docs/` : FROM_SCRATCH, DESIGN, CHECKLIST, ARCHITECTURE
- [ ] benchmark honnête vs Debian 12 (taille, RAM, boot, temps d'install)
- [ ] journal public des versions

---

## Ordre d'implémentation (ce qu'on fait d'abord)

1. **[v0.1]** noyau + busybox + initramfs + console série → boot QEMU (fait : v0.1→v0.7)
2. **[v0.1]** `osctl` CLI (status/config) — déjà commencé
3. **[v0.2]** rootfs sur disque ext4 + SSH dropbear + `osctl apply` (users/ssh/firewall)
4. **[v0.2]** `.fpkg` + `osctl pkg`
5. **[v0.3]** slots A/B + `osctl update`/`rollback`
6. **[v0.3]** conteneurs + proxy TLS auto
7. **[v1.0]** ISO hybride + couche cloud + site


## v0.13 — `fpkg` (gestionnaire de paquets façon apt)

- `bin/fpkg` : `sudo fpkg update | upgrade | install <nom|fichier.fpkg|url> | remove | list [--available] | search <mot> | show <nom> | clean | mkrepo <dossier>`
- depots : `/etc/fpkg/sources.list` (`deb <url-base>`), index `<url-base>/index.txt`
  (lignes `name|version|deps|sha256|fichier|description`) + `index.txt.sha256` verifie
- `install <nom>` : resout via l'index, installe d'abord les dependances manquantes, telecharge
  le `.fpkg` et delegue a `osctl pkg add` (sha256 verifie)
- `upgrade` : compare version installee vs index (`ver_gt` awk) et reinstalle les plus recentes
- `search` / `list --available` : une seule ligne par paquet (version la plus recente)
- `fpkg mkrepo <dir>` : genere `index.txt` + `.sha256` depuis les .fpkg d'un dossier
- root requis pour update/upgrade/install/remove/clean (message « sudo fpkg … ») ;
  `FPKG_TEST=1` + `FPKG_DB=<dir>` pour tester hors root
- rootfs : `/bin/fpkg` + `/etc/fpkg/sources.list` ajoutes par `build/mkrootfs.sh`
- test : `build/test-fpkg.sh` (mkrepo, depot HTTP local, update, search, show, list) — OK


## v0.14 — `fpkg convert` (.deb / Arch -> .fpkg) + zstd statique

- `bin/fpkg convert <fichier> [-o sortie.fpkg] [--keep-deps]`
  - `.deb` : `dpkg-deb -x` (busybox) + `dpkg-deb -e` -> control -> Package / Version / Depends / Description
  - Arch : `.pkg.tar.xz` (unxz) / `.pkg.tar.gz` / `.pkg.tar.zst` (zstd statique maison)
    meta lue dans `.PKGINFO` (pkgname, pkgver, pkgdesc, depend)
  - noms/versions normalises (Deja `a-z0-9._+-`), dependances d'origine listees mais **non importees**
    par defaut (elles viennent d'une autre distro) ; `--keep-deps` pour les conserver
  - sortie : `.fpkg` + `.fpkg.sha256`, meta.json avec `description`
- `zstd-static` (v1.5.6, 2,1 Mo, ELF statique) construit avec gcc-14 local -> copie dans
  `/usr/bin/zstd` du rootfs par `mkrootfs.sh`
- resultats de conversion testes :
  - `make_4.4.1-3_amd64.deb` -> make 4.4.1-3 (46 fichiers, deps libc6 avec --keep-deps)
  - `archhello-2.1-1-x86_64.pkg.tar.xz` -> archhello 2.1-1 (1 fichier, desc)
  - `make-4.4.1-2-x86_64.pkg.tar.zst` -> make 4.4.1-2 (37 fichiers, deps glibc,guile)


## v0.15 — `fpkg convert --install` / `--repo` + dépôt de démo

- `fpkg convert <pkg> --install` : convertit puis installe tout de suite (`osctl pkg add`)
- `fpkg convert <pkg> --repo <dir>` : convertit et range le `.fpkg` dans un dépôt local
  (recopie le `.sha256`, régénère `index.txt` via mkrepo)
- `build/mkrepo-demo.sh [dir]` : télécharge 3 petits .deb (hello, make, cowsay), les convertit
  et construit `build/work/repo-demo/` (index.txt) — servable par n'importe quel serveur web
- correctif : `+` autorisé dans le nom ET la version des paquets (.fpkg accepte `3.03+dfsg2-8`)


## v0.16 — `fpkg compat` : faire tourner les .deb convertis

But : `sudo fpkg compat` -> `sudo fpkg convert paquet.deb` -> `sudo fpkg install paquet.fpkg`

- `fpkg compat` telecharge libc6 (Debian 12 / glibc 2.36) + libgcc-s1, les convertit en .fpkg
  (via `convert_one`, deps ignorees) et les installe : `/lib/x86_64-linux-gnu/libc.so.6`,
  `/lib/x86_64-linux-gnu/ld-linux-x86-64.so.2` + `/lib64/ld-linux-x86-64.so.2` (lien absolu
  fourni par le .deb) -> les binaires dynamiques Debian trouvent leur loader + libs
- marqueur `/etc/system/compat` (glibc 2.36 - couche compat fpkg) ; idempotent (si deja la, ne refait rien)
- `fpkg install` affiche un indice si glibc absente : « sudo fpkg compat »
- verifie : conversion libc6.deb -> libc6.fpkg (285 fichiers, 12,8 Mo), charge utile avec
  lib/x86_64-linux-gnu/ld-linux-x86-64.so.2 + lib64/ld-linux-x86-64.so.2 (lien -> /lib/x86_64-linux-gnu/...)
