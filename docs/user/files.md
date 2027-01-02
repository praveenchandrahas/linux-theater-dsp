# Files, and what it changes

Everything runs as your own user; nothing needs `sudo` except installing the package. Nothing in this project opens a
network connection: the only socket it uses is mpv's local IPC socket.

## Files it writes

| File | Written by | What |
|---|---|---|
| `~/.local/state/theater/eq` | `eq on\|off\|toggle` | `on` or `off`. No file means on |
| `~/.local/state/theater/profile-mode` | `eq mode` | `auto`, `film`, `stereo` or `bed` |
| `~/.local/state/theater/flavour-stereo`, `flavour-bed` | `eq flavour` | the flavour of each upmix |
| `~/.local/state/theater/engine` | `eq engine`, the router | `on`, `off`, or `failed` when the engine did not come up |
| `~/.config/camilladsp/config.yml` | `set-eq.py` (and so the router) | the loaded profile. Its first line, `# theater-profile: NAME`, tells the router what is loaded |
| `~/.config/camilladsp/upmix/decor_sl.f32`, `decor_sr.f32`, `decor_tl.f32`, `decor_tr.f32` | `set-eq.py --upmix` | the four decorrelation filters the upmix profiles load (always the same bytes) |
| `~/.config/roomtone/layout.yml` | `roomtone-layout --init`, `--detect --write` | the speaker layout; the previous file is kept as `layout.yml.bak-<date>-<time>`, the newest 10 |
| `--write-config=PATH` | `set-eq.py` | only that file |

The state files, the layout file and a `--write-config` file are written to a temporary name first and then moved
into place, so a crash never leaves half a file. The state folder is shared with Roomtone's control page, which keeps its own files there.

From a checkout, `install-autoroute.sh` also writes into `~/.local/bin` (`theater-route`, `eq`, `set-eq.py`,
`upmix.py`, `upmix_engine.py`, `layout.py`, `roomtone-layout`) and `~/.config/systemd/user`
(`theater-router.service`, `theater-upmix.service`), and `make-default.sh` adds one line to the `mpv-atmos` on your
`PATH`, keeping the original as `mpv-atmos.bak`. The package writes only under `/usr`.

## Files it reads

| File | Read by | What for |
|---|---|---|
| `~/.config/roomtone/layout.yml` | all | your speakers |
| `~/.config/camilladsp/room.json` | `set-eq.py` | the live room numbers (Roomtone's autocal writes it) |
| `~/.config/omniphony/config.yaml` | the router | the object renderer's speaker order, for mpv's unnamed channels |
| CamillaDSP's log (`journalctl --user -u camilladsp.service`) | the router | the last 10 s, every 10 s, while sound goes into CamillaDSP, to spot a stall |
| the film being played | the router, through `ffprobe` | the audio track's channels and codec profile, when mpv does not report them or for `eq prepare`; local files only |

## What it changes on the computer

| What | When |
|---|---|
| **PipeWire links** | The router links mpv, matching apps (Chrome), the engine and CamillaDSP, and removes those programs' other links (mpv's direct links to the sound card while it goes through CamillaDSP; Chrome's link to its usual output while it is patched in). It links nothing else and removes no other program's links. |
| **`camilladsp.service`** | Reloaded (`SIGHUP`) or restarted by `set-eq.py` when the profile changes; restarted by the router when it stalls; started by `eq ensure`; enabled by the checkout's `install-autoroute.sh` and `make-default.sh`. Its unit file is never changed. |
| **`theater-upmix.service`** | Started and stopped by the router as the stereo upmix needs it. |
| **`theater-router.service`** | Started by `eq ensure`; enabled and started by `theater-setup install` or the checkout installers. |
| **Notifications** | `eq on`/`off` and a stall restart show one through `notify-send`, when it is installed. |

It never changes PipeWire's or WirePlumber's configuration, the sound card's settings, or the volume.

## Files it is given

The layout file and `room.json` are read as data and checked strictly: unknown keys, numbers out of range, duplicate
keys and files that are too large (64 KB for the layout, 1 MB for the room) are refused with a message, and nothing
in them is ever run. YAML is read with PyYAML's safe loader, or with a small built-in reader when PyYAML is missing.
