# How it is built

## The sound path

CamillaDSP runs as its own user service with PipeWire nodes at both ends. The router's whole job is to keep the right
PipeWire links between those nodes, the player and the sound card, and to keep the right file loaded in CamillaDSP.

```
                 EQ on, CamillaDSP ready                                          always kept linked
 mpv:output_* ─────────────────────► camilladsp-capture:input_1..N ─► CamillaDSP ─► camilladsp-playback:output_1..N ─► <sink>:playback_<port>
      │                                   ▲          ▲                                                                   ▲
      │ EQ off, or CamillaDSP not ready   │          │ SL SR TL TR inputs (stereo-ad only)                               │
      └───────────────────────────────────┼──────────┼───────────────────────────────────────────────────────────────────┘
                                          │          │
 <chrome>:output_FL/FR/MONO ──────────────┘   theater-upmix-out:output_AUX0..3 ◄─ upmix_engine.py ◄─ theater-upmix-in:input_FL/FR
   (FL and FR inputs, stereo profiles only)                                                         ◄─ mpv or Chrome FL, FR
```

Channel *i* of CamillaDSP is output port *i* of the sound card, in the layout's port order (the author's:
`FL FR RL RR FC LFE SL SR`, with RL and RR feeding the ceiling). The upmix is written in eight logical slots
(`FL FR TL TR FC LFE SL SR`) that the layout maps to ports.

## The processes

```
 theater-router.service ── theater-route daemon          (polls PipeWire every 0.5 s)
    ├─ pw-link -o / -i / -l, pw-link A B, pw-link -d A B   read the graph, add and remove links
    ├─ mpv's IPC socket                                    get_property current-tracks/audio, path (read only)
    ├─ ffprobe FILE                                        when mpv does not report the channel count
    ├─ set-eq.py --default | --upmix=KIND:FLAVOUR          switch the profile
    │     └─ camilladsp -c, write config.yml, systemctl --user kill --signal=HUP camilladsp.service (or restart + relink)
    ├─ systemctl --user start | stop theater-upmix.service
    └─ journalctl --user -u camilladsp.service             the stall watch → systemctl --user restart camilladsp.service

 theater-upmix.service ── upmix_engine.py run
    └─ pw-cat --record (theater-upmix-in, 2 ch) │ numpy STFT │ pw-cat --playback (theater-upmix-out, 4 ch)

 eq <command>         the same program, run by hand, by mpv-object-audio (ensure, prepare) or by Roomtone's theater-ctld
```

The router keeps no state in memory that matters: the switches are files in `~/.local/state/theater/`, and the loaded
profile is read back from the first line of CamillaDSP's config file. A restart of the router loses nothing, and
`eq` run by hand sees exactly what the daemon sees.

## One tick of the daemon

`daemon()` loops every 0.5 s. It reads the EQ switch and PipeWire's output ports, and acts when the set of relevant
ports (mpv, CamillaDSP, matching apps), the switch or the mode changed, or on every fourth tick anyway:

1. **`manage()`** decides the profile. `mpv_source()` asks mpv over IPC (at most every 2 s) and `classify()` turns
   channels and codec profile into `film`, `bed` or `stereo`; `want_profile()` adds the mode, the flavours and the
   engine switch; `decide()` applies the rate limit and the idle reset. If a switch is due, `run_seteq()` runs
   `set-eq.py`; otherwise `engine_watch()` keeps the engine service in step with the profile and falls back to the
   fixed upmix when its ports do not appear.
2. **`apply()`** makes the links. First CamillaDSP → sound card (lost at every CamillaDSP restart). Then Chrome
   (`route_apps()`), the engine (`route_engine()`) and mpv (`route_mpv()`): each adds the new links, checks that all of
   them exist, and only then deletes the old ones; if any is missing it rolls back. It returns the one-line summary
   that is logged when it changes (`[EQ on] mpv 8ch via CamillaDSP`).
3. **`stall_watch()`**, when nothing was switched in this tick and sound is going into CamillaDSP, reads CamillaDSP's
   recent log and restarts it when its capture keeps coming up short.

An exception in a tick is logged as `error: ...` and the loop goes on.

## What happens when a film starts

1. mpv-object-audio runs `eq ensure`, which starts `camilladsp.service` and the router if they are down.
2. It runs `eq prepare FILE`. `ffprobe` reads the default audio stream; `classify()` picks the kind; if the loaded
   profile differs, `set-eq.py` builds the new file, checks it with `camilladsp -c`, copies it over
   `~/.config/camilladsp/config.yml` and sends CamillaDSP `SIGHUP`. `reload_in_place()` then checks that the process,
   its ports and its links are exactly as before; if not, it restarts CamillaDSP and relinks (`relink()`).
3. mpv starts. Its ports appear in PipeWire, usually linked straight to the sound card by WirePlumber.
4. The daemon sees the new ports at its next tick. `manage()` finds the profile already right. `apply()` maps mpv's
   ports to the layout's (`mpv_ports()`: by name, or for the object renderer's unnamed `output_AUX<n>`, by the
   renderer's speaker order), links each into CamillaDSP, then removes the direct links and any link WirePlumber made
   by position.
5. While it plays, the stall watch reads CamillaDSP's log every 10 s.
6. When mpv closes, the daemon counts the silence; after 120 s it switches back to `film`.

Chrome follows the same path, except that it is only linked in while a stereo profile is loaded, and (with the engine
on) its left and right also go into `theater-upmix-in`.

## What `set-eq.py` writes

`build_config()` writes the YAML text itself (no YAML library), in this order:

```
# theater-profile: <profile>          ← read back by the router
devices:   PipeWire capture and playback, N channels, 48 kHz, chunk 1024, nodes camilladsp-capture / camilladsp-playback
filters:   bass set, upmix filters and decorrelators, heights high/low-pass, tone match, rattle, polarity, delays, gains
mixers:    up_in / up_out (upmix), heights_in / heights_out (bass to the sub through an extra channel N)
pipeline:  upmix → heights (bass to sub, tone match) → bass EQ → polarity → delay and trim per speaker
```

The numbers come from module tables (`FILTER_SETS`, `ALIGN`, `HEIGHT_TONE`), which `configure(layout)` rebuilds for a
layout and `apply_room()` overrides from a `room.json`. With the built-in layout the output is the same, byte for byte,
as before layouts existed.

## A reconnected sound card

The author's interface has no USB serial number, so after a reconnect PipeWire can register it under a suffixed name.
`resolve_usb()` (in both the router and `set-eq.py`) takes the configured name when all its ports exist, else the one
other sink whose name starts with it and has every port. `eq status` says when it did.
