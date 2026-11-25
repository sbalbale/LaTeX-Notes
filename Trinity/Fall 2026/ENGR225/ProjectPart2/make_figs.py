"""Figures and LaTeX tables for the Part 2 report (uses truss_solver.py)."""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Polygon, Circle, Rectangle
from truss_solver import *

plt.rcParams.update({"font.family": "serif", "mathtext.fontset": "cm",
                     "font.serif": ["cmr10"], "axes.formatter.use_mathtext": True, "font.size": 9})
INK, MID, LIGHT = "#2b2b2b", "#7a7a7a", "#c8c8c8"
H = 6.0


def fmt(v):
    return f"{abs(v):,.0f}"


def supports(ax, J, last):
    x0, _ = J["L0"]; x1, _ = J[last]
    ax.add_patch(Polygon([[x0, 0], [x0 - 1.0, -1.3], [x0 + 1.0, -1.3]], closed=True, fc=LIGHT, ec=INK, lw=0.8))
    ax.plot([x0 - 1.5, x0 + 1.5], [-1.3, -1.3], color=INK, lw=0.8)
    ax.add_patch(Polygon([[x1, 0], [x1 - 1.0, -1.0], [x1 + 1.0, -1.0]], closed=True, fc=LIGHT, ec=INK, lw=0.8))
    for dx in (-0.55, 0.0, 0.55):
        ax.add_patch(Circle((x1 + dx, -1.15), 0.15, fc="white", ec=INK, lw=0.7))
    ax.plot([x1 - 1.5, x1 + 1.5], [-1.3, -1.3], color=INK, lw=0.8)


def jlabel(ax, n, x, y, fs=8.5):
    if n[0] == "U":
        ax.text(x, y + 0.5, n, ha="center", va="bottom", fontsize=fs, color=INK)
    elif x == 0.0:
        ax.text(x - 0.6, y + 0.15, n, ha="right", va="bottom", fontsize=fs, color=INK)
    elif x == L:
        ax.text(x + 0.6, y + 0.15, n, ha="left", va="bottom", fontsize=fs, color=INK)
    else:
        ax.text(x + 0.5, y - 0.45, n, ha="left", va="top", fontsize=fs, color=INK)


def draw_truss(ax, J, M, lw=1.6, color=INK, labels=True):
    for _, a, b in M:
        ax.plot([J[a][0], J[b][0]], [J[a][1], J[b][1]], color=color, lw=lw, solid_capstyle="round", zorder=2)
    for n, (x, y) in J.items():
        ax.add_patch(Circle((x, y), 0.22, fc="white", ec=INK, lw=0.9, zorder=3))
        if labels:
            jlabel(ax, n, x, y)


def dim(ax, x0, x1, y, text, vertical=False):
    if vertical:
        ax.annotate("", (y, x0), (y, x1), arrowprops=dict(arrowstyle="<->", color=MID, lw=0.7))
        ax.text(y + 0.4, (x0 + x1) / 2, text, va="center", ha="left", color=INK, fontsize=8.5)
    else:
        ax.annotate("", (x0, y), (x1, y), arrowprops=dict(arrowstyle="<->", color=MID, lw=0.7))
        ax.text((x0 + x1) / 2, y - 0.35, text, ha="center", va="top", color=INK, fontsize=8.5)


# ---------------- Figure: chosen truss with geometry and loads ----------------
def fig_loads():
    J, M = build("Warren", 5, H)
    p = 12.0
    P = (w_D + w_T) * p
    fig, ax = plt.subplots(figsize=(6.6, 3.4))
    draw_truss(ax, J, M)
    supports(ax, J, "L5")
    for n in ["L1", "L2", "L3", "L4"]:
        x = J[n][0]
        ax.annotate("", (x, -3.0), (x, -0.3), arrowprops=dict(arrowstyle="-|>", color=INK, lw=1.1))
        ax.text(x, -3.15, f"{P:,.0f} kN", ha="center", va="top", fontsize=8.5)
    for n in ["L0", "L5"]:
        x = J[n][0]
        ax.annotate("", (x, 0.3), (x, 3.0), arrowprops=dict(arrowstyle="-|>", color=MID, lw=0.9))
        ax.text(x, 3.15, f"{P/2:,.0f} kN", ha="center", va="bottom", fontsize=8, color=MID)
    R = 2.5 * P
    for x, t in ((0, "pin"), (60, "roller")):
        ax.annotate("", (x, -1.5), (x, -4.0), arrowprops=dict(arrowstyle="-|>", color=INK, lw=1.1))
        ax.text(x, -4.15, f"{t}\n{R:,.0f} kN", ha="center", va="top", fontsize=8)
    dim(ax, 0, 60, -8.3, "60 m span = 5 panels at 12 m")
    dim(ax, 0, H, 65.0, "6 m", vertical=True)
    ax.text(10.3, 4.2, r"$45^\circ$", fontsize=8, color=MID)
    ax.set_xlim(-3, 68); ax.set_ylim(-9.4, 7.5); ax.set_aspect("equal"); ax.axis("off")
    fig.savefig("fig_truss_loads.pdf", bbox_inches="tight")


# ---------------- Figure: member forces on the chosen truss ----------------
def fig_forces(kind="Warren", N=5, fname="fig_truss_forces.pdf", title=None):
    J, M = build(kind, N, H)
    F, _ = solve(J, M, panel_loads(J, w_D + w_T))
    fig, ax = plt.subplots(figsize=(7.0, 2.9))
    for m, a, b in M:
        f = F[m]
        zero = abs(f) < 1
        style = dict(color=LIGHT if zero else (INK if f > 0 else MID), lw=1.0 if zero else 2.2,
                     ls=(0, (1, 1.2)) if zero else ("-" if f > 0 else (0, (4, 1.5))))
        ax.plot([J[a][0], J[b][0]], [J[a][1], J[b][1]], solid_capstyle="round", zorder=2, **style)
        xm, ym = (J[a][0] + J[b][0]) / 2, (J[a][1] + J[b][1]) / 2
        txt = "0" if zero else f"{fmt(f)} {'T' if f > 0 else 'C'}"
        dx, dy = J[b][0] - J[a][0], J[b][1] - J[a][1]
        ang = np.degrees(np.arctan2(dy, dx))
        if ang > 90: ang -= 180
        if ang < -90: ang += 180
        if abs(dx) < 1e-6: ang = 90
        ax.text(xm, ym, txt, ha="center", va="center", fontsize=7, zorder=4, rotation=ang,
                rotation_mode="anchor", bbox=dict(fc="white", ec="none", pad=0.4))
    for n, (x, y) in J.items():
        ax.add_patch(Circle((x, y), 0.22, fc="white", ec=INK, lw=0.9, zorder=3))
        jlabel(ax, n, x, y, fs=8)
    supports(ax, J, f"L{N}")
    ax.plot([], [], color=INK, lw=2.2, label="tension (T)")
    ax.plot([], [], color=MID, lw=2.2, ls=(0, (4, 1.5)), label="compression (C)")
    ax.legend(loc="upper center", bbox_to_anchor=(0.5, 0.02), ncol=2, frameon=False, fontsize=8)
    ax.set_xlim(-3.5, 63.5); ax.set_ylim(-2.0, 7.3); ax.set_aspect("equal"); ax.axis("off")
    fig.savefig(fname, bbox_inches="tight")


# ---------------- Figure: cross-section showing load split ----------------
def fig_section():
    W = 81.5 * 0.3048   # out-to-out width, m
    fig, ax = plt.subplots(figsize=(6.6, 1.9))
    ax.add_patch(Rectangle((0, 0), W, 0.35, fc=LIGHT, ec=INK, lw=0.8))
    for x in (0.0, W):
        ax.add_patch(Rectangle((x - 0.35, -0.3), 0.7, H * 0.5, fc="white", ec=INK, lw=1.2, hatch="////"))
    ax.text(0, H * 0.5 + 0.25, "Truss A", ha="center", va="bottom", fontsize=8.5)
    ax.text(W, H * 0.5 + 0.25, "Truss B", ha="center", va="bottom", fontsize=8.5)
    lanes = [("10' shldr", 3.05), ("lane", 3.66), ("lane", 3.66), ("4'", 1.22), ("4'", 1.22),
             ("lane", 3.66), ("lane", 3.66), ("10' shldr", 3.05)]
    x = (W - sum(l for _, l in lanes)) / 2
    for i, (t, l) in enumerate(lanes):
        if t == "lane":
            ax.add_patch(Rectangle((x + 0.6, 0.4), l - 1.2, 0.9, fc="white", ec=MID, lw=0.7))
        x += l
    ax.add_patch(Polygon([[W/2 - 0.3, 0.35], [W/2 + 0.3, 0.35], [W/2 + 0.12, 1.4], [W/2 - 0.12, 1.4]], fc=MID, ec=INK, lw=0.6))
    ax.annotate("", (0.05, -0.9), (W - 0.05, -0.9), arrowprops=dict(arrowstyle="<->", color=MID, lw=0.7))
    ax.text(W / 2, -1.1, "24.8 m (81.5 ft) out-to-out; deck and traffic split equally, 1/2 to each truss",
            ha="center", va="top", fontsize=8.5)
    ax.set_xlim(-1.5, W + 1.5); ax.set_ylim(-1.9, 3.8); ax.set_aspect("equal"); ax.axis("off")
    fig.savefig("fig_section.pdf", bbox_inches="tight")


# ---------------- LaTeX table of member forces ----------------
def force_table(kind, N, fname):
    J, M = build(kind, N, H)
    Ls = member_lengths(J, M)
    FD, Ff, Fx, Fn = envelope(J, M)
    rows = []
    for m in FD:
        f = Ff[m]
        tc = "--" if abs(f) < 1 else ("T" if f > 0 else "C")
        env = max(abs(Fx[m]), abs(Fn[m]))
        rows.append(f"{m[:2]}--{m[2:]} & {Ls[m]:.2f} & {FD[m]:,.0f} & {Ff[m]-FD[m]:,.0f} & {f:,.0f} & {tc} & {env:,.0f} \\\\")
    rows = [r.replace("-0 ", "0 ").replace("{-0}", "0") for r in rows]
    open(fname, "w").write("\n".join(rows) + "\n")


if __name__ == "__main__":
    fig_loads(); fig_forces(); fig_section()
    fig_forces("Pratt", 6, "fig_alt_pratt.pdf")
    force_table("Warren", 5, "table_warren.tex")
    print(open("table_warren.tex").read())
