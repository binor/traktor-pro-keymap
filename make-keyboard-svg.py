import sys, html

U = 84          # one key unit (px)
G = 7           # gap between keys
PAD = 36
FONT = "'Helvetica Neue', Helvetica, Arial, sans-serif"

C = {
    'A': ('#22a447', '#1a8a3a'),     # deck A green (fill, bottom edge)
    'B': ('#1f4e9e', '#173d7d'),     # deck B blue
    'K': ('#1d1f24', '#0e0f12'),     # plain black key
    'S': ('#f3d22b', '#c9ac17'),     # shift (yellow)
    'C': ('#3fd0e0', '#27a9b8'),     # ctrl (cyan)
    'L': ('#5b6068', '#43474d'),     # layout (grey)
}
SHIFT_TXT = '#ffe14a'
CTRL_TXT = '#5fe4f2'

def esc(s): return html.escape(s, quote=True)

# ---------- icons (drawn centred at 0,0, ~28px) ----------
def icon(name, color='#fff'):
    s = f'stroke="{color}" fill="none" stroke-width="3.2" stroke-linecap="round" stroke-linejoin="round"'
    f = f'fill="{color}"'
    if name == 'cue':
        return f'<circle r="11" {f}/>'
    if name == 'play':
        return f'<path d="M-14 -12 L2 0 L-14 12 Z" {f}/><rect x="5" y="-12" width="4" height="24" rx="1" {f}/><rect x="12" y="-12" width="4" height="24" rx="1" {f}/>'
    if name == 'jb':   # beat jump back
        return f'<path d="M-2 -13 L-17 0 L-2 13 Z" {f}/><rect x="2" y="-12" width="4" height="24" rx="1" {f}/><rect x="9" y="-12" width="4" height="24" rx="1" {f}/><rect x="16" y="-12" width="4" height="24" rx="1" {f}/>'
    if name == 'jf':
        return f'<rect x="-20" y="-12" width="4" height="24" rx="1" {f}/><rect x="-13" y="-12" width="4" height="24" rx="1" {f}/><rect x="-6" y="-12" width="4" height="24" rx="1" {f}/><path d="M2 -13 L17 0 L2 13 Z" {f}/>'
    if name == 'bendb':
        return f'<path d="M-12 -8 H6 A9 9 0 0 1 6 10 H-10" {s}/><path d="M-5 3 L-11 10 L-5 17" {s}/>'
    if name == 'bendf':
        return f'<path d="M12 12 H-6 A9 9 0 0 1 -6 -6 H10" {s}/><path d="M4 -13 L11 -6 L4 1" {s}/>'
    if name == 'sync':
        return (f'<path d="M-12 -2 A12 12 0 0 1 9 -8" {s}/><path d="M4 -13 L10 -8 L3 -3" {s}/>'
                f'<path d="M12 2 A12 12 0 0 1 -9 8" {s}/><path d="M-4 13 L-10 8 L-3 3" {s}/>')
    return ''

# ---------- key ----------
def chip(x, y, text, color, size=11.5, anchor='middle'):
    """label in a dark pill so yellow/cyan stay readable on any key colour"""
    w = len(text) * size * 0.62 + 10
    h = size + 7
    if anchor == 'middle': rx = x - w / 2
    elif anchor == 'end': rx = x - w
    else: rx = x
    tx = rx + w / 2
    return (f'<rect x="{rx:.1f}" y="{y - h + 4:.1f}" width="{w:.1f}" height="{h:.1f}" rx="{h/2:.1f}" fill="#000" fill-opacity="0.42"/>'
            f'<text x="{tx:.1f}" y="{y:.1f}" text-anchor="middle" font-size="{size}" font-weight="700" fill="{color}" letter-spacing="0.4">{esc(text)}</text>')

def key(x, y, w, h, col='K', legend='', alt='', main='', shift='', ctrl='', ico=None,
        legend_size=17, main_size=15, txt='#fff'):
    fill, edge = C[col]
    out = [f'<g transform="translate({x:.1f},{y:.1f})">',
           f'<rect y="3" width="{w:.1f}" height="{h:.1f}" rx="9" fill="{edge}"/>',
           f'<rect width="{w:.1f}" height="{h:.1f}" rx="9" fill="{fill}"/>',
           f'<rect x="1" y="1" width="{w-2:.1f}" height="{h*0.45:.1f}" rx="8" fill="#fff" fill-opacity="0.06"/>']
    dark_text = col in ('S', 'C')
    lc = '#1a1a1a' if dark_text else ('#ffffff' if col in 'AB' else '#d9dce1')
    if legend:
        out.append(f'<text x="10" y="{8+legend_size:.0f}" font-size="{legend_size}" font-weight="500" fill="{lc}" fill-opacity="0.9">{esc(legend)}</text>')
    if alt:
        out.append(f'<text x="{w-10:.1f}" y="{8+legend_size*0.8:.0f}" text-anchor="end" font-size="{legend_size*0.8:.0f}" fill="{lc}" fill-opacity="0.7">{esc(alt)}</text>')
    if ico:
        out.append(f'<g transform="translate({w/2:.1f},{h*0.47:.1f})">{icon(ico)}</g>')
        if shift:
            out.append(chip(w - 6, 24, shift, SHIFT_TXT, 10.5, 'end'))
    else:
        # stack: ctrl, shift chips above main label
        nl = main.count('\n') if main else 0
        cy = h - 30 - nl * (main_size + 1)
        if shift:
            out.append(chip(w/2, cy, shift, SHIFT_TXT)); cy -= 19
        if ctrl:
            out.append(chip(w/2, cy, ctrl, CTRL_TXT))
    if main:
        lines = main.split('\n')
        base = h - 10 - (len(lines)-1) * (main_size + 1)
        for i, ln in enumerate(lines):
            out.append(f'<text x="{w/2:.1f}" y="{base + i*(main_size+1):.1f}" text-anchor="middle" font-size="{main_size}" font-weight="700" fill="{lc if dark_text else "#fff"}" letter-spacing="0.3">{esc(ln)}</text>')
    out.append('</g>')
    return '\n'.join(out)

parts = []
TOTAL_U = 14.5
kb_w = TOTAL_U * U + 13 * G  # approx; rows computed below
def row(y, h, keys):
    """keys: list of (width_units, kwargs)"""
    n = len(keys)
    avail = TOTAL_U * U + (14) * G      # constant row width
    units = sum(k[0] for k in keys)
    unit_px = (avail - (n - 1) * G) / units
    x = PAD
    for wu, kw in keys:
        w = wu * unit_px
        parts.append(key(x, y, w, h, **kw))
        x += w + G

ROW_W = TOTAL_U * U + 14 * G
TOP = 120
y = TOP

# --- function row
fn = [(1.25, dict(legend='esc', legend_size=14))]
for i in range(1, 13):
    kw = dict(legend=f'F{i}', legend_size=13)
    if i <= 10:
        kw.update(main=f'FAV {i}', main_size=12, shift=f'+FAV {i}')
    fn.append((1, kw))
fn.append((1.25, dict(legend='⏏', legend_size=14)))
FH = 58
# function keys: shift chip would collide; put it differently -> custom smaller layout
def fn_row(y):
    n = len(fn); units = sum(k[0] for k in fn)
    unit_px = (ROW_W - (n - 1) * G) / units
    x = PAD
    for wu, kw in fn:
        w = wu * unit_px
        fill, edge = C['K']
        g = [f'<g transform="translate({x:.1f},{y})">',
             f'<rect y="3" width="{w:.1f}" height="{FH}" rx="8" fill="{edge}"/>',
             f'<rect width="{w:.1f}" height="{FH}" rx="8" fill="{fill}"/>',
             f'<text x="9" y="20" font-size="13" fill="#d9dce1">{esc(kw["legend"])}</text>']
        if 'main' in kw:
            g.append(f'<text x="{w-8:.1f}" y="20" text-anchor="end" font-size="11.5" font-weight="700" fill="#fff">{esc(kw["main"])}</text>')
            g.append(f'<text x="{w-8:.1f}" y="{FH-10}" text-anchor="end" font-size="11.5" font-weight="700" fill="{SHIFT_TXT}">{esc(kw["shift"])}</text>')
        g.append('</g>')
        parts.append('\n'.join(g))
        x += w + G
fn_row(y)
y += FH + G + 6
KH = 98

# --- number row
nr = [(1, dict(legend='`', alt='~'))]
loops = ['1/4 LOOP', '1/2 LOOP', '1 LOOP', '2 LOOP', '4 LOOP']
for d, keys, col in (('A', '12345', 'A'), ('B', '67890', 'B')):
    sym = dict(zip('1234567890', '!@#$%^&*()'))
    for i, k in enumerate(keys):
        nr.append((1, dict(col=col, legend=k, alt=sym[k], main=f'CUE {i+1}', shift=loops[i], ctrl='CLEAR')))
nr += [(1, dict(legend='-', alt='_')), (1, dict(legend='=', alt='+')),
       (1.5, dict(legend='delete', legend_size=14, main='UNDO', shift='PLAY', ctrl='CLEAR'))]
row(y, KH, nr); y += KH + G

def deck_row(keys, col):
    spec = [
        dict(main='CUE', ico='cue', shift='REL'),
        dict(main='PLAY/PAUSE', ico='play', shift='ABS', main_size=11.5),
        dict(main='BEAT JUMP', ico='jb', shift='FINE', main_size=11.5),
        dict(main='BEAT JUMP', ico='jf', shift='FINE', main_size=11.5),
        dict(main='BEND BACK', ico='bendb', main_size=11.5),
        dict(main='BEND FWD', ico='bendf', shift='KEY', main_size=12.5),
        dict(main='SYNC', ico='sync', shift='MASTER'),
        dict(main='TOP', shift='ADJUST GRID'),
        dict(main='IN', shift='÷2'),
        dict(main='OUT', shift='×2'),
        dict(main='4 BEAT', shift='ACTIVE'),
    ]
    return [(1, dict(col=col, legend=k, **s)) for k, s in zip(keys, spec)]

# --- tab row
tr = [(1.5, dict(legend='tab', legend_size=14))] + deck_row('QWERTYUIOP[', 'A') + \
     [(1, dict(legend=']', alt='}')), (1, dict(legend='\\', alt='|'))]
row(y, KH, tr); y += KH + G

# --- caps row
cr = [(1.75, dict(legend='caps lock', legend_size=14))] + deck_row(['A','S','D','F','G','H','J','K','L',';',"'"], 'B') + \
     [(1.75, dict(legend='return', legend_size=14, main='RECORD', shift='SIZE', ctrl='D/W'))]
row(y, KH, cr); y += KH + G

# --- shift row
sr = [(2.25, dict(col='S', legend='shift', legend_size=15))]
for i, k in enumerate('ZXCV'):
    sr.append((1, dict(col='A', legend=k, main=f'TRIGGER\nSLOT {i+1}', main_size=13, ctrl='CLEAR')))
for i, k in enumerate('BNM,'):
    sr.append((1, dict(col='B', legend=k, main=f'TRIGGER\nSLOT {i+1}', main_size=13, ctrl='CLEAR')))
sr += [(1, dict(col='L', legend='.', alt='>', main='LAYOUT +', shift='ZOOM OUT', main_size=13)),
       (1, dict(col='L', legend='/', alt='?', main='LAYOUT −', shift='ZOOM IN', ctrl='RESET ZOOM', main_size=13)),
       (2.25, dict(col='S', legend='shift', legend_size=15))]
row(y, KH, sr); y += KH + G

# --- bottom row (custom for space bar + arrows)
by = y
units = [1, 1, 1, 1.25, 5.0, 1.25, 1]
arrow_u = 3
n = len(units) + 3
unit_px = (ROW_W - (n - 1) * G) / (sum(units) + arrow_u)
x = PAD
labels = [dict(legend='fn', legend_size=15), dict(col='C', legend='control', legend_size=14),
          dict(legend='option', legend_size=14), dict(legend='command', legend_size=14), None,
          dict(legend='command', legend_size=14), dict(legend='option', legend_size=14)]
for wu, kw in zip(units, labels):
    w = wu * unit_px
    if kw is None:
        parts.append(key(x, by, w, KH, legend=''))
        # space bar content
        cy = by + KH / 2
        parts.append(f'<g transform="translate({x:.1f},{by})">'
                     f'<rect x="16" y="{KH/2-15}" width="104" height="30" rx="6" fill="{C["A"][0]}"/>'
                     f'<text x="68" y="{KH/2+6}" text-anchor="middle" font-size="15" font-weight="800" fill="#fff">DECK A</text>'
                     f'<rect x="{w-120:.1f}" y="{KH/2-15}" width="104" height="30" rx="6" fill="{C["B"][0]}"/>'
                     f'<text x="{w-68:.1f}" y="{KH/2+6}" text-anchor="middle" font-size="15" font-weight="800" fill="#fff">DECK B</text>'
                     f'<text x="{w/2:.1f}" y="{KH/2+6}" text-anchor="middle" font-size="15" font-weight="700" fill="#fff" letter-spacing="1">BROWSE TOGGLE</text>'
                     f'</g>')
    else:
        parts.append(key(x, by, w, KH, **kw))
    x += w + G
# arrows: half-height up/down, full-ish left/right
aw = unit_px
hh = (KH - G) / 2
ax = x
def arrow_key(x, y, w, h, glyph, label):
    fill, edge = C['K']
    return (f'<g transform="translate({x:.1f},{y:.1f})"><rect y="2" width="{w:.1f}" height="{h:.1f}" rx="7" fill="{edge}"/>'
            f'<rect width="{w:.1f}" height="{h:.1f}" rx="7" fill="{fill}"/>'
            f'<text x="{w/2:.1f}" y="{h/2+5:.1f}" text-anchor="middle" font-size="13" font-weight="700" fill="#fff">{glyph}  {label}</text></g>')
parts.append(arrow_key(ax, by + hh + G, aw, hh, '◀', 'TREE'))
parts.append(arrow_key(ax + aw + G, by, aw, hh, '▲', 'LIST'))
parts.append(arrow_key(ax + aw + G, by + hh + G, aw, hh, '▼', 'LIST'))
parts.append(arrow_key(ax + 2 * (aw + G), by + hh + G, aw, hh, '▶', 'TREE'))
y = by + KH + G

# ---------- legend ----------
W = ROW_W + 2 * PAD
ly = y + 30
def sw(x, color, label, txtcol=None):
    s = f'<rect x="{x}" y="{ly-16}" width="22" height="22" rx="5" fill="{color}"/>'
    s += f'<text x="{x+32}" y="{ly}" font-size="15" fill="#e6e8eb">{esc(label)}</text>'
    return s
legend = [sw(PAD, C['A'][0], 'Deck A (track)  ·  Z–V: Deck C sample slots'),
          sw(PAD + 400, C['B'][0], 'Deck B (track)  ·  B–,: Deck D sample slots'),
          sw(PAD + 800, '#3a3d44', '')]
legend[-1] = (f'<g>{chip(PAD+800, ly, "SHIFT +", SHIFT_TXT, 13, "start")}'
              f'<text x="{PAD+880}" y="{ly}" font-size="15" fill="#e6e8eb">hold shift</text>'
              f'{chip(PAD+975, ly, "CTRL +", CTRL_TXT, 13, "start")}'
              f'<text x="{PAD+1048}" y="{ly}" font-size="15" fill="#e6e8eb">hold control</text></g>')
H = ly + 34

svg = f'''<svg xmlns="http://www.w3.org/2000/svg" width="{W:.0f}" height="{H:.0f}" viewBox="0 0 {W:.0f} {H:.0f}" font-family="{FONT}">
<rect width="{W:.0f}" height="{H:.0f}" rx="22" fill="#2b2e34"/>
<rect x="12" y="12" width="{W-24:.0f}" height="{H-24:.0f}" rx="16" fill="#e9ebee" fill-opacity="0.04" stroke="#ffffff" stroke-opacity="0.08"/>
<text x="{PAD}" y="70" font-size="30" font-weight="800" fill="#fff" letter-spacing="1">TRAKTOR <tspan font-weight="300">KEYBOARD MAP</tspan></text>
<text x="{W-PAD:.0f}" y="70" text-anchor="end" font-size="15" fill="#aeb3ba">key = main function   ·   yellow = with Shift   ·   cyan = with Ctrl</text>
{chr(10).join(parts)}
{chr(10).join(legend)}
</svg>
'''
open(sys.argv[1], 'w').write(svg)
print(W, H)
