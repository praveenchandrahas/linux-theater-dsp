# Your speakers and room

Two files describe your system, and neither is needed on the author's rig:

- the **layout file** (`~/.config/roomtone/layout.yml`): which speakers you have, which output of the sound card each is
  on, and the sound card's PipeWire name;
- **`room.json`**: your room's numbers: a delay and trim per speaker, the ceiling speakers' tone match, the bass filters.

Paths, the PipeWire name of the author's 7.1 USB interface (a Vantec), and every delay, trim and EQ value built into
`scripts/set-eq.py` are **from the author's own machine and room**. The layout file replaces the first two; `room.json`
replaces the numbers, once you have measured your own room.

## Your speaker layout

The router, `set-eq.py` and the upmixers all read one layout file (`~/.config/roomtone/layout.yml`, or `$ROOMTONE_LAYOUT`): which speakers exist, which interface port each is on, the sink name, and whether your amplifier does its own bass management. With no file, the built-in layout is the author's 5.1.2, and the generated CamillaDSP configs, router links and upmix filters are byte-identical to before (golden tests in `tests/golden/layout/`).

```bash
roomtone-layout --detect                           # what PipeWire shows, and the preset it would propose (plays nothing)
roomtone-layout --detect --device <sink> --write   # write that proposal
roomtone-layout --init 7.1                          # or a plain preset: 2.0 2.1 5.1 5.1.2 7.1 7.1.2 7.1.4
roomtone-layout --validate                          # say what is wrong with the file
theater-set-eq --layout=FILE --write-config=/tmp/x.yml   # build a config for any layout without touching anything
```

(In a checkout: `scripts/layout.py` and `scripts/set-eq.py`; `install-autoroute.sh` installs `roomtone-layout` too.)
The stereo and 5.1 upmixes are offered only for layouts with `FL FR FC LFE SL SR` plus exactly two height speakers
(5.1.2, 7.1.2), listed left first; otherwise `eq` says why. Every preset except 5.1.2 starts with neutral room numbers
(zero delays and trims, no tone filters, flat bass set) until you measure.

The [Roomtone](https://github.com/praveenchandrahas/Roomtone) repository has the Layout page (identify each speaker with a quiet tone, preview, save with backup) and the full layout reference: [docs/layouts.md](https://github.com/praveenchandrahas/Roomtone/blob/main/docs/layouts.md).

### The presets

| Preset | Outputs | Speakers |
|---|---|---|
| `2.0` | 2 | FL FR. No sub, so no bass management; the upmixes are not offered |
| `2.1` | 6 | FL FR, and the sub on the LFE output (port 5) |
| `5.1` | 6 | FL FR FC LFE, surrounds on the interface's rear pair (ports 2, 3) |
| `5.1.2` | 8 | the author's rig: five speakers and the sub through an amplifier that does its own bass management, the ceiling pair on the interface's RL/RR outputs, his measured numbers |
| `7.1` | 8 | sides on ports 6, 7 and rears on ports 2, 3 |
| `7.1.2` | 10 | plus two top speakers on ports 8, 9 (PipeWire names them AUX8, AUX9) |
| `7.1.4` | 12 | plus four top speakers on ports 8 to 11 |

### The file, field by field

YAML or JSON, at most 64 KB. Nothing in it is ever run: it is read as data and checked, and an unknown key is an error.

```yaml
version: 1
name: 5.1 on my interface
preset: 5.1
room_defaults: neutral
amp_bass_management: false
crossover_hz: 140
output:
  device: alsa_output.usb-Example-00.analog-surround-51
  channels: 6
  port_names: [FL, FR, RL, RR, FC, LFE]
microphone:
  device: null
channels:
  - {name: FL, role: bed, port: 0, azimuth: -30, elevation: 0, bass: full}
  - {name: FR, role: bed, port: 1, azimuth: 30, elevation: 0, bass: full}
  - {name: FC, role: bed, port: 4, azimuth: 0, elevation: 0, bass: full}
  - {name: LFE, role: sub, port: 5, azimuth: 0, elevation: 0, bass: full}
  - {name: SL, role: bed, port: 2, azimuth: -110, elevation: 0, bass: full}
  - {name: SR, role: bed, port: 3, azimuth: 110, elevation: 0, bass: full}
```

| Field | Values | Default | Means |
|---|---|---|---|
| `version` | `1` | required | |
| `name` | 1 to 80 characters | `my layout` | shown in `eq status` and the tools |
| `preset` | text | none | which preset it started from; for information only |
| `room_defaults` | `author`, `neutral` | `neutral` | `author` uses the author's measured delays, trims and tone filters for the speakers with his names; `neutral` starts at zero |
| `amp_bass_management` | `true`, `false` | `false` | `true`: the amplifier sends the bass to the sub itself, so no bed speaker may have `bass: sub` |
| `crossover_hz` | 40 to 300 | 140 | the crossover for speakers with `bass: sub` |
| `note` | up to 400 characters | | |
| `output.device` | a PipeWire sink name, as `pw-link -i` shows it | empty | the sound card. `THEATER_USB` overrides it |
| `output.channels` | 2 to 32 | required | the card's number of outputs, and CamillaDSP's channel count |
| `output.port_names` | one name per output, all different | the standard 7.1 names, then `AUX8`, `AUX9`, ... | PipeWire's suffix for each output (`playback_FL`) |
| `microphone.device` | a PipeWire source name, or `null` | `null` | for Roomtone's measurements |
| `channels[].name` | 1 to 8 letters or digits, starting with a letter | required | |
| `channels[].role` | `bed`, `height`, `sub` | required | at ear height, on the ceiling, or the LFE output. At most one `sub`, at least one `bed` |
| `channels[].port` | 0 to `channels` - 1 | required | which output it is on; one speaker per output |
| `channels[].azimuth` | -180 to 180 | 0 | degrees from the seat, negative to the left; only draws the plan view |
| `channels[].elevation` | -10 to 90 | 0 | degrees above ear height; a `height` speaker needs at least 10 |
| `channels[].bass` | `full`, `sub` | `full` | `sub`: high-pass this speaker and send its bass to the sub (needs a `sub` in the layout) |

The list order is the order results are shown in. `roomtone-layout --init` and `--detect --write` back up an existing
file as `layout.yml.bak-<date>-<time>` and keep the newest 10.

If the file is broken, `set-eq.py` stops with `Invalid layout file, nothing changed`, and the router carries on with
the built-in layout so the sound does not go down. `roomtone-layout --validate` says what is wrong.

## Room numbers (`room.json`)

The room numbers (per-speaker delay and trim, the height-speaker tone match and trim, the bass set) can be kept in one JSON file, `room.json`, instead of editing the tables directly:

```bash
theater-set-eq --dump-room > room.json                            # the room in use now, as a template
$EDITOR room.json                                                  # change delays, trims, height tone, bass.base_set, bass.extra_filters
theater-set-eq --room=room.json --write-config=/tmp/proposed.yml   # build and check a config; nothing else is touched
theater-set-eq --room=room.json                                    # build it and load it (with your numbers)
```

`room.json` is plain JSON, strictly validated and never executed. Keys you leave out keep the built-in values; a bad file exits with code 2 and changes nothing.

`--write-config=PATH` validates with `camilladsp -c` when the binary exists, writes `PATH`, and does nothing else (no copy to `~/.config`, no restart, no relinking). `tests/golden/` holds configs generated before this feature existed; `tests/run.sh` checks that the default profile is still byte-identical.

### Make it last: the live room file

`--room=FILE` applies to that one build. To keep your numbers through the router's profile switches, put the file at
`~/.config/camilladsp/room.json` (or where `SETEQ_ROOM` points): every build then reads it, and says
`Room file in use: ...`. `--no-room` ignores it for one build. Roomtone's autocal writes this file when it applies a
measurement. A live room file that does not fit a layout other than the author's is ignored, with a message, rather
than breaking a profile switch.

### The file, field by field

```json
{
  "version": 1,
  "align": {
    "FL": {"delay_ms": 0.2, "trim_db": 0.0},
    "SL": {"delay_ms": 3.0, "trim_db": -4.4}
  },
  "height_tone": {
    "filters": [{"name": "ht_310", "type": "Peaking", "freq": 310, "gain": -7.5, "q": 1.0}],
    "trim_db": 1.0
  },
  "bass": {
    "base_set": "drone2",
    "extra_filters": [{"name": "my_cut_52", "freq": 52, "gain": -3.0, "q": 4.0}]
  }
}
```

| Field | Values | Means |
|---|---|---|
| `version` | `1` | required |
| `align.<speaker>.delay_ms` | 0 to 20 | delay of that speaker, in ms. Speaker names are the layout's (the author's: `FL FR FC LFE SL SR RL RR`) |
| `align.<speaker>.trim_db` | -20 to +6 | level change of that speaker, in dB |
| `height_tone.filters` | up to 16 filters: `name`, `type` (`Peaking`, `Highshelf`, `Lowshelf`), `freq` (20-20000 Hz), `gain` (-24 to +6 dB), `q` (0.3-12) | replaces the ceiling speakers' tone filters |
| `height_tone.trim_db` | -20 to +6 | level change of the ceiling speakers after their tone filters |
| `bass.base_set` | a [filter set](user/profiles.md#bass-filter-sets) name | the bass set, unless `--set` is given |
| `bass.extra_filters` | up to 32 peaking filters: `name`, `freq`, `gain`, `q` | added to the bass set, on the same speakers |

A filter name is 1 to 32 letters, digits or `_`, starting with a letter, used once, not the name of a built-in filter,
and not starting with a prefix the generator uses itself (`al_`, `h_hp_`, `h_lp_`, `h_dly_`, `inv_`, `up_`, `rt_`,
`ht_trim`). Duplicate keys, `NaN` and `Infinity` are refused. The file may be at most 1 MB.

**Tested how:** written with an AI assistant; checked against simulated rooms and REW exports; used and checked by the author in his own room (one room, one author). No external or second-person validation yet. Only the author's 5.1.2 layout has run on real hardware. Other layouts are tested by generating configs and router link sets and checking them (and `camilladsp -c` where it exists), not by listening.
