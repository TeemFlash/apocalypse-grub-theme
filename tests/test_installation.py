#!/usr/bin/env python3
"""Exercise generation and transactions in temporary directories, without root."""
import importlib.util
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

PROJECT = Path(__file__).resolve().parents[1]
UUID = '01234567-89ab-cdef-0123-456789abcdef'
BASE_ENV = dict(os.environ, GRUB_DEVICE_UUID=UUID, GRUB_DEVICE_BOOT_UUID=UUID,
                GRUB_DEVICE='/dev/test1', GRUB_FS='ext2',
                GRUB_CMDLINE_LINUX='rootfstype=ext4',
                GRUB_CMDLINE_LINUX_DEFAULT='quiet test_option=1',
                GRUB_EARLY_INITRD_LINUX_STOCK='intel-ucode.img amd-ucode.img')
spec = importlib.util.spec_from_file_location('validate', PROJECT / 'config/validate.py')
validator = importlib.util.module_from_spec(spec)
spec.loader.exec_module(validator)


def write(path, text, executable=False):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text)
    if executable:
        path.chmod(0o755)


def sandbox_generator(path):
    # Redirect only file-existence checks; emitted GRUB paths remain unchanged.
    text = path.read_text().replace('[ -s "$image" ]', '[ -s "$TEST_ROOT$image" ]')
    text = text.replace('[ ! -e "/boot/$image" ]', '[ ! -e "$TEST_ROOT/boot/$image" ]')
    path.write_text(text)


class PackageTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name)
        self.project = self.root / 'project'
        shutil.copytree(PROJECT / 'config', self.project / 'config')
        sandbox_generator(self.project / 'config/09_apocalypse')
        for relative in ('etc/arch-release', 'etc/default/grub', 'etc/grub.d/10_linux',
                         'boot/vmlinuz-linux', 'boot/initramfs-linux.img',
                         'boot/intel-ucode.img'):
            write(self.root / relative, 'fixture\n')
        for directory in ('sys/firmware/efi', 'run/lock', 'var/lib', 'var/backups'):
            (self.root / directory).mkdir(parents=True, exist_ok=True)
        for module in ('gfxmenu', 'png', 'jpeg', 'halt', 'chain', 'gfxterm', 'efi_gop', 'ext2', 'search_fs_file', 'search_fs_uuid', 'part_gpt', 'fat', 'gzio', 'sleep'):
            write(self.root / f'boot/grub/x86_64-efi/{module}.mod', 'fixture')
        for asset in ('theme.txt', 'painting.png', 'carta-magna28.pf2', 'dejavu20.pf2', 'apocalypse_nav.mod'):
            write(self.project / 'apocalypse' / asset, 'fixture')
        for name in ('arch', 'windows', 'kali', 'poweroff'):
            write(self.project / f'apocalypse/icons/apocalypse-{name}.png', 'fixture')
        for name in ('c', 'e', 'n', 'ne', 'nw', 's', 'se', 'sw', 'w'):
            write(self.project / f'apocalypse/terminal_{name}.png', 'fixture')
        self.bin = self.root / 'bin'
        self.env = dict(BASE_ENV, TEST_ROOT=str(self.root), APOCALYPSE_TEST='yes',
                        pkgdatadir=str(self.root / 'lib'),
                        PATH=f'{self.bin}:{os.environ["PATH"]}')
        write(self.root / 'lib/grub-mkconfig_lib',
              'grub_quote() { cat; }\nuses_abstraction() { [ "${TEST_ABSTRACTION:-}" = "$2" ]; }\n')
        write(self.bin / 'findmnt', '#!/bin/sh\ncase "$*" in *FSTYPE*) echo ext4 ;; *) echo /dev/test1 ;; esac\n', True)
        write(self.bin / 'grub-probe', '#!/bin/sh\nexit 0\n', True)
        write(self.bin / 'chown', '#!/bin/sh\nexit 0\n', True)
        write(self.bin / 'sync', '#!/bin/sh\nexit 0\n', True)
        write(self.bin / 'grub-script-check', '#!/bin/sh\n'
              'if [ "${1:-}" = --version ]; then\n'
              '  printf "grub-script-check (GRUB) %s\\n" "${TEST_GRUB_VERSION:-2:2.16-1}"\n'
              f'else exec {shutil.which("grub-script-check")} "$@"; fi\n', True)
        write(self.bin / 'rm', '''#!/usr/bin/env python3
import os
from pathlib import Path
import sys
theme = Path(os.environ['TEST_ROOT']) / 'boot/grub/themes/apocalypse'
if os.environ.get('TEST_PARTIAL_REMOVE') and str(theme) in sys.argv[1:]:
    (theme / 'terminal_c.png').unlink()
    raise SystemExit(1)
os.execv('/usr/bin/rm', ['/usr/bin/rm', *sys.argv[1:]])
''', True)
        write(self.bin / 'grub-mkconfig', '''#!/usr/bin/env python3
import os
from pathlib import Path
import subprocess
import sys
root = Path(os.environ['TEST_ROOT'])
generator = root / 'etc/grub.d/09_apocalypse'
output = '# fixture configuration\\n'
if generator.exists():
    custom = subprocess.check_output([str(generator)], text=True)
    output += '### BEGIN /etc/grub.d/09_apocalypse ###\\n' + custom + '### END /etc/grub.d/09_apocalypse ###\\n'
uuid = os.environ['GRUB_DEVICE_UUID']
extra = os.environ['GRUB_CMDLINE_LINUX'] + ' ' + os.environ['GRUB_CMDLINE_LINUX_DEFAULT']
if os.environ.get('TEST_BAD_STOCK'):
    extra += ' changed=1'
output += f'### BEGIN /etc/grub.d/10_linux ###\\nmenuentry "Arch" {{\\n linux /boot/vmlinuz-linux root=UUID={uuid} rw {extra}\\n initrd /boot/intel-ucode.img /boot/initramfs-linux.img\\n}}\\n### END /etc/grub.d/10_linux ###\\n'
Path(sys.argv[2]).write_text(output)
if os.environ.get('TEST_MKCONFIG_FAILURE'):
    raise SystemExit(1)
''', True)
        self.stock = self.root / 'boot/grub/grub.cfg'
        subprocess.run([str(self.bin / 'grub-mkconfig'), '-o', str(self.stock)],
                       env=self.env, check=True)
        self.original = self.stock.read_bytes()
        self.protected = {name: (self.root / name).read_bytes() for name in
                          ('etc/default/grub', 'etc/grub.d/10_linux')}
        for name in ('install_theme.sh', 'uninstall_theme.sh'):
            text = (PROJECT / name).read_text()
            # No test-root option is exposed by the real privileged scripts.
            text = text.replace('[[ $EUID == 0 ]]', '[[ ${APOCALYPSE_TEST:-} == yes ]]')
            for prefix in ('/var/lib/', '/var/backups', '/boot/grub', '/run/lock/',
                           '/etc/arch-release', '/sys/firmware/efi', '/etc/default/grub'):
                text = text.replace(prefix, str(self.root) + prefix)
            text = text.replace('generator=/etc/grub.d/09_apocalypse',
                                f'generator={self.root}/etc/grub.d/09_apocalypse')
            text = text.replace('cp -a /etc/grub.d ', f'cp -a {self.root}/etc/grub.d ')
            text = text.replace('for image in /boot/vmlinuz-linux /boot/initramfs-linux.img;',
                                f'for image in {self.root}/boot/vmlinuz-linux {self.root}/boot/initramfs-linux.img;')
            write(self.project / name, text, True)

    def run_script(self, name='install_theme.sh', **changes):
        return subprocess.run([str(self.project / name)], env=dict(self.env, **changes),
                              capture_output=True, text=True)

    def generate(self, **changes):
        return subprocess.run([str(self.project / 'config/09_apocalypse')],
                              env=dict(self.env, **changes), capture_output=True,
                              text=True, check=True)

    def assert_protected(self):
        for name, data in self.protected.items():
            self.assertEqual((self.root / name).read_bytes(), data)

    def assert_uninstalled(self):
        for name in ('etc/grub.d/09_apocalypse', 'boot/grub/apocalypse.cfg',
                     'boot/grub/themes/apocalypse', 'var/lib/apocalypse-grub-theme'):
            self.assertFalse((self.root / name).exists(), name)
        self.assert_protected()

    def test_current_args_optional_microcode_and_syntax(self):
        output = self.generate().stdout
        self.assertIn(f'root=UUID={UUID} rw rootfstype=ext4 quiet test_option=1', output)
        self.assertIn('initrd /boot/intel-ucode.img /boot/initramfs-linux.img', output)
        self.assertIn("echo 'Loading Arch Linux kernel...'\n    linux /boot/vmlinuz-linux", output)
        self.assertIn("echo 'Loading initial ramdisk...'\n    initrd /boot/intel-ucode.img", output)
        self.assertIn('if [ -f $prefix/themes/apocalypse/apocalypse_nav.mod ]; then', output)
        self.assertIn('insmod $prefix/themes/apocalypse/apocalypse_nav.mod\n        if [ "$apocalypse_navigation_loaded" = 1 ]; then\n            configfile $prefix/apocalypse.cfg\n        fi', output)
        subprocess.run(['grub-script-check'], input=output, text=True, check=True)
        future = self.generate(GRUB_CMDLINE_LINUX_DEFAULT='quiet future=2').stdout
        self.assertIn('future=2', future)
        self.assertNotIn('test_option=1', future)
        self.assertIn('set gfxpayload=text', self.generate(GRUB_GFXPAYLOAD_LINUX='text').stdout)
        (self.root / 'boot/intel-ucode.img').unlink()
        self.assertIn('initrd /boot/initramfs-linux.img', self.generate().stdout)
        write(self.root / 'boot/amd-ucode.img', 'fixture')
        self.assertIn('initrd /boot/amd-ucode.img /boot/initramfs-linux.img', self.generate().stdout)

    def test_unsupported_layouts_fall_back(self):
        cases = ({'GRUB_DEVICE_UUID': ''}, {'GRUB_DEVICE_UUID': "bad'uuid"},
                 {'GRUB_DEVICE_BOOT_UUID': 'other'}, {'GRUB_FS': 'btrfs'},
                 {'GRUB_DISABLE_LINUX_UUID': 'true'}, {'TEST_ABSTRACTION': 'cryptodisk'},
                 {'GRUB_EARLY_INITRD_LINUX_CUSTOM': '../outside'})
        for changes in cases:
            with self.subTest(changes=changes):
                result = self.generate(**changes)
                self.assertEqual(result.stdout, '')
                self.assertIn('retaining the stock menu', result.stderr)
        (self.root / 'boot/vmlinuz-linux').unlink()
        self.assertEqual(self.generate().stdout, '')

    def test_config_has_four_entries_and_file_discovery(self):
        menu = (PROJECT / 'config/apocalypse.cfg').read_text()
        subprocess.run(['grub-script-check', str(PROJECT / 'config/apocalypse.cfg')], check=True)
        self.assertEqual(len(validator.commands(menu, 'menuentry')), 4)
        self.assertLess(menu.index('insmod efi_gop'), menu.index('terminal_output gfxterm'))
        self.assertIn('set default=apocalypse-arch\n', menu)
        self.assertIn('set timeout=15\n', menu)
        for loader in ('/EFI/Microsoft/Boot/bootmgfw.efi', '/EFI/kali/grubx64.efi'):
            self.assertIn(f'search --no-floppy --file --set=root {loader}', menu)
        for message, command in (
            ('Starting Windows...', 'chainloader /EFI/Microsoft/Boot/bootmgfw.efi'),
            ('Starting Kali Linux...', 'chainloader /EFI/kali/grubx64.efi'),
            ('Powering off...', 'halt'),
        ):
            self.assertIn(f"echo '{message}'\n{command}", "\n".join(line.strip() for line in menu.splitlines()))
        self.assertNotIn('--fs-uuid', menu)

    def test_install_and_uninstall(self):
        result = self.run_script()
        self.assertEqual(result.returncode, 0, result.stderr)
        validator.validate(self.stock.read_text())
        self.assert_protected()
        # Regeneration during uninstall must use current arguments.
        result = self.run_script('uninstall_theme.sh', GRUB_CMDLINE_LINUX_DEFAULT='new_option=2')
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assert_uninstalled()
        self.assertIn('new_option=2', self.stock.read_text())
        self.assertNotIn('apocalypse.cfg', self.stock.read_text())

    def test_existing_theme_is_not_overwritten(self):
        marker = self.root / 'boot/grub/themes/apocalypse/precious.txt'
        write(marker, 'keep')
        result = self.run_script()
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(marker.read_text(), 'keep')
        self.assertEqual(self.stock.read_bytes(), self.original)

    def test_missing_navigation_module_is_not_installed(self):
        (self.project / 'apocalypse/apocalypse_nav.mod').unlink()
        result = self.run_script()
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('apocalypse_nav.mod', result.stderr)
        self.assertEqual(self.stock.read_bytes(), self.original)
        self.assert_uninstalled()

    def test_unsupported_grub_version_is_not_installed(self):
        result = self.run_script(TEST_GRUB_VERSION='2.12')
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('GRUB 2.16', result.stderr)
        self.assertEqual(self.stock.read_bytes(), self.original)
        self.assert_uninstalled()

    def test_failed_generation_rolls_back(self):
        for changes in ({'TEST_MKCONFIG_FAILURE': '1'}, {'TEST_BAD_STOCK': '1'}):
            with self.subTest(changes=changes):
                result = self.run_script(**changes)
                self.assertNotEqual(result.returncode, 0)
                self.assertEqual(self.stock.read_bytes(), self.original)
                self.assert_uninstalled()

    def test_failed_uninstall_rolls_back(self):
        result = self.run_script()
        self.assertEqual(result.returncode, 0, result.stderr)
        installed = self.stock.read_bytes()
        result = self.run_script('uninstall_theme.sh', TEST_MKCONFIG_FAILURE='1')
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(self.stock.read_bytes(), installed)
        check = subprocess.run(['sha256sum', '--check', '--quiet',
                                str(self.root / 'var/lib/apocalypse-grub-theme/installed.sha256')],
                               capture_output=True)
        self.assertEqual(check.returncode, 0, check.stderr)
        self.assert_protected()

    def test_partial_uninstall_removal_rolls_back(self):
        result = self.run_script()
        self.assertEqual(result.returncode, 0, result.stderr)
        installed = self.stock.read_bytes()
        result = self.run_script('uninstall_theme.sh', TEST_PARTIAL_REMOVE='1')
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(self.stock.read_bytes(), installed)
        check = subprocess.run(['sha256sum', '--check', '--quiet',
                                str(self.root / 'var/lib/apocalypse-grub-theme/installed.sha256')],
                               capture_output=True)
        self.assertEqual(check.returncode, 0, check.stderr)
        self.assert_protected()

    def test_modified_installation_is_not_removed(self):
        result = self.run_script()
        self.assertEqual(result.returncode, 0, result.stderr)
        theme = self.root / 'boot/grub/themes/apocalypse/theme.txt'
        theme.write_text('keep edited theme')
        result = self.run_script('uninstall_theme.sh')
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(theme.read_text(), 'keep edited theme')


if __name__ == '__main__':
    unittest.main()
