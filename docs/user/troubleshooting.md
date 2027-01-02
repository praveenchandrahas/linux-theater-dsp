# Troubleshooting

Start with `eq status`: it names the switch, both services, the loaded profile, what mpv plays and where each of its
channels goes. The router's own log says what it did and when:

```bash
journalctl --user -u theater-router.service -f      # the router
journalctl --user -u camilladsp.service -n 50       # CamillaDSP
journalctl --user -u theater-upmix.service -n 30    # the adaptive engine
```

## What the last line of `eq status` means

| `eq status` says | What it means, and what to do |
|---|---|
| `=> audio goes through CamillaDSP (EQ active)` | All is well. |
| `=> audio goes direct to the USB interface (no EQ)` | The EQ is off (`eq on`), or CamillaDSP is not ready. Check the `CamillaDSP:` line and its log. The router moves mpv back into CamillaDSP by itself once it is ready. |
| `=> mixed or unfinished routing (the daemon will normally fix this within a second)` | Wait a second and ask again. If it stays, check that `Router daemon:` is `active`. |
| `=> USB interface not connected: ...` | The sound card named in the layout (`output.device`) is not in PipeWire, under its own name or a reconnected one. Plug it in, or check the name with `pw-link -i`; `THEATER_USB` overrides it. |
| `=> NOT routed: its channels may reach the wrong speakers` | mpv's channels have no names (the object renderer opens them as `AUX0`, `AUX1`, ...), and the router could not match them to your speakers. See [unnamed channels](#unnamed-channels). |
| `PipeWire: not reachable` | `pw-link` did not answer. Is PipeWire running in this session? |
| `mpv: not playing` | No PipeWire node called `mpv` has output ports. The router only handles a node named `mpv` (mpv's default `--audio-client-name`). |
| `Source: not identified (mpv IPC socket missing or no audio track yet; see 'eq source')` | The router cannot ask mpv what it plays, so after 8 s it uses `film`. See [the profile is wrong](#the-profile-is-wrong). |
| `USB interface: found as "...", not the configured name` | The sound card came back under another name after a reconnect (it has no USB serial number to be recognised by). The router uses it anyway; harmless. |

## The profile is wrong

- **`eq source` says `Cannot reach mpv's IPC socket ...`.** mpv has no socket where the router looks
  (`$XDG_RUNTIME_DIR/theater-mpv.sock`). mpv-object-audio opens it; for plain mpv, add `input-ipc-server=` with that
  path to `mpv.conf` ([First run](first-run.md#7-let-the-router-see-the-audio-track)). `THEATER_MPV_SOCK` points the
  router elsewhere.
- **The mode is fixed.** `eq mode` shows it; `eq mode auto` lets the router choose again.
- **It is the rate limit.** Switches are at least 8 s apart, and Chrome must play for 4 s before it counts.
- **The layout cannot take the upmix.** Everything then gets `film`. `roomtone-layout --validate` says why.
- **The router log says `FAILED:`** after `profile A -> B`. `set-eq.py` could not build or load the file; the rest of
  the line is its last message. It tries again after 30 s. To see the whole message, run the same build by hand:
  `theater-set-eq --upmix=B` for an upmix profile (`B` as the log names it, such as `bed:balanced`; this loads it), or
  `theater-set-eq --write-config=/tmp/x.yml` for `film` (this only builds and checks).
- **`eq prepare` did nothing.** It only acts with the EQ on, in mode `auto`, on a local file (not a URL), and when
  `ffprobe` is installed.

## Unnamed channels

The object renderer in mpv-object-audio opens its output without channel names. The router then places mpv's
`output_AUX0`, `output_AUX1`, ... by the renderer's speaker order: `THEATER_RENDER_ORDER` when set (names separated by
spaces or commas), else the `current_layout` in Omniphony's `~/.config/omniphony/config.yaml`, else
`FL FR C LFE SL SR TFL TFR`. It leaves them alone, and says so, when the count differs from the renderer's or a name
has no speaker in your layout. `eq status` shows the mapping it used (`placed by the renderer's order (AUX0->FL ...)`).

## The ceiling and surrounds are silent in the stereo upmix

- `eq status` says `WARNING: the engine is running but nothing plays into it`: the engine runs but no source is linked
  into it. Give the router a few seconds, then check its log.
- `Adaptive engine: failed`: it did not come up within 12 s and the router switched to the fixed matrix. The router
  log says `adaptive engine did not come up within 12 s: using the fixed upmix`. Look at the engine's log; a missing
  numpy or scipy stops it at once. `eq engine on` tries again.
- Clicks in the surround or ceiling feeds: the engine logs `real-time scheduling: none` when it got no real-time
  priority, and `slow hop(s)` when the computer was too busy. Give your user an `rtprio` limit, or make sure rtkit is
  running.

## Chrome is not upmixed

`eq status` lists each matching app with how many of its channels are patched into CamillaDSP. `0/2 ... (not patched:
profile is not stereo, EQ is off or CamillaDSP is not ready)` is expected while mpv plays or the EQ is off. Only apps
whose PipeWire node name matches `THEATER_STEREO_APPS` (default: contains `chrom`, any case) are handled.

## Speakers go almost silent, but the meters move

CamillaDSP has stalled. The router restarts it by itself, within about 20 s of sound reaching it, and logs
`CamillaDSP was passing on almost nothing ... restarted it`, with a notification. If the restart failed, it says so.
Restarting `camilladsp.service` by hand does the same; the router relinks within a second. See
[Everyday use](../usage.md#the-router).

## Messages from `set-eq.py`

| Message | Means |
|---|---|
| `Config check FAILED, nothing changed:` | `camilladsp -c` refused the generated file; its reason follows. The old configuration is still loaded. |
| `Invalid layout file, nothing changed: ...` / `Invalid room file, nothing changed: ...` | The message says which key is wrong and why. Exit code 2. |
| `Ignoring the live room file ...: it does not fit the layout in use` | The live `room.json` was made for another layout; Roomtone's autocal writes a matching one on its next apply. |
| `No upmix is offered for the layout '...'` | The layout lacks a speaker the upmix writes to, or does not have exactly two height speakers. |
| `CamillaDSP's ports did not appear. Check: systemctl --user status camilladsp` | After a restart CamillaDSP did not come up within 12 s (`SETEQ_WAIT`). If mpv was going through it, it is put on the direct route: `Fell back to a direct route so you still have sound (no EQ).` |
| `Could not rebuild the full path (...). Fell back to a direct route (no EQ).` | Some links could not be made after a restart. The router normally puts things right within a second. |
| `--write-config cannot be combined with --upmix` | The upmix writes decorrelator files next to the live configuration, so it cannot be built to a side file. |

## Installing

| Message | Do this |
|---|---|
| `pw-link not found (install pipewire-bin).` | `sudo apt install pipewire-bin`. |
| `.../.local/bin/eq already exists and is not ours.` | Another program is called `eq`. Rename or remove it, then run `install-autoroute.sh` again. |
| `NOTE: numpy and scipy are needed by upmix_engine.py ...` | Install `python3-numpy python3-scipy`. numpy is also needed to build any profile. |
| `Run theater-setup as your normal user, not as root` | It sets up services for one user. |
| `No user systemd session available; nothing was changed.` | Run it from your desktop session (or an SSH login with a user session), not from `sudo` or a container. |
| `NOTE: .../.local/bin/eq exists. It is a hand-installed copy...` | An older checkout install hides the package. `./scripts/install-autoroute.sh remove` in that checkout removes it. |
| `layout error: ...` | `roomtone-layout` could not read or accept the layout file; the message says where. |

!!! note "A broken layout file and the router"
    The router does not stop for a broken layout file: it keeps the built-in layout so the sound stays up. The text of
    `eq status` does not say so; `eq status --json` has the reason in `layout.error`, and `roomtone-layout --validate`
    prints it.

## Still stuck

Open an [issue](https://github.com/praveenchandrahas/linux-theater-dsp/issues) with the output of `eq status` and the
last lines of the router's log.
