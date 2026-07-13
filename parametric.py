"""Parametric concept iteration driven by real environmental data.

Reads data/design_inputs.json (produced by power_client.py from NASA POWER +
solar geometry) and scores THREE figure-eight loop orientations for the
nabta wellness park:

  variant A - major axis at  0 deg (N-S)
  variant B - major axis at 45 deg (NE-SW)
  variant C - major axis at 90 deg (E-W)

Scores (0..1):
  shade    - fraction of loop length that a sun-side canopy row can shade at
             the design moment (Jun 21, 15:00). A segment is most shadeable
             when it runs perpendicular to the solar azimuth, so we integrate
             |sin(sun_az - bearing)| along the loop.
  wind     - alignment of the open lawn corridor (the major axis) with the
             prevailing cooling wind vector: |cos(wind_from - axis)|.
  combined - equal-weight mean.

Output: assets/concept_iterations.png (three maps, winner highlighted).
"""
import json
import math
import os

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ASSETS = os.path.join(HERE, "assets")

SURFACE, INK, INK2, MUTED = "#fcfcfb", "#0b0b0b", "#52514e", "#898781"
BLUE, GREEN, RED, YELLOW = "#2a78d6", "#008300", "#e34948", "#eda100"


def lemniscate(axis_deg, a=140.0, n=720):
    """Figure-eight (lemniscate of Bernoulli) rotated so its major axis
    points at compass bearing axis_deg. Returns x (east), y (north) metres."""
    t = np.linspace(0, 2 * np.pi, n, endpoint=False)
    d = 1 + np.sin(t) ** 2
    xl = a * np.cos(t) / d          # along major axis
    yl = a * np.sin(t) * np.cos(t) / d
    # bearing -> math rotation: compass 0 = +y (north), clockwise positive
    th = math.radians(90 - axis_deg)
    x = xl * math.cos(th) - yl * math.sin(th)
    y = xl * math.sin(th) + yl * math.cos(th)
    return x, y


def loop_scores(x, y, sun_az, wind_from, axis_deg):
    dx, dy = np.diff(np.r_[x, x[0]]), np.diff(np.r_[y, y[0]])
    seg_len = np.hypot(dx, dy)
    bearing = (np.degrees(np.arctan2(dx, dy))) % 360  # compass bearing
    # canopy on the sun side shades the path best when the path is
    # perpendicular to the solar azimuth
    shade = float(np.sum(np.abs(np.sin(np.radians(sun_az - bearing)))
                         * seg_len) / seg_len.sum())
    wind = abs(math.cos(math.radians(wind_from - axis_deg)))
    return shade, wind, 0.5 * shade + 0.5 * wind


def main():
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.patches import FancyArrow, Rectangle

    with open(os.path.join(HERE, "data", "design_inputs.json")) as f:
        di = json.load(f)
    sun_az = di["sun_jun21_15h"]["azimuth_deg"]
    sun_el = di["sun_jun21_15h"]["elevation_deg"]
    wind_from = di["prevailing_wind"]["from_deg"]
    wind_c = di["prevailing_wind"]["compass"]

    variants = [("A", 0), ("B", 45), ("C", 90)]
    results = []
    for name, axis in variants:
        x, y = lemniscate(axis)
        results.append((name, axis, x, y, *loop_scores(x, y, sun_az,
                                                       wind_from, axis)))
    best = max(range(3), key=lambda i: results[i][6])

    fig, axes = plt.subplots(1, 3, figsize=(12.6, 5.0), facecolor=SURFACE)
    for i, (name, axis, x, y, s_shade, s_wind, s_all) in enumerate(results):
        ax = axes[i]
        ax.set_facecolor(SURFACE)
        ax.set_aspect("equal")
        lim = 210
        ax.set_xlim(-lim, lim)
        ax.set_ylim(-lim, lim + 55)
        ax.set_xticks([])
        ax.set_yticks([])
        win = i == best
        for s in ax.spines.values():
            s.set_color(GREEN if win else "#e1e0d9")
            s.set_linewidth(2.5 if win else 1.0)

        # open lawn corridor along the major axis
        th = math.radians(90 - axis)
        cx, cy = math.cos(th), math.sin(th)
        ax.plot([-185 * cx, 185 * cx], [-185 * cy, 185 * cy],
                color=YELLOW, linewidth=16, alpha=0.30,
                solid_capstyle="round", zorder=1)
        # the loop path
        ax.plot(np.r_[x, x[0]], np.r_[y, y[0]], color=BLUE, linewidth=2.4,
                zorder=3)

        # sun vector (arrow points the way shadows fall)
        saz = math.radians(sun_az)
        sxu, syu = -math.sin(saz), -math.cos(saz)  # from sun toward site
        ax.add_patch(FancyArrow(-sxu * 165, -syu * 165 + 20, sxu * 55,
                                syu * 55, width=3, head_width=14,
                                color=RED, zorder=4))
        ax.text(-sxu * 165, -syu * 165 + 42,
                f"sun {sun_az:.0f}deg / el {sun_el:.0f}deg",
                fontsize=7.5, color=RED, ha="center")
        # wind vector (blows FROM wind_from)
        waz = math.radians(wind_from)
        wxu, wyu = -math.sin(waz), -math.cos(waz)
        ax.add_patch(FancyArrow(-wxu * 150, -wyu * 150 - 45, wxu * 55,
                                wyu * 55, width=3, head_width=14,
                                color=INK2, zorder=4))
        ax.text(-wxu * 150, -wyu * 150 - 68, f"wind {wind_c}",
                fontsize=7.5, color=INK2, ha="center")
        # north tick
        ax.annotate("N", (lim - 28, lim + 8), fontsize=9, color=MUTED)
        ax.annotate("", (lim - 22, lim + 4), (lim - 22, lim - 26),
                    arrowprops=dict(arrowstyle="-|>", color=MUTED))

        title = f"variant {name}  -  axis {axis} deg"
        if win:
            title += "  (winner)"
        ax.set_title(title, fontsize=10.5,
                     color=GREEN if win else INK, loc="left")
        ax.text(-lim + 14, -lim + 12,
                f"shadeable path  {s_shade:.2f}\n"
                f"wind alignment  {s_wind:.2f}\n"
                f"combined        {s_all:.2f}",
                fontsize=9, family="monospace", color=INK,
                va="bottom",
                bbox=dict(boxstyle="round,pad=0.4", facecolor="#ffffff",
                          edgecolor=GREEN if win else "#e1e0d9"))
        print(f"[variant {name}] axis {axis:>2} deg  shade {s_shade:.3f}  "
              f"wind {s_wind:.3f}  combined {s_all:.3f}"
              + ("  <- winner" if win else ""))

    fig.suptitle("Concept iteration: figure-eight loop orientation scored on "
                 "real sun + wind vectors (Jun 21, 15:00)",
                 fontsize=12, color=INK, x=0.02, ha="left")
    fig.text(0.99, 0.01, "inputs: NASA POWER climatology + solar geometry",
             ha="right", fontsize=7.5, color=MUTED)
    fig.tight_layout(rect=(0, 0.02, 1, 0.95))
    fig.savefig(os.path.join(ASSETS, "concept_iterations.png"), dpi=160,
                facecolor=SURFACE, bbox_inches="tight", pad_inches=0.25)
    plt.close(fig)
    print(f"[out] winner: variant {results[best][0]} "
          f"(axis {results[best][1]} deg)")


if __name__ == "__main__":
    main()
