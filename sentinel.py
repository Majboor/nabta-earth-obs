"""Sentinel-2 L2A site analysis for the nabta wellness park.

Site: Al Safa 2 Park, Dubai (25.163543 N, 55.230825 E)
Data: Copernicus Sentinel-2 L2A via Earth Search STAC (element84) - public
      COGs on the sentinel-cogs S3 bucket. Windowed reads only (~1.2 km chip).

Outputs:
  assets/truecolor_site.png - RGB chip with site box, scale bar, scene date
  assets/ndvi_site.png      - NDVI colormap, same extent
  printed stats             - mean NDVI inside the park block vs surroundings
"""
import json
import os
import urllib.request

import numpy as np

LAT, LON = 25.163543, 55.230825
HALF = 600.0          # metres either side of the site point (chip half-width)
PARK_HALF = 180.0     # half-width of the park block box
HERE = os.path.dirname(os.path.abspath(__file__))
ASSETS = os.path.join(HERE, "assets")
STAC = "https://earth-search.aws.element84.com/v1/search"

SURFACE, INK, INK2, MUTED = "#fcfcfb", "#0b0b0b", "#52514e", "#898781"


def stac_latest(retries=2):
    body = json.dumps({
        "collections": ["sentinel-2-l2a"],
        "intersects": {"type": "Point", "coordinates": [LON, LAT]},
        "query": {"eo:cloud_cover": {"lt": 10}},
        "sortby": [{"field": "properties.datetime", "direction": "desc"}],
        "limit": 1,
    }).encode()
    last = None
    for attempt in range(retries + 1):
        try:
            req = urllib.request.Request(
                STAC, data=body, headers={"Content-Type": "application/json"})
            with urllib.request.urlopen(req, timeout=60) as r:
                feats = json.loads(r.read().decode())["features"]
            if not feats:
                raise RuntimeError("no low-cloud Sentinel-2 scenes returned")
            return feats[0]
        except Exception as e:  # noqa: BLE001
            last = e
            print(f"STAC attempt {attempt + 1} failed: {e}")
    raise RuntimeError(f"Earth Search unavailable after retries: {last}")


def read_chip(href, x, y):
    """Windowed read of a 10 m COG around projected site coords (metres)."""
    import rasterio
    from rasterio.windows import from_bounds
    with rasterio.open(href) as src:
        win = from_bounds(x - HALF, y - HALF, x + HALF, y + HALF,
                          transform=src.transform)
        return src.read(1, window=win).astype("float32")


def to_reflectance(dn, item):
    """DN -> BOA reflectance, honouring the baseline-4 radiometric offset."""
    props = item["properties"]
    offset_applied = props.get("earthsearch:boa_offset_applied", False)
    baseline = props.get("s2:processing_baseline", "99.99")
    if offset_applied or float(baseline.split(".")[0]) < 4:
        return dn / 10000.0
    return np.clip(dn - 1000.0, 0, None) / 10000.0


def add_chrome(ax, extent_m, date_str, plt):
    """Site box, scale bar and scene date on a chip axes (extent in metres)."""
    from matplotlib.patches import Rectangle
    ax.add_patch(Rectangle((-PARK_HALF, -PARK_HALF), 2 * PARK_HALF,
                           2 * PARK_HALF, fill=False, edgecolor="#ffffff",
                           linewidth=1.8, linestyle=(0, (6, 3))))
    ax.text(-PARK_HALF, PARK_HALF + 18, "site block (~360 m)",
            color="#ffffff", fontsize=8.5,
            path_effects=[plt.matplotlib.patheffects.withStroke(
                linewidth=2, foreground="#00000090")])
    # 200 m scale bar, bottom left
    x0, y0 = -extent_m + 60, -extent_m + 55
    ax.plot([x0, x0 + 200], [y0, y0], color="#ffffff", linewidth=3,
            solid_capstyle="butt")
    ax.text(x0 + 100, y0 + 16, "200 m", color="#ffffff", ha="center",
            fontsize=8.5,
            path_effects=[plt.matplotlib.patheffects.withStroke(
                linewidth=2, foreground="#00000090")])
    ax.text(extent_m - 40, -extent_m + 45, date_str, color="#ffffff",
            ha="right", fontsize=9,
            path_effects=[plt.matplotlib.patheffects.withStroke(
                linewidth=2, foreground="#00000090")])
    ax.set_xticks([])
    ax.set_yticks([])


def main():
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    import matplotlib.patheffects  # noqa: F401 - accessed via plt.matplotlib
    from rasterio.warp import transform as warp_transform

    os.makedirs(ASSETS, exist_ok=True)
    item = stac_latest()
    props = item["properties"]
    epsg = props.get("proj:epsg") or int(
        str(props.get("proj:code", "")).split(":")[-1])
    date_str = props["datetime"][:10]
    print(f"[scene] {item['id']}  {props['datetime']}  "
          f"cloud {props['eo:cloud_cover']:.1f}%  EPSG:{epsg}")

    (xs, ys) = warp_transform("EPSG:4326", f"EPSG:{epsg}", [LON], [LAT])
    x, y = xs[0], ys[0]

    bands = {}
    for name in ("red", "green", "blue", "nir"):
        bands[name] = to_reflectance(
            read_chip(item["assets"][name]["href"], x, y), item)
        print(f"[read] {name}: {bands[name].shape}, "
              f"mean {bands[name].mean():.4f}")

    ext = [-HALF, HALF, -HALF, HALF]

    # --- true colour -------------------------------------------------------
    rgb = np.dstack([bands["red"], bands["green"], bands["blue"]])
    rgb = np.clip(rgb / 0.30, 0, 1) ** (1 / 1.6)  # stretch + gamma
    fig, ax = plt.subplots(figsize=(6.4, 6.4), facecolor=SURFACE)
    ax.imshow(rgb, extent=ext, origin="upper")
    add_chrome(ax, HALF, f"Sentinel-2 L2A  {date_str}", plt)
    ax.set_title("Al Safa 2 Park site - true colour (10 m)",
                 color=INK, fontsize=11, loc="left")
    fig.text(0.99, 0.01, "Copernicus Sentinel-2 via Earth Search / AWS",
             ha="right", fontsize=7.5, color=MUTED)
    fig.tight_layout()
    fig.savefig(os.path.join(ASSETS, "truecolor_site.png"), dpi=170,
                facecolor=SURFACE)
    plt.close(fig)

    # --- NDVI ---------------------------------------------------------------
    nir, red = bands["nir"], bands["red"]
    ndvi = (nir - red) / np.clip(nir + red, 1e-6, None)
    fig, ax = plt.subplots(figsize=(7.0, 6.4), facecolor=SURFACE)
    im = ax.imshow(ndvi, extent=ext, origin="upper", cmap="YlGn",
                   vmin=-0.1, vmax=0.7)
    add_chrome(ax, HALF, f"Sentinel-2 L2A  {date_str}", plt)
    cb = fig.colorbar(im, ax=ax, fraction=0.045, pad=0.03)
    cb.set_label("NDVI", color=INK2, fontsize=9)
    cb.ax.tick_params(colors=MUTED, labelsize=8)
    cb.outline.set_visible(False)
    ax.set_title("NDVI - vegetation density around the site",
                 color=INK, fontsize=11, loc="left")
    fig.text(0.99, 0.01, "Copernicus Sentinel-2 via Earth Search / AWS",
             ha="right", fontsize=7.5, color=MUTED)
    fig.tight_layout()
    fig.savefig(os.path.join(ASSETS, "ndvi_site.png"), dpi=170,
                facecolor=SURFACE)
    plt.close(fig)

    # --- stats: park block vs surroundings ----------------------------------
    n = ndvi.shape[0]
    px = HALF * 2 / n  # metres per pixel (~10)
    c = n // 2
    k = int(PARK_HALF / px)
    park_mask = np.zeros_like(ndvi, dtype=bool)
    park_mask[c - k:c + k, c - k:c + k] = True
    park_mean = float(ndvi[park_mask].mean())
    surround_mean = float(ndvi[~park_mask].mean())
    green_frac = float((ndvi[park_mask] > 0.3).mean())
    print(f"[ndvi] park block mean {park_mean:.3f} | surrounding 600 m mean "
          f"{surround_mean:.3f} | park pixels NDVI>0.3: {green_frac:.0%}")
    with open(os.path.join(HERE, "data", "ndvi_stats.json"), "w") as f:
        json.dump({"scene": item["id"], "date": date_str,
                   "park_mean_ndvi": round(park_mean, 3),
                   "surround_mean_ndvi": round(surround_mean, 3),
                   "park_frac_ndvi_gt_0.3": round(green_frac, 3)}, f, indent=2)


if __name__ == "__main__":
    main()
