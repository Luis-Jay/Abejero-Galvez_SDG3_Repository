"""Final polished charts for the SDG 3 paper (Philippines vs. Indonesia, Thailand, Malaysia).
Usage: python3 make_charts.py <wide_csv> <out_dir>
Design: focus encoding. Philippines = orange; neighbors = gray, told apart by direct labels + line style / marker shape.
"""
import sys, os
import pandas as pd, numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap

src, out = sys.argv[1], sys.argv[2]
os.makedirs(out, exist_ok=True)
df = pd.read_csv(src)

PH = "#f47230"; GRAY = "#7a7a7a"; INK = "#191919"; INK2 = "#666666"; GRID = "#e7e7e7"; AXIS = "#c2c2c2"
STYLE = {  # color, linestyle, marker, linewidth
    "Philippines": (PH, "-", "o", 2.0),
    "Indonesia": (GRAY, "-", "^", 1.1),
    "Thailand": (GRAY, (0, (4, 2)), "s", 1.1),
    "Malaysia": (GRAY, (0, (1, 1.6)), "D", 1.1),
}
ORDER = ["Indonesia", "Thailand", "Malaysia", "Philippines"]  # PH drawn last (on top)
plt.rcParams.update({
    "font.family": "DejaVu Sans", "font.size": 7, "axes.edgecolor": AXIS, "axes.labelcolor": INK2,
    "xtick.color": INK2, "ytick.color": INK2, "axes.titlesize": 7.6, "axes.titleweight": "bold",
    "axes.titlecolor": INK, "axes.titlelocation": "left", "axes.spines.top": False, "axes.spines.right": False,
    "axes.grid": True, "grid.color": GRID, "grid.linewidth": 0.5, "axes.axisbelow": True,
    "xtick.major.size": 2, "ytick.major.size": 0, "savefig.dpi": 300, "legend.frameon": False,
})
W, H = 3.4, 2.35

def source(fig, text, y=-0.24):
    ax = fig.axes[0]
    ax.annotate(text, xy=(0, y), xycoords="axes fraction", fontsize=5.6, color=INK2, ha="left", va="top", annotation_clip=False)

def save(fig, name):
    fig.savefig(os.path.join(out, name), bbox_inches="tight", pad_inches=0.04, facecolor="white")
    plt.close(fig)

def line_label(ax, x, y, text, color, dy=0, weight="normal"):
    ax.annotate(text, (x, y), xytext=(4, dy), textcoords="offset points", fontsize=6.4, color=INK if color == PH else INK2,
                va="center", ha="left", fontweight=weight)

# ---------- Fig 5: Under-5 mortality trend with SDG target ----------
fig, ax = plt.subplots(figsize=(W, H))
col = "Under5_Mortality_per1000"
for c in ORDER:
    d = df[df.Country == c].sort_values("Year"); clr, ls, mk, lw = STYLE[c]
    ax.plot(d.Year, d[col], color=clr, ls=ls, lw=lw, zorder=3 if c == "Philippines" else 2)
ax.axhline(25, color=INK2, lw=0.8, ls=(0, (2, 2)), zorder=1)
ax.text(2001, 128, "Flat dashed line = SDG 3.2\ntarget (25 per 1,000 by 2030)", fontsize=6, color=INK2, va="top")
last = df[df.Year == 2024].set_index("Country")[col]
offs = {"Philippines": 4, "Indonesia": 4.5, "Thailand": 0.5, "Malaysia": -6}
for c in ORDER:
    line_label(ax, 2024, last[c], f"{c} {last[c]:.1f}", STYLE[c][0], dy=offs[c], weight="bold" if c == "Philippines" else "normal")
ax.annotate("Indonesia passes\nthe Philippines (2014)", xy=(2014, 27.6), xytext=(1996, 70), fontsize=6, color=INK,
            arrowprops=dict(arrowstyle="-", color=INK2, lw=0.6))
ax.set_xlim(1976, 2024); ax.set_ylim(0, 145); ax.set_ylabel("Deaths per 1,000 live births")
ax.set_title("Under-5 mortality, 1976–2024: the Philippines' decline has slowed")
source(fig, "Source: World Bank WDI (SH.DYN.MORT; UN IGME estimates).", y=-0.14)
fig.subplots_adjust(right=0.78)
save(fig, "fig5_under5_trend.png")

# ---------- Fig 6: TB incidence 2000-2024 ----------
fig, ax = plt.subplots(figsize=(W, H))
col = "TB_Incidence_per100k"
ax.axvspan(2019, 2024, color="#f3f3f3", zorder=0)
ax.text(2019.3, 690, "Post-2019", fontsize=5.8, color=INK2, va="top")
for c in ORDER:
    d = df[(df.Country == c) & df[col].notna()].sort_values("Year"); clr, ls, mk, lw = STYLE[c]
    ax.plot(d.Year, d[col], color=clr, ls=ls, lw=lw, zorder=3 if c == "Philippines" else 2)
last = df[df.Year == 2024].set_index("Country")[col]
offs = {"Philippines": 0, "Indonesia": 0, "Thailand": 4, "Malaysia": -4}
for c in ORDER:
    line_label(ax, 2024, last[c], f"{c} {last[c]:.0f}", STYLE[c][0], dy=offs[c], weight="bold" if c == "Philippines" else "normal")
ax.scatter([2007], [520], s=14, color=PH, zorder=4, edgecolor="white", linewidth=0.8)
ax.annotate("Low point: 520 (2007)", (2007, 520), xytext=(2002.5, 445), fontsize=6, color=INK,
            arrowprops=dict(arrowstyle="-", color=INK2, lw=0.6))
ax.set_xlim(2000, 2024); ax.set_ylim(0, 700); ax.set_ylabel("New TB cases per 100,000 people")
ax.set_title("TB incidence, 2000–2024: the Philippines is rising again")
source(fig, "Source: World Bank WDI (SH.TBS.INCD; WHO estimates).", y=-0.14)
fig.subplots_adjust(right=0.78)
save(fig, "fig6_tb_trend.png")

# ---------- Fig 7: Scatter health spending vs under-5 (2000-2023) ----------
fig, ax = plt.subplots(figsize=(W, H))
w = df[(df.Year >= 2000) & (df.Year <= 2023)]
for c in ORDER:
    d = w[w.Country == c]; clr, ls, mk, lw = STYLE[c]
    ax.scatter(d.Health_Expenditure_PctGDP, d.Under5_Mortality_per1000, s=16 if c == "Philippines" else 13, marker=mk,
               facecolor=clr if c == "Philippines" else "white", edgecolor=clr if c != "Philippines" else "white",
               linewidth=0.8, label=c, zorder=3 if c == "Philippines" else 2)
r = w.Health_Expenditure_PctGDP.corr(w.Under5_Mortality_per1000)
ax.text(0.98, 0.97, f"All countries pooled: r = {r:.2f}", transform=ax.transAxes, ha="right", va="top", fontsize=6.2, color=INK)
ax.annotate("Philippines 2005–2023:\nhighest spending, yet\nstill ~27–33 deaths", xy=(4.6, 29.2), xytext=(4.55, 38), fontsize=6, color=INK,
            arrowprops=dict(arrowstyle="-", color=INK2, lw=0.6))
ax.set_xlabel("Current health expenditure (% of GDP)"); ax.set_ylabel("Under-5 deaths per 1,000")
ax.set_ylim(0, 56); ax.set_xlim(1.6, 6.3)
ax.legend(loc="upper center", fontsize=6, handletextpad=0.2, ncol=4, columnspacing=0.9, bbox_to_anchor=(0.5, -0.17))
ax.set_title("Health spending vs. under-5 mortality, 2000–2023")
source(fig, "Source: World Bank WDI (SH.XPD.CHEX.GD.ZS, SH.DYN.MORT). n = 96 country-years.", y=-0.30)
save(fig, "fig7_spending_scatter.png")

# ---------- Fig 8: Out-of-pocket share 2023 (secondary WDI indicator) ----------
oop = pd.Series({"Philippines": 44.36, "Malaysia": 37.09, "Indonesia": 31.08, "Thailand": 9.93}).sort_values()
fig, ax = plt.subplots(figsize=(W, 1.8))
colors = [PH if c == "Philippines" else "#a8a8a8" for c in oop.index]
ax.barh(oop.index, oop.values, color=colors, height=0.62, zorder=2)
for i, (c, val) in enumerate(oop.items()):
    ax.text(val + 0.8, i, f"{val:.1f}%", va="center", fontsize=6.4, color=INK, fontweight="bold" if c == "Philippines" else "normal")
ax.axvline(17.33, color=INK2, lw=0.8, ls=(0, (2, 2)), zorder=3)
ax.text(17.8, 3.62, "World average: 17.3%", fontsize=6, color=INK2, va="center"); ax.set_ylim(-0.5, 3.9)
ax.set_xlim(0, 52); ax.grid(axis="y", visible=False); ax.set_xlabel("Share of current health expenditure paid out of pocket (%)")
ax.tick_params(axis="y", colors=INK)
ax.set_title("Out-of-pocket share of health spending, 2023")
source(fig, "Source: World Bank WDI (SH.XPD.OOPC.CH.ZS; WHO Global Health Expenditure Database).", y=-0.33)
save(fig, "fig8_out_of_pocket.png")

# ---------- Fig 9: Annual rate of reduction of under-5 mortality by period ----------
def arr(c, y0, y1):
    a = df[(df.Country == c) & (df.Year == y0)].Under5_Mortality_per1000.iloc[0]
    b = df[(df.Country == c) & (df.Year == y1)].Under5_Mortality_per1000.iloc[0]
    return (1 - (b / a) ** (1 / (y1 - y0))) * 100
periods = [(1976, 2000), (2000, 2014), (2014, 2024)]
pc = ["#b6d5f8", "#519ced", "#1757ac"]  # sequential blue: earlier -> later
countries = ["Philippines", "Indonesia", "Thailand", "Malaysia"]
fig, ax = plt.subplots(figsize=(W, 2.2))
bh = 0.24
for j, (p, clr) in enumerate(zip(periods, pc)):
    vals = [arr(c, *p) for c in countries]
    ys = np.arange(len(countries)) + (j - 1) * (bh + 0.03)
    ax.barh(ys, vals, height=bh, color=clr, label=f"{p[0]}–{p[1]}", zorder=2)
    for y, val in zip(ys, vals):
        ax.text(val + 0.08 if val >= 0 else 0.08, y, f"{val:.1f}", va="center", fontsize=5.6, color=INK)
ax.axvline(0, color=AXIS, lw=0.8)
ax.set_yticks(range(len(countries))); ax.set_yticklabels(countries); ax.invert_yaxis()
ax.get_yticklabels()[0].set_fontweight("bold")
ax.tick_params(axis="y", colors=INK); ax.grid(axis="y", visible=False)
ax.set_xlim(-0.6, 6.4); ax.set_xlabel("Average yearly reduction in under-5 mortality (%)")
ax.legend(loc="upper center", fontsize=5.8, ncol=3, handlelength=1, bbox_to_anchor=(0.5, -0.2), columnspacing=1.0)
ax.set_title("How fast child mortality fell, by period")
source(fig, "Computed from WDI SH.DYN.MORT: yearly reduction = 1 − (end/start)^(1/years).", y=-0.34)
save(fig, "fig9_rate_of_reduction.png")

# ---------- Fig 10: Correlation heatmap 2000-2023 (complete window) ----------
labels = {"Under5_Mortality_per1000": "Under-5 mort.", "Infant_Mortality_per1000": "Infant mort.",
          "Maternal_Mortality_per100k": "Maternal mort.", "TB_Incidence_per100k": "TB incidence",
          "Life_Expectancy_Years": "Life expectancy", "Measles_Immunization_Pct": "Measles immun.",
          "Health_Expenditure_PctGDP": "Health spending"}
cols = list(labels)
cm = w[cols].corr().values
cmap = LinearSegmentedColormap.from_list("div", ["#1757ac", "#84b9f3", "#efefef", "#f3a1a1", "#c0282a"])
fig, ax = plt.subplots(figsize=(W, 2.9))
mask = np.triu(np.ones_like(cm, dtype=bool), k=1)
shown = np.where(mask, np.nan, cm)
ax.imshow(shown, cmap=cmap, vmin=-1, vmax=1)
for i in range(len(cols)):
    for j in range(len(cols)):
        if not mask[i, j]:
            val = cm[i, j]
            ax.text(j, i, f"{val:.2f}", ha="center", va="center", fontsize=5.6, color="white" if abs(val) >= 0.75 else INK)
ax.set_xticks(range(len(cols))); ax.set_xticklabels([labels[c] for c in cols], rotation=40, ha="right")
ax.set_yticks(range(len(cols))); ax.set_yticklabels([labels[c] for c in cols])
ax.grid(False)
for s in ax.spines.values(): s.set_visible(False)
ax.set_title("Correlations between indicators, 2000–2023")
sm = plt.cm.ScalarMappable(cmap=cmap, norm=plt.Normalize(-1, 1)); sm.set_array([])
cb = fig.colorbar(sm, ax=ax, fraction=0.04, pad=0.02, ticks=[-1, 0, 1]); cb.ax.tick_params(labelsize=5.6); cb.outline.set_visible(False)
cb.set_label("Pearson r  (blue = negative, red = positive)", fontsize=5.6, color=INK2)
source(fig, "Pearson r, complete 2000–2023 window (96 country-years, no missing values). Source: WDI.", y=-0.36)
save(fig, "fig10_correlation_heatmap.png")
print("done")
