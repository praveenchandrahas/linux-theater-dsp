# Using linux-theater-dsp

Three programs do the work, and you mostly talk to one of them:

- **`eq`** (also installed as `theater-route`) is the command you use. Run as a service (the *router*), it watches
  PipeWire and keeps the player and Chrome linked into CamillaDSP, and switches CamillaDSP's profile to suit what is
  playing. Run by hand, it shows what is happening and lets you switch things.
- **`set-eq.py`** (installed as `theater-set-eq`) writes the CamillaDSP configuration file for a profile and makes
  CamillaDSP load it. The router calls it when the profile must change; you call it when you want to see or change the
  room correction.
- **The adaptive engine** (`upmix_engine.py`, the `theater-upmix` service) makes the ambience for the stereo upmix.
  The router starts and stops it.

The sound goes: player → CamillaDSP (upmix, then room correction) → the USB sound card → the amplifier. With the EQ
switched off, it goes player → USB sound card, and CamillaDSP does nothing.

## Where to start

1. **[Install](../install.md)** it: the Debian package, or a checkout.
2. **[First run](first-run.md)**: describe your speakers, write the first profile, start the services, and check that
   a film really goes through CamillaDSP.
3. Then read what you need:

| I want to… | Read |
|---|---|
| switch the EQ off and on, fix a profile, change the upmix flavour, see what is going on | [Everyday use](../usage.md) |
| know what each profile and flavour does to the sound, and which one a film gets | [Profiles and upmixes](profiles.md) |
| set up a speaker layout that is not the author's, or put in my own measured delays and EQ | [Your speakers and room](../configuration.md) |
| find out why there is no sound, or why the EQ is not on | [Troubleshooting](troubleshooting.md) |
| look up a command, an option or an environment variable | [Commands](commands.md), [Settings](settings.md) |
| know which files it writes and what it changes on my computer | [Files, and what it changes](files.md) |
| understand why it is built this way rather than using EasyEffects or PipeWire's upmix | [How it differs](../design-notes.md) |

## What you need

| | Required | Optional, for more |
|---|---|---|
| **Computer** | Linux with PipeWire (`pw-link`) and a systemd user session; Ubuntu 24.04 is what the package is built and tested for | |
| **Python** | Python 3 with PyYAML and numpy (`set-eq.py` loads the upmix module, which needs numpy) | scipy, for the adaptive engine |
| **CamillaDSP** | The `camilladsp` program, built with the PipeWire backend (its `linux-pipewire` release asset), and a user service `camilladsp.service` that runs it on `~/.config/camilladsp/config.yml`. Not packaged here: get it from [its releases](https://github.com/HEnquist/camilladsp/releases), or let the main project's `install.sh` fetch it | |
| **A sound card** | A multichannel USB interface that PipeWire shows as one sink (the author's is 8 channels) | |
| **Player** | mpv, with PipeWire node name `mpv` (mpv's default) | Its IPC socket at `$XDG_RUNTIME_DIR/theater-mpv.sock`, so the router can read the audio track. [mpv-object-audio](https://github.com/praveenchandrahas/mpv-object-audio) opens it and asks for the profile before the film starts |
| **Tools** | | `ffprobe` (from ffmpeg), to read a file's audio before it plays; `notify-send`, for the pop-ups |
| **The rest of the theatre** | | [Roomtone](https://github.com/praveenchandrahas/Roomtone), for a control page, the mpv overlay, measuring your room and writing `room.json` for you |

!!! note "The built-in room is the author's"
    With no layout file, everything assumes the author's 5.1.2 rig: his USB interface's name, his speaker wiring, and
    his measured delays, trims and filters. On any other system, write a layout file first
    ([First run](first-run.md#2-describe-your-speakers)); every preset except 5.1.2 starts with neutral numbers.
