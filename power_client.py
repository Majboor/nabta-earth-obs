"""NASA POWER climatology analysis for the nabta wellness park site.

Site: Al Safa 2 Park, Dubai (25.163543 N, 55.230825 E)
Data: NASA POWER climatology API (MERRA-2 reanalysis, satellite-era).

Outputs:
  assets/solar_irradiance.png  - monthly all-sky surface shortwave (kWh/m^2/day)
  assets/heat_profile.png      - Tmax/Tmin monthly band + 35 C comfort threshold
  assets/wind_rose.png         - polar plot of monthly mean wind vectors
  data/design_inputs.json      - sun position (Jun 21, 15:00 local), prevailing
                                 wind vector, hottest months -> feeds parametric.py
"""
import json
import math
import os
import urllib.request

LAT, LON = 25.163543, 55.230825
HERE = os.path.dirname(os.path.abspath(__file__))
CACHE = os.path.join(HERE, "data", "power_climatology.json")
ASSETS = os.path.join(HERE, "assets")

POWER_URL = (
    "https://power.larc.nasa.gov/api/temporal/climatology/point"
    "?parameters=ALLSKY_SFC_SW_DWN,T2M_MAX,T2M_MIN,RH2M,WS10M,WD10M"
    f"&community=RE&longitude={LON}&latitude={LAT}&format=JSON"
)

MONTHS = ["JAN", "FEB", "MAR", "APR", "MAY", "JUN",
          "JUL", "AUG", "SEP", "OCT", "NOV", "DEC"]

# palette (light surface)
SURFACE = "#fcfcfb"
INK = "#0b0b0b"
INK2 = "#52514e"
MUTED = "#898781"
GRID = "#e1e0d9"
BLUE = "#2a78d6"
RED = "#e34948"
YELLOW = "#eda100"


def fetch_power(retries=2):
    """Return POWER climatology dict, using the committed cache when present."""
    if os.path.exists(CACHE):
        with open(CACHE) as f:
            return json.load(f)
    last = None
    for attempt in range(retries + 1):
        try:
            with urllib.request.urlopen(POWER_URL, timeout=60) as r:
                data = json.loads(r.read().decode())
            os.makedirs(os.path.dirname(CACHE), exist_ok=True)
            with open(CACHE, "w") as f:
                json.dump(data, f, indent=1)
            return data
        except Exception as e:  # noqa: BLE001 - graceful degradation
            last = e
            print(f"POWER fetch attempt {attempt + 1} failed: {e}")
    raise RuntimeError(f"NASA POWER unavailable after retries: {last}")


def monthly(param, params):
    return [params[param][m] for m in MONTHS]


def style_axes(ax):
    ax.set_facecolor(SURFACE)
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    for s in ("left", "bottom"):
        ax.spines[s].set_color("#c3c2b7")
    ax.tick_params(colors=MUTED, labelsize=9)
    ax.grid(axis="y", color=GRID, linewidth=0.8)
    ax.set_axisbelow(True)


def plot_solar(params, plt):
    ghi = monthly("ALLSKY_SFC_SW_DWN", params)
    fig, ax = plt.subplots(figsize=(8, 4.5), facecolor=SURFACE)
    style_axes(ax)
    ax.bar(MONTHS, ghi, width=0.62, color=BLUE, zorder=2)
    ax.plot(MONTHS, ghi, color=INK, linewidth=2, marker="o",
            markersize=5, zorder=3)
    peak = max(range(12), key=lambda i: ghi[i])
    ax.annotate(f"{ghi[peak]:.1f}", (peak, ghi[peak]),
                textcoords="offset points", xytext=(0, 8),
                ha="center", fontsize=9, color=INK2)
    ax.set_ylabel("kWh/m$^2$/day", color=INK2, fontsize=10)
    ax.set_title("All-sky solar irradiance, monthly climatology - Al Safa 2 Park, Dubai",
                 color=INK, fontsize=11, loc="left")
    ax.text(0, 1.02, "", transform=ax.transAxes)
    fig.text(0.99, 0.01, "NASA POWER (MERRA-2)", ha="right",
             fontsize=7.5, color=MUTED)
    fig.tight_layout()
    fig.savefig(os.path.join(ASSETS, "solar_irradiance.png"), dpi=160,
                facecolor=SURFACE)
    plt.close(fig)
    ann = sum(ghi) / 12.0
    print(f"[solar] annual mean {ann:.2f} kWh/m2/day, "
          f"peak {MONTHS[peak]} {ghi[peak]:.2f}")


def plot_heat(params, plt):
    tmax = monthly("T2M_MAX", params)
    tmin = monthly("T2M_MIN", params)
    x = list(range(12))
    fig, ax = plt.subplots(figsize=(8, 4.5), facecolor=SURFACE)
    style_axes(ax)
    # shade the "extreme months" (mean daily max above the 35 C threshold)
    extreme = [i for i in x if tmax[i] > 35.0]
    for i in extreme:
        ax.axvspan(i - 0.5, i + 0.5, color=RED, alpha=0.08, zorder=1)
    ax.fill_between(x, tmin, tmax, color=RED, alpha=0.18, zorder=2,
                    label="daily min-max band")
    ax.plot(x, tmax, color=RED, linewidth=2, marker="o", markersize=4,
            zorder=3, label="T2M max")
    ax.plot(x, tmin, color=BLUE, linewidth=2, marker="o", markersize=4,
            zorder=3, label="T2M min")
    ax.axhline(35, color=INK, linewidth=1.2, linestyle=(0, (5, 3)), zorder=3)
    ax.text(11.45, 35.4, "35 C outdoor-comfort threshold", ha="right",
            fontsize=8.5, color=INK2)
    ax.set_xticks(x)
    ax.set_xticklabels(MONTHS)
    ax.set_ylabel("Air temperature, C", color=INK2, fontsize=10)
    ax.set_title("Heat profile: monthly Tmax/Tmin with extreme months shaded",
                 color=INK, fontsize=11, loc="left")
    leg = ax.legend(loc="upper left", frameon=False, fontsize=9)
    for t in leg.get_texts():
        t.set_color(INK2)
    fig.text(0.99, 0.01, "NASA POWER (MERRA-2)", ha="right",
             fontsize=7.5, color=MUTED)
    fig.tight_layout()
    fig.savefig(os.path.join(ASSETS, "heat_profile.png"), dpi=160,
                facecolor=SURFACE)
    plt.close(fig)
    names = [MONTHS[i] for i in extreme]
    print(f"[heat] months with mean Tmax > 35 C: {names}")
    return extreme


def wind_vector_mean(params):
    """Speed-weighted vector mean of the monthly 'from' directions."""
    ws = monthly("WS10M", params)
    wd = monthly("WD10M", params)
    u = sum(-s * math.sin(math.radians(d)) for s, d in zip(ws, wd)) / 12
    v = sum(-s * math.cos(math.radians(d)) for s, d in zip(ws, wd)) / 12
    speed = math.hypot(u, v)
    from_dir = (math.degrees(math.atan2(-u, -v))) % 360
    return from_dir, speed, ws, wd


def compass(deg):
    pts = ["N", "NNE", "NE", "ENE", "E", "ESE", "SE", "SSE",
           "S", "SSW", "SW", "WSW", "W", "WNW", "NW", "NNW"]
    return pts[int((deg + 11.25) // 22.5) % 16]


def plot_wind(params, plt):
    import numpy as np
    from_dir, speed, ws, wd = wind_vector_mean(params)
    fig = plt.figure(figsize=(6.4, 6.4), facecolor=SURFACE)
    ax = fig.add_subplot(111, projection="polar", facecolor=SURFACE)
    ax.set_theta_zero_location("N")
    ax.set_theta_direction(-1)
    cmap = plt.get_cmap("YlOrRd")
    order = np.argsort(ws)  # draw slow months first
    for i in order:
        th = math.radians(wd[i])
        ax.annotate("", xy=(th, ws[i]), xytext=(th, 0),
                    arrowprops=dict(arrowstyle="-|>", lw=2,
                                    color=BLUE, alpha=0.55))
        ax.text(th, ws[i] + 0.28, MONTHS[i], fontsize=7.5, color=INK2,
                ha="center", va="center")
    # prevailing (vector-mean) direction
    ax.annotate("", xy=(math.radians(from_dir), speed),
                xytext=(math.radians(from_dir), 0),
                arrowprops=dict(arrowstyle="-|>", lw=3.5, color=RED))
    ax.set_rmax(max(ws) + 0.8)
    ax.set_rlabel_position(157.5)
    ax.tick_params(colors=MUTED, labelsize=8)
    ax.grid(color=GRID, linewidth=0.8)
    ax.set_title("Monthly mean wind vectors (direction FROM, speed m/s)\n"
                 f"prevailing (vector mean): {from_dir:.0f} deg = "
                 f"{compass(from_dir)} at {speed:.1f} m/s",
                 color=INK, fontsize=10, pad=18)
    fig.text(0.99, 0.01, "NASA POWER (MERRA-2), 10 m wind", ha="right",
             fontsize=7.5, color=MUTED)
    fig.tight_layout()
    fig.savefig(os.path.join(ASSETS, "wind_rose.png"), dpi=160,
                facecolor=SURFACE)
    plt.close(fig)
    rng = f"{min(wd):.0f}-{max(wd):.0f}"
    print(f"[wind] monthly mean directions span {rng} deg; "
          f"vector-mean prevailing {from_dir:.0f} deg ({compass(from_dir)}) "
          f"at {speed:.1f} m/s")
    return from_dir, speed


def sun_position(lat, lon, doy, local_hour, utc_offset=4.0):
    """Solar azimuth/elevation via standard NOAA-style formulas."""
    decl = 23.45 * math.sin(math.radians(360.0 * (284 + doy) / 365.0))
    b = math.radians(360.0 * (doy - 81) / 364.0)
    eot = 9.87 * math.sin(2 * b) - 7.53 * math.cos(b) - 1.5 * math.sin(b)  # minutes
    lstm = 15.0 * utc_offset
    tc = 4.0 * (lon - lstm) + eot  # minutes
    solar_time = local_hour + tc / 60.0
    h = math.radians(15.0 * (solar_time - 12.0))  # hour angle
    phi, d = math.radians(lat), math.radians(decl)
    sin_el = math.sin(phi) * math.sin(d) + math.cos(phi) * math.cos(d) * math.cos(h)
    el = math.degrees(math.asin(sin_el))
    cos_az = ((math.sin(d) - sin_el * math.sin(phi))
              / (math.cos(math.asin(sin_el)) * math.cos(phi)))
    az = math.degrees(math.acos(max(-1.0, min(1.0, cos_az))))
    if h > 0:  # afternoon -> sun in the western half
        az = 360.0 - az
    return az, el


def main():
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    os.makedirs(ASSETS, exist_ok=True)
    data = fetch_power()
    params = data["properties"]["parameter"]

    plot_solar(params, plt)
    extreme = plot_heat(params, plt)
    wind_from, wind_speed = plot_wind(params, plt)

    sun_az, sun_el = sun_position(LAT, LON, doy=172, local_hour=15.0)
    print(f"[sun] Jun 21 15:00 GST: azimuth {sun_az:.1f} deg, "
          f"elevation {sun_el:.1f} deg")

    design = {
        "site": {"lat": LAT, "lon": LON, "name": "Al Safa 2 Park, Dubai"},
        "sun_jun21_15h": {"azimuth_deg": round(sun_az, 1),
                          "elevation_deg": round(sun_el, 1)},
        "prevailing_wind": {"from_deg": round(wind_from, 1),
                            "compass": compass(wind_from),
                            "speed_ms": round(wind_speed, 2)},
        "extreme_months": [MONTHS[i] for i in extreme],
        "tmax_by_month": {m: params["T2M_MAX"][m] for m in MONTHS},
    }
    with open(os.path.join(HERE, "data", "design_inputs.json"), "w") as f:
        json.dump(design, f, indent=2)
    print("[out] data/design_inputs.json written")


if __name__ == "__main__":
    main()
