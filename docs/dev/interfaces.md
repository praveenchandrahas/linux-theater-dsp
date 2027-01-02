# Interfaces and siblings

What this project offers to other programs, and what it expects of them. Change any of these and a sibling may break:
search the sibling repositories for the name first.

## Commands

The `eq` commands are the way in for people and for the siblings; every one is on [Commands](../user/commands.md).
Programs should call `eq`, not edit the state files, so that the change takes effect at once.

## `eq status --json` {#eq-status-json}

One JSON object, `schema: 1`. New keys may be added; readers ignore what they do not know. Keys that need PipeWire are
absent or empty when `pipewire` is false.

| Key | Holds |
|---|---|
| `schema`, `time` | `1`; Unix time of the snapshot |
| `eq` | `switch` (`on`/`off`), `state_file`, `router` and `camilla` (the services' `systemctl --user is-active` answers), `camilla_summary` (a one-line reading of the loaded file: bass set, alignment, heights) |
| `dsp` | `profile` (from the config file's first line), `pmode`, `flavours` (`stereo`, `bed`), `engine` (`state`, `service`, `ports_up`, `linked`, `input_from`: the nodes feeding it) |
| `pipewire` | `false` when `pw-link` did not answer |
| `usb_up`, `usb_node` | whether every port of the sound card exists (set only while mpv plays); `usb_node` is set only when the card was found under another name |
| `apps` | one entry per matching app: `name`, `patched` and `total` channels |
| `mpv` | `playing`, `channels` (the layout ports it feeds), `source` (`codec`, `profile`, `channels`, `kind`, `why`), `route` (`via`, `direct`, `to_usb`, `channels`: link counts), `verdict` (`cam`, `direct`, `mixed`, `usb-missing`, `unmapped`), and when relevant `unnamed` (port → mpv's `AUX` port) or `why` |
| `layout` | `name`, `source`, `error` (why the layout file was not used, else `null`), `ports`, `device`, `amp_bass_management`, `channels` (name, role, port, port name, azimuth, elevation, bass), `upmix` (`fits`, `why`) |

`tests/test_status.py` holds the text output to golden files and checks that the JSON says the same.

## Files

| File | Format |
|---|---|
| `~/.local/state/theater/eq` | `on` or `off` and a newline; a missing file is `on` |
| `~/.local/state/theater/profile-mode`, `flavour-stereo`, `flavour-bed`, `engine` | one word and a newline; an unknown word counts as the default |
| `~/.config/camilladsp/config.yml` | CamillaDSP's file. The first line, `# theater-profile: NAME`, is the profile the router reads back (any of the first five lines is read; none means `film`) |
| `~/.config/roomtone/layout.yml` | the [layout](../configuration.md#the-file-field-by-field), version 1 |
| `~/.config/camilladsp/room.json` | the [room](../configuration.md#the-file-field-by-field_1), version 1 |

## PipeWire names

| Name | Who makes it |
|---|---|
| `mpv:output_<PORT>`, or `mpv:output_AUX<n>` without channel names | mpv (node `mpv`) |
| `camilladsp-capture:input_<i>`, `camilladsp-playback:output_<i>`, *i* = 1..N | CamillaDSP, from the `devices` section `set-eq.py` writes |
| `<sink>:playback_<PORT>` | the sound card; `<sink>` is the layout's `output.device`, `<PORT>` its `port_names` |
| `theater-upmix-in:input_FL`, `input_FR`; `theater-upmix-out:output_AUX0..3` | the engine, through `pw-cat` with `node.autoconnect = false` |

The engine's outputs go to CamillaDSP's SL, SR, TL and TR inputs: AUX0 and AUX1 are the ambience of left and right,
AUX2 and AUX3 their sum and difference divided by √2, for the ceiling.

## What it reads from others

| From | What |
|---|---|
| mpv's IPC socket | `get_property` of `current-tracks/audio` (`demux-channel-count`, `codec-profile`, `codec`) and `path`; `eq source` also `audio-codec-name` and `audio-params`. It never sends a command that changes anything. |
| Omniphony's `config.yaml` | the names under `current_layout:`, for the order of unnamed channels |
| CamillaDSP's journal | lines matching `Capture: waited ... but only got N of M bytes` with N > 0 |

## The siblings

- **[mpv-object-audio](https://github.com/praveenchandrahas/mpv-object-audio)** (and the older `mpv-atmos`) runs
  `eq ensure` and `eq prepare FILE` before it starts mpv, when `eq` is on the `PATH` (`OBJECT_AUDIO_DSP=0` turns this
  off), and opens mpv's IPC socket where the router looks. Its object renderer is why the router places unnamed
  channels by Omniphony's speaker order.
- **[Roomtone](https://github.com/praveenchandrahas/Roomtone)**:
    - its control page, `theater-ctld`, runs `eq status --json` (cached for about a second) and offers a fixed set of
      actions that run `eq on|off`, `eq mode`, `eq flavour` and `eq engine`, asking for confirmation while something
      plays. It finds `eq` through `THEATER_EQ`, the `PATH` or `~/.local/bin/eq`, and keeps its token in the same
      state folder. Its tests compare its copies of the mode and flavour names with the router's.
    - autocal builds proposals with `set-eq.py --room=FILE --write-config=PATH`, reads the room with `--dump-room`,
      checks its copy of the filter sets against `FILTER_SETS`, and writes the live `room.json` that every later build
      reads.
    - it carries a copy of `layout.py` as `autocal/layout.py`, and its package depends on this one.
- **[Foyer](https://github.com/praveenchandrahas/foyer)** changes the sound only through theater-ctld's actions, never
  by calling `eq` itself.
- **[The main project](https://github.com/praveenchandrahas/Software-Defined-Home-Theatre)** holds the shared packaging
  kit and CI workflows, the `install.sh` that fetches CamillaDSP, and `versions.lock`, which pins this package's release.
