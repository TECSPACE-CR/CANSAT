"""Mapa de |E| sobre las pistas y corte por la antena -> campo_antena.mp4 (1080 x 1920) y cuadros clave."""
import subprocess
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LogNorm
from fdtd import PPC, PPF, VS, F0, DT


def anima(m, cu, V, v, alt, sal="campo_antena.mp4", fps=24):
    ax_ = [m[k][a:b + 1] for k, (a, b) in zip("XYZ", m["nucleo"])]
    x, y, z = ax_
    sup, cor = (np.sqrt((cu[k] ** 2).sum(1)) for k in ("superficie", "corte"))
    nor = LogNorm(vmin=10, vmax=10 ** np.ceil(np.log10(np.percentile(sup[-60:], 99.7))))
    plt.rcParams.update({"font.family": "DejaVu Sans", "text.color": "w", "axes.labelcolor": "w", "xtick.color": "#b8c0cc", "ytick.color": "#b8c0cc", "axes.edgecolor": "#39424f", "font.size": 15})
    fig = plt.figure(figsize=(10.8, 19.2), dpi=100, facecolor="#0b0f16")
    a = fig.add_axes([0.10, 0.475, 0.80, 0.80 * 10.8 / 19.2 * 46.4 / 53.1]); b = fig.add_axes([0.10, 0.175, 0.80, 0.80 * 10.8 / 19.2 * 25.9 / 53.1]); c = fig.add_axes([0.10, 0.055, 0.80, 0.07])
    fig.text(0.10, 0.945, "Antena LoRa del CanSat · 915 MHz", fontsize=30, weight="bold"); tx = fig.text(0.10, 0.917, "", fontsize=21, color="#ffb366")
    fig.text(0.10, 0.893, "Simulación FDTD de un diseño. Valores calculados, no medidos.", fontsize=16, color="#b8c0cc")
    a.set_title(f"|E| a {alt:.1f} mm sobre las pistas (cara del radio)", loc="left", fontsize=19); b.set_title("|E| en el corte por la pista y el resorte", loc="left", fontsize=19)
    ext = lambda p, q: (p[0], p[-1], q[0], q[-1])
    ia = a.imshow(sup[0].T, norm=nor, cmap="inferno", extent=ext(x, y), origin="lower", interpolation="bilinear"); a.invert_yaxis()
    ib = b.imshow(cor[0].T, norm=nor, cmap="inferno", extent=ext(x, z), origin="lower", interpolation="bilinear")
    for p in m["datos"]["capas"]["B"]:                                          # contorno del cobre real
        if p["red"] in ("ANT", "ANT_RF", "GND"):
            for q in [p["ext"]] + p["huecos"]:
                q = np.array(q + q[:1])
                if np.ptp(q[:, 0]) > 0.9 or np.ptp(q[:, 1]) > 0.9:
                    s = p["red"] != "GND"
                    a.plot(q[:, 0], q[:, 1], color="#5cf0ff" if s else "w", lw=1.6 if s else 0.6, alpha=1 if s else 0.35)
    a.set_xlim(x[0], x[-1]); a.set_ylim(y[-1], y[0])
    j = int(np.argmin(abs(m["Y"] - 21.05)))
    (x0, x1), _, (z0, z1) = m["nucleo"]
    met = np.zeros((x1 - x0 + 1, z1 - z0 + 1), bool)
    for q in range(3):
        met |= m["pec"][q][x0:x1 + 1, j, z0:z1 + 1]
    b.imshow(np.where(met, 1.0, np.nan).T, extent=ext(x, z), origin="lower", cmap="winter_r", vmin=0, vmax=1.6, interpolation="nearest")
    b.set_xlim(x[0], x[-1]); b.set_ylim(z[0], z[-1])
    px, pz = np.arange(4, len(x) - 3, 7), np.arange(3, len(z) - 2, 6)
    G = np.meshgrid(x[px], z[pz])
    fl = b.quiver(*G, np.zeros(G[0].shape), np.zeros(G[0].shape), color="w", alpha=0.75, scale=34, width=0.0022, pivot="mid")
    for e in (a, b):
        e.set_xlabel("mm")
    t = np.arange(len(V)) / PPC
    c.plot(t, v[:len(V)], color="#7d8896", lw=1.5, label="fuente"); c.plot(t, V, color="#ffb366", lw=2.2, label="puerto"); c.set_xlim(0, t[-1]); c.set_ylabel("V"); c.set_xlabel("ciclos"); c.set_facecolor("#0b0f16")
    c.legend(loc="upper right", frameon=False, ncol=2, fontsize=12); li = c.axvline(0, color="w")
    cb = fig.colorbar(ia, cax=fig.add_axes([0.915, 0.475, 0.018, a.get_position().height])); cb.set_label("V/m")
    p = subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgba", "-s", "1080x1920", "-r", str(fps), "-i", "-", "-c:v", "libx264", "-crf", "17", "-pix_fmt", "yuv420p", sal], stdin=subprocess.PIPE)
    n = len(sup)
    for i in range(n):
        ia.set_data(sup[i].T); ib.set_data(cor[i].T)
        ex, ez = cu["corte"][i][0][np.ix_(px, pz)].T, cu["corte"][i][2][np.ix_(px, pz)].T
        mo = np.hypot(ex, ez) + 1e-9
        g = np.clip(np.log10(mo / 30) / 2, 0, 1) / mo
        fl.set_UVC(ex * g, ez * g)
        s = (i + 1) * PPF
        li.set_xdata([s / PPC] * 2); tx.set_text(f"t = {s * DT * 1e9:.2f} ns · ciclo {min((s - 1) // PPC + 1, 4)} de 4")
        fig.canvas.draw(); p.stdin.write(fig.canvas.buffer_rgba())
        if i + 1 in (n // 8, n // 2, n):
            fig.savefig(f"cuadro_{i + 1:03d}.png", facecolor=fig.get_facecolor())
    p.stdin.close(); assert p.wait() == 0
    plt.close(fig)
