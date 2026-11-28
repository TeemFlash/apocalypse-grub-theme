#!/usr/bin/env python3
"""Build the Apocalypse theme assets and GRUB bitmap fonts."""
from pathlib import Path
import hashlib
import base64
import os
import shutil
import subprocess

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / 'assets/sources/background.png'
THEME = ROOT / 'apocalypse'
FONT = ROOT / 'fonts/carta-magna/Carta_Magna-line-demo-FFP.ttf'
RIDERS = [
    ('apocalypse-arch', 'Death', 'Arch Linux', 218, 502, 290, 470, '#b4cfbf'),
    ('apocalypse-windows', 'Famine', 'Windows', 580, 467, 300, 435, '#d8c28f'),
    ('apocalypse-kali', 'War', 'Kali Linux', 960, 467, 345, 445, '#ddaf94'),
    ('apocalypse-poweroff', 'Pestilence', 'Power off', 1450, 492, 420, 475, '#aec4d4'),
]


def build_terminal():
    # Native-size slices keep faces, medallions and carving from stretching in GRUB.
    frame = ROOT / 'assets/sources/frame.png'
    image_uri = "data:image/png;base64," + base64.b64encode(frame.read_bytes()).decode("ascii")
    # Back the translucent inner shadow so the painting cannot show through its seams.
    drawing = (f'<rect x="240" y="200" width="1056" height="600" fill="black"/>'
               f'<image href="{image_uri}" width="1536" height="1024"/>'
               '<rect x="256" y="216" width="1024" height="568" fill="black"/>')
    # Rasterize scaling once so independent slice viewports cannot change edge sampling.
    artwork_svg = ROOT / 'build/terminal-artwork.svg'
    artwork_png = ROOT / 'build/terminal-artwork.png'
    artwork_svg.write_text(f'<svg xmlns="http://www.w3.org/2000/svg" width="1344" height="896" viewBox="0 0 1536 1024">{drawing}</svg>')
    subprocess.run(['rsvg-convert', str(artwork_svg), '-o', str(artwork_png)], check=True)
    image_uri = 'data:image/png;base64,' + base64.b64encode(artwork_png.read_bytes()).decode('ascii')
    drawing = f'<image href="{image_uri}" width="1344" height="896"/>'
    for name, x, y, width, height in (
        ('source', 0, 0, 1536, 1024),
        ('nw', 0, 0, 256, 216), ('n', 256, 0, 1024, 216), ('ne', 1280, 0, 256, 216),
        ('w', 0, 216, 256, 568), ('c', 256, 216, 1024, 568), ('e', 1280, 216, 256, 568),
        ('sw', 0, 784, 256, 240), ('s', 256, 784, 1024, 240), ('se', 1280, 784, 256, 240),
    ):
        x, y, width, height = (value * 7 // 8 for value in (x, y, width, height))
        source = ROOT / 'build' / f'terminal_{name}.svg'
        source.write_text(f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="{x} {y} {width} {height}">{drawing}</svg>')
        target = ROOT / 'build/terminal-source.png' if name == 'source' else THEME / f'terminal_{name}.png'
        subprocess.run(['rsvg-convert', str(source), '-o', str(target)], check=True)
    assert len(list(THEME.glob('terminal_*.png'))) == 9


def build():
    (THEME / 'icons').mkdir(parents=True, exist_ok=True)
    (ROOT / 'build').mkdir(exist_ok=True)
    subprocess.run(['bash', str(ROOT / 'navigation/build.sh')], check=True)
    # Load the supplied font for this build only; do not install it system-wide.
    fontconfig = ROOT / 'build/fontconfig.xml'
    fontconfig.write_text(f'''<?xml version="1.0"?>
<!DOCTYPE fontconfig SYSTEM "urn:fontconfig:fonts.dtd">
<fontconfig><include>/etc/fonts/fonts.conf</include><dir>{FONT.parent}</dir>
<cachedir>{ROOT / '.font-cache'}</cachedir></fontconfig>''')
    render_env = dict(os.environ, FONTCONFIG_FILE=str(fontconfig))
    resolved = subprocess.check_output(['fc-match', '-f', '%{file}', 'Carta Magna Line'], env=render_env, text=True)
    assert Path(resolved).resolve() == FONT.resolve(), 'The requested font must not silently fall back'
    (THEME / 'fonts').mkdir(exist_ok=True)
    shutil.copyfile(FONT.parent / 'LICENSE.pdf', THEME / 'fonts/Carta-Magna-LICENSE.pdf')
    shutil.copyfile(ROOT / 'fonts/dejavu/LICENSE', THEME / 'fonts/DejaVu-LICENSE.txt')
    shutil.copyfile(SOURCE, THEME / 'painting.png')
    assert hashlib.sha256(SOURCE.read_bytes()).digest() == hashlib.sha256((THEME / 'painting.png').read_bytes()).digest()
    for selected, (key, _, _, cx, cy, rx, ry, accent) in enumerate(RIDERS):
        labels = []
        for index, (_, name, action, *_rest) in enumerate(RIDERS):
            x = 240 + index * 480
            color = '#f6eee0' if index == selected else '#a6a39d'
            labels.append(f'<text x="{x}" y="951" text-anchor="middle" font-family="Carta Magna Line" font-size="48" fill="{color}">{name}</text>')
            labels.append(f'<text x="{x}" y="986" text-anchor="middle" font-family="Carta Magna Line" font-size="27" fill="{color}">{action}</text>')
            if index == selected:
                labels.append(f'<path d="M {x-70} 1002 H {x+70}" stroke="{accent}" stroke-width="2"/>')
        svg = f'''<svg xmlns="http://www.w3.org/2000/svg" width="1920" height="1080" viewBox="0 0 1920 1080">
<defs>
 <radialGradient id="focus"><stop offset="0" stop-color="black" stop-opacity="0"/><stop offset="0.6" stop-color="black" stop-opacity="0.02"/><stop offset="1" stop-color="black" stop-opacity="0.42"/></radialGradient>
 <radialGradient id="light"><stop offset="0" stop-color="{accent}" stop-opacity="0.055"/><stop offset="1" stop-color="{accent}" stop-opacity="0"/></radialGradient>
 <linearGradient id="footer" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#080b0c" stop-opacity="0"/><stop offset="0.62" stop-color="#080b0c" stop-opacity="0.84"/><stop offset="1" stop-color="#080b0c" stop-opacity="0.98"/></linearGradient>
 <mask id="outside"><rect width="1920" height="1080" fill="white"/><ellipse cx="{cx}" cy="{cy}" rx="{rx}" ry="{ry}" fill="black"/></mask>
</defs>
<rect width="1920" height="1080" fill="black" opacity="0.42" mask="url(#outside)"/>
<ellipse cx="{cx}" cy="{cy}" rx="{rx}" ry="{ry}" fill="url(#focus)"/>
<ellipse cx="{cx}" cy="{cy}" rx="{rx}" ry="{ry}" fill="url(#light)"/>
<rect y="760" width="1920" height="320" fill="url(#footer)"/>
{''.join(labels)}
<text x="64" y="1051" font-family="Carta Magna Line" font-size="28" fill="#aaa8a2">Left Right  Select     Enter  Boot     C  Console</text>
</svg>'''
        source = ROOT / 'build' / f'{key}.svg'
        source.write_text(svg)
        subprocess.run(['rsvg-convert', str(source), '-o', str(THEME / 'icons' / f'{key}.png')], env=render_env, check=True)
    # Keep the existing loaded filename so the nested boot configuration stays untouched.
    subprocess.run(['grub-mkfont', '-s', '16', '-o', str(THEME / 'dejavu20.pf2'), str(ROOT / 'fonts/dejavu/DejaVuSansMono.ttf')], check=True)
    subprocess.run(['grub-mkfont', '-n', 'Carta Magna Line', '-s', '28', '-o', str(THEME / 'carta-magna28.pf2'), str(FONT)], check=True)
    build_terminal()
    (THEME / 'theme.txt').write_text('''# One full-screen icon per row; the navigation module maps Left/Right to these rows.
# shortcut: layout targets 1920x1080, regenerate the layers for another display.
title-text: ""
desktop-color: "#080b0c"
desktop-image: "painting.png"
desktop-image-scale-method: "stretch"
desktop-image-h-align: "center"
desktop-image-v-align: "center"
terminal-font: "DejaVu Sans Mono Regular 16"
terminal-box: "terminal_*.png"
terminal-border: "8"
# Content and all nine artwork slices have matching native pixel dimensions.
terminal-left: "512"
terminal-top: "189"
terminal-width: "896"
terminal-height: "497"
+ label {
  id = "__timeout__"
  left = 610
  top = 1026
  width = 700
  height = 40
  align = "center"
  font = "Carta Magna Line Regular 28"
  color = "#e4d4ad"
  text = "Arch Linux starts automatically"
}
+ boot_menu {
  left = 0
  top = 0
  width = 100%
  height = 1080
  icon_width = 1920
  icon_height = 1080
  item_height = 1080
  item_padding = 0
  item_spacing = 0
  item_icon_space = 0
  item_font = "Carta Magna Line Regular 28"
  item_color = "#ffffff"
  selected_item_color = "#ffffff"
  scrollbar = false
  # GRUB reserves this margin even when the scrollbar is hidden.
  scrollbar_left_pad = 0
}
''')
    icons = list((THEME / 'icons').glob('*.png'))
    assert len(icons) == 4
    for icon in icons:
        data = icon.read_bytes()
        assert data[:8] == b'\x89PNG\r\n\x1a\n'
        assert int.from_bytes(data[16:20], 'big') == 1920
        assert int.from_bytes(data[20:24], 'big') == 1080
        assert data[25] == 6, 'UI layers must retain RGBA transparency'
    assert 'Carta Magna Line' in (THEME / 'theme.txt').read_text()
    assert all(ord(c) < 0x400 or ord(c) > 0x4ff for c in (THEME / 'theme.txt').read_text())
    print('Built Apocalypse: four rider states, decorative terminal and Carta Magna lettering.')


if __name__ == '__main__':
    build()
