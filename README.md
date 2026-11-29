# LA Peak Shaking History

**https://laquakes.cadenkraft.com**

For any spot in the Los Angeles area, this site estimates how hard the ground has shaken in every
recorded earthquake since 1800. It shows the strongest single jolt (peak ground acceleration, in g),
the largest shaking "impulse" (cumulative absolute velocity, which also accounts for how long the
shaking lasted), when each happened, and whether the spot has been shaken harder than it was today.

Everything is a model estimate, not a recording. This document explains how the numbers are made,
what is simplified, how the code was checked, and where every method and dataset comes from.

---

## 1. The question being answered

A magnitude only describes the earthquake at its source. What a building feels depends on how far
it is from the fault rupture, the type of faulting, and the ground under it. A distant M7.9 can
shake a site less than a nearby M6.0, but for much longer.

So for every earthquake in the catalog and every point on the map, the site predicts the shaking
that point would have experienced, then keeps:

- **Peak g:** the largest predicted peak ground acceleration (PGA). This is closest to the
  peak *force* on a stiff structure (F = m·a).
- **Impulse:** the largest predicted cumulative absolute velocity, CAV = ∫|a(t)| dt, in g·s. It is
  acceleration integrated over the whole record, i.e. the impulse per unit mass the ground
  delivers, so long shaking from a big, distant rupture can build it up even when the peak is
  modest.

Each of these is kept as a *record*: the maximum over all earthquakes in the selected time range,
along with which earthquake set it.

## 2. Earthquake catalog

- Source: USGS Comprehensive Catalog (ComCat), via the FDSN event web service.
- Selection: magnitude ≥ 4.0, within 400 km of downtown LA (34.05 N, 118.25 W), 1800 to present.
  Only events of type `earthquake` are kept; explosions, nuclear tests (Nevada Test Site), quarry
  blasts, mine collapses and sonic booms are removed. That leaves about 3,600 earthquakes.
- Magnitudes are used as listed. Most large events are moment magnitude (Mw); smaller and older
  ones may be local (ML), body-wave (mb) or other scales, which are treated as approximately Mw.
- Before 1932 there were no seismographs in Southern California. Pre-1932 locations and magnitudes
  were reconstructed from damage and felt reports and can be off by tens of kilometres; the site
  labels them as historical estimates.
- For the "today vs history" comparison, the last 30 days are also loaded down to M2.5, because a
  small nearby quake can matter at a single site. These recent events are not mixed into the
  long-term catalog statistics.

The page loads a saved copy of the catalog and, when it can, tops it up live from the USGS API on
every visit. A GitHub Actions job refreshes the saved copy weekly (`scripts/update_data.py`).

## 3. Ground-motion models

### 3.1 Peak ground acceleration and velocity: BSSA14

Boore, Stewart, Seyhan and Atkinson (2014), one of the NGA-West2 models built from a global
database of shallow crustal earthquakes, with California well represented. For each earthquake and
site:

```
ln Y = F_E(M, mechanism) + F_P(R_JB, M) + F_S(Vs30, PGA_rock)
```

- **F_E, magnitude scaling:** a hinged quadratic in M with a hinge magnitude M_h (5.5 for PGA,
  6.2 for PGV) and a style-of-faulting coefficient (unspecified, strike-slip, normal, reverse).
- **F_P, path:** `[c1 + c2 (M − 4.5)] ln(R/1) + c3 (R − 1)`, with `R = √(R_JB² + h²)` and the
  Joyner–Boore distance R_JB (Section 4). The global/California anelastic term (Δc3 = 0) is used.
- **F_S, site:** a linear Vs30 term `c ln(min(Vs30, Vc)/760)` plus a nonlinear term
  `f2 ln((PGA_r + 0.1)/0.1)`, where PGA_r is the predicted PGA on reference rock (Vs30 = 760 m/s)
  and f2 decreases for softer soils. Soft soil amplifies weak shaking but stops amplifying, or
  de-amplifies, strong shaking.
- The basin-depth term is not used (no basin model), so `F_S` has no δz1 term.

Output: PGA in g and PGV in cm/s, as medians.

### 3.2 Shaking impulse: CB19 CAV

Campbell and Bozorgnia (2019) extended their NGA-West2 model (CB14) to Arias intensity and CAV.
The model has the CB14 form:

```
ln CAV = f_mag + f_dis + f_flt + f_hng + f_site + f_sed + f_hyp + f_dip + f_atn
```

- **f_mag:** piecewise-linear magnitude scaling with breaks at M 4.5, 5.5 and 6.5.
- **f_dis:** `(c5 + c6 M) ln √(R_rup² + c7²)`, using rupture distance R_rup.
- **f_flt:** reverse and normal faulting terms, tapered in from M 4.5 to 5.5.
- **f_site:** linear Vs30 scaling above k1 = 400 m/s, and below it a nonlinear term driven by
  A1100, the predicted PGA on Vs30 = 1100 m/s rock, which is computed with the CB14 PGA
  coefficients.
- **f_sed, basin:** uses Z2.5 estimated from Vs30 with the CB14 California relation,
  `Z2.5 = exp(7.089 − 1.144 ln Vs30)` km.
- **f_hyp, hypocentral depth:** applied for depths 7 to 20 km.
- **f_dip:** only matters below M 5.5.
- **f_atn:** extra anelastic attenuation beyond 80 km.
- **f_hng, hanging wall:** set to zero. See the limitations section.

Inputs the catalog does not give directly are estimated:

| Input | How it's set |
|---|---|
| Depth to top of rupture, Z_tor | Modelled ruptures: from the rupture model. Others: the Chiou and Youngs (2014) magnitude relation, capped at the catalog depth. |
| Rupture distance, R_rup | `√(R_JB² + Z_tor²)` |
| Hypocentral depth | Catalog depth (capped at 25 km); if missing, `max(Z_tor + 3, 8)` km |
| Dip | 90° strike-slip, 45° reverse, or the modelled value (Northridge 40°, San Fernando 45°, Kern County 60°) |

**A unit correction.** The OpenQuake implementation documents CAV as g·s, but its output is only
physically consistent as m/s. With PGA ≈ 0.22 g and about 10 s of strong shaking, a value of
5.8 g·s would need an average |acceleration| above the peak. Read as m/s, the implied mean
|acceleration| matches the RMS acceleration implied by the same model's Arias intensity (for
example 0.061 g vs 0.057 g at M6.7, 10 km). So the site divides the model output by
g = 9.80665 m/s² and reports g·s. Typical results: about 0.6 g·s at 10 km from an M6.7 on rock,
and about 1 g·s in downtown LA from the 1857 M7.9 Fort Tejon earthquake.

The 0.16 g·s line on the charts is the CAV threshold the US nuclear industry uses to decide
whether shaking was potentially damaging (EPRI, 1988).

### 3.3 Shaking duration: AS16

Afshari and Stewart (2016), significant duration D5–95 (the time between 5% and 95% of the
Arias-intensity build-up). The source term is a Brune-type corner-frequency duration that grows
with magnitude; the path term grows piecewise-linearly with R_rup (breaks at 10 and 50 km); the
site term scales with Vs30 (capped at 600 m/s). Shown as "seconds of strong shaking". The
California Z1 basin adjustment is zero because no basin depth is used.

### 3.4 Intensity (MMI)

Modified Mercalli Intensity is estimated from PGA and PGV with the bilinear California relations
of Worden et al. (2012), and the two estimates are averaged. MMI is only used for the descriptive
words ("very strong shaking") and colour keys; the records themselves are in g and g·s.

## 4. Distance and rupture geometry

Large earthquakes break tens to hundreds of kilometres of fault, and distance must be measured to
the rupture, not the epicentre. Treating the 1857 Fort Tejon rupture as a point near Parkfield would
put it about 290 km from LA, when its rupture actually passed within about 55 km.

- **Modelled ruptures (11 events).** Approximate surface traces or, for dipping thrusts, the surface
  projection of the fault plane:

  | Earthquake | Rupture modelled as |
  |---|---|
  | 1857 Fort Tejon | San Andreas trace from Parkfield to Wrightwood |
  | 1812 Wrightwood | San Andreas, Mojave segment |
  | 1952 Kern County | White Wolf fault, dipping plane |
  | 1971 San Fernando | Dipping thrust plane |
  | 1994 Northridge | South-dipping blind thrust plane |
  | 1933 Long Beach | Newport–Inglewood fault, Newport to Long Beach |
  | 1992 Landers, 1999 Hector Mine, 2019 Ridgecrest (M7.1) | Surface traces |
  | 1872 Owens Valley, 2010 El Mayor–Cucapah | Surface traces |

  R_JB is the distance to the nearest segment, or zero inside a projected plane. These traces
  are hand-simplified from published rupture maps (for example Sieh, 1978 for 1857; Sieh et al.,
  1993 for Landers; Wald et al., 1996 for Northridge) and are accurate to a few kilometres,
  not survey-grade.
- **All other earthquakes** are points, with a correction for rupture size. The rupture length L
  comes from Wells and Coppersmith (1994), subsurface rupture length for all slip types:
  `log10 L = −2.44 + 0.59 M` km. Because the strike is unknown, R_JB is reduced by the average
  projection of a half-length over a random strike: `R_JB ≈ max(0, R_epi − (2/π)(L/2))`. For M5
  this is under 1 km; for M7 it is about 13 km.
- Distances use a local flat projection centred on LA (equirectangular at 34.3° N), which is
  accurate to a few percent across the region.

## 5. Ground type (Vs30)

Vs30, the average shear-wave velocity of the top 30 m, controls site amplification in all three
models.

- By default every point uses its own Vs30 from the USGS global hybrid Vs30 mosaic (Heath et al.,
  2020). In California the mosaic uses the Thompson Vs30 map, built from geology, topographic
  slope and measured sites. The site cuts out the LA window (30 arc-second cells, about 900 m) by
  reading only the needed HDF5 chunks over HTTP (`scripts/build_vs30.py`).
- You can override it with a fixed ground type (rock 760, dense soil 450, stiff soil 360, soft
  soil 250, very soft fill 190 m/s), for example from a geotechnical report.
- Ground-type words follow the NEHRP site classes: rock above 760 m/s, very dense soil or soft
  rock 360–760, stiff soil 180–360, and soft soil below 180.

## 6. Maps and records

- **Grid:** 0.02° cells (about 2 km) over 33.2–35.15° N and 116.4–119.8° W. Each cell uses its own
  Vs30. For each earthquake in the selected years, every cell within that event's cutoff radius is
  evaluated, and the cell keeps the maximum PGA and maximum CAV and which earthquake produced each.
- **Cutoff radius:** per event, the distance beyond which even very soft ground (Vs30 190) would
  see under 0.003 g and under 0.006 g·s. This skips negligible work without changing any records.
- **Record holders:** the share of land cells (masked with US Census county outlines) whose
  record each earthquake holds, counted within 5, 10 (default) or 25 km of the chosen spot, or
  across the whole map. At 2 km cells, a 5 km circle holds about 20 cells and a 10 km circle about
  80, so small radii give a coarse share. The earthquake that holds the record at the spot itself
  (from the exact point query) is marked. Selecting an earthquake recomputes its own shaking at every cell.
  Solid colour marks where it holds the record; faded colour marks where something else shook
  harder.
- **Your spot:** the point query uses the same models at the exact coordinates with that point's
  Vs30, so it can differ slightly from the 2 km map cell.
- **Has this spot been shaken harder than today?** The strongest predicted shaking from the
  window's recent quakes (M2.5+, past 1, 7 or 30 days) is compared with every catalog earthquake
  in the selected years, excluding the recent quakes themselves. It reports how many shook the
  spot harder, the most recent one that did, and the all-time record. Dates are worded relative
  to the visitor's date on the LA calendar (today, yesterday, on Tuesday, 3 weeks ago…).

## 7. How the code was checked

- **BSSA14:** the JavaScript was compared with an independent Python port of the OpenQuake
  hazard library's `boore_2014.py`, with coefficients parsed directly from its table. Across 144
  combinations of magnitude (4.5–7.9), distance (0–150 km), Vs30 (190–760) and mechanism, the
  largest relative difference was 1×10⁻¹⁵.
- **CB19 CAV and AS16:** compared the same way against ports of `campbell_bozorgnia_2014.py` and
  `afshari_stewart_2016.py` over 180 cases: largest relative differences 8×10⁻⁶ (CAV) and
  4×10⁻¹⁶ (duration).
- **Units:** CAV was cross-checked against the same model's Arias intensity (Section 3.2).
- **Sanity checks against known events:** Northridge's 1994 rupture gives about 0.5 g in
  Northridge, the 1933 quake about 0.5 g in Long Beach, and the 1857 rupture about 0.6 g in
  Palmdale. These are in line with recorded or historically reported shaking.

## 8. Limitations

- **Medians only:** a single site commonly sees half to double the median, and more in rare
  cases. Between-event and within-event variability (σ ≈ 0.6–0.7 in ln units) is not shown.
- **No basin effects:** deep sedimentary basins (LA Basin, San Fernando Valley) amplify
  long-period shaking beyond what Vs30 captures.
- **No hanging-wall or directivity effects:** sites above dipping thrusts (Northridge, San
  Fernando) and in the forward direction of a rupture can shake harder than shown.
- **Approximate rupture traces;** other large events are points with a size correction.
- **Historical events (pre-1932)** have uncertain locations and magnitudes.
- **Mixed magnitude scales** are treated as Mw.
- **Not for design:** this is not a substitute for recorded ShakeMaps or a site-specific hazard
  analysis.

## 9. Data files and scripts

| File | Contents | Built by |
|---|---|---|
| `data/events.json` | ComCat M4+ within 400 km, 1800 to present | `scripts/update_data.py` (weekly in CI) |
| `data/recent.json` | ComCat M2.5+, last 30 days | `scripts/update_data.py` |
| `data/vs30.bin` | USGS Vs30 mosaic, LA window, uint8 (Vs30 = 100 + 4·byte) | `scripts/build_vs30.py` |
| `data/faults.json` | USGS Quaternary faults, simplified (Douglas–Peucker, ~130 m) | `scripts/build_faults.py` |
| `data/places.json` | GeoNames places and ZIP code centroids for Southern California | one-off |
| `data/counties.json` | US Census county outlines (us-atlas, 1:10M) | one-off |

Services used from the browser, all free and keyless:

| Service | Used for |
|---|---|
| USGS earthquake API | Live catalog updates |
| OpenStreetMap tiles | Basemap |
| Photon (Komoot, OpenStreetMap data) | As-you-type address search |
| US Census Geocoder (via JSONP) | Exact house-number matches |
| Nominatim | One-shot address fallback |

To run locally, serve the folder (`python3 -m http.server`) and open http://localhost:8000.
Pushes to `main` deploy to GitHub Pages.

## 10. References

**Ground-motion and duration models**

- Afshari, K., and Stewart, J. P. (2016). Physically parameterized prediction equations for
  significant duration in active crustal regions. *Earthquake Spectra* 32(4), 2057–2081.
- Boore, D. M., Stewart, J. P., Seyhan, E., and Atkinson, G. M. (2014). NGA-West2 equations for
  predicting PGA, PGV, and 5% damped PSA for shallow crustal earthquakes. *Earthquake Spectra*
  30(3), 1057–1085. https://doi.org/10.1193/070113EQS184M
- Campbell, K. W., and Bozorgnia, Y. (2014). NGA-West2 ground motion model for the average
  horizontal components of PGA, PGV, and 5% damped linear acceleration response spectra.
  *Earthquake Spectra* 30(3), 1087–1115. https://doi.org/10.1193/062913EQS175M
- Campbell, K. W., and Bozorgnia, Y. (2019). Ground motion models for the horizontal components
  of Arias intensity (AI) and cumulative absolute velocity (CAV) using the NGA-West2 database.
  *Earthquake Spectra* 35(3), 1289–1310.
- Chiou, B. S.-J., and Youngs, R. R. (2014). Update of the Chiou and Youngs NGA model for the
  average horizontal component of peak ground motion and response spectra. *Earthquake Spectra*
  30(3), 1117–1153. https://doi.org/10.1193/072813EQS219M
- Worden, C. B., Gerstenberger, M. C., Rhoades, D. A., and Wald, D. J. (2012). Probabilistic
  relationships between ground-motion parameters and Modified Mercalli intensity in California.
  *Bulletin of the Seismological Society of America* 102(1), 204–221.
  https://doi.org/10.1785/0120110156

**Rupture size and geometry**

- Sieh, K. E. (1978). Slip along the San Andreas fault associated with the great 1857
  earthquake. *Bulletin of the Seismological Society of America* 68(5), 1421–1448.
- Sieh, K., et al. (1993). Near-field investigations of the Landers earthquake sequence,
  April to July 1992. *Science* 260, 171–176.
- Wald, D. J., Heaton, T. H., and Hudnut, K. W. (1996). The slip history of the 1994 Northridge,
  California, earthquake determined from strong-motion, teleseismic, GPS, and leveling data.
  *Bulletin of the Seismological Society of America* 86(1B), S49–S70.
- Wells, D. L., and Coppersmith, K. J. (1994). New empirical relationships among magnitude,
  rupture length, rupture width, rupture area, and surface displacement. *Bulletin of the
  Seismological Society of America* 84(4), 974–1002.

**Site conditions and damage thresholds**

- Electric Power Research Institute (1988). *A criterion for determining exceedance of the
  operating basis earthquake.* EPRI NP-5930.
- Heath, D. C., Wald, D. J., Worden, C. B., Thompson, E. M., and Smoczyk, G. M. (2020). A global
  hybrid VS30 map with a topographic slope–based default and regional map insets. *Earthquake
  Spectra* 36(3), 1570–1584.

**Software used as the reference implementation**

- Pagani, M., et al. (2014). OpenQuake Engine: an open hazard (and risk) software for the Global
  Earthquake Model. *Seismological Research Letters* 85(3), 692–702.
  https://doi.org/10.1785/0220130087

**Data**

- U.S. Geological Survey. Advanced National Seismic System Comprehensive Earthquake Catalog
  (ComCat). https://earthquake.usgs.gov/data/comcat/
- U.S. Geological Survey. Quaternary Fault and Fold Database of the United States.
  https://www.usgs.gov/programs/earthquake-hazards/faults
- U.S. Geological Survey. Vs30 models and data. https://earthquake.usgs.gov/data/vs30/
- OpenStreetMap contributors. Map data and tiles, ODbL. https://www.openstreetmap.org/copyright
- U.S. Census Bureau. TIGER/Line address ranges (via the Census Geocoder) and county boundaries.
- GeoNames. Place names, CC BY 4.0. https://www.geonames.org/
