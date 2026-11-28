# Horizontal menu navigation

`apocalypse_nav.mod` adds Left/Right selection to the Apocalypse graphical menu.
It loads alongside the installed GRUB modules; it does not replace GRUB, its EFI
executable, or `normal.mod`.

The module delegates rendering to GRUB's existing graphical menu. Once that
viewer opens successfully, it translates Left to Up and Right to Down on the
active input terminals. A companion menu viewer restores the original input
callbacks when GRUB leaves the menu, including entry execution, Escape, the
command line, the editor, and automatic boot. Other keys pass through unchanged.
The mapping requires `apocalypse_navigation=1` and the exact theme path
`$prefix/themes/apocalypse/theme.txt`.

The module stays loaded for the boot session so its rendering callback cannot be
unloaded while GRUB still references it. It remains inactive outside this theme.
Successful initialization exports `apocalypse_navigation_loaded=1`. The menu
configuration checks this signal before opening the theme, since `insmod` alone
does not reliably report a missing module through a GRUB `if` statement.

## Build and check

Requires a C compiler and GNU binutils on x86-64 Linux:

```sh
bash navigation/build.sh
cc -std=c11 -Wall -Wextra -Werror tests/test_navigation.c -o /tmp/test-apocalypse-navigation
/tmp/test-apocalypse-navigation
```

The build is offline and produces `apocalypse/apocalypse_nav.mod`. It preserves
the module entry-point symbols and uses the x86-64 GRUB calling convention and
relocation model.

## Compatibility and sources

The header contains the small set of ABI declarations used by this module,
from the official [GRUB 2.16 source tree](https://gitlab.freedesktop.org/gnu-grub/grub/-/tree/grub-2.16):

- [term.h](https://gitlab.freedesktop.org/gnu-grub/grub/-/blob/grub-2.16/include/grub/term.h): input terminal structure and key codes.
- [menu_viewer.h](https://gitlab.freedesktop.org/gnu-grub/grub/-/blob/grub-2.16/include/grub/menu_viewer.h): viewer lifecycle and graphical menu hook.
- [dl.h](https://gitlab.freedesktop.org/gnu-grub/grub/-/blob/grub-2.16/include/grub/dl.h): module entry points, metadata and reference counting.
- [normal.h](https://gitlab.freedesktop.org/gnu-grub/grub/-/blob/grub-2.16/include/grub/normal.h) and [err.h](https://gitlab.freedesktop.org/gnu-grub/grub/-/blob/grub-2.16/include/grub/err.h): exit state and error codes.
- [env.h](https://gitlab.freedesktop.org/gnu-grub/grub/-/blob/grub-2.16/include/grub/env.h): initialization signal and theme settings.
- [menu.c](https://gitlab.freedesktop.org/gnu-grub/grub/-/blob/grub-2.16/grub-core/normal/menu.c): menu event handling and viewer cleanup.

The target is GRUB 2.16 on x86_64-efi. Other versions and platforms require ABI
review and testing. Secure Boot policies that prohibit external modules can
prevent loading this module; the installer must retain the ordinary menu.

Only terminals present when the graphical menu opens are wrapped. Firmware USB
keyboards delivered through the EFI console use the same wrapped terminal.
Direct GRUB USB keyboard terminals registered later are outside this scope.

Code in this directory is licensed under [GPL-3.0-or-later](LICENSE). The theme
artwork and bundled fonts retain their separately documented terms.
