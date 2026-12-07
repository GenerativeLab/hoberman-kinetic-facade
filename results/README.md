# Results

Result tables behind the paper's tables and figures. Metrics are in percent unless stated otherwise. Climates:
STO Stockholm, TOR Turin, MAD Madrid, NIC Nicosia (TMYx 2011–2025). Views A–E as in the paper (Section 3.4).

| File | Content | Paper |
| --- | --- | --- |
| `annual_metrics_four_climates.csv` | DA, sDA, UDI, ASE, sunlit share and imageless glare share per view, 19 models × 4 climates | Table 2, Fig. 8 |
| `sun_in_view_four_climates.csv` | Share of occupied hours with the sun in view, clear or through the textile, per weather file, model and view | Fig. 9 |
| `image_vs_imageless_dgp_turin.csv` | Image-based and imageless DGP for the 4,025 cases (7 configurations × 115 hours × 5 views), with sun visibility | Table 3, Fig. 11 |
| `annual_metrics_sensitivity_turin.csv` | DA, sDA, UDI and ASE of the backing series and optical variants, Turin | Section 5.3 |
| `backing_series_annual_metrics.csv` | DA, sDA, UDI and ASE against backing coverage (40, 30, 20, 12, 0 %), by state | Fig. 12a–b |
| `backing_series_sun_seat_B.csv` | Hours with the sun seen clear or through the textile from seat B against backing coverage | Fig. 12c |
| `optical_sensitivity.csv` | Change from the base case for each optical variant, K1 and K3 | Table 4 |
| `direct_sun_sampling_check.csv` | Illuminance at sample sensors for one clear-sky hour: single runs, `-dj 0`, the earlier correction and the 32-sample mean with its standard error | Fig. 2 |
| `geometry_audit.csv` | Checks of the exported geometry: panel and backing counts, layer gap, modifiers, layer areas | Supplementary Table S1 |

`sun_in_view_four_climates.csv` is the output of `scripts/sun_in_view.py` run on the models in `models/` with the four
TMYx weather files.
