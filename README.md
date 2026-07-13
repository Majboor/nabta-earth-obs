# nabta-earth-obs

**Real-satellite-data environmental analysis for the *nabta* wellness park** — an entry
to the [Dubai AI Park Design Challenge](https://aipark.dm.gov.ae/ai-competition).

Site: **Al Safa 2 Park, Dubai** — `25.163543 N, 55.230825 E`.

Every figure below is generated from real, publicly available Earth-observation data
(no synthetic numbers): NASA POWER reanalysis climatology and a Copernicus Sentinel-2
L2A scene read directly from cloud-optimized GeoTIFFs on AWS. The pipeline closes the
loop from **satellite data → environmental metrics → parametric concept iteration**.

![True colour Sentinel-2 chip of the Al Safa 2 Park site](assets/truecolor_site.png)

*Sentinel-2 L2A true colour, 2026-07-11, 6.1 % cloud, 10 m resolution, ±600 m around
the site point. Dashed box = the ~360 m park block analysed below.*

## 1. Environmental analysis (shade / heat / solar / wind)

### Solar resource

![Monthly solar irradiance](assets/solar_irradiance.png)

**Finding:** annual mean 5.67 kWh/m²/day with a June peak of 7.35 — abundant PV
potential for shade-canopy-integrated solar, and a hard driver for daytime shading.

### Heat profile

![Monthly Tmax/Tmin with 35 C threshold](assets/heat_profile.png)

**Finding:** mean daily maxima exceed the 35 °C outdoor-comfort threshold for
**8 months (Mar–Oct)**, peaking at 44.6 °C in July — shade and evaporative cooling are
the primary design constraints, not amenities.

### Wind

![Monthly mean wind vectors](assets/wind_rose.png)

**Finding (honest read):** monthly mean 10 m wind directions span **276°–346°**
(W to NNW); the speed-weighted vector mean is **297° = WNW at 3.5 m/s**. This broadly
*supports* the entry's "NW shamal" claim — the prevailing flow is genuinely from the
NW quadrant — but the climatological mean sits **west-northwest rather than due NW**,
and summer months (May–Jul) lean closer to due west. Cooling corridors should be
tuned to ~295°–300°, not 315°.

## 2. Site observation (Sentinel-2, 10 m)

![NDVI around the site](assets/ndvi_site.png)

**Finding:** mean NDVI inside the park block is **0.130 vs 0.099** in the surrounding
600 m — the block is measurably greener than its urban context, and ~10 % of its
pixels exceed NDVI 0.3 (established tree canopy worth preserving in any redesign).

## 3. Real data → parametric concept iteration

`power_client.py` distils the analysis into `data/design_inputs.json`
(Jun 21 15:00 sun azimuth 275.9° / elevation 53.8°, prevailing wind 297° WNW,
extreme months). `parametric.py` then scores three figure-eight loop orientations on
(a) the fraction of path a sun-side canopy row can shade at the design moment and
(b) alignment of the open lawn corridor with the cooling wind vector:

![Concept iteration scores](assets/concept_iterations.png)

**Finding:** the E–W axis (**variant C**, combined 0.72) wins — its lawn corridor
aligns strongly (0.89) with the WNW cooling breeze, outweighing variant A's better
path-shading geometry (0.76 vs 0.54). A real trade-off surfaced by real data.

## Data sources

- **NASA POWER** — Prediction Of Worldwide Energy Resources, climatology API
  (MERRA-2 reanalysis). NASA Langley Research Center. https://power.larc.nasa.gov/
- **Copernicus Sentinel-2 L2A** (ESA), accessed via the
  [Earth Search STAC API](https://earth-search.aws.element84.com/v1) (Element 84) and
  the public `sentinel-cogs` bucket on AWS. Contains modified Copernicus Sentinel
  data (2026).

## Honest limitations

- NASA POWER is **~0.5° gridded reanalysis**, not on-site sensing — it characterises
  the regional climate, not park-scale microclimate (no urban-canyon or coastal-breeze
  detail at 100 m scale).
- Sentinel-2 is **10 m** — individual trees are sub-pixel; NDVI aggregates canopy,
  turf and shadow. The July scene also captures peak-stress vegetation, not the
  winter green maximum.
- **SAR is not used**: Sentinel-1 GRD on AWS is a requester-pays bucket, so
  surface-roughness / moisture analysis is noted as future work.
- The parametric scoring is a first-order geometric heuristic (single design moment,
  straight-corridor wind model), meant to demonstrate the data-to-design loop rather
  than replace CFD or full solar-envelope simulation.

## How to run

```bash
pip install -r requirements.txt
python3 power_client.py   # -> solar/heat/wind PNGs + data/design_inputs.json
python3 sentinel.py       # -> truecolor + NDVI chips (streams ~1.2 km windows)
python3 parametric.py     # -> concept_iterations.png
```

`data/power_climatology.json` is committed so the POWER plots reproduce offline;
delete it to force a fresh fetch. The `experiment/hourly-design-day` branch adds an
hourly Jun-21 design-day analysis.

## License

MIT — see [LICENSE](LICENSE).
