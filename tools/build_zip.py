# -*- coding: utf-8 -*-
"""Crea dist/plugin.video.s4me.bridge-<versione>.zip, installabile da Kodi ("Installa da file zip").

Uso: python tools/build_zip.py
"""
import os
import re
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ADDON = 'plugin.video.s4me.bridge'


def main():
    src = os.path.join(ROOT, ADDON)
    xml = open(os.path.join(src, 'addon.xml'), encoding='utf-8').read()
    version = re.search(r'<addon[^>]*\sversion="([^"]+)"', xml).group(1)
    os.makedirs(os.path.join(ROOT, 'dist'), exist_ok=True)
    out = os.path.join(ROOT, 'dist', '%s-%s.zip' % (ADDON, version))
    with zipfile.ZipFile(out, 'w', zipfile.ZIP_DEFLATED) as z:
        for folder, dirs, files in os.walk(src):
            dirs[:] = [d for d in dirs if d != '__pycache__']
            for name in sorted(files):
                if name.endswith('.pyc'):
                    continue
                path = os.path.join(folder, name)
                # dentro lo zip tutto sta nella cartella dell'addon, con "/" come separatore
                z.write(path, os.path.relpath(path, ROOT).replace(os.sep, '/'))
    print(out)


if __name__ == '__main__':
    main()
