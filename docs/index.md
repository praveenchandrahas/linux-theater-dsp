# linux-theater-dsp

**The sound path of a software-defined home theatre on Linux.** It keeps the player linked into
[CamillaDSP](https://github.com/HEnquist/camilladsp) (a program that applies filters, delays and level changes to
audio in real time) through PipeWire, picks the right CamillaDSP profile for what is playing, and generates those
profiles: room correction for every source, plus an upmix that turns stereo and 5.1 into 5.1.2, with the two ceiling
speakers fed.

It is one part of the [Software Defined Home Theatre](https://github.com/praveenchandrahas/Software-Defined-Home-Theatre)
(SDHT). Its siblings: [mpv-object-audio](https://github.com/praveenchandrahas/mpv-object-audio) (the player, which asks
this project for the right profile before a film starts), [Roomtone](https://github.com/praveenchandrahas/Roomtone)
(measurement, the control page and the mpv overlay, which read and drive the `eq` command),
[Foyer](https://github.com/praveenchandrahas/foyer), [seekthumbs](https://github.com/praveenchandrahas/seekthumbs) and
[mpv-shelf](https://github.com/praveenchandrahas/mpv-shelf).

<div class="grid cards" markdown>

-   **Using linux-theater-dsp**

    ---

    Install it, describe your speakers, and let it route every film and YouTube video through the room correction.
    Switch it off, change the upmix, see what it is doing.

    [Start here](user/index.md)

-   **Developing linux-theater-dsp**

    ---

    A small router that polls PipeWire, a generator of CamillaDSP configuration files, and a real-time ambience engine.
    How they fit, what they talk to, and how to test and release them.

    [For developers](dev/index.md)

</div>

## What it does

| | |
|---|---|
| **Routes by what is playing** | The router watches PipeWire twice a second. When the player or Chrome starts, it links them into CamillaDSP and only then removes the direct route, so there is no silent gap. See [Everyday use](usage.md). |
| **Picks the profile** | Atmos and DTS:X play with no upmix (`film`). A 5.1 track gets the ceiling speakers added (`bed`). Stereo, and Chrome, get the full upmix (`stereo`). See [Profiles and upmixes](user/profiles.md). |
| **Generates the room correction** | `set-eq.py` writes the CamillaDSP file: bass EQ, per-speaker delays and level trims, bass management for the ceiling speakers, and their tone match. Your numbers go in a `room.json`; your speakers in a layout file. See [Your speakers and room](configuration.md). |
| **Upmixes adaptively** | For stereo, an optional engine separates what is direct sound from what is ambience, and sends only the ambience to the surrounds and the ceiling. If it does not start, the fixed matrix takes over. |
| **Falls back rather than goes quiet** | If CamillaDSP is missing or not ready, the player is put straight on the sound card, without the EQ. If CamillaDSP stalls (running, but passing on almost nothing), the router restarts it. |

## Install in one line

On Ubuntu 24.04, download `linux-theater-dsp_<version>_all.deb` and `SHA256SUMS` from
[Releases](https://github.com/praveenchandrahas/linux-theater-dsp/releases), then:

```bash
sha256sum -c --ignore-missing SHA256SUMS
sudo apt install ./linux-theater-dsp_*_all.deb
```

The package switches nothing on. [First run](user/first-run.md) takes you from there to a film playing through
CamillaDSP.

!!! warning "Experimental, and written for one room"
    Every delay, trim and filter built into the code was measured in the author's room, for his 5.1.2 rig. Other
    speaker layouts are tested only by generating their files and checking them, not by listening. Written with an AI
    assistant; checked against simulated rooms and REW exports; used and checked by the author in his own room (one
    room, one author). No external or second-person validation yet. What has been checked on the real rig, and when,
    is in the main project's [status page](https://github.com/praveenchandrahas/Software-Defined-Home-Theatre/blob/main/docs/status.md).
