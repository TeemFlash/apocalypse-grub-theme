# Apocalypse GRUB Theme

Four horsemen, four choices. A GRUB menu inspired by Viktor Vasnetsov's *Four Horsemen of the Apocalypse* (1887), with gothic lettering, a softly lit selection and a carved-gold terminal frame.

![Apocalypse GRUB menu with Death selected](assets/theme-preview.png)

[Installation](#installation) · [Controls](#controls) · [Customization](#customization) · [Uninstall](#uninstall) · [Credits](CREDITS.md)

| Rider | Action |
| --- | --- |
| Death | Arch Linux |
| Famine | Windows |
| War | Kali Linux |
| Pestilence | Power off |

Arch Linux is selected by default and starts after **15 seconds** without keyboard input. Pressing a key cancels the countdown. The selected rider stays bright while the surrounding painting darkens.

The terminal has its own frame, with angels, the lamb and seven seals, ruins and four medallions.

![Decorative frame around GRUB terminal output](assets/terminal-preview.png)

The previews show the interface in a 1920 × 1080 UEFI virtual machine. The terminal screenshot uses sample boot messages.

After Enter, the frame shows GRUB messages while it loads the Arch kernel and initial ramdisk, or starts an EFI loader. These messages can be brief on a fast disk. Once control passes to the operating system, its own console or splash screen takes over; Linux startup and shutdown logs do not appear inside the GRUB frame. The theme preserves your existing kernel arguments, including `quiet` and `loglevel` settings.

## Installation

### Supported setup

The installer targets **Arch Linux with GRUB 2.16 on x86-64 UEFI**, with an unencrypted ext4 root filesystem and `/boot` on that same filesystem. It uses the standard `linux` kernel package. Other GRUB versions need a navigation-module compatibility review; other distributions, encrypted storage, LVM, RAID, Btrfs and a separate `/boot` need a different boot configuration.

The artwork and terminal geometry are built for **1920 × 1080**. Automatic scaling to other resolutions is not implemented. Check that your firmware offers this mode with `videoinfo` in the GRUB console before installing.

### Install script

Clone the repository:

```sh
git clone https://github.com/TeemFlash/apocalypse-grub-theme.git
cd apocalypse-grub-theme
```

Install the build dependencies:

```sh
sudo pacman -S --needed grub git python librsvg fontconfig gcc binutils
```

Build the theme and install it:

```sh
python3 scripts/build.py
sudo ./install_theme.sh
```

The installer checks the supported storage layout and Arch boot entry, backs up the affected files, then regenerates and validates the GRUB configuration. It prints the backup path. A failed installation rolls back its changes; the script does not reboot the computer.

Existing GRUB defaults, standard generators and EFI boot files are preserved. The installer refuses to overwrite an existing Apocalypse installation.

### Installed files

| Path | Purpose |
| --- | --- |
| `/boot/grub/themes/apocalypse/` | Painting, selection layers, fonts, terminal frame and navigation module |
| `/boot/grub/apocalypse.cfg` | Four-rider menu |
| `/etc/grub.d/09_apocalypse` | Arch boot function and entry into the theme |
| `/boot/grub/grub.cfg` | Regenerated GRUB configuration |
| `/var/lib/apocalypse-grub-theme/` | Installed file hashes and backup location |

Arch's kernel arguments are read from the current GRUB defaults whenever `grub-mkconfig` runs. Windows and Kali use their own EFI loaders. If an EFI loader cannot be found, its menu entry reports the failure.

## Controls

| Key | Action |
| --- | --- |
| Left / Right | Select the previous / next rider |
| Up / Down | Select the previous / next rider |
| Enter | Run the selected action |
| C | Open the GRUB console |
| E | Edit the selected menu entry |
| Esc | Return to the standard GRUB menu |
| Ctrl + X | Boot an entry from the editor |

Left and Right change the highlighted rider without starting an operating system. Selection stops at the first and last rider. Enter runs the selected action; any navigation key cancels the countdown.

The small `apocalypse_nav` module changes arrow handling only while the graphical rider menu is visible. The console, entry editor and standard menu retain their normal keys. It loads into the existing GRUB; no second bootloader or replacement EFI executable is installed. If the module cannot load, the standard menu remains available. Mouse input is not implemented.

The themed Arch entry calls a boot function, so pressing E there shows the function call. To change kernel arguments for one boot, press **Esc**, select the standard Arch entry and press **E**. The Esc shortcut is intentionally absent from the painting.

The main menu uses words instead of arrows and countdown digits because the supplied Carta Magna demo font has a limited glyph set. The automatic-start message disappears when the countdown is cancelled.

## Retained frame after Linux starts

If the GRUB frame reappears during login or shutdown, Linux may be preserving the bootloader's framebuffer because console takeover is deferred. The kernel's [`fbcon=nodefer` option](https://docs.kernel.org/fb/fbcon.html#c-boot-options) makes the console take over immediately.

For an affected system, append `fbcon=nodefer` to the existing `GRUB_CMDLINE_LINUX_DEFAULT` in `/etc/default/grub`, preserving its other arguments, then run `sudo grub-mkconfig -o /boot/grub/grub.cfg`. This can show a blank console or cursor earlier in startup. To undo it, remove only that argument and regenerate the configuration. The theme installer does not add it automatically.

## Customization

Edit the sources, then run `python3 scripts/build.py` to regenerate the contents of `apocalypse/`.

| File | Change |
| --- | --- |
| `assets/sources/background.png` | Main painting |
| `assets/sources/frame.png` | Decorative terminal frame |
| `scripts/build.py` | Rider labels, highlight positions, colors and layout |
| `config/apocalypse.cfg` | Menu actions, default selection and timeout |
| `config/09_apocalypse` | Arch boot generation |
| `navigation/` | Menu-only horizontal keyboard navigation |

Keep the rider order, menu classes and selection images aligned when changing the actions. The terminal frame is split into nine pieces with matching dimensions; changing only its width or height can distort the frame or leave too little room for text.

If you change the default entry, update the automatic-start message in the builder too.

Changing the display resolution requires rebuilding the selection layers and adjusting the menu, font and terminal dimensions together. Changing only `GRUB_GFXMODE` is not enough.

<details>
<summary>Development checks</summary>

After building the assets, run:

```sh
sudo pacman -S --needed python-pillow
python3 scripts/check_assets.py
python3 tests/test_installation.py
cc -std=c11 -Wall -Wextra -Werror tests/test_navigation.c -o /tmp/test-apocalypse-navigation
/tmp/test-apocalypse-navigation
```

The checks cover navigation key handling and cleanup, image geometry, readable terminal dimensions, configuration generation and installation rollback in temporary directories. They do not install the theme or boot an operating system.

</details>

## Uninstall

```sh
sudo ./uninstall_theme.sh
```

The uninstaller verifies the installed files, removes the files owned by this installation and regenerates the standard menu from the current system configuration. It does not restore an old kernel list. If an installed file has changed since installation, review that change before removing it.

## Project layout

```text
apocalypse/         Built GRUB theme
assets/             Preview images
  sources/          Painting and frame sources
config/             GRUB menu and generator
fonts/              Font sources and their licenses
navigation/         GRUB navigation module source and build script
scripts/            Theme builder
tests/              Installation checks
install_theme.sh    Installer
uninstall_theme.sh  Uninstaller
```

## Credits and font terms

The lettering uses **Carta Magna Line by deFharo**, downloaded from [1001Fonts](https://www.1001fonts.com/carta-magna-line-font.html). It is supplied under the author's personal-use terms; see the original [font license](fonts/carta-magna/LICENSE.pdf). Attribution does not change those terms.

The terminal uses DejaVu Sans Mono. Artwork references, font credits and documentation inspiration are listed in [CREDITS.md](CREDITS.md). Third-party fonts retain their own licenses.
