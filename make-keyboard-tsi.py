#!/usr/bin/env python3
"""Build the Traktor Pro 4 keyboard mapping (.tsi) for the classic keyboard overlay.

Usage:
    python3 make-keyboard-tsi.py ["Traktor Keyboard - Classic Overlay.tsi"] [--template PATH]

The script starts from Traktor's stock English keyboard mapping (browse & load
keys), which it finds in your Traktor installation, and adds the deck, loop,
sample-slot and loop-recorder keys defined in MAPPINGS below. Edit MAPPINGS to
change or add keys, then re-import the generated file in Traktor's
Controller Manager.

Only the Python standard library is used.

Notes on the .tsi format (reverse-engineered, Traktor Pro 4.5):
  * The file is XML; the mapping is a base64 blob of big-endian chunks
    (4-byte tag, 4-byte length, payload). Strings are a 4-byte char count
    followed by UTF-16BE.
  * DIOM > DEVS > DEVI > DDAT holds one device. DDDC/DDCI lists the controls
    (key names), DDCB/CMAS holds the commands (CMAI + CMAD) and DDCB/DCBM
    binds each command's binding id to a key name.
  * Every command needs its OWN binding id, even when several commands share a
    key. If they share one id, Traktor silently keeps only the first command.
"""
import argparse
import base64
import glob
import os
import re
import struct
import sys

# ---------------------------------------------------------------------------
# Traktor command ids (found in Traktor's bundled controller mappings)
# ---------------------------------------------------------------------------
PLAY = 100              # Play/Pause
SEEK = 103              # Seek Position (Reset = jump to track start)
SYNC = 125              # Beat Sync
LOOP_ACTIVE = 202
CUE = 206
SLOT_CLEAR = 236        # Remix/sample slot unload
SLOT_TRIGGER = 246
REC_RECORD = 280        # Loop recorder
REC_SIZE = 281
REC_DRYWET = 282
REC_PLAY = 283
REC_UNDO = 284
REC_DELETE = 287
KEYLOCK = 400
TEMPO_BEND = 406        # value -1 = back, 1 = forward
LOOP_SIZE = 2196        # enum: 3=1/4, 4=1/2, 5=1, 6=2, 7=4 beats ...
MASTER = 2293           # Set as tempo master
LOOP_SET_SIZE = 2317    # Loop Size Select + Set (same enum as LOOP_SIZE)
HOTCUE = 2328           # Select/Set+Store Hotcue (value = hotcue index 0..7)
HOTCUE_DELETE = 2331
MOVE = 2351             # Beatjump (Inc = forward, Dec = back)
MOVE_SIZE = 2372        # enum: 6=1 beat, 7=2, 8=4, 9=8 ...
MOVE_MODE = 2391        # "Mode Selector": 0 = Beatjump
LOOP_IN = 2392
LOOP_OUT = 2393
TREE_NODE = 3328        # Browser: select next/previous node in tree
FULL_BROWSER = 4209     # Browser: toggle full browser view
PLAYBACK_MODE = 5129    # Timecode playback mode: 0 = Absolute, 1 = Relative

# Interaction modes
TRIG, TOG, HOLD, DIRECT, INC, DEC, RESET = 0, 1, 2, 3, 5, 6, 7

# Assignments: 0..3 = Deck A..D; 8..11 = Deck C slots 1-4; 12..15 = Deck D slots 1-4
DECK_A, DECK_B = 0, 1

F5 = 0x40A00000   # float 5.0  (default rotary sensitivity)
F10 = 0x41200000  # float 10.0
F1 = 0x3F800000   # float 1.0
F005 = 0x3D800000 # float 0.0625

# Per-command template: (rotary sensitivity, flag, value type, value-range tail).
# Copied from Traktor's own mappings for the same command and interaction mode.
INT_BTN = [1, 0, 1, 1, 0, 127, 0, 0, 1, 1, 0]
FLOAT = [2, 0, 2, F1, 0, 127, 0, 1, 2, F005, 0]
TEMPLATES = {
    (HOTCUE, HOLD): (F5, 1, 1, [1, -1, 1, 7, 0, 127, 0, 1, 1, 1, 0]),
    (LOOP_SET_SIZE, DIRECT): (F5, 1, 1, [1, -1, 1, 10, 0, 127, 0, 1, 1, 1, 0]),
    (HOTCUE_DELETE, DIRECT): (F5, 1, 1, [1, -1, 1, 7, 0, 127, 0, 1, 1, 1, 0]),
    (CUE, HOLD): (F5, 0, 1, INT_BTN),
    (PLAYBACK_MODE, DIRECT): (F5, 1, 1, [1, 0, 1, 2, 0, 127, 0, 1, 1, 1, 0]),
    (PLAY, TOG): (F5, 0, 1, INT_BTN),
    (MOVE_MODE, DIRECT): (F5, 1, 1, [1, 0, 1, 3, 0, 127, 0, 1, 1, 1, 0]),
    (MOVE_SIZE, DIRECT): (F5, 1, 1, [1, 0, 1, 12, 0, 127, 0, 1, 1, 1, 0]),
    (MOVE, DEC): (F5, 0, 1, [1, -1, 1, 1, 0, 127, 0, 1, 1, 1, 0]),
    (MOVE, INC): (F5, 0, 1, [1, -1, 1, 1, 0, 127, 0, 1, 1, 1, 0]),
    (TEMPO_BEND, HOLD): (F5, 1, 1, [1, -1, 1, 1, 0, 127, 0, 1, 1, 1, 0]),
    (KEYLOCK, TOG): (F5, 0, 1, INT_BTN),
    (SYNC, TOG): (F5, 0, 1, INT_BTN),
    (MASTER, TRIG): (F5, 0, 1, INT_BTN),
    (SEEK, RESET): (F5, 0, 2, FLOAT),
    (LOOP_IN, TRIG): (F5, 0, 1, INT_BTN),
    (LOOP_SIZE, DEC): (F5, 0, 1, [1, 0, 1, 10, 0, 127, 0, 1, 1, 1, 0]),
    (LOOP_OUT, TRIG): (F5, 0, 1, INT_BTN),
    (LOOP_SIZE, INC): (F5, 0, 1, [1, 0, 1, 10, 0, 127, 0, 1, 1, 1, 0]),
    (LOOP_ACTIVE, TOG): (F5, 0, 1, INT_BTN),
    (SLOT_TRIGGER, TRIG): (F5, 0, 1, INT_BTN),
    (SLOT_CLEAR, TRIG): (F5, 0, 1, INT_BTN),
    (REC_UNDO, TRIG): (F5, 0, 1, INT_BTN),
    (REC_PLAY, TOG): (F5, 0, 1, INT_BTN),
    (REC_DELETE, TRIG): (F5, 0, 1, INT_BTN),
    (REC_RECORD, TOG): (F5, 0, 1, INT_BTN),
    (REC_SIZE, INC): (F5, 0, 1, [1, 0, 1, 3, 0, 127, 0, 1, 1, 1, 0]),
    (REC_DRYWET, INC): (F10, 0, 2, FLOAT),
    (FULL_BROWSER, TOG): (F5, 0, 1, INT_BTN),
    (TREE_NODE, DEC): (F5, 0, 1, [1, -64, 1, 64, 0, 127, 0, 1, 1, 1, 0]),
    (TREE_NODE, INC): (F5, 0, 1, [1, -64, 1, 64, 0, 127, 0, 1, 1, 1, 0]),
}

# ---------------------------------------------------------------------------
# The key map: (key name, command, interaction mode, assignment, value, comment)
# Key names are Traktor's: "Q", "Shift+Q", "Ctrl+1", "Backspace", "Return", ...
# Several rows may use the same key; they run in order.
# ---------------------------------------------------------------------------
MAPPINGS = []


def m(key, cmd, mode, assignment, value, comment):
    MAPPINGS.append((key, cmd, mode, assignment, value, comment))


DECKS = {
    #      assignment, hotcue keys, top/home-row keys, slot keys, first slot assignment, sample deck
    'A': (DECK_A, '12345', 'QWERTYUIOP[', 'ZXCV', 8, 'C'),
    'B': (DECK_B, '67890', "ASDFGHJKL;'", 'BNM,', 12, 'D'),
}
LOOP_SIZES = [(3, '1/4'), (4, '1/2'), (5, '1'), (6, '2'), (7, '4')]

for deck, (asg, cues, row, slots, slot_base, sample_deck) in DECKS.items():
    d = f'Deck {deck}'
    for i, k in enumerate(cues):
        m(k, HOTCUE, HOLD, asg, i, f'{d}: Hotcue {i + 1}')
        m('Shift+' + k, LOOP_SET_SIZE, DIRECT, asg, LOOP_SIZES[i][0], f'{d}: Loop {LOOP_SIZES[i][1]} beat')
        m('Ctrl+' + k, HOTCUE_DELETE, DIRECT, asg, i, f'{d}: Delete hotcue {i + 1}')

    cue, play, back, fwd, bend_b, bend_f, sync, top, l_in, l_out, l4 = row
    m(cue, CUE, HOLD, asg, 0, f'{d}: Cue')
    m('Shift+' + cue, PLAYBACK_MODE, DIRECT, asg, 1, f'{d}: Playback mode Relative')
    m(play, PLAY, TOG, asg, 0, f'{d}: Play/Pause')
    m('Shift+' + play, PLAYBACK_MODE, DIRECT, asg, 0, f'{d}: Playback mode Absolute')

    # Beatjump: set Move mode to Beatjump, set the jump size, then jump.
    for k in (back, 'Shift+' + back, fwd, 'Shift+' + fwd):
        m(k, MOVE_MODE, DIRECT, asg, 0, f'{d}: Move mode = Beatjump')
    for k, size, label, mode, direction in (
            (back, 8, 'size 4', DEC, 'back'),
            ('Shift+' + back, 6, 'size 1 (fine)', DEC, 'back fine'),
            (fwd, 8, 'size 4', INC, 'fwd'),
            ('Shift+' + fwd, 6, 'size 1 (fine)', INC, 'fwd fine')):
        m(k, MOVE_SIZE, DIRECT, asg, size, f'{d}: Beatjump {label}')
        m(k, MOVE, mode, asg, 0, f'{d}: Beatjump {direction}')

    m(bend_b, TEMPO_BEND, HOLD, asg, -1, f'{d}: Tempo bend back')
    m(bend_f, TEMPO_BEND, HOLD, asg, 1, f'{d}: Tempo bend fwd')
    m('Shift+' + bend_f, KEYLOCK, TOG, asg, 0, f'{d}: Keylock on/off')
    m(sync, SYNC, TOG, asg, 0, f'{d}: Sync')
    m('Shift+' + sync, MASTER, TRIG, asg, 0, f'{d}: Set as tempo master')
    m(top, SEEK, RESET, asg, 0, f'{d}: Jump to track start')
    m(l_in, LOOP_IN, TRIG, asg, 0, f'{d}: Loop in')
    m('Shift+' + l_in, LOOP_SIZE, DEC, asg, 7, f'{d}: Loop size /2')
    m(l_out, LOOP_OUT, TRIG, asg, 0, f'{d}: Loop out')
    m('Shift+' + l_out, LOOP_SIZE, INC, asg, 7, f'{d}: Loop size x2')
    m(l4, LOOP_SET_SIZE, DIRECT, asg, 7, f'{d}: 4-beat loop')
    m('Shift+' + l4, LOOP_ACTIVE, TOG, asg, 0, f'{d}: Loop active on/off')

    for i, k in enumerate(slots):
        m(k, SLOT_TRIGGER, TRIG, slot_base + i, 0, f'Deck {sample_deck}: Trigger slot {i + 1}')
        m('Ctrl+' + k, SLOT_CLEAR, TRIG, slot_base + i, 0, f'Deck {sample_deck}: Clear slot {i + 1}')

m('Backspace', REC_UNDO, TRIG, 0, 0, 'Loop recorder: Undo/Redo')
m('Shift+Backspace', REC_PLAY, TOG, 0, 0, 'Loop recorder: Play')
m('Ctrl+Backspace', REC_DELETE, TRIG, 0, 0, 'Loop recorder: Clear')
m('Return', REC_RECORD, TOG, 0, 0, 'Loop recorder: Record')
m('Shift+Return', REC_SIZE, INC, 0, 3, 'Loop recorder: Size')
m('Ctrl+Return', REC_DRYWET, INC, 0, 0, 'Loop recorder: Dry/Wet +')
m('Space', FULL_BROWSER, TOG, 0, 0, 'Browser: Toggle full browser view')
m('Left', TREE_NODE, DEC, 0, 0, 'Browser: Previous node in tree')
m('Right', TREE_NODE, INC, 0, 0, 'Browser: Next node in tree')

DEVICE_COMMENT = 'Keyboard - Traktor classic overlay (Deck A green / Deck B blue)'

# ---------------------------------------------------------------------------
# Binary helpers
# ---------------------------------------------------------------------------


def wstr(s):
    return struct.pack('>I', len(s)) + s.encode('utf-16-be')


def chunk(tag, body):
    return tag + struct.pack('>I', len(body)) + body


def chunks(b):
    out, o = [], 0
    while o < len(b):
        tag, n = b[o:o + 4], struct.unpack('>I', b[o + 4:o + 8])[0]
        out.append((tag, b[o + 8:o + 8 + n]))
        o += 8 + n
    return out


def read_wstr(b, o=0):
    n = struct.unpack('>I', b[o:o + 4])[0]
    return b[o + 4:o + 4 + 2 * n].decode('utf-16-be'), o + 4 + 2 * n


def cmad(cmd, mode, assignment, value, comment):
    try:
        sens, flag, vtype, tail = TEMPLATES[(cmd, mode)]
    except KeyError:
        sys.exit(f'No template for command {cmd} with interaction mode {mode}; add one to TEMPLATES.')
    head = [4, 0, mode, assignment, 0, 0, 0, sens, 0, flag, vtype, value]
    modifiers = [0] * 6  # keyboard modifiers are part of the key name, not Traktor modifiers
    return chunk(b'CMAD', struct.pack('>12i', *[to_i32(v) for v in head]) + wstr(comment)
                 + struct.pack('>17i', *[to_i32(v) for v in modifiers + tail]))


def to_i32(v):
    return v - (1 << 32) if v >= 1 << 31 else v


def find_template():
    patterns = [
        '~/Documents/Native Instruments/Traktor */Settings/Default Settings/Keyboard/01 - Keyboard - Traktor - En.tsi',
        '/Library/Application Support/Native Instruments/Traktor Pro 4/Factory Settings/*/Default Settings/Keyboard/01 - Keyboard - Traktor - En.tsi',
    ]
    for p in patterns:
        hits = sorted(glob.glob(os.path.expanduser(p)))
        if hits:
            return hits[-1]
    return None


def build(template_path, out_path):
    xml = open(template_path, encoding='utf-8').read()
    match = re.search(r'Name="DeviceIO.Config.Keyboard" Type="3" Value="([^"]*)"', xml)
    if not match:
        sys.exit(f'{template_path} is not a Traktor keyboard mapping.')
    blob = base64.b64decode(match.group(1))

    diom = chunks(blob)[0][1]
    devs = dict(chunks(diom))[b'DEVS']
    devi = chunks(devs[4:])[0][1]
    _, name_end = read_wstr(devi)
    device_name = devi[:name_end]
    ddat = chunks(chunks(devi[name_end:])[0][1])

    # Stock browse & load mappings
    ddcb = dict(chunks(dict(ddat)[b'DDCB']))
    old_cmai = [c for _, c in chunks(ddcb[b'CMAS'][4:])]
    names = {}
    for _, c in chunks(ddcb[b'DCBM'][4:]):
        names[struct.unpack('>I', c[:4])[0]] = read_wstr(c, 4)[0]
    ddci = chunks(dict(ddat)[b'DDDC'])[0][1]
    old_controls = [read_wstr(c)[0] for _, c in chunks(ddci[4:])]

    # Drop stock mappings on keys we redefine, then append ours.
    our_keys = {k for k, *_ in MAPPINGS}
    cmai = [c for c in old_cmai if names[struct.unpack('>I', c[:4])[0]] not in our_keys]
    next_id = 200
    for key, cmd, mode, asg, val, comment in MAPPINGS:
        binding = next_id  # one binding id per command (see module docstring)
        next_id += 1
        names[binding] = key
        cmai.append(struct.pack('>3I', binding, 0, cmd) + cmad(cmd, mode, asg, val, comment))

    used = sorted({struct.unpack('>I', c[:4])[0] for c in cmai})
    new_ddcb = (chunk(b'CMAS', struct.pack('>I', len(cmai)) + b''.join(chunk(b'CMAI', c) for c in cmai))
                + chunk(b'DCBM', struct.pack('>I', len(used))
                        + b''.join(chunk(b'DCBM', struct.pack('>I', i) + wstr(names[i])) for i in used)))
    controls = old_controls + sorted({names[i] for i in used} - set(old_controls))
    new_ddci = struct.pack('>I', len(controls)) + b''.join(
        chunk(b'DCDT', wstr(n) + struct.pack('>IIfII', 1, 0, 1.0, 3, 0xFFFFFFFF)) for n in controls)

    out = b''
    for tag, body in ddat:
        if tag == b'DDCB':
            body = new_ddcb
        elif tag == b'DDDC':
            body = chunk(b'DDCI', new_ddci) + b''.join(chunk(t, c) for t, c in chunks(body)[1:])
        elif tag == b'DDIC':
            body = wstr(DEVICE_COMMENT)
        out += chunk(tag, body)
    new_devi = device_name + chunk(b'DDAT', out)

    new_diom = b''
    for tag, body in chunks(diom):
        if tag == b'DEVS':
            body = struct.pack('>I', 1) + chunk(b'DEVI', new_devi)
        new_diom += chunk(tag, body)
    new_blob = base64.b64encode(chunk(b'DIOM', new_diom)).decode()

    with open(out_path, 'w', encoding='utf-8') as f:
        f.write(xml.replace(match.group(1), new_blob))
    print(f'Wrote {out_path}: {len(cmai)} commands ({len(MAPPINGS)} from this script).')


def main():
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('output', nargs='?', default='Traktor Keyboard - Classic Overlay.tsi')
    ap.add_argument('--template', help="Traktor's stock keyboard .tsi (found automatically if omitted)")
    args = ap.parse_args()
    template = args.template or find_template()
    if not template:
        sys.exit("Couldn't find Traktor's stock keyboard mapping. Pass it with --template.")
    build(template, args.output)


if __name__ == '__main__':
    main()
