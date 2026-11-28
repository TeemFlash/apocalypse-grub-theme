#!/usr/bin/env bash
set -euo pipefail

project=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)
build=$(mktemp -d)
trap 'rm -rf -- "$build"' EXIT

cc -std=c11 -Os -Wall -Wextra -Werror -m64 -mcmodel=large -mno-red-zone \
    -mno-mmx -mno-sse -mno-sse2 -mno-3dnow -ffreestanding -fno-builtin \
    -fno-stack-protector -fno-pie -fno-pic -fno-asynchronous-unwind-tables \
    -fno-unwind-tables -fcf-protection=none \
    -c "$project/navigation/apocalypse_nav.c" -o "$build/apocalypse_nav.mod"
objcopy --remove-section=.comment --remove-section=.note.GNU-stack \
    "$build/apocalypse_nav.mod"
install -m 644 "$build/apocalypse_nav.mod" "$project/apocalypse/apocalypse_nav.mod"
printf '%s\n' 'Built apocalypse/apocalypse_nav.mod (GRUB 2.16, x86_64-efi).'
