"""Annual metrics from the recipe outputs: DA300, sDA300/50%, UDI 100-3000, ASE1000/250 and, where available,
the share of occupied hours with imageless DGP >= 0.40 at each view.

Usage:  python scripts/annual_metrics.py runs/<list>.txt   (same run list as run_annual_daylight.py)
Output: results/annual_metrics.csv (appends; one row per tag)
Requires numpy.
"""
import os, sys, glob
import numpy as np
import os as _os, sys as _sys
_sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__)))  # find common.py
from common import RESULTS, WORK, VIEWS, read_runs, occupancy

OCC = np.array([occupancy(h) for h in range(8760)])
ASE_HOURS = np.array([8 <= h % 24 < 18 for h in range(8760)])  # IES LM-83: 8-18 every day


def load(folder, kind):
    f = glob.glob(os.path.join(folder, '**', 'results', '**', kind, '*.npy'), recursive=True)  # flat or __static_apertures__/default/<kind>/
    s = glob.glob(os.path.join(folder, '**', 'results', 'sun-up-hours.txt'), recursive=True)
    if not f or not s: return None
    hrs = (np.loadtxt(s[0]) - 0.5).astype(int)   # recipe hours are mid-hour values (8.5 = 08:00-09:00)
    v = np.load(f[0]); full = np.zeros((v.shape[0], 8760)); full[:, hrs] = v; return full


rows = []
for f in read_runs(sys.argv[1]):
    tag = f[0]
    tot = load(os.path.join(WORK, 'annual_daylight', tag), 'total'); dirr = load(os.path.join(WORK, 'annual_daylight', tag), 'direct')
    if tot is None: print(tag, 'no results'); continue
    E = tot[:, OCC]
    da = (E >= 300).mean(1) * 100
    r = dict(tag=tag, DA=da.mean(), sDA=(da >= 50).mean() * 100, UDI=((E >= 100) & (E <= 3000)).mean(1).mean() * 100,
             ASE=((dirr[:, ASE_HOURS] > 1000).sum(1) > 250).mean() * 100 if dirr is not None else np.nan)
    g = glob.glob(os.path.join(WORK, 'imageless_glare', tag, '**', 'results', 'glare_views.dgp'), recursive=True)
    if g:
        s = glob.glob(os.path.join(os.path.dirname(g[0]), 'sun-up-hours.txt'))[0]
        hrs = (np.loadtxt(s) - 0.5).astype(int); D = np.loadtxt(g[0]).reshape(len(VIEWS), -1)
        full = np.zeros((len(VIEWS), 8760)); full[:, hrs] = D
        for i, v in enumerate(VIEWS): r['glare_' + v] = (full[i, OCC] >= 0.40).mean() * 100
    rows.append(r)
out = os.path.join(RESULTS, 'annual_metrics.csv'); new = not os.path.isfile(out)
keys = ['tag', 'DA', 'sDA', 'UDI', 'ASE'] + ['glare_' + v for v in VIEWS]
with open(out, 'a') as fo:
    if new: fo.write(','.join(keys) + '\n')
    for r in rows: fo.write(','.join(('%.2f' % r[k]) if isinstance(r.get(k), float) else str(r.get(k, '')) for k in keys) + '\n')
print('%d rows -> %s' % (len(rows), out))
