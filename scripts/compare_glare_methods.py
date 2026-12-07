"""Image-based DGP (run_image_glare.py) against imageless DGP (run_imageless_glare.py) at the same hours,
split by whether the sun is visible from the view (clear, through the textile, or not at all).

Usage:  python scripts/compare_glare_methods.py <weather.epw> <tag prefix of the imageless runs, e.g. TOR_>
Output: results/glare_method_comparison.csv (one row per model, hour and view) and a summary printed to screen.
Requires numpy, pandas and shapely >= 2.
"""
import os, sys, glob
import numpy as np, pandas as pd
import os as _os, sys as _sys
_sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__)))
from common import RESULTS, WORK, VIEWS, read_epw, sun_position
from sun_in_view import layers, classify

wea, prefix = sys.argv[1], sys.argv[2]
lat, lon, tz, _ = read_epw(os.path.join(os.path.dirname(RESULTS), 'weather', wea))
t = pd.read_csv(os.path.join(RESULTS, 'image_glare', 'image_glare.csv')); t = t[(t.status == 'OK') & (t.weather == wea)]
cum = np.cumsum([0, 31, 28, 31, 30, 31, 30, 31, 31, 30, 31, 30]); t['hoy'] = (cum[t.month - 1] + t.day - 1) * 24 + t.hour
out = []
for model, s in t.groupby('model'):
    g = glob.glob(os.path.join(WORK, 'imageless_glare', prefix + model, '**', 'results', 'glare_views.dgp'), recursive=True)
    if not g: print('no imageless result for', model); continue
    su = np.loadtxt(os.path.join(os.path.dirname(g[0]), 'sun-up-hours.txt')); D = np.loadtxt(g[0]).reshape(len(VIEWS), -1)
    idx = {round(h, 1): i for i, h in enumerate(su)}; s = s.copy()
    s['dgp_imageless'] = [D[list(VIEWS).index(v), idx[round(h, 1)]] if round(h, 1) in idx else np.nan for h, v in zip(s.hoy, s.view)]
    Bk, Tx = layers(model); vis = []
    for _, r in s.iterrows():
        S = np.array([sun_position(lat, lon, tz, int(r.month), int(r.day), r.hour)[2]]); eye, vd = VIEWS[r.view]
        c, x = classify(eye, S, Bk, Tx); inv = float(S[0] @ np.array(vd, float)) > 0
        vis.append('clear' if c[0] > 0 and inv else ('textile' if x[0] > 0 and inv else 'none'))
    s['sun_visible'] = vis; out.append(s)
a = pd.concat(out); a['error'] = a.dgp_imageless - a.dgp
a.to_csv(os.path.join(RESULTS, 'glare_method_comparison.csv'), index=False)
print(a.groupby('sun_visible').agg(n=('dgp', 'size'), dgp_image=('dgp', 'mean'), dgp_imageless=('dgp_imageless', 'mean'),
      bias=('error', 'mean'), image_ge040=('dgp', lambda x: (x >= 0.4).mean() * 100),
      imageless_ge040=('dgp_imageless', lambda x: (x >= 0.4).mean() * 100)).round(3).to_string())
