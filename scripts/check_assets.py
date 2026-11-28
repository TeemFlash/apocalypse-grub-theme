#!/usr/bin/env python3
"""Check the fixed-size theme and GRUB terminal's minimum text area."""
from pathlib import Path
import re
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
THEME = ROOT / 'apocalypse'
RIDERS = {'apocalypse-arch', 'apocalypse-windows', 'apocalypse-kali', 'apocalypse-poweroff'}


def check():
    icons = {p.stem: p for p in (THEME / 'icons').glob('*.png')}
    assert set(icons) == RIDERS, 'Exactly four rider images are required'
    for name, path in icons.items():
        with Image.open(path) as picture:
            assert picture.size == (1920, 1080) and picture.mode == 'RGBA', name
        assert 'Esc' not in (ROOT / 'build' / f'{name}.svg').read_text(), name
    assert (ROOT / 'assets/sources/background.png').read_bytes() == (THEME / 'painting.png').read_bytes()

    boxes = {
        'nw': (0, 0, 224, 189), 'n': (224, 0, 1120, 189), 'ne': (1120, 0, 1344, 189),
        'w': (0, 189, 224, 686), 'c': (224, 189, 1120, 686), 'e': (1120, 189, 1344, 686),
        'sw': (0, 686, 224, 896), 's': (224, 686, 1120, 896), 'se': (1120, 686, 1344, 896),
    }
    assert {p.stem.removeprefix('terminal_') for p in THEME.glob('terminal_*.png')} == set(boxes)
    reference = Image.open(ROOT / 'build/terminal-source.png').convert('RGBA')
    for name, box in boxes.items():
        with Image.open(THEME / f'terminal_{name}.png') as picture:
            assert picture.size == (box[2] - box[0], box[3] - box[1]), name
            assert picture.convert('RGBA').tobytes() == reference.crop(box).tobytes(), name
    center = Image.open(THEME / 'terminal_c.png').convert('RGBA')
    assert center.getextrema() == ((0, 0), (0, 0), (0, 0), (255, 255))
    assert reference.getpixel((0, 0))[3] < 32, 'Frame exterior must remain transparent'
    assert reference.crop((214, 182, 1130, 693)).getchannel('A').getextrema() == (255, 255), \
        'The inner shadow and all four center seams must be opaque'

    data = (THEME / 'dejavu20.pf2').read_bytes()
    sections, pos = {}, 0
    while pos + 8 <= len(data):
        tag, length = data[pos:pos + 4], int.from_bytes(data[pos + 4:pos + 8], 'big')
        pos += 8
        if tag == b'DATA':
            break
        assert pos + length <= len(data), 'Truncated PF2 font'
        sections[tag] = data[pos:pos + length]
        pos += length
    assert sections[b'FILE'] == b'PFF2'
    index = sections[b'CHIX']
    assert len(index) % 9 == 0
    entry = next(index[i:i + 9] for i in range(0, len(index), 9)
                 if int.from_bytes(index[i:i + 4], 'big') == ord('M'))
    offset = int.from_bytes(entry[5:9], 'big')
    assert entry[4] == 0 and offset + 10 <= len(data)
    advance = int.from_bytes(data[offset + 8:offset + 10], 'big')
    max_height = int.from_bytes(sections[b'MAXH'], 'big')
    theme = (THEME / 'theme.txt').read_text()
    props = dict(re.findall(r'^terminal-([a-z-]+): "([^"]+)"$', theme, re.M))
    assert sections[b'NAME'].rstrip(b'\0').decode() == props['font']
    border, width, height = (int(props[key]) for key in ('border', 'width', 'height'))
    assert width >= 80 * advance + 2 * border and height >= 24 * max_height + 2 * border
    assert (width, height) == center.size == (896, 497)
    assert int(props['top']) >= 189 and int(props['top']) + height + 210 < 900
    assert int(props['left']) >= 224 and int(props['left']) + width + 224 <= 1920
    assert 'id = "__timeout__"' in theme
    print('PASS: four rider layers, original background, matching frame slices and readable terminal geometry')


if __name__ == '__main__':
    check()
