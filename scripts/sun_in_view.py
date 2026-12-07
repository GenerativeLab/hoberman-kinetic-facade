"""Sun-in-view indicator: share of occupied sunny hours in which the solar disc is visible from each view,
either clear or through the kinetic textile, traced exactly through the window and both facade layers.

Method: 13 rays across the solar disc (centre + two rings at 0.13 and 0.24 deg), each intersected with the
window (y = 0), the fixed backing plane (y = -0.001 m) and the textile plane (y = -0.051 m), using the exact
layer polygons (holes included) from the model. An hour counts by the share of disc rays that pass; only suns
in the 180-degree hemisphere around the view direction count. Hours: occupied (8-18 weekdays), sun up, DNI >= 120 W/m2.

Usage:  python scripts/sun_in_view.py <weather.epw> <model> [<model> ...]
Output: results/sun_in_view.csv (appends)
Requires numpy and shapely >= 2.
"""
import os, sys, json
import numpy as np, shapely
from shapely.geometry import Polygon, box
from shapely.ops import unary_union
import os as _os, sys as _sys
_sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__)))  # find common.py
from common import MODELS, WEATHER, RESULTS, VIEWS, read_epw, sun_position, occupancy

WIN = box(0.001, 1.0, 3.499, 2.2)
OFFS = [(0, 0)] + [(r * np.cos(a), r * np.sin(a)) for r in (0.13, 0.24) for a in np.linspace(0, 2 * np.pi, 7)[:-1]]


def layers(model):
    """Backing (y > -0.01 m) and textile polygons projected on the x-z plane."""
    d = json.load(open(os.path.join(MODELS, model + '.hbjson'))); L = {'b': [], 't': []}
    for s in d.get('orphaned_shades', []):
        g = s['geometry']; v = np.array(g['boundary'])
        P = Polygon(v[:, [0, 2]], [np.array(h)[:, [0, 2]] for h in g.get('holes', [])]).buffer(0)
        L['b' if v[0, 1] > -0.01 else 't'].append(P)
    return (unary_union(L['b']) if L['b'] else None, unary_union(L['t']) if L['t'] else None)


def classify(eye, S, Bk, Tx):
    eye = np.asarray(eye, float); clear = np.zeros(len(S)); tex = np.zeros(len(S))
    up = np.array([0, 0, 1.]); u = np.cross(S, up); u /= np.linalg.norm(u, axis=1)[:, None]; w = np.cross(u, S)
    for a, b in OFFS:
        D = S + np.radians(a) * u + np.radians(b) * w; D /= np.linalg.norm(D, axis=1)[:, None]; ok = D[:, 1] < -1e-6
        def hit(y0):
            t = np.where(ok, (y0 - eye[1]) / np.where(ok, D[:, 1], -1), 0.0); return eye[0] + t * D[:, 0], eye[2] + t * D[:, 2]
        x0, z0 = hit(0.0); inwin = ok & shapely.contains_xy(WIN, x0, z0)
        xb, zb = hit(-0.001); blk = shapely.contains_xy(Bk, xb, zb) if Bk is not None else np.zeros(len(S), bool)
        xt, zt = hit(-0.051); txt = shapely.contains_xy(Tx, xt, zt) if Tx is not None else np.zeros(len(S), bool)
        pas = inwin & ~blk; clear += pas & ~txt; tex += pas & txt
    return clear / len(OFFS), tex / len(OFFS)


if __name__ == '__main__':
    wea = sys.argv[1]; lat, lon, tz, wx = read_epw(os.path.join(WEATHER, wea))
    hoys, S = [], []
    cum = np.cumsum([0, 31, 28, 31, 30, 31, 30, 31, 31, 30, 31, 30])
    for hoy in range(8760):
        d, h = divmod(hoy, 24); m = int(np.searchsorted(cum, d, side='right')); day = d - cum[m - 1] + 1
        alt, az, vec = sun_position(lat, lon, tz, m, day, h + 0.5)
        if occupancy(hoy) and alt > 0 and wx[(m, day, h + 1)][0] >= 120: hoys.append(hoy); S.append(vec)
    S = np.array(S); n_occ = sum(occupancy(h) for h in range(8760))
    out = os.path.join(RESULTS, 'sun_in_view.csv'); new = not os.path.isfile(out)
    with open(out, 'a') as fo:
        if new: fo.write('weather,model,view,sunny_occupied_h,sun_clear_inview_pct,sun_textile_inview_pct\n')
        for model in sys.argv[2:]:
            Bk, Tx = layers(model)
            for v, (eye, vd) in VIEWS.items():
                inv = (S @ np.array(vd, float)) > 0; c, t = classify(eye, S, Bk, Tx)
                fo.write('%s,%s,%s,%d,%.2f,%.2f\n' % (wea, model, v, len(S), 100 * (c * inv).sum() / n_occ, 100 * (t * inv).sum() / n_occ))
    print('->', out)
