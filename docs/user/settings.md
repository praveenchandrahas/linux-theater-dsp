# Settings (environment)

There is no settings file of its own: your speakers are in the [layout file](../configuration.md#your-speaker-layout),
your room in [`room.json`](../configuration.md#room-numbers-roomjson), and the switches you flip with `eq` are kept in
`~/.local/state/theater/` ([Files](files.md)). The rest can be changed with environment variables. Each is read only by
the program named.

To change one for the router, add it to the service with `systemctl --user edit theater-router.service`:

```ini
[Service]
Environment=THEATER_IDLE_RESET=300
```

A command you run by hand (`eq mode ...`) must see the same values as the router for the names and paths
(`THEATER_STATE_DIR`, `THEATER_CAMILLA_CONFIG`, `THEATER_USB`), so set those for your session too, or not at all.

## Everyone

| Variable | Default | Read by | Means |
|---|---|---|---|
| `ROOMTONE_LAYOUT` | `~/.config/roomtone/layout.yml` | router, `set-eq.py`, `roomtone-layout` | the layout file |
| `THEATER_USB` | the layout's `output.device` | router, `set-eq.py` | the sound card's PipeWire sink name |

## The router (`eq`, `theater-route`)

| Variable | Default | Means |
|---|---|---|
| `THEATER_STATE_DIR` | `~/.local/state/theater` | where the switches are kept |
| `THEATER_CAMILLA_CONFIG` | `~/.config/camilladsp/config.yml` | the file whose first line names the loaded profile. `set-eq.py` always writes the default path |
| `THEATER_MPV_SOCK` | `$XDG_RUNTIME_DIR/theater-mpv.sock` (`/tmp/...` without `XDG_RUNTIME_DIR`) | mpv's IPC socket |
| `THEATER_STEREO_APPS` | `chrom` | a regular expression (any case) for the PipeWire node names of stereo apps to upmix |
| `THEATER_APP_GRACE` | 4 s | how long such an app must play before it counts |
| `THEATER_UNKNOWN_GRACE` | 8 s | how long to wait for mpv to report its track before using `film` |
| `THEATER_MIN_GAP` | 8 s | the least time between two profile switches |
| `THEATER_IDLE_RESET` | 120 s | silence before going back to `film` |
| `THEATER_SETEQ` | `set-eq.py` beside the router | the profile generator to run |
| `THEATER_ENGINE_UNIT` | `theater-upmix.service` | the adaptive engine's service |
| `THEATER_ENGINE_GRACE` | 12 s | how long the engine gets to appear before the fixed upmix is used |
| `THEATER_CAMILLA_UNIT` | `camilladsp.service` | the service restarted when CamillaDSP stalls. `eq ensure`, `eq status` and `set-eq.py` always use `camilladsp.service` |
| `THEATER_STALL_WINDOW` | 10 s | how much of CamillaDSP's log is read, and how often, while sound goes into it |
| `THEATER_STALL_LINES` | 5 | short captures in that window that count as a stall |
| `THEATER_STALL_HOLD` | 120 s | the least time between two restarts for a stall |
| `THEATER_RENDER_ORDER` | from Omniphony's config | the object renderer's speaker order, for mpv's unnamed channels (`FL FR C LFE SL SR TFL TFR`) |
| `THEATER_OMNIPHONY_CONFIG` | `~/.config/omniphony/config.yaml` | where that order is read (its `current_layout`) |
| `THEATER_PW_LINK` | `pw-link` | the `pw-link` program (the tests use a stand-in) |
| `THEATER_CAMILLA_JOURNAL` | | tests only: a file read in place of CamillaDSP's log |

## `set-eq.py` (`theater-set-eq`)

| Variable | Default | Means |
|---|---|---|
| `SETEQ_ROOM` | `~/.config/camilladsp/room.json` | the live room file, read at every build when it exists |
| `SETEQ_RELOAD` | `hup` | `restart` always restarts CamillaDSP instead of reloading it in place |
| `SETEQ_RELOAD_WAIT` | 1.5 s | how long to wait after the reload before checking that nothing changed |
| `SETEQ_WAIT` | 12 s | how long to wait for CamillaDSP's ports after a restart |

## The adaptive engine (`upmix_engine.py`)

| Variable | Default | Means |
|---|---|---|
| `THEATER_ENGINE_N` | 1024 | the analysis window in samples (at 48 kHz, 1024 is 21.3 ms of added delay) |
| `THEATER_ENGINE_ALPHA` | 0.85 | smoothing over time |
| `THEATER_ENGINE_Q` | 0.4 | lower takes out more of the direct sound |
| `THEATER_ENGINE_LATENCY` | `10ms` | the `pw-cat` buffer |

## `theater-setup`

| Variable | Means |
|---|---|
| `SDHT_ALLOW_ROOT` | allow `install` and `uninstall` as root |
| `XDG_CONFIG_HOME` | where it looks for user units that would hide the packaged ones (default `~/.config`) |
