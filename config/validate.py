#!/usr/bin/env python3
"""Compare the generated Arch commands with the independent stock entry."""
from pathlib import Path
import shlex
import sys


def commands(text, command):
    result = []
    for line in text.splitlines():
        tokens = shlex.split(line, comments=True)
        if tokens and tokens[0] == command:
            result.append(tokens)
    return result


def section(text, name):
    return text.split(f'### BEGIN /etc/grub.d/{name} ###\n', 1)[1].split(
        f'### END /etc/grub.d/{name} ###', 1)[0]


def validate(generated):
    custom = section(generated, '09_apocalypse')
    stock = section(generated, '10_linux')
    for command in ('linux', 'initrd'):
        ours = commands(custom, command)
        if len(ours) != 1 or ours[0] not in commands(stock, command):
            raise ValueError(f'{command} differs from the stock Arch entry')
    if commands(custom, 'linux')[0][1] != '/boot/vmlinuz-linux':
        raise ValueError('Unexpected Arch kernel path')
    if 'configfile $prefix/apocalypse.cfg' not in custom:
        raise ValueError('Nested menu is missing')
    if generated.index('09_apocalypse') >= generated.index('10_linux'):
        raise ValueError('Nested menu must precede the stock menu')


if __name__ == '__main__':
    if len(sys.argv) != 2:
        raise SystemExit('Usage: validate.py generated-grub.cfg')
    try:
        validate(Path(sys.argv[1]).read_text())
    except (IndexError, ValueError) as error:
        raise SystemExit(f'Validation failed: {error}') from error
    print('Arch kernel and initrd commands match the stock menu.')
