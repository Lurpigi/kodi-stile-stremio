# -*- coding: utf-8 -*-
"""Crea la pagina che Kodi apre come sorgente ("Gestione file › Aggiungi sorgente").

La pubblica .github/workflows/sorgente.yml su GitHub Pages a ogni release.
Controlla lo zip con il suo .sha256, poi lo copia accanto a un index.html con il link.

Uso: python tools/genera_sorgente.py CARTELLA_CON_ZIP_E_SHA256 CARTELLA_DI_USCITA
"""
import glob
import hashlib
import os
import shutil
import sys

ADDON = 'plugin.video.s4me.bridge'

# Kodi mostra solo i link il cui testo è uguale al nome del file: uno solo, niente altri <a>.
PAGE = """<!DOCTYPE html>
<html lang="it">
<head><meta charset="utf-8"><title>S4Me Ponte - sorgente per Kodi</title></head>
<body>
<h1>S4Me Ponte - sorgente per Kodi</h1>
<p>Aggiungi l'indirizzo di questa pagina in Kodi: Impostazioni, Gestione file, Aggiungi sorgente.
Poi Add-on, Installa da file zip.</p>
<table>
<tr><td><a href="%(name)s">%(name)s</a></td><td> </td></tr>
</table>
</body>
</html>
"""


def main(source, out):
    zips = glob.glob(os.path.join(source, ADDON + '-*.zip'))
    if len(zips) != 1:
        sys.exit('Serve un solo zip in %s, trovati: %d' % (source, len(zips)))
    path = zips[0]
    name = os.path.basename(path)
    with open(path, 'rb') as f:
        digest = hashlib.sha256(f.read()).hexdigest()
    with open(path + '.sha256', encoding='utf-8') as f:
        if f.read().split()[0] != digest:
            sys.exit('Checksum sbagliato: %s' % name)
    os.makedirs(out, exist_ok=True)
    shutil.copy(path, os.path.join(out, name))
    with open(os.path.join(out, 'index.html'), 'w', encoding='utf-8', newline='\n') as f:
        f.write(PAGE % {'name': name})
    print(name)


if __name__ == '__main__':
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    main(sys.argv[1], sys.argv[2])
