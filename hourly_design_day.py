"""Hourly design-day analysis: June 21 diurnal heat + solar curves.

Fetches NASA POWER hourly data for 2025-06-21 (the most recent complete
summer-solstice design day) at the Al Safa 2 Park site and plots the diurnal
temperature and irradiance profiles as two stacked panels sharing the hour
axis (no dual-axis chart).

Output: assets/design_day_hourly.png, data/power_hourly_jun21.json
"""
import json
import os
import urllib.request

LAT, LON = 25.163543, 55.230825
HERE = os.path.dirname(os.path.abspath(__file__))
CACHE = os.path.join(HERE, "data", "power_hourly_jun21.json")
ASSETS = os.path.join(HERE, "assets")

URL = ("https://power.larc.nasa.gov/api/temporal/hourly/point"
       "?parameters=T2M,ALLSKY_SFC_SW_DWN&community=RE"
       f"&longitude={LON}&latitude={LAT}"
       "&start=20250621&end=20250621&format=JSON&time-standard=LST")

SURFACE, INK, INK2, MUTED = "#fcfcfb", "#0b0b0b", "#52514e", "#898781"
GRID, BLUE, RED = "#e1e0d9", "#2a78d6", "#e34948"


def fetch(retries=2):
    if os.path.exists(CACHE):
        with open(CACHE) as f:
            return json.load(f)
    last = None
    for attempt in range(retries + 1):
        try:
            with urllib.request.urlopen(URL, timeout=90) as r:
                data = json.loads(r.read().decode())
            with open(CACHE, "w") as f:
                json.dump(data, f, indent=1)
            return data
        except Exception as e:  # noqa: BLE001
            last = e
            print(f"POWER hourly attempt {attempt + 1} failed: {e}")
    raise RuntimeError(f"POWER hourly unavailable after retries: {last}")


def style(ax):
    ax.set_facecolor(SURFACE)
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    ax.tick_params(colors=MUTED, labelsize=9)
    ax.grid(axis="y", color=GRID, linewidth=0.8)
    ax.set_axisbelow(True)


def main():
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    data = fetch()
    p = data["properties"]["parameter"]
    keys = sorted(p["T2M"].keys())  # YYYYMMDDHH, local solar time
    hours = [int(k[-2:]) for k in keys]
    t2m = [p["T2M"][k] for k in keys]
    ghi = [p["ALLSKY_SFC_SW_DWN"][k] for k in keys]

    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(8, 6.4), sharex=True,
                                   facecolor=SURFACE)
    style(ax1)
    ax1.plot(hours, t2m, color=RED, linewidth=2, marker="o", markersize=4)
    ax1.axhline(35, color=INK, linewidth=1.1, linestyle=(0, (5, 3)))
    ax1.text(23.4, 35.3, "35 C threshold", ha="right", fontsize=8, color=INK2)
    hot = [h for h, t in zip(hours, t2m) if t > 35]
    if hot:
        ax1.axvspan(min(hot) - 0.5, max(hot) + 0.5, color=RED, alpha=0.08)
    peak_i = max(range(len(t2m)), key=lambda i: t2m[i])
    ax1.annotate(f"{t2m[peak_i]:.1f} C", (hours[peak_i], t2m[peak_i]),
                 textcoords="offset points", xytext=(0, 8), ha="center",
                 fontsize=9, color=INK2)
    ax1.set_ylabel("T2M, C", color=INK2, fontsize=10)
    ax1.set_title("Design day Jun 21 (2025): diurnal heat and solar, "
                  "local solar time", color=INK, fontsize=11, loc="left")

    style(ax2)
    ax2.plot(hours, ghi, color=BLUE, linewidth=2, marker="o", markersize=4)
    ax2.fill_between(hours, ghi, color=BLUE, alpha=0.15)
    ax2.set_ylabel("GHI, W/m$^2$", color=INK2, fontsize=10)
    ax2.set_xlabel("hour (LST)", color=INK2, fontsize=10)
    ax2.set_xticks(range(0, 24, 3))

    fig.text(0.99, 0.01, "NASA POWER hourly (MERRA-2)", ha="right",
             fontsize=7.5, color=MUTED)
    fig.tight_layout()
    fig.savefig(os.path.join(ASSETS, "design_day_hourly.png"), dpi=160,
                facecolor=SURFACE)
    plt.close(fig)

    if hot:
        print(f"[design-day] T2M > 35 C from {min(hot)}:00 to {max(hot)}:00 "
              f"LST, peak {max(t2m):.1f} C at {hours[peak_i]}:00; "
              f"peak GHI {max(ghi):.0f} W/m2")
    else:
        print(f"[design-day] peak {max(t2m):.1f} C; peak GHI {max(ghi):.0f}")


if __name__ == "__main__":
    main()
