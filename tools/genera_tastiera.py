#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Scrive i tasti della pagina Cerca in s4me-ponte-cerca.xml, tra i due segni "tasti".

Ogni tasto e' un pulsante con il suo numero, e non la voce di una lista: di una lista il ponte puo'
solo chiedere quale voce e' selezionata, e su una TV lenta, scrivendo in fretta, quando lo chiede
la selezione e' gia' sul tasto dopo. I numeri sono gli stessi di cerca.py (KEY e SPECIAL).
"""
import os
import re

FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'plugin.video.s4me.bridge', 'resources',
                    'skins', 'Default', '1080i', 's4me-ponte-cerca.xml')
LETTERS = 'ABCDEFGHIJKLMNOPQRSTUVWXYZ1234567890'
SPECIALS = ('Spazio', 'Cancella', 'Svuota')
SPECIAL, KEY = 200, 300
COLUMNS = 6
KODI_KEYBOARD, GRID = 40, 50

BUTTON = '''            <control type="button" id="%d">
                <left>%d</left><top>%d</top><width>%d</width><height>%d</height>
                <onup>%d</onup><ondown>%d</ondown><onleft>%d</onleft><onright>%d</onright>
                <font>%s</font><textcolor>FFE6E6E6</textcolor><focusedcolor>FFFFFFFF</focusedcolor>
                <align>center</align><aligny>center</aligny>
                <texturefocus colordiffuse="FF12A0C8">white.png</texturefocus>
                <texturenofocus colordiffuse="FF22262C">white.png</texturenofocus>
                <label>%s</label>
            </control>
'''


def buttons():
    for n, label in enumerate(SPECIALS):
        me = SPECIAL + n
        yield BUTTON % (me, 4 + 200 * n, 4, 192, 62, me, KEY + 2 * n, me - 1 if n else me,
                        me + 1 if n < len(SPECIALS) - 1 else GRID, 'TinyPlot', label)
    for n, label in enumerate(LETTERS):
        me, row, column = KEY + n, n // COLUMNS, n % COLUMNS
        yield BUTTON % (me, 4 + 100 * column, 84 + 85 * row, 92, 77,
                        me - COLUMNS if row else SPECIAL + column // 2,
                        me + COLUMNS if me + COLUMNS < KEY + len(LETTERS) else KODI_KEYBOARD,
                        me - 1 if column else me, me + 1 if column < COLUMNS - 1 else GRID, 'font13',
                        '$NUMBER[%s]' % label if label.isdigit() else label)      # un numero da solo e' un testo tradotto


with open(FILE, encoding='utf-8') as f:
    text = f.read()
text, done = re.subn(r'(<!-- tasti:[^\n]*-->\n).*?( *<!-- fine tasti -->)',
                     lambda m: m.group(1) + ''.join(buttons()) + m.group(2), text, flags=re.S)
assert done == 1
with open(FILE, 'w', encoding='utf-8', newline='\n') as f:
    f.write(text)
print('%d tasti' % (len(SPECIALS) + len(LETTERS)))
