# Everyday use

Once it is set up ([First run](user/first-run.md)), the router does its work by itself: it keeps mpv and Chrome linked
into CamillaDSP and switches the profile to suit what is playing. The **`eq`** command (the `theater-route` program)
is how you see what it is doing and change what it does.

## The `eq` command

| Command | Does |
|---|---|
| `eq` or `eq status` | What is happening now: the switch, the services, the profile, what mpv plays and where each channel goes. |
| `eq status --json` | The same facts as one JSON object, for scripts and the status page ([format](dev/interfaces.md#eq-status-json)). |
| `eq on` / `eq off` / `eq toggle` | EQ on: player → CamillaDSP → USB interface (upmix, bass EQ, delays, trims). EQ off: player → USB interface directly, nothing from CamillaDSP at all. Takes effect at once. |
| `eq mode` | Show the mode and the profile. |
| `eq mode auto\|film\|stereo\|bed` | Which profile is used. `auto` (the default) picks it from what is playing; the others fix it until you set `auto` again. |
| `eq flavour stereo voice\|balanced\|wide` | The flavour of the stereo upmix (also used by the adaptive one). |
| `eq flavour bed subtle\|balanced\|wide` | The flavour of the 5.1 upmix. |
| `eq engine` | Show whether the adaptive engine is on, off or failed, and its service state. |
| `eq engine on\|off` | Stereo upmix with the adaptive ambience engine (on, the default) or the fixed matrix (off). `on` also clears a *failed*. |
| `eq source` | What mpv reports about its audio track and how it is classified; use it to check detection. |
| `eq prepare FILE` | Read `FILE`'s audio with `ffprobe` and switch the profile now. mpv-object-audio calls this before it starts mpv. |
| `eq ensure` | Start `camilladsp.service` and `theater-router.service` if they are not running. mpv-object-audio calls this too. |

`eq mode`, `eq flavour` and `eq engine` switch the profile straight away if what is playing calls for it. Every option
of every command is on [Commands](user/commands.md).

!!! tip "EQ off is louder (on the author's numbers)"
    The author's room correction mostly cuts: level trims of up to 4.4 dB and bass filters that cut room peaks. So on
    his rig the direct route sounds louder. Compare at matched levels, not by which is louder. A neutral room (any
    layout other than the author's, before you add numbers) has no cuts.

## What plays how (mode `auto`)

| What is playing | Profile | Why |
|---|---|---|
| mpv, a track whose codec profile names Atmos or DTS:X | `film` | Object audio already drives the ceiling speakers: no upmix |
| mpv, a 5.1 track (6 channels) | `bed:<flavour>` | The ceiling speakers are made from the surrounds |
| mpv, a mono or stereo track | `stereo-ad:<flavour>` (engine on) or `stereo:<flavour>` | The full upmix |
| mpv, any other channel count (7.1, for example) | `film` | No upmix |
| mpv, but it has not said what it plays after 8 s | `film` | mpv's IPC socket is missing, or there is no audio track yet |
| Chrome (or another app matching `THEATER_STEREO_APPS`), playing for 4 s, and no mpv | the stereo upmix | Short sounds (a notification) do not count |
| nothing, for 120 s | back to `film` | So the next film starts clean |

mpv always wins over Chrome. Profile switches are at least 8 s apart (unless you ask for one with a command), and a
failed switch is tried again after 30 s. What each profile and flavour does to the sound is on
[Profiles and upmixes](user/profiles.md).

If your speaker layout cannot take the upmix (it needs front left and right, centre, LFE, two surrounds and exactly two
height speakers), every source gets `film`, and `eq mode stereo` or `bed` says why and changes nothing.

## The router

The daemon (`theater-route daemon`, run by `theater-router.service`) checks PipeWire twice a second, acts at once when
something relevant appears or goes, and looks at everything again every 2 s anyway. Whenever mpv shows up, it links
its channels to CamillaDSP and removes the direct route, "make before break", so there is never a silent gap. If
CamillaDSP is missing or half-ready, it leaves (or puts) mpv on the direct route instead. It also keeps CamillaDSP's
outputs linked to the USB interface, since those links are lost every time CamillaDSP restarts.

Chrome is linked into CamillaDSP's front left and right inputs only while a stereo profile is on; otherwise it is left
on its own output. What the router did is in its log: `journalctl --user -u theater-router.service -f`.

**A stalled CamillaDSP is restarted.** CamillaDSP can keep running yet pass on only a trickle of sound: its own meters (and so `eq status`, the control page and anything reading its levels) still show levels, but the speakers get almost silence. On the author's rig this happened on 1 Jan 2027 after the USB interface was plugged in again, and a restart cured it. Its log shows it: `Capture: waited 1s but only got 8192 of 32768 bytes` about once a second (a capture of 0 bytes is only silence, with nothing playing). While something is linked into CamillaDSP, the daemon looks at the last 10 s of its journal every 10 s; with 5 or more such short captures it restarts `camilladsp.service`, relinks, logs it and shows a notification. It waits at least 120 s between two such restarts. Settings: `THEATER_STALL_WINDOW` (10 s), `THEATER_STALL_LINES` (5), `THEATER_STALL_HOLD` (120 s), `THEATER_CAMILLA_UNIT` (`camilladsp.service`). Tested in simulation with the log lines from that day; it hasn't yet met a real stall.

## Profile switching

**Profile switches are gapless by default.** After writing a new config, `set-eq.py` sends CamillaDSP a `SIGHUP` so it re-reads the config in place (no websocket, no change to the unit file). It then checks that the same process is still running with all of its ports and exactly the same links; if anything differs it falls back to a full restart plus relinking, as before. Set `SETEQ_RELOAD=restart` to force the restart, and `SETEQ_RELOAD_WAIT` (default 1.5 s) to change how long it waits before checking.

If the restart leaves CamillaDSP without its ports, or the path cannot be rebuilt, `set-eq.py` puts mpv on the direct
route so you still have sound, without the EQ.

## Status and control page

`eq status --json` is meant to be read by other tools. A local control page (`theater-ctld`) and an mpv overlay that read this status and drive `eq` live in the [Roomtone](https://github.com/praveenchandrahas/Roomtone) repository (`gui/`, `overlay/`). Install this project first (the package, or `./scripts/install-autoroute.sh` in a checkout) so that `eq status --json` exists, then install those from the Roomtone repository.

For adapting the upmixers and room correction to your own speakers and room, see [Your speakers and room](configuration.md).
