# Commands

Package names first; the checkout's script is in brackets. Each packaged command also has a short manual page
(`man eq`, `man theater-set-eq`, `man roomtone-layout`, `man theater-setup`, `man theater-route`).

## `eq` and `theater-route` (`scripts/theater-route`)

One program that decides what to do by the name it is started under. With no arguments, `eq` shows the status and
`theater-route` runs the daemon; otherwise both take the same commands. An unknown command prints the help and exits 1.

| Command | Does |
|---|---|
| `theater-route daemon` | The router: runs until stopped. This is what `theater-router.service` runs. |
| `eq status [--json]` | Everything it knows, as text or as one JSON object ([format](../dev/interfaces.md#eq-status-json)). |
| `eq on`, `eq off`, `eq toggle` | Set the EQ switch and relink at once. Shows a notification when `notify-send` is installed. |
| `eq mode [auto\|film\|stereo\|bed]` | Show, or set, how the profile is chosen. `stereo` and `bed` are refused when the layout cannot take the upmix. |
| `eq flavour stereo voice\|balanced\|wide`, `eq flavour bed subtle\|balanced\|wide` | Set the upmix flavour. |
| `eq engine [on\|off]` | Show, or set, the adaptive engine for the stereo upmix. |
| `eq source` | mpv's audio track as mpv reports it, and its classification. |
| `eq prepare FILE` | Classify `FILE` with `ffprobe` and switch the profile now. Does nothing if the EQ is off, the mode is not `auto`, `FILE` is a URL, or `ffprobe` is missing. |
| `eq ensure` | Start `camilladsp.service` and `theater-router.service` if they are not active; silent when both are. |

`mode`, `flavour` and `engine` are kept in `~/.local/state/theater/` ([Files](files.md)) and then applied at once.
The daemon's timings and names can be changed with [environment variables](settings.md).

## `theater-set-eq` (`scripts/set-eq.py`)

Builds the CamillaDSP configuration for a profile, checks it with `camilladsp -c`, writes it to
`~/.config/camilladsp/config.yml`, and makes CamillaDSP load it (in place with `SIGHUP`, or by a restart).

**With no options** (or only `--default`, `--dry`, `--no-room`, `--rattle`, `--upmix=`, `--room=`, `--write-config=`,
`--layout=`) it builds the standing profile: `--set=drone2 --align --heights --heights-tone` on the author's layout,
`--set=flat` in place of `drone2` on any other. Otherwise only the options you give apply.

| Option | Does |
|---|---|
| `--set=NAME` | The bass filter set ([list](profiles.md#bass-filter-sets)). Default `rew`, or the live room's `bass.base_set`. |
| `SCALE MAX_HZ` | Two numbers: multiply every bass cut by `SCALE` (0 = no cuts) and keep only filters at or below `MAX_HZ`. Required with the `rew` set; otherwise they default to 1.0 and 300. |
| `--skip=a,b` | Leave out the named filters of the set. |
| `--align` | Apply each speaker's delay and trim. `--align=bed` leaves the height speakers untouched. |
| `--invert=FC,SL` | Flip the polarity of the named speakers. |
| `--heights` | High-pass the speakers with `bass: sub` and send their bass to the sub. With `--heights-hp=HZ` (default: the layout's `crossover_hz`), `--heights-lfe=DB` (gain as it joins the LFE, default 0), `--heights-delay=MS`, `--heights-invert`. |
| `--heights-tone` | Tone-match the height speakers (with `--heights`). |
| `--rattle[=X]` | Experimental: two broad cuts of 3 dB × `X` at 38 and 58 Hz, and a 28 Hz high-pass, to reduce a sub's buzz. |
| `--upmix=KIND[:FLAVOUR]` | Put an upmix in front: `stereo`, `stereo-ad` or `bed`, with a flavour. Refused for a layout that cannot take it. |
| `--dry` | Print the filter response, delays, trims and heights; write and load nothing. |
| `--dump-room` | Print the room in use (built-in or live) as `room.json`, and exit. |
| `--room=FILE` | Use this `room.json` for this build. |
| `--no-room` | Ignore the live `~/.config/camilladsp/room.json`. |
| `--write-config=PATH` | Check with `camilladsp -c` if found, write to `PATH`, and do nothing else. Not with `--upmix`. |
| `--layout=FILE` | Use this layout file instead of the default. |

Exit codes: 0 done; 1 a bad option, an unknown set or flavour, or `camilladsp -c` refused the file; 2 a bad layout or
room file, an option missing its value, or `--write-config` with `--upmix`. In each case nothing was changed.

## `roomtone-layout` (`scripts/layout.py`)

Shows, checks, writes or detects the speaker layout. Nothing here plays sound.

| Option | Does |
|---|---|
| (none) or `--show` | Print the active layout (the file, or the built-in one). |
| `--validate` | Check the file and say what is wrong, and whether the upmixes fit. Exit 2 if there is no file or it is wrong. |
| `--presets` | List the presets. |
| `--init PRESET` | Write a preset to the layout file, backing up the old one. |
| `--detect` | Read the sound cards' outputs from `pw-link -i` (or `pactl list sinks`) and propose a preset. Writes nothing unless `--write`. |
| `--device SINK` | With `--detect`: which sink, when there are several (the widest is the default). |
| `--write` | With `--detect`: write the proposal. |
| `--file PATH` | Use this layout file (default `~/.config/roomtone/layout.yml`, or `$ROOMTONE_LAYOUT`). |

## `theater-setup` (package only)

Turns the packaged router on or off for one user. It never touches CamillaDSP or PipeWire configuration.

| Command | Does |
|---|---|
| `theater-setup install` | `systemctl --user daemon-reload`, then `enable --now theater-router.service`. Notes hand-installed copies that would hide the package, reports CamillaDSP and linger. |
| `theater-setup uninstall` | Stop and disable `theater-router.service` and `theater-upmix.service`. Your files stay. |
| `theater-setup check` | Report only: the service, hand-installed copies, CamillaDSP, which `eq` is on the `PATH`. |
| `--dry-run` (or `-n`) | With `install` or `uninstall`: print each step as `would run: ...` and change nothing. |

`install` and `uninstall` refuse to run as root (unless `SDHT_ALLOW_ROOT` is set). Exit code 2 for a missing or unknown argument.

## Checkout scripts

| Script | Does |
|---|---|
| `scripts/install-autoroute.sh` | Copy the router, `set-eq.py`, the upmix modules and `layout.py` into `~/.local/bin`, link `eq` and `roomtone-layout`, write `theater-router.service` and `theater-upmix.service` into `~/.config/systemd/user`, enable and restart the router, enable `camilladsp.service` if it is not, then show `eq status`. Safe to re-run; this is how a checkout is updated. |
| `scripts/install-autoroute.sh remove` | Stop and disable both services and delete what it installed. |
| `scripts/make-default.sh` | Load the standing profile with `set-eq.py`, install the router if needed (and refresh `theater-route` and `layout.py`), enable and start `camilladsp.service` and `theater-router.service`, switch the EQ on, add `eq ensure` to the `mpv-atmos` on your `PATH` (keeping `mpv-atmos.bak`), then check it all. |
| `scripts/make-default.sh --check` | Only the checks. Exit 1 if something needs attention. |
| `scripts/route-mpv.sh on\|off\|status` | Link a playing mpv through CamillaDSP, or straight to the interface, by hand, building the new route before removing the old one. Written for the author's interface and its 8 channels only; it does not read the layout file. |

## `upmix_engine.py`

In `/usr/lib/linux-theater-dsp/` (or `scripts/`). The router starts it through `theater-upmix.service`; you do not
need to run it.

| Command | Does |
|---|---|
| `upmix_engine.py run` | The engine as a service: records `theater-upmix-in` and plays `theater-upmix-out` with `pw-cat`. |
| `upmix_engine.py stdio` | Raw 32-bit float stereo on standard input, four feeds on standard output: for tests and offline use. |
| `upmix_engine.py bench` | How long each step takes against the real-time budget. |
