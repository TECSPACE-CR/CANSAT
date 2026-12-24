"""En Colab: python por_partes.py mide | final. Render por tramos reanudables (partes/pNN.mp4) -> limpio.mp4. Usa el Blender que dejo hace_reel.py."""
import glob
import os
import subprocess
import sys
import time

import numpy as np

import tomas

TRAMO, AN, AL = 100, 1080, 1920
BLENDER = "./" + glob.glob("blender-5.2.*-linux-x64")[0] + "/blender"


def blender(cuadros, sal, *extra):
    return subprocess.Popen([BLENDER, "-b", "obcc.blend", "--python-exit-code", "1", "--python", "escena3d.py", "--", "--salida", sal, "--ancho", str(AN), "--alto", str(AL), "--cuadros", cuadros, *extra],
                            stdout=open("blender.log", "a"), stderr=subprocess.STDOUT)


RAPIDO = ("--muestras", "64", "--rapido")
if sys.argv[1] == "mide":
    import compone
    q = [int(30 * (tomas.INI[k] + u * (tomas.INI[k + 1] - tomas.INI[k]))) for k, u in ((0, .5), (1, .3), (2, .5), (2, .8), (3, .5), (5, .5))]
    for sal, extra in (("m_fino", ()), ("m_rapido", RAPIDO)):
        assert blender(",".join(map(str, q)), sal, *extra).wait() == 0
        t = [os.path.getmtime(f"{sal}/p{i:04d}.exr") for i in q]
        print(sal, f"{(t[-1] - t[0]) / (len(q) - 1):.2f} s por cuadro", flush=True)
    for i in q:
        a, b = (np.clip(compone.lee(f"{d}/p{i:04d}.exr")[0], 0, 1) ** (1 / 2.2) for d in ("m_fino", "m_rapido"))
        print(i, f"PSNR {-10 * np.log10(np.mean((a - b) ** 2)):.1f} dB", flush=True)
else:
    import compone
    os.makedirs("partes", exist_ok=True)
    pend = [k for k in range(-(-tomas.NF // TRAMO)) if not os.path.exists(f"partes/p{k:02d}.mp4")]
    lanza = lambda k: blender(f"{k * TRAMO}:{min(tomas.NF, (k + 1) * TRAMO)}", "placa_f", *RAPIDO)
    t0, R = time.time(), None
    p = lanza(pend[0]) if pend else None
    for n, k in enumerate(pend):
        assert p.wait() == 0, "Blender fallo: ver blender.log"
        p = lanza(pend[n + 1]) if n + 1 < len(pend) else None      # el siguiente tramo se renderiza mientras se compone este
        R = R or compone.Reel("placa_f")
        sal = f"partes/p{k:02d}.mp4"
        f = subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{AN}x{AL}", "-r", "30", "-i", "-", "-c:v", "libx264", "-preset", "veryfast", "-crf", "14", "-pix_fmt", "yuv420p", "-f", "mp4", sal + ".tmp"], stdin=subprocess.PIPE)
        q = range(k * TRAMO, min(tomas.NF, (k + 1) * TRAMO))
        for i in q:
            f.stdin.write(R.cuadro(i).tobytes())
        f.stdin.close()
        assert f.wait() == 0
        os.replace(sal + ".tmp", sal)
        for i in q:
            os.remove(f"placa_f/p{i:04d}.exr")
        print("TRAMO", k, f"{n + 1}/{len(pend)}", f"{(time.time() - t0) / 60:.1f} min", flush=True)
    ps = sorted(glob.glob("partes/p*.mp4"))
    open("lista.txt", "w").writelines(f"file '{x}'\n" for x in ps)
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "concat", "-i", "lista.txt", "-c", "copy", "-movflags", "+faststart", "limpio.mp4"], check=True)
    print("LISTO limpio.mp4", f"{os.path.getsize('limpio.mp4') / 1e6:.1f} MB", flush=True)
