# Traktor Pro 4 | Keyboard Mapping

A keyboard mapping for **Traktor Pro 4** that turns a Mac keyboard into a two-deck controller. It's based on the classic Traktor keyboard overlay: Deck A on the left in green, Deck B on the right in blue, with extra functions on Shift and Ctrl.

![Traktor keyboard map](traktor-keyboard.svg)

## Files

| File | What it is |
|---|---|
| `Traktor Keyboard - Classic Overlay.tsi` | The mapping. Import it into Traktor. |
| `traktor-keyboard.svg` | The key map shown above. Print it or keep it open next to Traktor. |
| `make-keyboard-tsi.py` | Script that builds the `.tsi`. Edit it to change or add key mappings. |
| `make-keyboard-svg.py` | Script that builds the SVG. Edit it to change labels or colours. |

## Install

1. Open Traktor Pro 4 and go to **Preferences → Controller Manager**.
2. If you already have a keyboard device, delete it or switch it off so its keys don't clash with this mapping.
3. Click **Add… → Import TSI → Import Other** and choose `Traktor Keyboard - Classic Overlay.tsi`.
4. Make sure the new **Generic Keyboard** device is selected and active.

## Key map

On the map, the white label is the plain key, yellow means hold **Shift** and cyan means hold **Ctrl** (the Control key, not Cmd).

### Decks A and B

| Deck A | Deck B | Key | Shift | Ctrl |
|---|---|---|---|---|
| `1`–`5` | `6`–`0` | Hotcue 1–5 | Loop of 1/4, 1/2, 1, 2 or 4 beats | Delete hotcue |
| `Q` | `A` | Cue | Relative playback mode | |
| `W` | `S` | Play / Pause | Absolute playback mode | |
| `E` | `D` | Beatjump back 4 beats | Beatjump back 1 beat | |
| `R` | `F` | Beatjump forward 4 beats | Beatjump forward 1 beat | |
| `T` | `G` | Tempo bend back (hold) | | |
| `Y` | `H` | Tempo bend forward (hold) | Keylock on/off | |
| `U` | `J` | Sync | Set as tempo master | |
| `I` | `K` | Jump to track start | | |
| `O` | `L` | Loop in | Loop size ÷2 | |
| `P` | `;` | Loop out | Loop size ×2 | |
| `[` | `'` | 4-beat loop | Loop on/off | |

### Sample slots

| Keys | Key | Ctrl |
|---|---|---|
| `Z` `X` `C` `V` | Trigger Deck C slots 1–4 | Clear slot |
| `B` `N` `M` `,` | Trigger Deck D slots 1–4 | Clear slot |

### Loop recorder and browser

| Key | Key | Shift | Ctrl |
|---|---|---|---|
| `delete` | Loop recorder undo/redo | Loop recorder play | Loop recorder clear |
| `return` | Loop recorder record | Loop recorder size | Loop recorder dry/wet up |
| `space` | Toggle full browser view | | |
| `↑` / `↓` | Previous / next track in list | Previous / next favourite | |
| `←` / `→` | Previous / next folder in tree | | |
| `Ctrl`/`Cmd` + `←` / `→` | Load selected track to Deck A / B | | |
| `Alt` + `←` / `→` | Load selected track as stems to Deck A / B | | |
| `Ctrl`/`Cmd` + `F` | Search | | |

## Known gaps

- **Not mapped yet:** Shift+`I`/`K` (Adjust Grid), Shift+`T`/`G`, Layout ± and zoom on `.` and `/`, and the F1–F10 favourites. The map shows the overlay's labels for these keys, but the `.tsi` doesn't map them yet. Add them in the Controller Manager with **Learn**.
- **Possible key-name mismatch:** if Shift with a number or punctuation key, or `delete`, `return` or `space`, does nothing, Traktor may name that key differently. Select the entry in the Controller Manager and use **Learn** to re-capture the key; the command is already set.
- **Ctrl + number keys:** macOS can take these when the Mission Control "Switch to Desktop" shortcuts are on. Turn those off under **System Settings → Keyboard → Keyboard Shortcuts → Mission Control**.
- **Beatjump:** each beatjump key first sets the deck's Move mode to Beatjump and the jump size (4 beats, or 1 beat with Shift), then jumps. This overrides the Move mode and size set elsewhere in Traktor.
- **Not tested on every key:** the mapping was generated outside Traktor, and the tempo bend, sample slot and slot clear commands are the least certain. If one does the wrong thing, please open an issue.

## Changing the mapping

```sh
python3 make-keyboard-tsi.py
```

This rebuilds `Traktor Keyboard - Classic Overlay.tsi`. The script starts from Traktor's stock keyboard mapping, which it finds in your Traktor install, and adds every key listed in `MAPPINGS`. To add or change a key:

1. Add or edit a `m(key, command, mode, assignment, value, comment)` line in `MAPPINGS`.
2. If you use a command and interaction mode the script hasn't used before, add a line for it to `TEMPLATES`.
3. Run the script, delete the old keyboard device in Traktor's Controller Manager, and import the new file.

Traktor doesn't show command ids in its interface. The ids the script uses are listed and named at the top of the file, and the script's docstring explains the `.tsi` format. The script needs only the Python standard library.

## Editing the key map image

```sh
python3 make-keyboard-svg.py traktor-keyboard.svg
```

The script uses only the Python standard library. Key labels, colours and sizes are defined near the top and in the row definitions.

## License

[MIT](LICENSE)

## Credits

The layout follows the classic Traktor keyboard overlay, originally made for Traktor Pro 2 and the Kontrol S4. Traktor is a trademark of Native Instruments. This project is not affiliated with or endorsed by Native Instruments.
