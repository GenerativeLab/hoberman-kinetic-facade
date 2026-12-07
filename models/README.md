# Models

Honeybee models (HBJSON) used in the paper. The file name is the model name used in the run lists (`runs/`).

| Model | Content |
| --- | --- |
| `P15_BaseOptical_Model` | Reference office with bare glazing (visible transmittance 0.546) |
| `P19M_GEN0x_030_Kn_TEX-OPQ` | Full two-layer façade: array GEN-04 or GEN-05, state K1–K3, textile Meru (MER) or Serge (SRG), opaque backing |
| `P19X_GEN0x_030_STA-ONLY` | Fixed backing only (textile surfaces removed) |
| `P19X_GEN05_030_Kn_TEX-KINONLY` | Kinetic textile only (backing surfaces removed), K1 and K3 |

The full-façade models are exported from the Grasshopper definition in `grasshopper/`. The layer-isolation models
(`P19X`) are obtained from them by removing the backing or the textile surfaces, so every remaining surface and
material is identical to that of the full model.

The thinner-backing series (`P20E_*`, backing coverage 30 / 20 / 12 % of the window) and the optical variants
(`P20O_*`: backing reflectance BR, textile transmittance TV, textile specular fraction TS) are not stored here. They
are regenerated from the models above with:

```
python scripts/make_backing_variants.py
```
