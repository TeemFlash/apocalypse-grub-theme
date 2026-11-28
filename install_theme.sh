#!/usr/bin/env bash
set -euo pipefail

project=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)
state=/var/lib/apocalypse-grub-theme
theme=/boot/grub/themes/apocalypse
generator=/etc/grub.d/09_apocalypse
nested=/boot/grub/apocalypse.cfg
fail() { printf '%s\n' "$*" >&2; exit 1; }
[[ $EUID == 0 ]] || fail 'Run this script with sudo.'
[[ $# == 0 ]] || fail 'Usage: sudo ./install_theme.sh'
for command in grub-mkconfig grub-script-check grub-probe python3 findmnt flock sha256sum; do
    command -v "$command" >/dev/null || fail "Missing command: $command"
done
grub-script-check --version | grep -Eq '\(GRUB\) ([0-9]+:)?2\.16(-[^ ]+)?$' || fail 'The navigation module supports GRUB 2.16 on x86_64-efi.'
exec 9>/run/lock/apocalypse-grub-theme.lock
flock -n 9 || fail 'Another installation is running.'
[[ -f /etc/arch-release && -d /sys/firmware/efi ]] || fail 'This installer supports Arch Linux booted in UEFI mode.'
[[ $(findmnt -n -o FSTYPE /) == ext4 ]] || fail 'The root filesystem must be ext4.'
[[ $(findmnt -n -o SOURCE --target /) == "$(findmnt -n -o SOURCE --target /boot)" ]] || fail '/boot must be on the root filesystem.'
[[ -z $(grub-probe --target=abstraction /) ]] || fail 'Encrypted, LVM and RAID roots are not supported.'
[[ -s /boot/grub/grub.cfg && ! -L /boot/grub/grub.cfg ]] || fail 'An existing regular GRUB configuration is required.'
for target in "$state" "$theme" "$generator" "$nested"; do
    [[ ! -e $target && ! -L $target ]] || fail "Already exists; no files were replaced: $target"
done
for image in /boot/vmlinuz-linux /boot/initramfs-linux.img; do
    [[ -s $image ]] || fail "Missing kernel file: $image"
done
for module in gfxmenu png jpeg halt chain gfxterm efi_gop ext2 search_fs_file search_fs_uuid part_gpt fat gzio sleep; do
    [[ -s /boot/grub/x86_64-efi/$module.mod ]] || fail "Missing GRUB module: $module"
done
for asset in theme.txt painting.png carta-magna28.pf2 dejavu20.pf2 apocalypse_nav.mod \
    icons/apocalypse-{arch,windows,kali,poweroff}.png terminal_{c,e,n,ne,nw,s,se,sw,w}.png; do
    [[ -s "$project/apocalypse/$asset" ]] || fail "Missing theme asset: $asset; run python3 scripts/build.py first."
done
[[ -z $(find "$project/apocalypse" -type l -print -quit) ]] || fail 'The theme payload must not contain symlinks.'
bash -n "$project/config/09_apocalypse"
grub-script-check "$project/config/apocalypse.cfg"
grub-script-check /boot/grub/grub.cfg
install -d -m 755 /var/backups /boot/grub/themes
backup=$(mktemp -d /var/backups/apocalypse-grub-theme-XXXXXXXX)
chmod 700 "$backup"
cp -a /boot/grub/grub.cfg "$backup/grub.cfg"
# The backup is evidence; stock generators and defaults remain in place.
cp -a /etc/grub.d "$backup/grub.d"
cp -a /etc/default/grub "$backup/default-grub"
[[ ! -d /etc/default/grub.d ]] || cp -a /etc/default/grub.d "$backup/default-grub.d"
staged=$(mktemp /boot/grub/.apocalypse-XXXXXXXX.cfg)
committed=0
cleanup() {
    result=$?
    trap - EXIT
    if [[ $committed == 0 ]]; then
        cp -a "$backup/grub.cfg" "$staged"
        mv -f -- "$staged" /boot/grub/grub.cfg
        rm -f -- "$generator" "$nested"
        rm -rf -- "$theme" "$state"
        printf 'Installation failed; previous menu restored. Backup: %s\n' "$backup" >&2
    fi
    rm -f -- "$staged" "$staged.new"
    exit "$result"
}
trap cleanup EXIT
trap 'exit 130' INT
trap 'exit 143' TERM
install -d -m 700 "$state"
cp -a "$project/apocalypse" "$theme"
chown -R root:root "$theme"
find "$theme" -type d -exec chmod 755 {} +
find "$theme" -type f -exec chmod 644 {} +
install -m 755 "$project/config/09_apocalypse" "$generator"
install -m 644 "$project/config/apocalypse.cfg" "$nested"
grub-mkconfig -o "$staged"
grub-script-check "$staged"
python3 "$project/config/validate.py" "$staged"
# Refuse a generated menu that omits an existing stock script's output section.
while IFS= read -r marker; do
    [[ $marker == '### BEGIN /etc/grub.d/09_apocalypse ###' ]] && continue
    grep -Fqx -- "$marker" "$staged" || fail "Stock menu section disappeared: $marker"
done < <(grep '^### BEGIN /etc/grub.d/' "$backup/grub.cfg")
{ printf '%s\0' "$generator" "$nested"; find "$theme" -type f -print0; } |
    sort -z | xargs -0 sha256sum > "$state/installed.sha256"
printf '%s\n' "$backup" > "$state/backup"
chmod 600 "$staged"
mv -f -- "$staged" /boot/grub/grub.cfg
sync /boot/grub/grub.cfg
committed=1
printf 'Apocalypse installed. Arch starts after 15 seconds. Backup: %s\nNo reboot performed.\n' "$backup"
