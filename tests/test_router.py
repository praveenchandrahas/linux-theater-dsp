"""Tests for scripts/theater-route against a simulated PipeWire graph (tests/fake-pw-link).
Run:  python3 tests/test_router.py      (no PipeWire needed)
"""
import importlib.machinery
import importlib.util
import json
import os
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
tmp = tempfile.mkdtemp()
os.environ.update(FAKE_PW_STATE=f"{tmp}/s.json", THEATER_PW_LINK=f"{HERE}/fake-pw-link", THEATER_STATE_DIR=f"{tmp}/state")
loader = importlib.machinery.SourceFileLoader("tr", os.path.join(HERE, "..", "scripts", "theater-route"))
spec = importlib.util.spec_from_loader("tr", loader)
T = importlib.util.module_from_spec(spec)
loader.exec_module(T)
P, U = T.PORTS, T.USB

# These tests run on machines that are a live theatre, so nothing here may reach this computer's real services, player
# or DSP. Every way out is stood in for before the first test (sections below swap in their own stand-ins), and the
# tripwire makes any program that slipped through fail the run instead of running: systemctl could start or stop
# theater-upmix.service or restart CamillaDSP, and the real set-eq.py would rewrite CamillaDSP's config and reload it.
T.MPV_SOCK = f"{tmp}/no-mpv.sock"                  # not the running player's socket
T.CONFIG = f"{tmp}/no-config.yml"                  # not CamillaDSP's config
T.SETEQ = f"{tmp}/no-set-eq.py"                    # not the real set-eq.py (a section below sets its own fake)
T.CAMILLA_JOURNAL = f"{tmp}/no-journal.txt"        # CamillaDSP's log is read from here, never from journalctl
T.service_state = lambda name: "inactive"
T.engine_service = lambda action: None
T.camilla_restart = lambda: False
T.notify = lambda *a, **k: None
REAL_SETEQ = os.path.realpath(os.path.join(HERE, "..", "scripts", "set-eq.py"))


class _Tripwire:
    """T's subprocess module, refusing the programs that act on this computer's theatre."""
    def __getattr__(self, name):
        return getattr(_subprocess, name)

    @staticmethod
    def run(cmd, *a, **k):
        argv = [str(x) for x in (cmd if isinstance(cmd, (list, tuple)) else [cmd])]
        if os.path.basename(argv[0]) in ("systemctl", "journalctl", "notify-send") or \
                any(os.path.realpath(x) == REAL_SETEQ for x in argv):
            raise AssertionError(f"a test reached a real program: {' '.join(argv)}")
        return _subprocess.run(cmd, *a, **k)


import subprocess as _subprocess  # noqa: E402
T.subprocess = _Tripwire()


def save(st):
    json.dump(st, open(os.environ["FAKE_PW_STATE"], "w"))


def load():
    return json.load(open(os.environ["FAKE_PW_STATE"]))


def cam_up(st):
    for n in range(1, 9):
        st["out"].append(f"camilladsp-playback:output_{n}")
        st["in"].append(f"camilladsp-capture:input_{n}")


def cam_down(st):
    st["out"] = [x for x in st["out"] if not x.startswith("camilladsp")]
    st["in"] = [x for x in st["in"] if not x.startswith("camilladsp")]
    st["links"] = [l for l in st["links"] if not any(x.startswith("camilladsp") for x in l)]


def mpv_up(st, chans):                    # WirePlumber autoconnects a new stream straight to the sink
    for p in chans:
        st["out"].append(f"mpv:output_{p}")
        st["links"].append([f"mpv:output_{p}", f"{U}:playback_{p}"])


def mpv_down(st):
    st["out"] = [x for x in st["out"] if not x.startswith("mpv")]
    st["links"] = [l for l in st["links"] if not l[0].startswith("mpv")]


def counts():
    L = [tuple(l) for l in load()["links"]]
    return (sum(l[0].startswith("mpv") and l[1].startswith(U) for l in L),
            sum(l[0].startswith("mpv") and l[1].startswith("camilladsp") for l in L),
            sum(l[0].startswith("camilladsp") and l[1].startswith(U) for l in L))


ok = True


def check(name, got, want):
    global ok
    good = got == want
    ok &= good
    print(("PASS" if good else "FAIL"), name, got, "" if good else f"(wanted {want})")


def refused(cmd):
    try:
        T.subprocess.run(cmd, capture_output=True, timeout=5)
    except AssertionError:
        return True
    return False


check("tripwire: systemctl, journalctl, notify-send and the real set-eq.py are refused, other programs run",
      (refused(["systemctl", "--user", "is-active", "theater-upmix.service"]), refused(["journalctl", "--user"]),
       refused(["notify-send", "x"]), refused([sys.executable, REAL_SETEQ, "--default"]), refused(["true"])),
      (True, True, True, True, False))


st = {"out": [], "in": [f"{U}:playback_{p}" for p in P], "links": []}
cam_up(st); save(st)
check("idle: CamillaDSP -> USB linked", (T.apply("on"), counts()), ("idle", (0, 0, 8)))
s = load(); mpv_up(s, P); save(s)
check("8ch mpv, EQ on -> via CamillaDSP", (T.apply("on"), counts()), ("mpv 8ch via CamillaDSP", (0, 8, 8)))
T.apply("on"); check("repeat is stable", counts(), (0, 8, 8))
check("EQ off -> direct", (T.apply("off"), counts()), ("mpv 8ch direct (EQ off)", (8, 0, 8)))
check("EQ on again", (T.apply("on"), counts()), ("mpv 8ch via CamillaDSP", (0, 8, 8)))
s = load(); cam_down(s); save(s)
check("CamillaDSP gone -> direct fallback", (T.apply("on"), counts()), ("mpv 8ch direct (CamillaDSP not ready)", (8, 0, 0)))
s = load(); cam_up(s); save(s)
check("CamillaDSP back -> via CamillaDSP", (T.apply("on") is not None, counts()), (True, (0, 8, 8)))
s = load(); mpv_down(s); save(s); T.apply("on")
s = load(); mpv_up(s, ["FL", "FR"]); save(s)
check("stereo mpv -> 2 channels via CamillaDSP", (T.apply("on"), counts()), ("mpv 2ch via CamillaDSP", (0, 2, 8)))
s = load(); mpv_down(s); mpv_up(s, ["FL", "FR", "FC", "LFE", "SL", "SR"]); save(s); T.apply("on")
links = sorted((a.split("_")[1], b.split("_")[1]) for a, b in load()["links"] if "camilla" in b and a.startswith("mpv"))
check("5.1 channel mapping (FC->5, LFE->6, SL->7, SR->8)", links,
      sorted([("FC", "5"), ("FL", "1"), ("FR", "2"), ("LFE", "6"), ("SL", "7"), ("SR", "8")]))
s = load(); mpv_down(s); s["in"].remove("camilladsp-capture:input_8"); mpv_up(s, P); save(s)
check("half-ready CamillaDSP -> stays direct, never silent", (T.apply("on"), counts()[:2]), ("mpv 8ch direct (CamillaDSP not ready)", (8, 0)))
s = load(); s["in"] = [x for x in s["in"] if not x.startswith(U)]; s["links"] = [l for l in s["links"] if not l[1].startswith(U)]; save(s)
check("USB interface missing handled", T.apply("on"), "mpv 8ch: USB interface not found")
T.PW_LINK = "/nonexistent"
check("PipeWire unreachable -> None", T.apply("on"), None)

# ------------------------------------------------------------------ the object renderer's unnamed ports (output_AUXn)
T.PW_LINK = f"{HERE}/fake-pw-link"


def mpv_aux_up(st, n=8):                  # WirePlumber links unnamed ports to the sink by position
    for i in range(n):
        st["out"].append(f"mpv:output_AUX{i}")
        st["links"].append([f"mpv:output_AUX{i}", f"{U}:playback_{P[i]}"])


def aux_links():
    return sorted((a.split("_", 1)[1], b.split(":", 1)[1]) for a, b in load()["links"] if a.startswith("mpv"))


os.environ["THEATER_RENDER_ORDER"] = "FL FR C LFE SL SR TFL TFR"
st = {"out": [], "in": [f"{U}:playback_{p}" for p in P], "links": []}
cam_up(st); mpv_aux_up(st); save(st)
check("renderer's 8 unnamed ch, EQ on -> via CamillaDSP", (T.apply("on"), counts()), ("mpv 8ch via CamillaDSP", (0, 8, 8)))
check("unnamed ch placed by the renderer's order (C->FC, LFE->LFE, TFL/TFR->the ceiling pair)", aux_links(),
      sorted([("AUX0", "input_1"), ("AUX1", "input_2"), ("AUX2", "input_5"), ("AUX3", "input_6"),
              ("AUX4", "input_7"), ("AUX5", "input_8"), ("AUX6", "input_3"), ("AUX7", "input_4")]))
check("EQ off: unnamed ch direct to the right ports, WirePlumber's positional links gone", (T.apply("off"), counts(), aux_links()),
      ("mpv 8ch direct (EQ off)", (8, 0, 8), sorted([("AUX0", "playback_FL"), ("AUX1", "playback_FR"), ("AUX2", "playback_FC"),
       ("AUX3", "playback_LFE"), ("AUX4", "playback_SL"), ("AUX5", "playback_SR"), ("AUX6", "playback_RL"), ("AUX7", "playback_RR")])))
check("EQ on again, stable", (T.apply("on"), T.apply("on"), counts()), ("mpv 8ch via CamillaDSP", "mpv 8ch via CamillaDSP", (0, 8, 8)))
s = load(); mpv_down(s); mpv_aux_up(s, 6); save(s)
before = aux_links()
check("6 unnamed ch against an 8-speaker order: said, and left alone", (T.apply("on").startswith("mpv 6ch unnamed"), aux_links()), (True, before))
check("eq status marks it unmapped", T.collect_status()["mpv"]["verdict"], "unmapped")
del os.environ["THEATER_RENDER_ORDER"]
yml = os.path.join(tmp, "omniphony.yaml")
open(yml, "w").write("render:\n input_mode: pipe\n current_layout:\n   radius_m: 1.0\n   speakers:\n     - name: FL\n       x: -0.4\n"
                     "     - name: FR\n     - name: C\n     - name: LFE\n     - name: SL\n     - name: SR\n     - name: TFL\n     - name: TFR\n"
                     " other:\n   - name: NOTME\n")
check("the renderer's order read from Omniphony's layout", T.render_order(yml), ["FL", "FR", "C", "LFE", "SL", "SR", "TFL", "TFR"])
check("no Omniphony file: the usual 5.1.2", T.render_order(os.path.join(tmp, "none.yaml")), T.RENDER_DEFAULT)

# ------------------------------------------------------------------ Chrome patching and profile selection
import socket, stat, threading
T.PW_LINK = f"{HERE}/fake-pw-link"
CH = "Google Chrome"


def chrome_up(st, ports=("FL", "FR")):          # WirePlumber autoconnects it straight to the sink (here: the USB sink's FL/FR)
    for p in ports:
        st["out"].append(f"{CH}:output_{p}")
        st["links"].append([f"{CH}:output_{p}", f"{U}:playback_{p}"])


def chrome_links():
    return sorted((a.split("_")[-1], b) for a, b in load()["links"] if a.startswith(CH))


st = {"out": [], "in": [f"{U}:playback_{p}" for p in P], "links": []}
cam_up(st); chrome_up(st); save(st)
check("Chrome while profile is film: left alone", (T.apply("on", profile="film"), chrome_links()),
      (f"{CH} on its own output", [("FL", f"{U}:playback_FL"), ("FR", f"{U}:playback_FR")]))
check("Chrome while profile is stereo: patched into CamillaDSP FL/FR, direct links dropped",
      (T.apply("on", profile="stereo:balanced"), chrome_links()),
      (f"{CH} 2ch via CamillaDSP", [("FL", "camilladsp-capture:input_1"), ("FR", "camilladsp-capture:input_2")]))
check("Chrome patch is stable on repeat", (T.apply("on", profile="stereo:balanced"), len(chrome_links())), (f"{CH} 2ch via CamillaDSP", 2))
check("EQ off: Chrome handed back (its CamillaDSP links removed)", (T.apply("off", profile="stereo:balanced"), [b for _, b in chrome_links() if "camilla" in b]),
      (f"{CH} on its own output", []))
s = load(); s["in"].remove("camilladsp-capture:input_2"); save(s)
check("half-ready CamillaDSP: Chrome not patched", [b for _, b in chrome_links() if "camilla" in b], [])
s = load(); mpv_up(s, P); save(s)
check("Chrome + mpv together: mpv result first, Chrome second", T.apply("on", profile="film").split("; ")[0], "mpv 8ch direct (CamillaDSP not ready)")
st = {"out": [], "in": [f"{U}:playback_{p}" for p in P], "links": []}
cam_up(st); chrome_up(st, ("MONO",)); save(st)
s = load(); s["out"] = [x for x in s["out"] if "MONO" not in x] + [f"{CH}:output_MONO"]; save(s)
check("mono Chrome stream feeds both FL and FR", (T.apply("on", profile="stereo:wide"), sorted(b for _, b in chrome_links() if "camilla" in b)),
      (f"{CH} 1ch via CamillaDSP", ["camilladsp-capture:input_1", "camilladsp-capture:input_2"]))
check("only matching apps are touched (other app ignored)", T.stereo_apps(["Spotify:output_FL", f"{CH}:output_FL", "mpv:output_FL", "camilladsp-playback:output_1"]),
      {CH: ["FL"]})

check("classify: Atmos TrueHD -> film", T.classify(8, "Dolby TrueHD + Dolby Atmos")[0], "film")
check("classify: Atmos E-AC-3 (6ch) -> film, not bed", T.classify(6, "Dolby Digital Plus + Dolby Atmos")[0], "film")
check("classify: DTS:X (6ch core) -> film, not bed", T.classify(6, "DTS-HD MA + DTS:X")[0], "film")
check("classify: DTS:X IMAX -> film", T.classify(8, "DTS-HD MA + DTS:X IMAX")[0], "film")
check("classify: DTS-HD MA 7.1 without X -> film, as before", T.classify(8, "DTS-HD MA")[0], "film")
check("classify: plain 5.1 -> bed", T.classify(6, "DTS-HD MA")[0], "bed")
check("classify: stereo -> stereo", T.classify(2, "")[0], "stereo")
check("classify: 7.1 -> film", T.classify(8, "")[0], "film")
check("classify: unknown -> film", T.classify(None)[0], "film")
F = T.DEFAULT_FLAVOUR
check("want: Chrome only -> stereo:balanced", T.want_profile("auto", False, None, True, F), "stereo:balanced")
check("want: mpv 5.1 -> bed:balanced", T.want_profile("auto", True, {"kind": "bed"}, False, F), "bed:balanced")
check("want: mpv Atmos wins over Chrome", T.want_profile("auto", True, {"kind": "film"}, True, F), "film")
check("want: mpv not identified yet -> keep", T.want_profile("auto", True, None, False, F) is T.KEEP, True)
check("want: nothing playing -> None", T.want_profile("auto", False, None, False, F), None)
check("want: explicit mode beats everything", T.want_profile("bed", True, {"kind": "film"}, True, {"stereo": "x", "bed": "wide"}), "bed:wide")
check("decide: switch when wanted and gap respected", (T.decide("film", "stereo:balanced", 100, None, 0), T.decide("film", "stereo:balanced", 100, None, 95)),
      ("stereo:balanced", None))
check("decide: force ignores the gap", T.decide("film", "bed:balanced", 100, None, 99, force=True), "bed:balanced")
check("decide: idle returns to film only after the hold time",
      (T.decide("stereo:balanced", None, 100, 90, 0, idle_reset=120), T.decide("stereo:balanced", None, 300, 90, 0, idle_reset=120),
       T.decide("film", None, 300, 90, 0, idle_reset=120)), (None, "film", None))
check("decide: already there -> None", T.decide("bed:balanced", "bed:balanced", 100, None, 0), None)

# profile header in the config, state files, switching through a fake set-eq, mpv IPC
cfg = f"{tmp}/config.yml"; T.CONFIG = cfg
open(cfg, "w").write("# theater-profile: stereo:wide\ndevices:\n")
check("current_profile reads the config header", T.current_profile(), "stereo:wide")
open(cfg, "w").write("devices:\n"); check("no header -> film", T.current_profile(), "film")
check("default profile-mode is auto, flavours default", (T.read_pmode(), T.read_flavours()), ("auto", {"stereo": "balanced", "bed": "balanced"}))
T.write_state("flavour-bed", "wide"); T.write_state("profile-mode", "nonsense")
check("state files: valid flavour read, invalid mode falls back to auto", (T.read_flavours()["bed"], T.read_pmode()), ("wide", "auto"))
T.write_state("flavour-bed", "balanced")

fake = f"{tmp}/fake-seteq.py"; calls = f"{tmp}/calls"
open(fake, "w").write(f"""import sys
a = sys.argv[1]
open({calls!r}, 'a').write(a + chr(10))
prof = 'film' if a == '--default' else a.split('=')[1]
open({cfg!r}, 'w').write('# theater-profile: ' + prof + chr(10) + 'devices:' + chr(10))
""")
T.SETEQ = fake
T.write_mode("on")
sw = T.Switcher()
out = [f"{CH}:output_FL", f"{CH}:output_FR"]
T.manage(out, sw, now=1000.0)
check("manage: a short Chrome sound (notification ping) does not switch anything", (open(calls).read() if os.path.exists(calls) else "", T.manage([], sw, now=1002.0)), ("", None))
T.manage(out, sw, now=1010.0)
note = T.manage(out, sw, now=1010.0 + T.APP_GRACE + 1)
check("manage: Chrome starts playing -> switches to stereo:balanced via set-eq", (note.split(" (")[0], open(calls).read().split()), ("profile film -> stereo-ad:balanced", ["--upmix=stereo-ad:balanced"]))
check("manage: nothing more to do once there", T.manage(out, sw, now=1020.0), None)
check("manage: Chrome stops, still inside the hold time -> stays", T.manage([], sw, now=1030.0), None)
check("manage: idle long enough -> back to film", (T.manage([], sw, now=1030.0 + T.IDLE_RESET + 1) or "").split(" (")[0], "profile stereo-ad:balanced -> film")
sw2 = T.Switcher(); open(cfg, "w").write("# theater-profile: bed:balanced\\ndevices:\\n")
check("manage: a Chrome ping during a film changes nothing", (T.manage(["mpv:output_FL", f"{CH}:output_FL", f"{CH}:output_FR"], sw2, now=7000.0, force=False)), None)
T.write_mode("off")
check("manage: EQ off -> never switches", T.manage(out, T.Switcher(), now=5000.0), None)
T.write_mode("on")

sock_path = f"{tmp}/mpv.sock"; T.MPV_SOCK = sock_path
TRACK = {"codec": "truehd", "codec-profile": "Dolby TrueHD + Dolby Atmos", "demux-channel-count": 8}


def fake_mpv(track):
    srv = socket.socket(socket.AF_UNIX); srv.bind(sock_path); srv.listen(1)

    def serve():
        c, _ = srv.accept(); f = c.makefile("rw")
        for line in f:
            req = json.loads(line); name = req["command"][1]
            data = {"current-tracks/audio": track, "path": "/films/x.mkv"}.get(name)
            reply = {"request_id": req["request_id"], "error": "success", "data": data} if data is not None else {"request_id": req["request_id"], "error": "property unavailable"}
            f.write(json.dumps(reply) + "\n"); f.flush()
        c.close(); srv.close()
    threading.Thread(target=serve, daemon=True).start()


check("ipc: no socket -> None", T.mpv_source(), None)
fake_mpv(TRACK)
src = T.mpv_source()
check("mpv IPC: Atmos TrueHD track is read and classified film", (src["kind"], src["channels"]), ("film", 8))
os.unlink(sock_path)
fake_mpv({"codec": "dts", "codec-profile": "DTS-HD MA", "demux-channel-count": 6})
check("mpv IPC: 5.1 DTS-HD MA classified bed", T.mpv_source()["kind"], "bed")
os.unlink(sock_path)
T.write_state("profile-mode", "auto")
sw = T.Switcher(); open(cfg, "w").write("# theater-profile: film\ndevices:\n"); open(calls, "w").write("")
fake_mpv({"codec": "dts", "codec-profile": "DTS-HD MA", "demux-channel-count": 6})
note = T.manage(["mpv:output_FL", "mpv:output_FR"], sw, now=9000.0)
check("manage: mpv plays 5.1 -> bed:balanced", (note or "").split(" (")[0], "profile film -> bed:balanced")
os.unlink(sock_path)
sw = T.Switcher(); open(cfg, "w").write("# theater-profile: bed:balanced\ndevices:\n")
check("manage: mpv up but no IPC yet -> keeps profile", T.manage(["mpv:output_FL"], sw, now=9100.0), None)
check("manage: still unidentified after the grace time -> film", (T.manage(["mpv:output_FL"], sw, now=9100.0 + T.UNKNOWN_GRACE + 1, force=True) or "").split(" (")[0],
      "profile bed:balanced -> film")

# ------------------------------------------------------------------ adaptive engine: links, lifecycle, fallback
T.write_state("engine", "on")
calls_svc = []
T.service_state = lambda name: svc["state"]
T.engine_service = lambda action: calls_svc.append(action)
svc = {"state": "inactive"}


def engine_up(st):
    st["in"] += list(T.ENGINE_IN); st["out"] += list(T.ENGINE_OUT)


def eng_links():
    return sorted((a, b) for a, b in load()["links"] if a.startswith("theater-upmix-out") or b.startswith("theater-upmix-in"))


st = {"out": [], "in": [f"{U}:playback_{p}" for p in P], "links": []}
cam_up(st); engine_up(st); chrome_up(st); save(st)
msg = T.apply("on", profile="stereo-ad:balanced")
want_links = sorted([(f"{CH}:output_FL", "theater-upmix-in:input_FL"), (f"{CH}:output_FR", "theater-upmix-in:input_FR"),
                     ("theater-upmix-out:output_AUX0", "camilladsp-capture:input_7"), ("theater-upmix-out:output_AUX1", "camilladsp-capture:input_8"),
                     ("theater-upmix-out:output_AUX2", "camilladsp-capture:input_3"), ("theater-upmix-out:output_AUX3", "camilladsp-capture:input_4")])
check("stereo-ad: Chrome -> engine in, engine out -> CamillaDSP SL SR TL TR", eng_links(), want_links)
check("stereo-ad: Chrome also still feeds CamillaDSP FL/FR, direct links gone",
      (sorted(b for _, b in chrome_links() if "camilla" in b), [b for _, b in chrome_links() if b.startswith(U)]),
      (["camilladsp-capture:input_1", "camilladsp-capture:input_2"], []))
before = sorted(map(tuple, load()["links"])); T.apply("on", profile="stereo-ad:balanced"); T.apply("on", profile="stereo-ad:balanced")
check("stereo-ad: stable on repeat (no link flapping)", sorted(map(tuple, load()["links"])), before)
check("stereo-ad: message mentions the engine", "adaptive engine linked" in msg, True)
T.apply("on", profile="stereo:balanced")
check("fixed stereo profile: engine links removed again", eng_links(), [])
s2 = load(); s2["in"] = [x for x in s2["in"] if not x.startswith("theater-upmix")]; s2["out"] = [x for x in s2["out"] if not x.startswith("theater-upmix")]; save(s2)
check("stereo-ad but engine ports missing: reported, Chrome still reaches the fronts", ("adaptive engine not running" in T.apply("on", profile="stereo-ad:balanced"),
      sorted(b for _, b in chrome_links() if "camilla" in b)), (True, ["camilladsp-capture:input_1", "camilladsp-capture:input_2"]))

# mpv with its usual 8 output ports (the wrapper asks for 7.1) playing a 2-channel file must still feed the engine (found at the rig, 2026-10-30:
# the engine ran, but nothing was linked to it, so the surrounds and heights stayed silent)
st = {"out": [], "in": [f"{U}:playback_{p}" for p in P], "links": []}
cam_up(st); engine_up(st); mpv_up(st, P); save(st)
T.apply("on", profile="stereo-ad:balanced")
check("stereo-ad: 8-port mpv FL/FR -> engine in (and only FL/FR)",
      sorted(l for l in eng_links() if l[1].startswith("theater-upmix-in")),
      [("mpv:output_FL", "theater-upmix-in:input_FL"), ("mpv:output_FR", "theater-upmix-in:input_FR")])
check("stereo-ad: 8-port mpv still reaches all 8 CamillaDSP inputs", counts()[1], 8)
T.apply("on", profile="film")
check("film profile: 8-port mpv no longer feeds the engine", eng_links(), [])
mpv_down(load()); st = load(); mpv_down(st); save(st)

# lifecycle
cfg_w = lambda prof: open(cfg, "w").write(f"# theater-profile: {prof}\ndevices:\n")
sw = T.Switcher(); cfg_w("stereo-ad:balanced"); svc["state"] = "inactive"; calls_svc.clear()
st = {"out": [], "in": [f"{U}:playback_{p}" for p in P], "links": []}; cam_up(st); save(st)
T.engine_watch(set(), sw, "stereo-ad:balanced", 100.0)
check("lifecycle: stereo-ad profile starts the engine service", calls_svc, ["start"])
svc["state"] = "active"; calls_svc.clear()
check("lifecycle: leaving stereo-ad stops it", (T.engine_watch(set(), sw, "film", 101.0), calls_svc), ("adaptive engine stopped", ["stop"]))
check("lifecycle: nothing to do when already stopped", (T.engine_watch(set(), sw, "film", 102.0) if (svc.update(state="inactive") or True) else None), None)

# fallback to the fixed matrix
svc["state"] = "active"; T.write_state("engine", "on"); sw = T.Switcher(); calls_svc.clear()
check("fallback: engine missing, still inside the grace time -> wait", T.engine_watch(set(), sw, "stereo-ad:balanced", 1000.0), None)
note = T.engine_watch(set(), sw, "stereo-ad:balanced", 1000.0 + T.ENGINE_GRACE + 1)
check("fallback: grace exceeded -> engine marked failed", (T.engine_state(), "using the fixed upmix" in (note or "")), ("failed", True))
check("fallback: want_profile now picks the fixed stereo profile", T.want_profile("auto", False, None, True, T.DEFAULT_FLAVOUR, T.engine_state() == "on"), "stereo:balanced")
sw = T.Switcher(); cfg_w("stereo-ad:balanced"); open(calls, "w").write("")
out = [f"{CH}:output_FL", f"{CH}:output_FR"]
T.manage(out, sw, now=2000.0, force=True)
check("fallback: manage switches CamillaDSP to the fixed stereo config", open(calls).read().split(), ["--upmix=stereo:balanced"])
T.write_state("engine", "on")
check("eq engine on clears the failure", T.engine_state(), "on")
check("engine off -> stereo upmix is the fixed one", T.with_flavour("stereo", T.DEFAULT_FLAVOUR, False), "stereo:balanced")
check("bed and film unaffected by the engine setting", (T.with_flavour("bed", T.DEFAULT_FLAVOUR, True), T.with_flavour("film", T.DEFAULT_FLAVOUR, True)), ("bed:balanced", "film"))

# a stalled CamillaDSP (1 Jan 2027: running, meters moving, speakers nearly silent until it was restarted)
W = "2027-01-01 13:30:{:02d}.5 WARN [camillalib::pipewire_backend::device] <src/pipewire_backend/device.rs:{}> {}"
STUCK = "\n".join(W.format(i, 1083, "Capture: waited 1s but only got 8192 of 32768 bytes, skipping chunk") + "\n"
                  + W.format(i, 443, "PipeWire playback: buffer empty, outputting silence") for i in range(10))
IDLE = "\n".join(W.format(i, 1083, "Capture: waited 1s but only got 0 of 32768 bytes, skipping chunk") for i in range(10))
check("stall: a capture that keeps coming up short is a stall", T.stalled(STUCK), True)
check("stall: empty captures are only silence, not a stall", T.stalled(IDLE), False)
check("stall: a few short captures (a stream starting or stopping) are not a stall", T.stalled("\n".join(STUCK.splitlines()[:6])), False)
check("stall: nothing in the log", T.stalled(""), False)
check("stall: fed = something linked into CamillaDSP's capture",
      (T.feeding({("mpv:output_AUX0", "camilladsp-capture:input_1")}), T.feeding({("camilladsp-playback:output_1", f"{U}:playback_FL")})), (True, False))
jf = f"{tmp}/journal.txt"; open(jf, "w").write(STUCK); T.CAMILLA_JOURNAL = jf
restarts = []; T.camilla_restart = lambda: restarts.append(1) or True
sw = T.Switcher()
check("stall: nothing fed -> never looks", (T.stall_watch(False, sw, 100.0), restarts), (None, []))
check("stall: just started feeding -> waits a window first", (T.stall_watch(True, sw, 200.0), restarts), (None, []))
note = T.stall_watch(True, sw, 200.0 + T.STALL_WINDOW)
check("stall: stuck for a window -> restarts CamillaDSP", ("restarted it" in (note or ""), restarts), (True, [1]))
check("stall: still stuck right after -> holds off", (T.stall_watch(True, sw, 200.0 + 3 * T.STALL_WINDOW), restarts), (None, [1]))
check("stall: stuck again after the hold -> restarts again", (bool(T.stall_watch(True, sw, 200.0 + T.STALL_WINDOW + T.STALL_HOLD)), restarts), (True, [1, 1]))
open(jf, "w").write(IDLE); sw = T.Switcher(); restarts.clear()
T.stall_watch(True, sw, 500.0)
check("stall: a healthy log -> left alone", (T.stall_watch(True, sw, 500.0 + T.STALL_WINDOW), restarts), (None, []))
T.camilla_restart = lambda: False; open(jf, "w").write(STUCK); sw = T.Switcher()
T.stall_watch(True, sw, 900.0)
check("stall: a failed restart is said so", "restarting it failed" in (T.stall_watch(True, sw, 900.0 + T.STALL_WINDOW) or ""), True)

print("\nALL PASS" if ok else "\nSOME FAILED")
sys.exit(0 if ok else 1)
