#!/usr/bin/env python3
"""Screenshots of the real sddm-greeter-qt6 (--test-mode) with made-up users, inside a bubblewrap sandbox with its own Xvfb.
The sandbox has no network, an empty /home, /tmp and /var/lib and its own /etc/passwd, so neither the host desktop nor
host accounts are visible.   usage: greeter.py OUTDIR [case ...]     needs: bwrap Xvfb xdotool imagemagick sddm plasma"""
import json, os, pathlib, shutil, subprocess, sys, tempfile, time

REPO = pathlib.Path(__file__).resolve().parent.parent
NAMES = ["Alice Example", "Bob Builder", "Carol", "Dmytro Kovalenko", "Eve", "Frank", "Grace Hopper", "Heidi"]
LONG = "Maximiliana Wilhelmina Konstantinopolskaya-Featherstonehaugh the Third"
BASE = {"users": 1, "size": "1920x1080"}
CASES = {
    "users1": {},
    "users1-face": {"face": True},
    "users3": {"users": 3},
    "users3-keys-right": {"users": 3, "actions": [["key", "Right"], ["type", "secret"]]},
    "users3-typed": {"users": 3, "actions": [["type", "secret"], ["key", "Return"]]},
    "users6": {"users": 6},
    "users7": {"users": 7},
    "users8-prompt": {"users": 8},
    "users30-prompt": {"users": 30},
    "users0": {"users": 0},
    "longnames": {"users": 3, "names": [LONG, "Bob", LONG.replace(" ", "")]},
    "longname-single": {"names": [LONG]},
    "other-page": {"users": 3, "actions": [["click", "other"]]},
    "session-menu": {"users": 3, "actions": [["click", "session"]]},
    "sessions-many": {"sessions": 25, "actions": [["click", "session"]]},
    "sessions-none": {"sessions": 0},
    "keyboard": {"users": 3, "actions": [["click", "keyboard"]]},
    "no-wallpaper": {"wall": False},
    "bright-wallpaper": {"users": 3, "wall": "white"},
    "software": {"users": 3, "env": {"QT_QUICK_BACKEND": "software"}},
    "size-1024x768": {"users": 6, "size": "1024x768"},
    "size-1366x768": {"users": 3, "size": "1366x768"},
    "size-1080x1920": {"users": 3, "size": "1080x1920"},
    # no 4K case: under Xvfb software rendering the UI never appears in the capture, with stock Breeze too
}


def inner(spec_path):
    """Runs inside the sandbox."""
    s = json.loads(pathlib.Path(spec_path).read_text())
    w, h = s["size"].split("x")
    x = subprocess.Popen(["Xvfb", ":5", "-screen", "0", f"{w}x{h}x24", "-nolisten", "tcp"],
                         stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    os.environ["DISPLAY"] = ":5"
    for _ in range(100):
        if os.path.exists("/tmp/.X11-unix/X5"):
            break
        time.sleep(0.1)
    log = open("/out/greeter.log", "w")
    g = subprocess.Popen(["sddm-greeter-qt6", "--test-mode", "--theme", "/tmp/theme"], stdout=log, stderr=log)
    # The first frame can take many seconds under llvmpipe: wait for a non-black screen, then let the animations finish.
    for _ in range(s["wait"]):
        time.sleep(1)
        mean = subprocess.run("import -window root png:- | magick png:- -format '%[fx:mean]' info:", shell=True,
                              capture_output=True, text=True, timeout=120).stdout
        if float(mean or 0) > 0.01:
            break
    time.sleep(6)
    xdo = lambda *a: subprocess.run(["xdotool", *a], check=True, timeout=10)
    # click positions of the footer buttons and the "Other" action in the 1920x1080 layout
    spots = s["spots"]
    for kind, arg in s.get("actions", []):
        if kind == "key":
            xdo("key", arg)
        elif kind == "type":
            xdo("type", "--delay", "30", arg)
        else:
            xdo("mousemove", str(spots[arg][0]), str(spots[arg][1]))
            time.sleep(0.3)
            xdo("click", "1")
        time.sleep(5)
    subprocess.run(["import", "-window", "root", "/out/shot.png"], check=True, timeout=120)
    alive = g.poll() is None
    g.kill(); x.kill()
    sys.exit(0 if alive else 1)


def run(name, out, spots):
    s = {**BASE, "wait": int(os.environ.get("WAIT", 120)), **CASES[name], "spots": spots}
    with tempfile.TemporaryDirectory() as d:
        d = pathlib.Path(d)
        shutil.copytree(pathlib.Path(os.environ.get("THEME", REPO / "theme")), d / "theme", symlinks=True)
        names = s.get("names") or (NAMES * 5)[: s["users"]]
        users = len(names) if "names" in s else s["users"]
        passwd = "root:x:0:0::/root:/bin/bash\nsddm:x:999:999::/tmp:/usr/bin/nologin\n"
        for i in range(users):
            passwd += f"user{i}:x:{1000 + i}:{1000 + i}:{names[i]}:/home/user{i}:/bin/bash\n"
        (d / "passwd").write_text(passwd)
        (d / "nsswitch").write_text("passwd: files\ngroup: files\nshadow: files\n")
        (d / "conf").mkdir()
        (d / "conf/test.conf").write_text("[X11]\nSessionDir=/tmp/sessions\n[Wayland]\nSessionDir=/tmp/none\n"
                                          "[Theme]\nThemeDir=/tmp\nCurrent=theme\n"
                                          "[Users]\nMinimumUid=1000\nMaximumUid=60000\n")
        (d / "sessions").mkdir()
        for i in range(s.get("sessions", 2)):
            title = ["Plasma (Wayland)", "Sunshine (Hyprland)"][i] if i < 2 else f"Session number {i} with a fairly long name"
            (d / f"sessions/s{i:02}.desktop").write_text(f"[Desktop Entry]\nName={title}\nExec=/bin/true\nType=Application\n")
        user_conf = "[General]\nlogo=/tmp/logo.png\n"
        wall = s.get("wall", True)
        if wall:
            src = os.environ.get("WALLPAPER", "")
            if wall == "white" or not src:
                subprocess.run(["magick", "-size", "1920x1080", "xc:white" if wall == "white" else "gradient:#0b1020-#f5a442",
                                str(d / "wall.png")], check=True)
            else:
                shutil.copy(src, d / "wall.png")
            user_conf += "background=/tmp/wall.png\n"
        else:
            user_conf += "background=/tmp/missing.png\n"
        (d / "theme/theme.conf.user").write_text(user_conf)
        logo = os.environ.get("LOGO", "")
        if logo:
            shutil.copy(logo, d / "logo.png")
        if s.get("face"):
            subprocess.run(["magick", "-size", "200x200", "gradient:#2d6a7a-#ffd9a0", "png:" + str(d / "face")], check=True)
        (d / "spec.json").write_text(json.dumps(s))
        (d / "out").mkdir()
        cmd = ["bwrap", "--unshare-all", "--die-with-parent", "--new-session", "--clearenv", "--uid", "999", "--gid", "999",
               "--ro-bind", "/usr", "/usr", "--ro-bind", "/etc", "/etc", "--symlink", "usr/bin", "/bin",
               "--symlink", "usr/lib", "/lib", "--symlink", "usr/lib", "/lib64", "--proc", "/proc", "--dev", "/dev",
               "--tmpfs", "/tmp", "--tmpfs", "/run", "--tmpfs", "/home", "--tmpfs", "/var",
               "--ro-bind", "/var/cache/fontconfig", "/var/cache/fontconfig", "--dir", "/var/lib/sddm",
               "--tmpfs", "/etc/sddm.conf.d", "--ro-bind", str(d / "conf/test.conf"), "/etc/sddm.conf.d/test.conf",
               "--ro-bind", str(d / "passwd"), "/etc/passwd", "--ro-bind", str(d / "nsswitch"), "/etc/nsswitch.conf",
               "--bind", str(d / "theme"), "/tmp/theme", "--ro-bind", str(d / "sessions"), "/tmp/sessions",
               "--ro-bind", str(d / "spec.json"), "/tmp/spec.json", "--ro-bind", __file__, "/tmp/greeter.py",
               "--bind", str(d / "out"), "/out", "--setenv", "HOME", "/tmp", "--setenv", "PATH", "/usr/bin",
               "--setenv", "LANG", "C.UTF-8", "--setenv", "XDG_RUNTIME_DIR", "/run",
               "--setenv", "QT_QPA_PLATFORM", "xcb", "--setenv", "QT_IM_MODULE", "qtvirtualkeyboard",
               "--setenv", "LIBGL_ALWAYS_SOFTWARE", "1", "--setenv", "QT_FORCE_STDERR_LOGGING", "1", "--setenv", "QT_NO_XDG_DESKTOP_PORTAL", "1", "--setenv", "DBUS_SESSION_BUS_ADDRESS", "disabled:"]
        if os.path.exists("/etc/sddm.conf"):
            cmd += ["--ro-bind", "/dev/null", "/etc/sddm.conf"]
        for f in ("wall.png", "logo.png"):
            if (d / f).exists():
                cmd += ["--ro-bind", str(d / f), "/tmp/" + f]
        if s.get("face"):
            cmd += ["--ro-bind", str(d / "face"), "/home/user0/.face.icon"]
        for k, v in s.get("env", {}).items():
            cmd += ["--setenv", k, v]
        cmd += ["python3", "-I", "/tmp/greeter.py", "--inner", "/tmp/spec.json"]
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=420)
        if (d / "out/shot.png").exists():
            shutil.copy(d / "out/shot.png", out / f"{name}.png")
        log = (d / "out/greeter.log").read_text() if (d / "out/greeter.log").exists() else ""
        (out / f"{name}.log").write_text(log + r.stderr)
        bad = [l for l in log.splitlines() if "/tmp/theme/" in l and ".qml" in l and not l.startswith("Loading ") and "missing.png" not in l] + [l for l in log.splitlines() if "Fallback to embedded theme" in l]
        ok = r.returncode == 0 and not bad and (out / f"{name}.png").exists()
        if ok:   # a black frame is a failure, not a screenshot
            ok = float(subprocess.run(["magick", str(out / f"{name}.png"), "-format", "%[fx:mean]", "info:"],
                                      capture_output=True, text=True).stdout) > 0.01
        print(("ok   " if ok else "FAIL ") + name, *bad[:6], *([r.stderr[-800:]] if r.returncode else []), sep="\n     ", flush=True)
        return ok


if __name__ == "__main__":
    if sys.argv[1] == "--inner":
        inner(sys.argv[2])
    out = pathlib.Path(sys.argv[1]).resolve()
    out.mkdir(parents=True, exist_ok=True)
    spots = json.loads(os.environ.get("SPOTS", '{"other":[1215,830],"session":[240,1060],"keyboard":[70,1060]}'))
    results = [run(n, out, spots) for n in (sys.argv[2:] or CASES)]
    print(f"{sum(results)}/{len(results)} cases passed")
    sys.exit(0 if all(results) else 1)
