#!/usr/bin/env python3
"""pcmon: scrcpy al revés. El celular hace de monitor del PC por USB (adb).
En el celu no se instala nada: sube un .jar a /data/local/tmp y lo corre con
app_process (igual que scrcpy). En el PC: Python 3, adb, ffmpeg, X11.

  python3 pcmon.py                # espejo de la pantalla principal
  python3 pcmon.py --extend       # monitor extra (modo spacedesk)
  python3 pcmon.py --extend --touch   # además, tocar el celu mueve/clickea el mouse
Ctrl+C para cortar (limpia todo).
"""
import argparse, base64, ctypes, ctypes.util, os, re, subprocess, sys, time, atexit, tempfile, threading

PORT = 27183
DISPLAY = os.environ.get("DISPLAY", ":0")
JAR_B64 = """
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
ZGV4UEsFBgAAAAADAAMAtgAAAMcPAAAAAA==
"""

def sh(cmd):
    return subprocess.run(cmd, shell=True, capture_output=True, text=True).stdout

def adb(*a):
    return subprocess.run(["adb", *a], capture_output=True, text=True).stdout

def phone_size():
    out = adb("shell", "wm", "size")
    m = re.search(r"Override size: (\d+)x(\d+)", out) or re.search(r"Physical size: (\d+)x(\d+)", out)
    if not m: sys.exit("No veo el celular por adb (adb devices).")
    w, h = map(int, m.groups())
    return min(w, h) // 2 * 2, max(w, h) // 2 * 2   # vertical, pares

def primary_geom():
    out = sh("xrandr --query")
    m = re.search(r" connected primary (\d+)x(\d+)\+(\d+)\+(\d+)", out) or         re.search(r" connected (\d+)x(\d+)\+(\d+)\+(\d+)", out)
    if not m: sys.exit("No pude leer la pantalla con xrandr (¿Wayland? entrá con Xorg).")
    return tuple(map(int, m.groups()))

def make_virtual(vw, vh):
    cur = re.search(r"current (\d+) x (\d+)", sh("xrandr --query"))
    fw, fh = int(cur.group(1)), int(cur.group(2))
    sh(f"xrandr --fb {fw + vw}x{max(fh, vh)}")
    sh(f"xrandr --setmonitor PCMON {vw}/0x{vh}/0+{fw}+0 none")
    atexit.register(lambda: (sh("xrandr --delmonitor PCMON"), sh(f"xrandr --fb {fw}x{fh}")))
    return vw, vh, fw, 0

# ---------- toque del celu -> mouse del PC (XTest nativo) ----------
def touch_loop(region, pw, ph, rot, ox, oy, k):
    x11 = ctypes.cdll.LoadLibrary(ctypes.util.find_library("X11") or "libX11.so.6")
    xt = ctypes.cdll.LoadLibrary(ctypes.util.find_library("Xtst") or "libXtst.so.6")
    x11.XOpenDisplay.restype = ctypes.c_void_p; x11.XOpenDisplay.argtypes = [ctypes.c_char_p]
    x11.XFlush.argtypes = [ctypes.c_void_p]
    xt.XTestFakeMotionEvent.argtypes = [ctypes.c_void_p, ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_ulong]
    xt.XTestFakeButtonEvent.argtypes = [ctypes.c_void_p, ctypes.c_uint, ctypes.c_int, ctypes.c_ulong]
    d = x11.XOpenDisplay(DISPLAY.encode())
    rw, rh, rx, ry = region
    # rangos del touchscreen
    maxx = maxy = None
    for line in adb("shell", "getevent", "-lp").splitlines():
        m = re.search(r"ABS_MT_POSITION_([XY]).*max (\d+)", line)
        if m:
            if m.group(1) == "X" and maxx is None: maxx = int(m.group(2))
            if m.group(1) == "Y" and maxy is None: maxy = int(m.group(2))
    if not maxx: print("No encontré el touchscreen; sigo sin toque."); return
    p = subprocess.Popen(["adb", "shell", "getevent", "-l"], stdout=subprocess.PIPE, text=True)
    atexit.register(p.kill)
    tx = ty = 0; down = down_new = False
    for line in p.stdout:
        parts = line.split()
        if len(parts) < 4: continue
        code, val = parts[-2], parts[-1]
        if code == "ABS_MT_POSITION_X": tx = int(val, 16) * pw / maxx
        elif code == "ABS_MT_POSITION_Y": ty = int(val, 16) * ph / maxy
        elif code == "BTN_TOUCH": down_new = val == "DOWN"
        elif code == "SYN_REPORT":
            u, v = (tx - ox) / k, (ty - oy) / k          # coords en el frame (ya rotado)
            x, y = (v, rh - 1 - u) if rot else (u, v)      # deshace transpose=1
            if 0 <= x < rw and 0 <= y < rh:
                xt.XTestFakeMotionEvent(d, -1, int(rx + x), int(ry + y), 0)
            if down_new != down:
                down = down_new; xt.XTestFakeButtonEvent(d, 1, 1 if down else 0, 0)
            x11.XFlush(d)

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--extend", action="store_true", help="monitor extra en vez de espejo")
    ap.add_argument("--landscape", action="store_true", help="con --extend: monitor horizontal (celu acostado)")
    ap.add_argument("--touch", action="store_true", help="tocar el celu controla el mouse")
    ap.add_argument("--fps", type=int, default=30)
    ap.add_argument("--bitrate", default="8M")
    a = ap.parse_args()

    pw, ph = phone_size()
    if a.extend:
        region = make_virtual(ph, pw) if a.landscape else make_virtual(pw, ph)
    else:
        region = primary_geom()
    rw, rh, rx, ry = region
    rot = rw > rh                       # fuente horizontal -> girar para la capa vertical
    fw, fh = (rh, rw) if rot else (rw, rh)
    k = min(pw / fw, ph / fh); ox = (pw - fw * k) / 2; oy = (ph - fh * k) / 2

    # subir y arrancar el receptor en el celu
    jar = os.path.join(tempfile.gettempdir(), "pcview.jar")
    open(jar, "wb").write(base64.b64decode(JAR_B64))
    adb("push", jar, "/data/local/tmp/pcview.jar")
    adb("forward", f"tcp:{PORT}", f"tcp:{PORT}")
    stay = adb("shell", "settings", "get", "global", "stay_on_while_plugged_in").strip() or "0"
    adb("shell", "svc", "power", "stayon", "usb")
    srv = subprocess.Popen(["adb", "shell", f"CLASSPATH=/data/local/tmp/pcview.jar app_process / --nice-name=pcview "
                            f"PcView {pw} {ph} {PORT}; echo EXIT=$?"],
                           stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    def cleanup():
        adb("shell", "pkill", "-f", "pcview"); srv.kill()
        adb("forward", "--remove", f"tcp:{PORT}")
        adb("shell", "settings", "put", "global", "stay_on_while_plugged_in", stay)
    atexit.register(cleanup)
    t0 = time.time()
    for line in srv.stdout:
        print("[celu]", line.rstrip())
        if line.startswith("LISTENING"): break
        if time.time() - t0 > 15: sys.exit("El celu no respondió.")
    else:
        print(adb("logcat", "-d", "-t", "40", "-s", "AndroidRuntime:E", "app_process:*", "pcview:*"))
        sys.exit("El receptor del celu se cerró (mirá el error arriba).")
    threading.Thread(target=lambda: [print("[celu]", l.rstrip()) for l in srv.stdout], daemon=True).start()

    if a.touch:
        threading.Thread(target=touch_loop, args=(region, pw, ph, rot, ox, oy, k), daemon=True).start()

    vf = ("transpose=1," if rot else "") +          f"scale={pw}:{ph}:force_original_aspect_ratio=decrease,pad={pw}:{ph}:(ow-iw)/2:(oh-ih)/2,format=yuv420p"
    cmd = ["ffmpeg", "-loglevel", "warning", "-f", "x11grab", "-draw_mouse", "1", "-framerate", str(a.fps),
           "-video_size", f"{rw}x{rh}", "-i", f"{DISPLAY}+{rx},{ry}", "-vf", vf,
           "-c:v", "libx264", "-preset", "ultrafast", "-tune", "zerolatency", "-profile:v", "baseline",
           "-b:v", a.bitrate, "-x264-params", "sliced-threads=0:slices=1:aud=1:repeat-headers=1", "-g", str(a.fps * 2), "-bf", "0",
           "-f", "h264", f"tcp://127.0.0.1:{PORT}"]
    print(f"Transmitiendo {rw}x{rh} -> celu {pw}x{ph}. Ctrl+C para cortar.")
    try:
        rc = subprocess.run(cmd).returncode
        print(f"ffmpeg terminó (código {rc}).")
        time.sleep(1.5)
    except KeyboardInterrupt: pass

if __name__ == "__main__":
    main()
