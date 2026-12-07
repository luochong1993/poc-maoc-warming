"""Shared V3 figure style: Arial 7 pt, 180 mm width, Equal Earth, colour-blind-safe palettes, png/pdf/svg.
Writes only under figures_v3/.
"""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import json
from pathlib import Path
import cartopy.crs as ccrs
import cartopy.feature as cfeature

R = Path("/workspace/topic2_POC_MAOC/revision_2026-11-25")
FIG = R / "figures_v3"
plt.rcParams.update({
    "font.family": "Arial",
    "font.size": 7,
    "axes.titlesize": 7,
    "axes.labelsize": 7,
    "xtick.labelsize": 6.5,
    "ytick.labelsize": 6.5,
    "legend.fontsize": 6.5,
    "axes.linewidth": 0.5,
    "xtick.major.width": 0.5,
    "ytick.major.width": 0.5,
    "xtick.major.size": 2,
    "ytick.major.size": 2,
    "lines.linewidth": 0.9,
    "pdf.fonttype": 42,
    "svg.fonttype": "none",
    "savefig.dpi": 450,
    "axes.spines.top": False,
    "axes.spines.right": False,
})
MM = 1 / 25.4
W = 180 * MM
OI = {
    "black": "#000000",
    "orange": "#E69F00",
    "sky": "#56B4E9",
    "green": "#009E73",
    "yellow": "#F0E442",
    "blue": "#0072B2",
    "verm": "#D55E00",
    "purple": "#CC79A7",
    "grey": "#999999",
}
C_POC = OI["verm"]
C_MAOC = OI["blue"]
C_HM = OI["green"]
C_LM = OI["orange"]
PROJ = ccrs.EqualEarth()
PC = ccrs.PlateCarree()


def grid(values, gidx):
    a = np.full(360 * 720, np.nan)
    a[np.asarray(gidx, int)] = values
    return a.reshape(360, 720)


LON = np.linspace(-180, 180, 721)
LAT = np.linspace(90, -90, 361)


def mapax(fig, pos):
    ax = fig.add_axes(pos, projection=PROJ)
    ax.set_global()
    ax.set_extent([-180, 180, -60, 90], crs=PC)
    ax.add_feature(cfeature.LAND.with_scale("110m"), facecolor="#e6e6e6", edgecolor="none", zorder=0)
    ax.add_feature(cfeature.COASTLINE.with_scale("110m"), linewidth=0.25, edgecolor="#555555", zorder=3)
    ax.spines["geo"].set_linewidth(0.4)
    return ax


def pmesh(ax, arr, **kw):
    return ax.pcolormesh(LON, LAT, arr, transform=PC, shading="flat", rasterized=True, **kw)


def stipple(ax, mask, step=4):
    ii, jj = np.where(mask[::step, ::step])
    lon = -180 + (jj * step + 0.5) * 0.5
    lat = 90 - (ii * step + 0.5) * 0.5
    ax.scatter(lon, lat, s=0.15, c="k", marker=".", linewidths=0, transform=PC, zorder=4)


def letter(ax, s, x=-0.02, y=1.02):
    ax.text(x, y, s, transform=ax.transAxes, fontweight="bold", fontsize=8, va="bottom", ha="right")


def save(fig, name, sub="main"):
    d = FIG / sub
    d.mkdir(parents=True, exist_ok=True)
    for ext in ["png", "pdf", "svg"]:
        fig.savefig(d / f"{name}.{ext}", dpi=450 if ext == "png" else None)
    plt.close(fig)
    return str(d / f"{name}.png")


def J(p):
    return json.loads((R / p).read_text())


def sym_norm(arrays, q=98):
    """Symmetric TwoSlopeNorm from the q-th percentile of |values|."""
    import matplotlib.colors as mcolors
    vals = np.concatenate([np.asarray(a, float).ravel() for a in arrays])
    vals = vals[np.isfinite(vals)]
    v = float(np.nanpercentile(np.abs(vals), q))
    v = max(v, 1e-6)
    # nice number
    exp = 10 ** np.floor(np.log10(v))
    v = np.ceil(v / exp * 4) / 4 * exp
    return mcolors.TwoSlopeNorm(vmin=-v, vcenter=0, vmax=v), v
