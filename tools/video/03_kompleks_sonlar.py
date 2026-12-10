"""Animated explainer: Signal analysis lesson 3 (kompleks sonlar). Renders scenes in parallel with
matplotlib and pipes raw frames to ffmpeg, then concatenates them into one MP4."""
import math, subprocess, sys, textwrap, os
from multiprocessing import Pool
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, Circle, Arc

matplotlib.rcParams["font.family"] = "DejaVu Sans"
matplotlib.rcParams["mathtext.fontset"] = "dejavusans"

W, H, FPS = 1280, 720, 25
BG = "#0f172a"; FG = "#f1f5f9"; MUT = "#94a3b8"; GRID = "#1e293b"; AXC = "#64748b"
BLUE = "#60a5fa"; ORANGE = "#fbbf24"; GREEN = "#34d399"; PINK = "#f472b6"; CARD = "#1e293b"
OUT = sys.argv[1] if len(sys.argv) > 1 else "out"

fig = None
PI = math.pi


def clip(x, a=0.0, b=1.0):
    return max(a, min(b, x))


def ease(x):
    x = clip(x)
    return x * x * (3 - 2 * x)


def prog(t, a, b):
    return ease((t - a) / (b - a))


def fade(t, a, d=0.6):
    return clip((t - a) / d)


def tx(x, y, s, t, a=0.0, size=22, color=FG, box=False, ec=BLUE, **kw):
    if t < a:
        return
    al = fade(t, a)
    if box:
        kw["bbox"] = dict(boxstyle="round,pad=0.45", fc=CARD, ec=ec, lw=2, alpha=al)
    fig.text(x, y, s, fontsize=size, color=color, alpha=al, **kw)


def header(s, t):
    fig.text(0.04, 0.92, s, fontsize=30, color=FG, weight="bold", alpha=fade(t, 0, 0.4))
    fig.add_artist(Rectangle((0.04, 0.905), 0.12, 0.006, transform=fig.transFigure, color=BLUE,
                             alpha=fade(t, 0, 0.4)))


def caption(caps, t, idx=None, t_start=None):
    cur = None
    for a, s in caps:
        if t >= a:
            cur = (a, s)
    if idx is not None:
        cur = (t_start, caps[idx][1])
    if cur is None:
        return
    a, s = cur
    lines = textwrap.wrap(s, 88, break_long_words=False)
    fig.add_artist(Rectangle((0, 0), 1, 0.125, transform=fig.transFigure, color="#020617", alpha=0.92))
    fig.text(0.5, 0.062, "\n".join(lines), fontsize=19, color="#fde68a", ha="center", va="center",
             alpha=fade(t, a, 0.35), linespacing=1.35)


def plane(rect, xl, yl, grid=True, labels=("Re", "Im"), unit_ticks=False):
    ax = fig.add_axes(rect)
    ax.set_xlim(*xl); ax.set_ylim(*yl); ax.set_aspect("equal"); ax.axis("off")
    if grid:
        for i in range(math.ceil(xl[0]), math.floor(xl[1]) + 1):
            ax.plot([i, i], yl, color=GRID, lw=1, zorder=0)
        for i in range(math.ceil(yl[0]), math.floor(yl[1]) + 1):
            ax.plot(xl, [i, i], color=GRID, lw=1, zorder=0)
    ap = dict(arrowstyle="-|>", color=AXC, lw=1.6, mutation_scale=14)
    ax.annotate("", xy=(xl[1], 0), xytext=(xl[0], 0), arrowprops=ap)
    ax.annotate("", xy=(0, yl[1]), xytext=(0, yl[0]), arrowprops=ap)
    sx = (xl[1] - xl[0]) * 0.02
    if labels:
        ax.text(xl[1] - sx, sx * 1.5, labels[0], color=MUT, fontsize=16, ha="right", va="bottom")
        ax.text(sx * 1.5, yl[1] - sx, labels[1], color=MUT, fontsize=16, ha="left", va="top")
    return ax


def arrow(ax, p0, p1, c, lw=3.5, alpha=1.0, ms=24, z=5):
    if math.hypot(p1[0] - p0[0], p1[1] - p0[1]) < 1e-3 or alpha <= 0:
        return
    ax.annotate("", xy=p1, xytext=p0, zorder=z,
                arrowprops=dict(arrowstyle="-|>", color=c, lw=lw, mutation_scale=ms,
                                shrinkA=0, shrinkB=0, alpha=alpha))


# ---------------------------------------------------------------- scenes
def s_title(t):
    tx(0.5, 0.70, "Signal analysis  ·  3-dars", t, 0, 24, MUT, ha="center")
    tx(0.5, 0.55, "Kompleks sonlar", t, 0.4, 54, FG, ha="center", weight="bold")
    tx(0.5, 0.44, "va aylanuvchi strelka", t, 0.8, 40, FG, ha="center")
    tx(0.5, 0.27, r"$e^{j\theta}=\cos\theta+j\,\sin\theta$", t, 2.0, 34, ORANGE, ha="center", box=True,
       ec=ORANGE)


C_TITLE = [(0, "Bu videoda: j nima, kompleks son qanday chiziladi, modul va faza, qo'shma son, "
               "Eyler formulasi va kosinus — ikkita aylanuvchi strelka.")]


def s_why(t):
    header("Nega bu kerak?", t)
    tx(0.5, 0.62, r"$X(f)=\int x(t)\,e^{-j2\pi ft}\,dt$", t, 0.8, 40, FG, ha="center")
    if t > 3:
        tx(0.5, 0.45, r"$e^{-j2\pi ft}$", t, 3, 36, ORANGE, ha="center", box=True, ec=ORANGE)
        tx(0.5, 0.35, "← Furye jadvalining deyarli har bir qatorida shu bor", t, 3.4, 20, MUT, ha="center")
    tx(0.5, 0.20, "Kompleks son — hisobni osonlashtiradigan matematik vosita", t, 6, 22, GREEN, ha="center")


C_WHY = [(0, "Imtihondagi Furye almashtirishi formulasini ko'ring. Uning ichida doim bitta bo'lak bor."),
         (3, "Mana shu e^(−j2πft) — kompleks son. Furye jadvalining deyarli har bir qatorida u bor."),
         (6, "Haqiqiy signallar oddiy sonlar bilan yoziladi, kompleks sonlar esa faqat hisobni osonlashtiradi. "
             "Bugun noldan o'rganamiz.")]


def s_j(t):
    header("1. Yangi son: j", t)
    tx(0.08, 0.74, "2² = 4", t, 0.5, 30)
    tx(0.08, 0.64, "(−2)² = 4", t, 2.0, 30)
    tx(0.08, 0.51, "Kvadrati manfiy bo'lgan oddiy son yo'q!", t, 3.5, 24, PINK)
    tx(0.76, 0.66, "j² = −1", t, 5.5, 56, ORANGE, ha="center", box=True, ec=ORANGE, weight="bold")
    tx(0.76, 0.545, "yangi “son” — mavhum birlik", t, 6.2, 20, MUT, ha="center")
    tx(0.08, 0.38, "Matematikada i, elektronikada j  (i harfi — tok uchun band)", t, 9, 22)
    tx(0.08, 0.24, "j·j = −1     j³ = −j     j⁴ = 1     1/j = −j", t, 12, 28, GREEN)


C_J = [(0, "Maktabdan bilamiz: har qanday oddiy sonning kvadrati manfiy emas. 2² = 4, (−2)² = 4."),
       (5.5, "Matematiklar kelishib olgan: kvadrati −1 bo'lgan yangi son kiritamiz va uni j deymiz."),
       (9, "Kitoblarda u i deb yoziladi, lekin elektronikada i — tok. Shuning uchun muhandislar j yozadi."),
       (12, "Qoida oddiy: hisoblashda j² ni ko'rsangiz, o'rniga −1 qo'ying. Qolgani oddiy algebra.")]


def s_plane(t):
    header("2. Kompleks son — tekislikdagi nuqta", t)
    ax = plane([0.03, 0.14, 0.5, 0.72], (-1, 5.5), (-1, 5.2))
    for i in range(1, 6):
        ax.text(i, -0.35, str(i), color=MUT, fontsize=12, ha="center")
        if i < 5:
            ax.text(-0.3, i, str(i), color=MUT, fontsize=12, ha="center", va="center")
    p = prog(t, 3, 5.5)
    if t > 3:
        arrow(ax, (0, 0), (3 * p, 0), BLUE, lw=4)
        ax.text(1.5, 0.25, "a = 3", color=BLUE, fontsize=17, ha="center", alpha=fade(t, 4))
    q = prog(t, 6.5, 9)
    if t > 6.5:
        arrow(ax, (3, 0), (3, 4 * q), ORANGE, lw=4)
        ax.text(3.2, 2, "b = 4", color=ORANGE, fontsize=17, va="center", alpha=fade(t, 7.5))
    if t > 9.5:
        ax.add_patch(Circle((3, 4), 0.13, color=FG, alpha=fade(t, 9.5), zorder=6))
        ax.text(3.2, 4.3, "z = 3 + 4j", color=FG, fontsize=19, alpha=fade(t, 9.5))
    if t > 13:
        r = prog(t, 13, 15)
        arrow(ax, (0, 0), (3 * r, 4 * r), GREEN, lw=4.5, z=7)
    tx(0.58, 0.72, "z = a + j·b", t, 0.5, 40, FG, box=True)
    tx(0.58, 0.56, "a — haqiqiy qism, Re(z)", t, 3, 22, BLUE)
    tx(0.58, 0.50, "      o'ngga necha qadam", t, 3.3, 18, MUT)
    tx(0.58, 0.41, "b — mavhum qism, Im(z)", t, 6.5, 22, ORANGE)
    tx(0.58, 0.35, "      yuqoriga necha qadam", t, 6.8, 18, MUT)
    tx(0.58, 0.22, "Kompleks son = nuqta = strelka", t, 13.5, 22, GREEN)


C_PLANE = [(0, "Kompleks son ikki qismdan iborat: z = a + j·b."),
           (3, "Xaritadagi manzil kabi: “3 ko'cha o'ngga, 4 ko'cha yuqoriga”. a — o'ngga qadam, "
               "bu haqiqiy qism."),
           (6.5, "b — yuqoriga qadam, bu mavhum qism. Gorizontal o'q Re, vertikal o'q Im deyiladi."),
           (9.5, "Natija — tekislikdagi bitta nuqta: z = 3 + 4j."),
           (13, "Boshdan shu nuqtagacha strelka chizamiz. Kompleks sonni strelka deb tasavvur qiling.")]


def s_modphase(t):
    header("Modul va faza", t)
    ax = plane([0.03, 0.14, 0.5, 0.72], (-1, 5.5), (-1, 5.2))
    th = math.atan2(4, 3)
    ax.plot([0, 3, 3], [0, 0, 4], color=MUT, lw=1.5, ls="--")
    ax.text(1.5, -0.4, "3", color=BLUE, fontsize=17, ha="center")
    ax.text(3.25, 2, "4", color=ORANGE, fontsize=17, va="center")
    pulse = 4.5 + 1.5 * math.sin(t * 4) if 1 < t < 8 else 4.5
    arrow(ax, (0, 0), (3, 4), GREEN, lw=pulse, z=7)
    if t > 4:
        ax.text(1.0, 2.3, "|z| = 5", color=GREEN, fontsize=19, rotation=53, alpha=fade(t, 4))
    if t > 10:
        a = prog(t, 10, 12.5) * math.degrees(th)
        ax.add_patch(Arc((0, 0), 2.2, 2.2, theta1=0, theta2=a, color=PINK, lw=3))
        ax.text(1.25, 0.45, "θ", color=PINK, fontsize=22, alpha=fade(t, 11))
    tx(0.56, 0.74, "Modul — strelka uzunligi", t, 0.5, 22, GREEN)
    tx(0.56, 0.64, "|z| = √(a² + b²)", t, 1.5, 30, FG, box=True, ec=GREEN)
    tx(0.56, 0.55, "= √(9 + 16) = √25 = 5", t, 4, 22)
    tx(0.56, 0.45, "Faza — strelka burchagi", t, 10, 22, PINK)
    tx(0.56, 0.35, "θ = arctan(b / a)", t, 11, 30, FG, box=True, ec=PINK)
    tx(0.56, 0.26, "= arctan(4/3) ≈ 0,93 rad ≈ 53°", t, 13, 22)
    tx(0.56, 0.18, "π/2 = 90°   π = 180°   2π = 360°", t, 17, 20, ORANGE)


C_MODPHASE = [(0, "Strelkaning ikkita xususiyati bor: uzunligi va burchagi."),
              (1.5, "Uzunlik — modul, |z|. To'g'ri burchakli uchburchak: Pifagor teoremasi bilan topamiz."),
              (4, "3 + 4j uchun: |z| = √(9 + 16) = 5."),
              (10, "Burchak — faza (argument), θ. U haqiqiy o'qdan strelka qancha burilganini bildiradi."),
              (13, "θ = arctan(4/3) ≈ 0,93 radian ≈ 53°. Diqqat: a < 0 bo'lsa (chap yarim), burchakka π qo'shiladi."),
              (17, "Bu kursda burchak radianda: π/2 = 90°, π = 180°, 2π = 360° (to'liq aylana).")]


def s_conj(t):
    header("3. Qo'shma son: z*", t)
    ax = plane([0.03, 0.14, 0.45, 0.72], (-1, 5.2), (-5, 5))
    arrow(ax, (0, 0), (3, 4), GREEN, lw=4)
    ax.text(3.2, 4.1, "z = 3 + 4j", color=GREEN, fontsize=17)
    if t > 3:
        ax.plot([3, 3], [4, -4], color=MUT, lw=1.2, ls=":", alpha=fade(t, 3))
        y = 4 - 8 * prog(t, 3, 6)
        arrow(ax, (0, 0), (3, y), PINK, lw=4, alpha=0.9)
        ax.text(3.2, -4.3, "z* = 3 − 4j", color=PINK, fontsize=17, alpha=fade(t, 6))
        ax.text(1.3, 0.2, "ko'zgu (Re o'qi)", color=MUT, fontsize=13, alpha=fade(t, 6))
    tx(0.52, 0.72, "z = a + jb   →   z* = a − jb", t, 2.5, 28, FG, box=True, ec=PINK)
    tx(0.52, 0.58, "z·z* = (a+jb)(a−jb) = a² − j²b²", t, 8, 22)
    tx(0.52, 0.50, "        = a² + b² = |z|²", t, 9.5, 26, ORANGE)
    tx(0.52, 0.39, "3+4j uchun:  9 + 16 = 25 = 5²", t, 11.5, 22)
    tx(0.52, 0.25, "Energiyada kerak:  |f(t)|² = f(t)·f*(t)", t, 13.5, 22, GREEN)


C_CONJ = [(0, "Qo'shma son z* — mavhum qismining ishorasi teskari qilingan son."),
          (3, "Rasmda u haqiqiy o'qqa nisbatan ko'zgudagi aksi: 3 + 4j → 3 − 4j."),
          (8, "Eng muhim xossa: sonni o'z qo'shmasiga ko'paytirsak, j² = −1 tufayli modul kvadrati chiqadi."),
          (13.5, "Bu tenglik keyingi darsda energiya formulasida ishlatiladi.")]


def unit_circle(rect, lim=1.45, ticks=True):
    ax = plane(rect, (-lim, lim), (-lim, lim), grid=False)
    ax.add_patch(Circle((0, 0), 1, fill=False, color=MUT, lw=1.5, ls="--"))
    return ax


def s_euler(t):
    header("4. Eyler formulasi", t)
    ax = unit_circle([0.02, 0.14, 0.48, 0.74], lim=1.6)
    th0 = 0.9
    th = th0 + 2 * PI * prog(t, 5, 16) if t < 16 else th0
    c, s = math.cos(th), math.sin(th)
    if t > 1:
        ax.plot([0, c], [0, 0], color=BLUE, lw=5, solid_capstyle="butt", zorder=4)
        ax.plot([c, c], [0, s], color=ORANGE, lw=5, solid_capstyle="butt", zorder=4)
        ax.text(c / 2, -0.15 if s >= 0 else 0.08, "cos θ", color=BLUE, fontsize=16, ha="center")
        ax.text(c + (0.06 if c >= 0 else -0.06), s / 2, "sin θ", color=ORANGE, fontsize=16,
                ha="left" if c >= 0 else "right", va="center")
    arrow(ax, (0, 0), (c, s), GREEN, lw=4.5, z=7)
    a = math.degrees(th) % 360
    ax.add_patch(Arc((0, 0), 0.5, 0.5, theta1=0, theta2=a, color=PINK, lw=2.5))
    if t > 17:
        for k, (ang, lab) in enumerate([(0, r"$e^{j0}=1$"), (PI / 2, r"$e^{j\pi/2}=j$"),
                                        (PI, r"$e^{j\pi}=-1$"), (-PI / 2, r"$e^{-j\pi/2}=-j$")]):
            tk = 17 + k * 1.2
            if t > tk:
                x, y = math.cos(ang), math.sin(ang)
                ax.add_patch(Circle((x, y), 0.045, color=FG, alpha=fade(t, tk), zorder=8))
                ax.text(x * 1.08, y * 1.13 + (0.04 if y > 0 else (-0.12 if y < 0 else -0.2)),
                        lab, color=FG, fontsize=15, alpha=fade(t, tk),
                        ha="left" if x > 0.5 else ("right" if x < -0.5 else "center"))
    tx(0.54, 0.76, "Uzunligi 1, burchagi θ bo'lgan strelka:", t, 0.3, 21)
    tx(0.54, 0.63, r"$e^{j\theta}=\cos\theta+j\,\sin\theta$", t, 2.5, 34, FG, box=True, ec=GREEN)
    tx(0.54, 0.50, f"θ = {a:5.1f}°", t, 5, 24, PINK, family="DejaVu Sans Mono")
    tx(0.54, 0.40, "Uchi doim radiusi 1 aylanada:  " + r"$|e^{j\theta}|=1$", t, 9, 20)
    tx(0.54, 0.24, r"Har qanday son:  $z=|z|\cdot e^{j\theta}$", t, 22, 26, ORANGE, box=True, ec=ORANGE)


C_EULER = [(0, "Strelkani ikki xil yozish mumkin: qadamlar bilan (a + jb) yoki uzunlik va burchak bilan."),
           (2.5, "Uzunligi 1 bo'lgan strelka uchun: o'ngga qadam cos θ, yuqoriga qadam sin θ. "
                 "Eyler buni qisqa yozdi: e^(jθ)."),
           (5, "e^(jθ) ni “sehrli daraja” deb emas, oddiy belgi deb tushuning: uzunligi 1, burchagi θ bo'lgan strelka."),
           (9, "Burchak o'zgarsa strelka aylanadi, lekin uzunligi doim 1 qoladi."),
           (17, "Muhim qiymatlar: e^(j0) = 1, e^(jπ/2) = j, e^(jπ) = −1, e^(−jπ/2) = −j."),
           (22, "Istalgan kompleks son = uzunlik × burchak strelkasi: z = |z|·e^(jθ). Masalan, 3 + 4j = 5·e^(j0,93).")]


def s_mult(t):
    header("Ko'paytirish = burish", t)
    ax = unit_circle([0.02, 0.14, 0.48, 0.74])
    al, be = PI / 6, PI / 3
    if t < 11:
        arrow(ax, (0, 0), (math.cos(al), math.sin(al)), BLUE, lw=4)
        ax.text(1.05 * math.cos(al), 1.05 * math.sin(al) - 0.12, "α", color=BLUE, fontsize=18)
        if t > 3:
            arrow(ax, (0, 0), (0.6 * math.cos(be), 0.6 * math.sin(be)), ORANGE, lw=2.5, alpha=fade(t, 3))
            ax.text(0.68 * math.cos(be), 0.68 * math.sin(be), "β", color=ORANGE, fontsize=18, alpha=fade(t, 3))
        if t > 5.5:
            g = al + be * prog(t, 5.5, 8.5)
            arrow(ax, (0, 0), (math.cos(g), math.sin(g)), GREEN, lw=4.5, z=8)
            ax.add_patch(Arc((0, 0), 1.4, 1.4, theta1=math.degrees(al), theta2=math.degrees(g), color=GREEN, lw=2))
    else:
        g = PI / 2 + PI / 2 * prog(t, 12.5, 15)
        ax.text(0.08, 1.06, "j", color=BLUE, fontsize=20)
        arrow(ax, (0, 0), (0, 1), BLUE, lw=3, alpha=0.5)
        arrow(ax, (0, 0), (math.cos(g), math.sin(g)), GREEN, lw=4.5, z=8)
        if t > 15:
            ax.text(-1.15, 0.1, "−1", color=GREEN, fontsize=20, alpha=fade(t, 15))
    tx(0.54, 0.70, r"$e^{j\alpha}\cdot e^{j\beta}=e^{j(\alpha+\beta)}$", t, 0.5, 32, FG, box=True, ec=GREEN)
    tx(0.54, 0.58, "Burchaklar qo'shiladi, uzunlik o'zgarmaydi", t, 5.5, 18, GREEN)
    tx(0.54, 0.50, "(xuddi 2³·2⁴ = 2⁷ kabi)", t, 6.5, 18, MUT)
    tx(0.54, 0.34, r"$j\cdot j=e^{j\pi/2}\cdot e^{j\pi/2}=e^{j\pi}=-1$", t, 11, 26, ORANGE, box=True, ec=ORANGE)
    tx(0.54, 0.22, "j ga ko'paytirish = 90° ga burish", t, 15, 21)


C_MULT = [(0, "Ikki strelkani ko'paytirsak nima bo'ladi? Oddiy daraja qoidasi: ko'rsatkichlar qo'shiladi."),
          (5.5, "Ma'nosi: e^(jβ) ga ko'paytirish strelkani β burchakka buradi, uzunligini o'zgartirmaydi."),
          (11, "Misol: j = e^(jπ/2), ya'ni 90°. j·j = 90° + 90° = 180°, ya'ni −1. Bu j² = −1 ning o'zi!")]


def s_rotate(t):
    header("5. Aylanuvchi strelka va kosinus", t)
    ax = plane([0.02, 0.135, 0.42, 0.75], (-1.55, 1.55), (-5.0, 1.45), grid=False, labels=("Re", ""))
    ax.add_patch(Circle((0, 0), 1, fill=False, color=MUT, lw=1.5, ls="--"))
    rev = 0.22  # aylanish / sekund (video vaqti)
    t0, t1 = 3.0, 21.0
    tt = clip(t - t0, 0, t1 - t0)
    th = 2 * PI * rev * tt
    c, s = math.cos(th), math.sin(th)
    sp = 0.2
    y0 = -1.25
    ax.plot([-1.5, 1.5], [y0, y0], color=GRID, lw=1)
    ax.annotate("", xy=(0, -4.9), xytext=(0, y0), arrowprops=dict(arrowstyle="-|>", color=AXC, lw=1.4))
    ax.text(-1.5, -4.85, "vaqt t ↓", color=MUT, fontsize=14, va="bottom")
    if tt > 0:
        ss = np.linspace(0, tt, max(2, int(tt * 25)))
        ax.plot(np.cos(2 * PI * rev * ss), y0 - sp * ss, color=BLUE, lw=3)
    ax.plot([c, c], [s, y0 - sp * tt], color=ORANGE, lw=1.2, ls=":")
    ax.add_patch(Circle((c, 0), 0.06, color=ORANGE, zorder=9))
    ax.add_patch(Circle((c, y0 - sp * tt), 0.05, color=BLUE, zorder=9))
    arrow(ax, (0, 0), (c, s), GREEN, lw=4.5, z=8)
    tx(0.48, 0.76, "Burchak vaqt bilan o'sadi:  " + r"$\theta=2\pi f_0 t$", t, 0.5, 22)
    tx(0.48, 0.65, r"$e^{j2\pi f_0 t}$" + "  — sekundiga f₀ marta aylanadi", t, 2, 22, GREEN)
    tx(0.48, 0.52, "Soyasi (haqiqiy qismi) — kosinus to'lqini:", t, 8, 21, ORANGE)
    tx(0.48, 0.42, r"$\mathrm{Re}\{e^{j2\pi f_0 t}\}=\cos(2\pi f_0 t)$", t, 10, 30, FG, box=True, ec=BLUE)
    tx(0.48, 0.27, r"$e^{j2\pi f_0 t}=\cos(2\pi f_0 t)+j\,\sin(2\pi f_0 t)$", t, 17, 22, MUT)


C_ROT = [(0, "Endi burchak o'rniga vaqt bilan o'sadigan θ = 2πf₀t qo'yamiz. Strelka aylana boshlaydi."),
         (3, "Charxpalakni tasavvur qiling: kabina aylana bo'ylab tekis yuradi, quyosh tepadan tushyapti..."),
         (8, "...kabinaning yerdagi soyasi esa chapga-o'ngga yuradi. Soyani vaqt bo'yicha chizsak — to'lqin chiqadi."),
         (12, "Bu to'lqin — kosinus! Aylanuvchi strelkaning haqiqiy qismi aynan cos(2πf₀t)."),
         (17, "Mavhum qismi esa sin(2πf₀t). Strelka uzunligi doim 1, shuning uchun |e^(j2πf₀t)| = 1.")]


def s_twoarrows(t):
    header("Kosinus = ikkita teskari aylanuvchi strelka", t)
    ax = plane([0.02, 0.15, 0.42, 0.72], (-1.3, 1.3), (-1.3, 1.3), grid=False)
    ax.add_patch(Circle((0, 0), 0.5, fill=False, color=MUT, lw=1.2, ls="--"))
    rev = 0.2
    tt = clip(t - 3, 0, 15)
    th = 0.6 + 2 * PI * rev * tt
    a = (0.5 * math.cos(th), 0.5 * math.sin(th))
    b = (0.5 * math.cos(-th), 0.5 * math.sin(-th))
    sm = (a[0] + b[0], 0)
    arrow(ax, (0, 0), a, BLUE, lw=4)
    arrow(ax, a, sm, PINK, lw=4)
    if t > 1.5:
        arrow(ax, (0, 0), b, PINK, lw=1.8, alpha=0.35)
    if t > 7:
        ax.plot([-1, 1], [0, 0], color=GREEN, lw=1, alpha=0.4)
        arrow(ax, (0, 0), sm, GREEN, lw=3, alpha=fade(t, 7), z=9)
        ax.add_patch(Circle(sm, 0.05, color=GREEN, zorder=10, alpha=fade(t, 7)))
    tx(0.47, 0.77, r"$\frac{1}{2}e^{j\theta}$" + "  — soat strelkasiga teskari", t, 0.5, 21, BLUE)
    tx(0.47, 0.69, r"$\frac{1}{2}e^{-j\theta}$" + "  — soat strelkasi bo'yicha", t, 1.5, 21, PINK)
    tx(0.47, 0.61, "Yig'indi doim Re o'qida: mavhum qismlar yo'qoladi", t, 7, 16, GREEN)
    tx(0.47, 0.49, r"$\cos\theta=\frac{e^{j\theta}+e^{-j\theta}}{2}$", t, 10, 30, FG, box=True, ec=GREEN)
    tx(0.47, 0.37, r"$\sin\theta=\frac{e^{j\theta}-e^{-j\theta}}{2j}$", t, 13, 22, MUT)
    if t > 18:
        al = fade(t, 18)
        sx = fig.add_axes([0.66, 0.15, 0.31, 0.22])
        sx.set_xlim(-2, 2); sx.set_ylim(-0.3, 0.75); sx.axis("off")
        sx.annotate("", xy=(2, 0), xytext=(-2, 0), arrowprops=dict(arrowstyle="-|>", color=AXC))
        for f0 in (-1, 1):
            sx.annotate("", xy=(f0, 0.5), xytext=(f0, 0), arrowprops=dict(arrowstyle="-|>", color=ORANGE,
                                                                           lw=3, alpha=al))
            sx.text(f0, 0.58, "½", color=ORANGE, fontsize=16, ha="center", alpha=al)
            sx.text(f0, -0.18, "−f₀" if f0 < 0 else "+f₀", color=FG, fontsize=15, ha="center", alpha=al)
        sx.text(1.95, 0.06, "f", color=MUT, fontsize=14, ha="right")
        tx(0.47, 0.24, "Furye:", t, 18, 20, ORANGE)


C_TWO = [(0, "Furye uchun eng kerakli fakt. Ko'k strelka soat strelkasiga teskari, pushti — soat strelkasi bo'yicha aylanadi."),
         (7, "Ularni uchma-uch qo'shsak, yig'indi doim haqiqiy o'qda qoladi: mavhum qismlar bir-birini yo'qotadi."),
         (10, "Natija: cos θ — ikki teskari aylanuvchi strelkaning yarim yig'indisi."),
         (18, "Shuning uchun Furye spektrida cos(2πf₀t) ikki chiziq beradi: +f₀ va −f₀ da, har biri ½. "
              "“Manfiy chastota” — ikkinchi strelka.")]


def s_examples(t):
    header("Ishlangan misollar", t)
    tx(0.06, 0.78, "1)  z = 1 + j", t, 0.3, 24, BLUE, weight="bold")
    tx(0.10, 0.71, "|z| = √(1+1) = √2      θ = arctan(1/1) = π/4 (45°)      z* = 1 − j", t, 2, 21)
    tx(0.10, 0.64, r"$\Rightarrow\ 1+j=\sqrt{2}\,e^{j\pi/4}$", t, 5, 24, GREEN)
    tx(0.06, 0.52, r"2)  $e^{j\pi}=\ ?$", t, 8, 24, BLUE, weight="bold")
    tx(0.10, 0.45, r"$\cos\pi+j\,\sin\pi=-1+j\cdot0=-1$" + "   (chapga qaragan strelka)", t, 9.5, 21)
    tx(0.06, 0.33, "3)  4·cos(2π·50·t) ni strelkalar bilan yozing", t, 13, 24, BLUE, weight="bold")
    tx(0.10, 0.24, r"$4\cos(2\pi\cdot50t)=2e^{j2\pi\cdot50t}+2e^{-j2\pi\cdot50t}$", t, 15, 24, GREEN)
    tx(0.10, 0.17, "ikki strelka, har biri uzunligi 2: biri +50 Hz, biri −50 Hz", t, 17, 18, MUT)


C_EX = [(0, "Birinchi misol: z = 1 + j. Modul, faza va qo'shma sonni topamiz."),
        (5, "Demak, 1 + j ni uzunlik va burchak bilan yozsak: √2·e^(jπ/4)."),
        (8, "Ikkinchi misol: e^(jπ). Burchak π = 180°, uzunlik 1 — strelka chapga qaraydi. Javob: −1."),
        (13, "Uchinchi misol: kosinus formulasidan foydalanamiz. 4 ni ikkiga bo'lamiz: har bir strelka uzunligi 2.")]


def s_quiz(t):
    header("O'zingizni tekshiring", t)
    tx(0.08, 0.72, "1)  (2 + 3j)·(2 − 3j) = ?", t, 0.3, 30)
    tx(0.55, 0.72, "= |z|² = 4 + 9 = 13", t, 6, 30, GREEN)
    tx(0.08, 0.52, r"2)  $|e^{j7}|=\ ?$", t, 0.8, 30)
    tx(0.55, 0.52, "= 1  (har doim uzunligi 1)", t, 7, 30, GREEN)
    tx(0.08, 0.32, "3)  z = −3 + 4j:  |z| = ?", t, 1.3, 30)
    tx(0.55, 0.32, "= √(9+16) = 5", t, 8, 30, GREEN)
    if t < 6:
        tx(0.5, 0.18, f"{max(0, 6 - t):.0f}", t, 1.5, 34, ORANGE, ha="center")


C_QUIZ = [(0, "Videoni to'xtatib, avval o'zingiz javob bering..."),
          (6, "Javoblar: 1) bu z·z* ko'rinishi, demak |z|² = 13.  2) e^(jθ) ning uzunligi doim 1.  3) 5.")]

KONSPEKT = [
    "j² = −1,  1/j = −j   (elektronikada i emas, j)",
    "z = a + jb:   a = Re(z),  b = Im(z),  tekislikda nuqta (a; b)",
    "Modul |z| = √(a² + b²);   faza θ = arctan(b/a)  (a < 0 bo'lsa +π)",
    "Qo'shma: z* = a − jb;   z·z* = |z|²   →   |f(t)|² = f(t)·f*(t)",
    r"Eyler: $e^{j\theta}=\cos\theta+j\sin\theta$,   $|e^{j\theta}|=1$;   $z=|z|\,e^{j\theta}$",
    r"$e^{j0}=1,\ e^{j\pi/2}=j,\ e^{j\pi}=-1,\ e^{-j\pi/2}=-j,\ e^{j2\pi}=1$",
    r"$e^{j\alpha}e^{j\beta}=e^{j(\alpha+\beta)}$:  modullar ko'paytiriladi, fazalar qo'shiladi",
    r"$\cos\theta=(e^{j\theta}+e^{-j\theta})/2$,   $\sin\theta=(e^{j\theta}-e^{-j\theta})/(2j)$",
    r"$e^{j2\pi f_0t}$: sekundiga f₀ marta aylanadi;  Re = cos(2πf₀t), modul doim 1",
]


def s_konspekt(t):
    header("📝 Konspekt", t) if False else header("Konspekt", t)
    for i, s in enumerate(KONSPEKT):
        tx(0.05, 0.80 - i * 0.073, "•  " + s, t, 1 + i * 2.6, 20, FG if i % 2 == 0 else "#e2e8f0")


C_KON = [(0, "Shularni bilsangiz, bu mavzuni bilasiz. Videoni to'xtatib, har bir qatorni daftarga yozib oling."),
         (13, "Eng muhimi: e^(jθ) — uzunligi 1, burchagi θ bo'lgan strelka. Kosinus — ikkita shunday strelkaning yarim yig'indisi.")]


def s_end(t):
    tx(0.5, 0.60, "Darsning to'liq matni va mashqlar — saytda, 3-dars", t, 0.2, 26, FG, ha="center")
    tx(0.5, 0.48, "Keyingi dars:  4. Energiya va quvvat", t, 1.2, 30, GREEN, ha="center", weight="bold")
    tx(0.5, 0.34, "isadulla7.github.io/preparing-exams", t, 2, 20, MUT, ha="center")


C_END = [(0, "Darsning to'liq matni va mashqlar — saytda. Keyingi dars: 4. Energiya va quvvat.")]

SCENES = [
    ("title", 8, s_title, C_TITLE), ("why", 11, s_why, C_WHY), ("j", 17, s_j, C_J),
    ("plane", 20, s_plane, C_PLANE), ("modphase", 23, s_modphase, C_MODPHASE),
    ("conj", 18, s_conj, C_CONJ), ("euler", 28, s_euler, C_EULER), ("mult", 19, s_mult, C_MULT),
    ("rotate", 24, s_rotate, C_ROT), ("two", 27, s_twoarrows, C_TWO), ("ex", 22, s_examples, C_EX),
    ("quiz", 14, s_quiz, C_QUIZ), ("kon", 32, s_konspekt, C_KON), ("end", 6, s_end, C_END),
]


import json
from narration import NARR
VOICE = os.environ.get("VOICE", "uz-UZ-SardorNeural")
GAP = 0.5


def tts_all():
    os.makedirs(f"{OUT}/audio", exist_ok=True)
    res = {}
    for name, dur, fn, caps in SCENES:
        assert len(NARR[name]) == len(caps), name
        ds = []
        for i, text in enumerate(NARR[name]):
            mp3 = f"{OUT}/audio/{name}_{i}.mp3"; wav = mp3[:-4] + ".wav"
            if not os.path.exists(wav):
                for _ in range(4):
                    r = subprocess.run(["edge-tts", "--proxy", os.environ["HTTPS_PROXY"], "--voice", VOICE,
                                        "--rate=-8%", "--text", text, "--write-media", mp3])
                    if r.returncode == 0 and os.path.getsize(mp3) > 0:
                        break
                subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", mp3, "-ar", "44100", "-ac", "1", wav],
                               check=True)
            out = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", wav],
                                 capture_output=True, text=True).stdout
            ds.append(float(out))
        res[name] = ds
    return res


def warp(idx, ds):
    name, dur, fn, caps = SCENES[idx]
    a = [c[0] for c in caps]
    n = [0.0]
    for i in range(1, len(a)):
        n.append(max(n[i - 1] + 0.25 + ds[i - 1] + GAP, a[i] + (n[i - 1] - a[i - 1])))
    total = n[-1] + max(dur - a[-1], 0.25 + ds[-1] + 1.0)
    return a, n, total


def render(args, only_frame=None):
    global fig
    idx, ds = args
    name, dur, fn, caps = SCENES[idx]
    a, n, total = warp(idx, ds)
    fig = plt.figure(figsize=(W / 100, H / 100), dpi=100, facecolor=BG)
    vpath = f"{OUT}/v_{idx:02d}_{name}.mp4"
    path = f"{OUT}/scene_{idx:02d}_{name}.mp4"
    nfr = int(round(total * FPS))
    proc = None
    if only_frame is None:
        proc = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgba",
                                 "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset",
                                 "medium", "-crf", "22", "-pix_fmt", "yuv420p", vpath], stdin=subprocess.PIPE)
    frames = range(nfr) if only_frame is None else [int(only_frame * FPS)]
    for f in frames:
        T = f / FPS
        k_i = max(i for i in range(len(n)) if T >= n[i])
        if k_i + 1 < len(a):
            t = a[k_i] + (T - n[k_i]) * (a[k_i + 1] - a[k_i]) / (n[k_i + 1] - n[k_i])
        else:
            t = a[k_i] + (T - n[k_i])
        fig.clf(); fig.set_facecolor(BG)
        fn(t)
        caption(caps, T, k_i, n[k_i] if k_i else 0.0)
        k = min(fade(T, 0, 0.4), clip((total - T) / 0.4))
        if k < 1:
            fig.add_artist(Rectangle((0, 0), 1, 1, transform=fig.transFigure, color=BG, alpha=1 - k, zorder=100))
        fig.canvas.draw()
        if proc:
            proc.stdin.write(bytes(fig.canvas.buffer_rgba()))
        else:
            fig.savefig(f"{OUT}/preview_{idx:02d}_{name}.png", facecolor=BG)
    plt.close(fig)
    if not proc:
        return None
    proc.stdin.close(); proc.wait()
    # audio track
    import wave
    sr = 44100
    buf = np.zeros(int(nfr / FPS * sr) + 1, dtype=np.float32)
    for i in range(len(caps)):
        with wave.open(f"{OUT}/audio/{name}_{i}.wav") as w:
            x = np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16).astype(np.float32)
        st = int((n[i] + 0.25) * sr)
        e = min(len(buf), st + len(x))
        buf[st:e] += x[: e - st]
    apath = f"{OUT}/a_{idx:02d}_{name}.wav"
    with wave.open(apath, "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr)
        w.writeframes(np.clip(buf, -32767, 32767).astype(np.int16).tobytes())
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", vpath, "-i", apath, "-c:v", "copy", "-c:a", "aac",
                    "-b:a", "96k", "-ar", "44100", "-shortest", path], check=True)
    return path


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    mode = sys.argv[2] if len(sys.argv) > 2 else "all"
    if mode == "preview":
        tt = float(sys.argv[3]) if len(sys.argv) > 3 else None
        ds = tts_all()
        for i, sc in enumerate(SCENES):
            render((i, ds[sc[0]]), only_frame=tt if tt is not None else sc[1] * 0.85)
    else:
        ds = tts_all()
        with Pool(4) as p:
            paths = p.map(render, [(i, ds[sc[0]]) for i, sc in enumerate(SCENES)])
        with open(f"{OUT}/list.txt", "w") as fh:
            for pth in paths:
                fh.write(f"file '{os.path.abspath(pth)}'\n")
        print("total", sum(warp(i, ds[sc[0]])[2] for i, sc in enumerate(SCENES)), "s")
