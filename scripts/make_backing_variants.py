"""Model variants for the sensitivity study, written as new HBJSON files in models/.

1. Thinner backing: the union of the fixed-backing polygons is eroded by a distance d (mitred buffer), which keeps the
   pattern and thins its strips. d = 4, 8.5 and 13 mm give 30, 20 and 12 % window coverage (40 % originally).
2. Optical one-at-a-time changes: backing reflectance 0.30 / 0.80 (base 0.58); textile visible transmittance
   0.30 / 0.58 (base 0.44, via the Radiance trans 'transmitted_diff' term); textile specular fraction 0 / 0.15 (base 0.045).

Usage:  python scripts/make_backing_variants.py
Requires numpy and shapely >= 2.
"""
import os, json, copy
import numpy as np
from shapely.geometry import Polygon, box
from shapely.ops import unary_union
from shapely.geometry.polygon import orient
import os as _os, sys as _sys
_sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__)))  # find common.py
from common import MODELS

WIN = box(0, 1.0, 3.5, 2.2)
SRC = {'K1': 'P19M_GEN05_030_K1_MER-OPQ', 'K2': 'P19M_GEN05_030_K2_MER-OPQ', 'K3': 'P19M_GEN05_030_K3_MER-OPQ',
       'STA': 'P19X_GEN05_030_STA-ONLY'}
EROSION = {'B30': 0.004, 'B20': 0.0085, 'B10': 0.013}
TEX, BKM = 'P15_Meru105_Tv44', 'P15_StaticBacking_R58'
OPTICAL = {'BR30': (BKM, dict(r_reflectance=0.30, g_reflectance=0.30, b_reflectance=0.30)),
           'BR80': (BKM, dict(r_reflectance=0.80, g_reflectance=0.80, b_reflectance=0.80)),
           'TV30': (TEX, dict(transmitted_diff=0.30 / 0.96)), 'TV58': (TEX, dict(transmitted_diff=0.58 / 0.96)),
           'TS00': (TEX, dict(transmitted_spec=0.0)), 'TS15': (TEX, dict(transmitted_spec=0.15))}


def load(n): return json.load(open(os.path.join(MODELS, n + '.hbjson')))
def is_backing(s): return s['geometry']['boundary'][0][1] > -0.01
def to3d(ring): return [[float(x), -0.001, float(z)] for x, z in list(ring.coords)[:-1]]


def backing_union(m):
    P = []
    for s in m['orphaned_shades']:
        if is_backing(s):
            g = s['geometry']; v = np.array(g['boundary'])
            P.append(Polygon(v[:, [0, 2]], [np.array(h)[:, [0, 2]] for h in g.get('holes', [])]).buffer(0))
    return unary_union(P)


def replace_backing(m, geom, tag):
    m = copy.deepcopy(m)
    mod = [s for s in m['orphaned_shades'] if is_backing(s)][0]['properties']['radiance']['modifier']
    keep = [s for s in m['orphaned_shades'] if not is_backing(s)]; new = []
    for i, p in enumerate(p for p in getattr(geom, 'geoms', [geom]) if p.area > 1e-6):
        p = orient(p, 1.0); g = {'type': 'Face3D', 'boundary': to3d(p.exterior)}
        holes = [to3d(h) for h in p.interiors if Polygon(h).area > 1e-7]
        if holes: g['holes'] = holes
        new.append({'type': 'Shade', 'identifier': '%s_STA_%04d' % (tag, i), 'display_name': '%s_STA_%04d' % (tag, i), 'geometry': g,
                    'properties': {'type': 'ShadePropertiesAbridged', 'energy': {'type': 'ShadeEnergyPropertiesAbridged'},
                                   'radiance': {'type': 'ShadeRadiancePropertiesAbridged', 'modifier': mod}}})
    m['orphaned_shades'] = new + keep
    return m


def set_modifier(m, old_id, new_id, **vals):
    m = copy.deepcopy(m); r = m['properties']['radiance']
    nm = copy.deepcopy([x for x in r['modifiers'] if x['identifier'] == old_id][0]); nm.update(vals)
    nm['identifier'] = nm['display_name'] = new_id; r['modifiers'].append(nm)
    for s in m['orphaned_shades']:
        if s['properties']['radiance'].get('modifier') == old_id: s['properties']['radiance']['modifier'] = new_id
    return m


def save(m, name):
    m['identifier'] = m['display_name'] = name
    json.dump(m, open(os.path.join(MODELS, name + '.hbjson'), 'w')); return name


if __name__ == '__main__':
    for st, src in SRC.items():
        m = load(src); U = backing_union(m)
        for tag, d in EROSION.items():
            E = U.buffer(-d, join_style=2)
            name = 'P20E_GEN05_%s_MER_%s' % (st, tag) if st != 'STA' else 'P20E_GEN05_STA-ONLY_%s' % tag
            save(replace_backing(m, E, name.replace('-', '')), name)
            print(name, 'backing covers %.1f %% of the window' % (100 * E.intersection(WIN).area / WIN.area))
    for st in ['K1', 'K3', 'STA']:
        m = load(SRC[st])
        for tag, (old, vals) in OPTICAL.items():
            if st == 'STA' and old == TEX: continue
            name = 'P20O_GEN05_%s_MER_%s' % (st, tag) if st != 'STA' else 'P20O_GEN05_STA-ONLY_%s' % tag
            print(save(set_modifier(m, old, old + '_' + tag, **vals), name))
