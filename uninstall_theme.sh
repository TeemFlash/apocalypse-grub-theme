#!/usr/bin/env bash
set -euo pipefail

state=/var/lib/apocalypse-grub-theme
theme=/boot/grub/themes/apocalypse
generator=/etc/grub.d/09_apocalypse
nested=/boot/grub/apocalypse.cfg
fail() { printf '%s\n' "$*" >&2; exit 1; }
[[ $EUID == 0 ]] || fail 'Run this script with sudo.'
[[ $# == 0 ]] || fail 'Usage: sudo ./uninstall_theme.sh'
exec 9>/run/lock/apocalypse-grub-theme.lock
flock -n 9 || fail 'Another installation is running.'
[[ -f $state/installed.sha256 && ! -L $state ]] || fail 'No installation owned by this package was found.'
sha256sum --check --quiet "$state/installed.sha256" || fail 'Installed files were modified; refusing to remove them.'
[[ -z $(find "$theme" -type l -print -quit) ]] || fail 'Installed theme contains unexpected symlinks.'
# Do not remove extra files added after installation.
expected=$(wc -l < "$state/installed.sha256")
actual=$(find "$theme" -type f | wc -l)
[[ $expected == $((actual + 2)) ]] || fail 'Installed theme contains unexpected files.'
backup=$(mktemp -d /var/backups/apocalypse-grub-theme-uninstall-XXXXXXXX)
chmod 700 "$backup"
cp -a /boot/grub/grub.cfg "$backup/grub.cfg"
cp -a "$generator" "$nested" "$theme" "$state" "$backup/"
staged=$(mktemp /boot/grub/.apocalypse-XXXXXXXX.cfg)
committed=0
cleanup() {
    result=$?
    trap - EXIT
    if [[ $committed == 0 ]]; then
        cp -a "$backup/09_apocalypse" "$generator"
        cp -a "$backup/apocalypse.cfg" "$nested"
        cp -a "$backup/apocalypse" /boot/grub/themes/
        cp -a "$backup/apocalypse-grub-theme" /var/lib/
        cp -a "$backup/grub.cfg" "$staged"
        mv -f -- "$staged" /boot/grub/grub.cfg
        printf 'Uninstall failed; installed menu restored. Backup: %s\n' "$backup" >&2
    fi
    rm -f -- "$staged" "$staged.new"
    exit "$result"
}
trap cleanup EXIT
trap 'exit 130' INT
trap 'exit 143' TERM
rm -- "$generator"
grub-mkconfig -o "$staged"
grub-script-check "$staged"
grep -Fq '### BEGIN /etc/grub.d/10_linux ###' "$staged" || fail 'Stock Arch menu is missing.'
! grep -Fq 'configfile $prefix/apocalypse.cfg' "$staged" || fail 'The generated menu still uses Apocalypse.'
chmod 600 "$staged"
mv -f -- "$staged" /boot/grub/grub.cfg
sync /boot/grub/grub.cfg
rm -f -- "$nested"
rm -rf -- "$theme" "$state"
committed=1
printf 'Apocalypse removed. The current stock menu was regenerated. Backup: %s\nNo reboot performed.\n' "$backup"
