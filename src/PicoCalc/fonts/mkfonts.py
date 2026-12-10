#!/usr/bin/env python3
"""mkfonts.py -- makes pc_fonts.c, the PicoCalc's text-mode fonts.

  python3 mkfonts.py CALCTERM_FONT4_C TEXT_STARTER_FONT_8X10_C SPLEEN_8X16_BDF > ../pc_fonts.c

Characters 0x20-0x7E only; anything else, and any character redefined with
VDU 23, is drawn from BBC BASIC's own 8x8 font.  Rows are one byte each,
the leftmost pixel in the top bit.
"""
import re, sys

FIRST, LAST = 0x20, 0x7E

def calcterm_font4(path):
    src = open(path).read()
    rows = [[int(v, 16) for v in m.split(',')] for m in re.findall(r'\{(0x[0-9A-Fa-f,x]+)\}', src)]
    return {c: [v << 4 for v in rows[c]] for c in range(FIRST, LAST + 1)}   # 4 bits, left-aligned

def four_by_eight(f10):
    """4x10 to 4x8: drop the always-empty top row; a glyph that reaches the
    bottom row (g j p q y) loses one repeated row from its body instead."""
    out = {}
    for c, g in f10.items():
        r = g[1:]                       # 9 rows
        if r[8]:
            for i in range(2, 7):
                if r[i] == r[i + 1]:
                    del r[i]
                    break
        out[c] = r[:8]
    return out

def text_starter_8x10(path):
    src = open(path).read()
    vals = [int(v, 2) for v in re.findall(r'0b([01]{8})', src)]
    return {c: vals[c * 10:c * 10 + 10] for c in range(FIRST, LAST + 1)}

def spleen_8x16(path):
    out, cur, bits, bbx = {}, None, None, None
    ascent = 12
    for line in open(path):
        w = line.split()
        if not w: continue
        if w[0] == 'FONT_ASCENT': ascent = int(w[1])
        elif w[0] == 'ENCODING': cur = int(w[1])
        elif w[0] == 'BBX': bbx = list(map(int, w[1:5]))
        elif w[0] == 'BITMAP': bits = []
        elif w[0] == 'ENDCHAR':
            if cur is not None and FIRST <= cur <= LAST:
                bw, bh, bx, by = bbx
                cell = [0] * 16
                top = ascent - (by + bh)
                for i, v in enumerate(bits):
                    if 0 <= top + i < 16: cell[top + i] = (v >> bx) & 0xFF
                out[cur] = cell
            cur, bits = None, None
        elif bits is not None:
            bits.append(int(w[0], 16))
    return out

def emit(name, font, h, comment):
    print(f'/* {comment} */')
    print(f'const uint8_t {name}[{LAST - FIRST + 1}][{h}] = {{')
    for c in range(FIRST, LAST + 1):
        rows = ','.join(f'0x{v:02X}' for v in font[c])
        shown = chr(c) if c not in (0x5C,) else 'backslash'
        print(f'\t{{{rows}}},\t/* {c:#04x} {shown} */')
    print('};\n')

f4 = calcterm_font4(sys.argv[1])
print('''/* pc_fonts.c -- the PicoCalc's text-mode fonts, characters 0x20-0x7E.
 * Made by fonts/mkfonts.py; edit that, not this.
 *
 * font_4x10: calcterm's 80-column font, (c) 2026 Chris Torkildson, MIT licence.
 * font_4x8:  the same, cut to 8 rows by mkfonts.py.
 * font_8x10: Blair Leduc's 8x10 font from picocalc-text-starter (after the
 *            VT100's), MIT licence.
 * font_8x16: Spleen 2.3.0 8x16, (c) 2018-2026 Frederic Cambus, BSD 2-Clause
 *            licence; the full notice is in fonts/LICENCE-spleen.
 */
#include <stdint.h>
''')
emit('font_4x8', four_by_eight(f4), 8, '80 columns in 8-line modes')
emit('font_4x10', f4, 10, '80 columns in 10-line modes')
emit('font_8x10', text_starter_8x10(sys.argv[2]), 10, '40 columns in 10-line modes')
emit('font_8x16', spleen_8x16(sys.argv[3]), 16, '40 columns in 16-line modes')
