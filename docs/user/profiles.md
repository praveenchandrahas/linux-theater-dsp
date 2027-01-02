# Profiles and upmixes

A *profile* is one CamillaDSP configuration file. Each has the same room correction (the *standing profile*), and all
but `film` put an upmix stage in front of it. The first line of the file names the profile
(`# theater-profile: bed:balanced`), which is how `eq status` knows what is loaded.

| Profile | Upmix | For |
|---|---|---|
| `film` | none | Atmos and DTS:X (the object renderer already feeds the ceiling), 7.1, and anything not identified |
| `bed:subtle`, `bed:balanced`, `bed:wide` | 5.1 → 5.1.2: the ceiling speakers are made from the surrounds | 5.1 films (DTS-HD MA, TrueHD, FLAC 5.1) |
| `stereo:voice`, `stereo:balanced`, `stereo:wide` | 2.0 → 5.1.2, a fixed matrix | stereo films, YouTube in Chrome |
| `stereo-ad:voice`, ... | 2.0 → 5.1.2, with the adaptive engine making the surround and ceiling feeds | the same, when `eq engine` is on (the default) |

The default flavour of each is `balanced`. Which profile plays when is on [Everyday use](../usage.md#what-plays-how-mode-auto).

## The standing profile: room correction

`theater-set-eq` with no options (or `--default`) builds the standing profile. On the author's layout that is
`--set=drone2 --align --heights --heights-tone`; on any other layout, `--set=flat` in place of `drone2`. In the order
CamillaDSP runs them:

1. **Heights' bass to the sub** (`--heights`). Each speaker whose layout entry says `bass: sub` (the author's two
   ceiling speakers) is high-passed at the layout's `crossover_hz` (140 Hz), and what it loses, summed and low-passed at
   the same frequency, is added to the LFE channel. Both filters are 4th-order Linkwitz-Riley.
2. **Tone match of the height speakers** (`--heights-tone`). On the author's rig: a cut of 7.5 dB at 310 Hz and of
   7 dB at 1.7 kHz, a 2.5 dB high shelf from 6 kHz, then +1 dB. Measured in his room; a neutral room has none until a
   `room.json` brings some.
3. **Bass EQ** (`--set=NAME`): a set of peaking filters on every speaker that plays bass (the layout's `bass: full`
   speakers, and the sub).
4. **Alignment** (`--align`): a delay and a level trim per speaker, so every speaker arrives at the seat at the same
   time and level.

The numbers for 2 to 4 come from the code's built-in tables (the author's room), overridden by a `room.json` when
there is one. See [Your speakers and room](../configuration.md).

!!! warning "Hand-made profiles last until the next switch"
    The router always builds the standing profile, with the upmix it needs. A `theater-set-eq --set=hump14` typed by
    hand stays loaded only until the router next switches profile. Changes meant to last go in the live room file,
    `~/.config/camilladsp/room.json`, which every build reads (and which Roomtone's autocal writes).

### Bass filter sets

All were fitted to sweeps of the author's room, so they fit no other room. `flat` has no filters.

| Set | Filters |
|---|---|
| `rew` | the 8 cuts REW fitted to flatten the left speaker's sweep |
| `hump8`, `hump14`, `hump20` | fitted so that 36-160 Hz sits about 8, 14 or 20 dB above the mids, tapering to flat by 250 Hz; Q at most 5 |
| `thump14`, `thump20`, `thump20x` | a hump set with the region around 63 Hz lifted back, by different amounts |
| `punch20`, `punch20x` | a thump set with 45-52 Hz cut harder |
| `tight20x` | `thump20x` with 80-130 Hz cut harder |
| `drone1`, `drone2`, `drone3` | `punch20x` plus two more cuts at 72 and 84-88 Hz, gentle to strong; `drone2` is the author's standing set |
| `flat` | none: the starting point for any layout that is not the author's |

## The stereo upmix

Written in CamillaDSP as mixers, filters, delays and four all-pass FIR filters (decorrelators, which smear the timing
of a copy so it no longer sounds like the same source). From left and right:

- **Centre**: part of the *phantom centre* (what left and right have in common, `(L+R)/2`) above 150 Hz moves to the
  centre speaker, so speech sits on the screen.
- **Surrounds**: only the *side signal* (what differs, `(L-R)/2`), limited to 200 Hz-9 kHz, decorrelated and
  delayed, so it fuses with the front image rather than sounding like an echo. Mono material, such as a voice, has no
  side signal, so nothing goes behind or above you.
- **Ceiling**: the same side signal (with a little of the centre in `wide`), high-passed at 300 Hz, decorrelated and
  delayed more.
- **Bass** stays in front left and right; the LFE output gets nothing from the upmix. On the author's rig the amplifier
  sends the bass to the sub itself.

| Flavour | Centre share | Surrounds | Surround delays | Ceiling | Ceiling delays |
|---|---|---|---|---|---|
| `voice` | 65 % | -12 dB | 10 / 14 ms | -16 dB | 18 / 22 ms |
| `balanced` | 40 % | -6 dB | 12 / 17 ms | -10 dB | 20 / 25 ms |
| `wide` | 25 % | -3 dB | 14 / 19 ms | -6 dB | 24 / 30 ms |

Levels are relative to each front channel, for a fully uncorrelated stereo signal. A fixed matrix cannot follow the
music: a hard-panned instrument leaks into the surrounds at the side signal's level. So the levels are kept
deliberately modest, in three flavours you can compare by ear.

### The adaptive engine (`stereo-ad`)

With `eq engine on`, the router starts `theater-upmix.service` and links left and right into it as well. For each
slice of time and frequency, the engine estimates how much is direct sound (a voice or instrument with a stable
left/right relationship) and how much is ambience (reverb, applause, anything uncorrelated), and outputs only the
ambience, nothing below 150 Hz. CamillaDSP then treats that ambience like the fixed upmix treats the side signal
(filtered, decorrelated, delayed), 4 dB louder to make up for what the engine removes, and with shorter delays because
the engine itself adds about 21 ms. The front speakers and the centre never go through the engine, so lip-sync is
unchanged.

If the engine's ports do not appear within 12 s, the router marks it *failed* and uses the fixed matrix;
`eq engine on` tries again. The engine needs numpy and scipy, and real-time priority (through rtkit, or an `rtprio`
limit) to be safe from clicks in the surround and ceiling feeds under load; it logs which it got.

## The 5.1 upmix (`bed`)

The five main channels and the LFE pass through untouched. Each ceiling speaker is made from the surround on its side
plus some of the front side signal, high-passed at 300 Hz, decorrelated and delayed. The centre, and so the dialogue,
never goes up.

| Flavour | Ceiling level (from the surround) | Front side signal | Ceiling delays |
|---|---|---|---|
| `subtle` | -12 dB | 35 % | 18 / 22 ms |
| `balanced` | -9 dB | 50 % | 20 / 25 ms |
| `wide` | -6 dB | 70 % | 22 / 28 ms |

## How well it works

The upmixes were measured offline on synthetic signals, where the right answer is known; the results are in
[`tools/upmixtest/README.md`](https://github.com/praveenchandrahas/linux-theater-dsp/blob/main/tools/upmixtest/README.md).
On the author's rig they have been tried by ear on real material. See
[How it differs from other upmixers](../design-notes.md) for what that does and does not show.
