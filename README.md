# From one parametric module to a two-layer kinetic façade

[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.24943613.svg)](https://doi.org/10.5281/zenodo.24943613)

Code, parametric definition, models and result tables for the paper *From one parametric module to a two-layer
kinetic façade: generative design and layer-by-layer assessment of daylight and glare* (L. Sardone, in preparation).

A single Hoberman-inspired parametric module, defined in Grasshopper, generates both layers of a kinetic façade on a
south-facing office: a fixed perforated backing (1 mm outside the glazing) and a kinetic textile layer (50 mm outside
the glazing) in three states, K1–K3. Every simulated model is either exported from the definition or derived by
script from the exported models, so each layer can be removed or modified while everything else stays identical.
The scripts use this to attribute daylight, direct-sun and glare performance to each layer in four climates, to test
how the layers interact through a series of thinner backings, and to check imageless annual glare against an
image-based method.

> Please cite the article and this repository (see `CITATION.cff`).

## Contents

```
grasshopper/   parametric definition (Rhino 8 + Grasshopper, Python 3 components) that generates both layers
models/        Honeybee models (HBJSON) exported from the definition, plus the layer-isolation models
scripts/       simulation, analysis and figure scripts (Python)
runs/          run lists used in the paper (one simulation per line)
results/       result tables behind the paper's tables and figures
weather/       weather files (not included, see below)
```

## Parametric definition (`grasshopper/`)

`20261115_Hoberman_P19_Study2_PRODUCTION_WORKING_v01.ghx` is the definition used for the models of the paper.
Open it in Rhino 8 with Grasshopper and Ladybug Tools 1.10. **Disable the solver before opening** (Solution →
Disable Solver): the file is large and contains Honeybee components that may start simulations. File paths in the
panels point to a local folder and must be set to your own.

The definition contains, in order: the module and array generators (GEN-04 and GEN-05, collision-free by
construction), the fixed backing (open-state panels, exact infill between modules, perimeter completion and clipping,
groups P13A–C), projected coverage metrics (P14), the Honeybee assembly with validation (P15) and a read-only audit
of the installed geometry before export (P18). `20261012_Hoberman_Phase16_Study1_FROZEN_REFERENCE_v01.ghx` is an
earlier, frozen version kept for reference.

## Scripts

| Script | Purpose | Paper |
| --- | --- | --- |
| `make_backing_variants.py` | Thinner-backing series (inward offset of the backing polygons) and optical variants | Sections 3.2, 4.3; Table 4; Figs. 7, 12 |
| `run_annual_daylight.py` | Annual daylight (Honeybee `annual_daylight_enhanced`, direct sun computed separately) | Sections 3.3, 5.1, 5.3 |
| `annual_metrics.py` | DA300, sDA300/50 %, UDI100–3000, ASE1000/250 and imageless glare shares per view | Tables 2, 4; Figs. 8, 12 |
| `run_imageless_glare.py` | Annual imageless glare (Honeybee `imageless_annual_glare`, dcglare) at five views | Section 3.4; Table 3 |
| `run_image_glare.py` | Image-based glare on the 21st of each month (Ev with interreflections + direct-light fisheye, evalglare) | Sections 3.4, 5.2; Table 3 |
| `compare_glare_methods.py` | Image-based vs imageless DGP at the same hours, split by sun visibility | Section 5.2; Fig. 11 |
| `sun_in_view.py` | Ray tracing of the solar disc through window, backing and textile: sun seen clear or through the textile | Sections 3.4, 5.2; Figs. 9, 12 |
| `direct_sun_sampling.py` | Direct-sun noise at one hour: single run vs 32-sample mean per sensor | Section 3.3; Fig. 2 |
| `figures.py` | Figures from the result tables | Figs. 8, 9 |
| `common.py` | Paths, views, Radiance parameters, NOAA sun position, occupancy schedule | all |

## Requirements

* [Radiance](https://github.com/LBNL-ETA/Radiance/releases) 6.0.3, installed in `C:\Radiance` on Windows or set
  `RADIANCE_PATH`.
* [Ladybug Tools](https://www.ladybug.tools) 1.10 Python (`~/ladybug_tools/python`, or set `LBT_PYTHON`), which
  provides `honeybee`, `honeybee-radiance` and `lbt-recipes`. Run the simulation scripts with this Python.
* For the analysis scripts (`sun_in_view.py`, `make_backing_variants.py`, `annual_metrics.py`,
  `compare_glare_methods.py`, `figures.py`): Python 3.8+ with numpy, pandas, shapely ≥ 2 and matplotlib.

The paper's runs used Windows (Intel i9-13980HX, 24 cores), Radiance 6.0.3 and Ladybug Tools 1.10.
`make_backing_variants.py` reproduces the study's models byte for byte. A fresh annual run of the Turin GEN-05 K3 model
with the scripts of this repository gave DA 67.3, sDA 74.1, UDI 82.7 and ASE 22.2 %, against 67.2, 72.2, 82.9 and 22.2 % in
`results/`: Radiance's stochastic sampling moves DA and UDI by about 0.2 points, and one of the 54 sensors crossed the
50 % threshold of sDA.

## Weather data

Weather files are not redistributed. Download them from [climate.onebuilding.org](https://climate.onebuilding.org)
and place them in `weather/`:

* TMYx 2011–2025: Stockholm Arlanda (024600), Torino Caselle (160590), Madrid Barajas (082210), Nicosia Aglantzia
  (176070).
* `ITA_Torino.160590_IWEC.epw` (ASHRAE IWEC), for the comparison with the IWEC year.

## Reproducing the results

```
python scripts/make_backing_variants.py                                  # thinner backings and optical variants
python scripts/run_annual_daylight.py runs/annual_four_climates.txt      # ~3 min per run on 24 cores
python scripts/run_annual_daylight.py runs/annual_sensitivity.txt
python scripts/run_imageless_glare.py runs/imageless_glare_four_climates.txt
python scripts/annual_metrics.py runs/annual_four_climates.txt
python scripts/sun_in_view.py <weather.epw> <model> [<model> ...]
python scripts/run_image_glare.py runs/image_glare_turin.txt             # ~10 h on 24 cores
python scripts/compare_glare_methods.py <weather.epw> TOR_
python scripts/figures.py
```

Quick check of one case (about 3 minutes): copy one line of `runs/annual_four_climates.txt` into a new list and run
`run_annual_daylight.py` and `annual_metrics.py` on it.

## Methods notes

* **Direct-sun sampling.** With Radiance's default source jitter, sensors near the edge of a sun patch switch between
  about 800 and 11,700 lx from one run to the next. Tracing each sensor 32 times in one `rtrace` call (ambient cache
  reused) gives the expected value; `-dj 0` samples only the centre of the disc and is biased low (−6.5 % here).
* **Solar position.** `gendaylit M D H` differs from the NOAA algorithm by up to 1.3° in altitude. The image-based
  runs pass the NOAA position with `gendaylit -ang`.
* **Imageless glare.** The recipe can exit with code 0 after a failed `dcglare` step (an empty sensor grid when sensors
  are split across CPUs); `run_imageless_glare.py` uses one grid of five views and checks the recipe output.
* **Occupancy.** 8:00–18:00 on weekdays (2,610 h/year), the schedule that reproduces Honeybee's annual metrics. ASE uses
  8:00–18:00 on every day (IES LM-83).

## Licence

Code: MIT (`LICENSE`). Parametric definition, models and data: CC BY 4.0.
