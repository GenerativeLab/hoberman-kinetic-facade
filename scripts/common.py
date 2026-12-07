"""Shared settings and helpers for the Hoberman two-layer facade study.

All paths are relative to the repository root. Radiance and the Ladybug Tools Python
are located automatically (see README); override them with the environment variables
RADIANCE_PATH and LBT_PYTHON if they are installed elsewhere.
"""
import os, sys, math, shutil, time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MODELS = os.path.join(ROOT, 'models')
WEATHER = os.path.join(ROOT, 'weather')
RESULTS = os.path.join(ROOT, 'results')
WORK = os.path.join(ROOT, 'work')          # simulation folders (large, not versioned)
RUNS = os.path.join(ROOT, 'runs')

# Room: x 0-3.5 m (east = +x), y 0-5.5 m (window at y = 0, facing south), z 0-3.0 m.
# Window: x 0-3.5, z 1.0-2.2. Fixed backing at y = -0.001 m, kinetic textile at y = -0.051 m.
# Observer views, eye height 1.2 m:
#   A near window (y = 1.0) looking east     B near window looking at the window
#   C room centre (y = 2.75) looking east    D back of room (y = 4.5) looking at the window
#   E room centre looking at the window
VIEWS = {'A': ((1.75, 1.0, 1.2), (1, 0, 0)), 'B': ((1.75, 1.0, 1.2), (0, -1, 0)),
         'C': ((1.75, 2.75, 1.2), (1, 0, 0)), 'D': ((1.75, 4.5, 1.2), (0, -1, 0)),
         'E': ((1.75, 2.75, 1.2), (0, -1, 0))}

# Radiance parameters used in the paper
ANNUAL_PARAMS = '-ab 8 -ad 20000 -lw 5e-06 -dr 0'
GLARE_PARAMS = '-ab 6 -ad 10000 -lw 1e-05'
POINT_PARAMS = ('-aa 0.1 -ab 6 -ad 4096 -ar 128 -as 4096 -dc 0.75 -dj 1.0 -dp 512 -dr 3 '
                '-ds 0.05 -dt 0.15 -lr 8 -lw 0.005 -ss 1.0 -st 0.15')


def radiance_dir():
    for d in [os.environ.get('RADIANCE_PATH'), r'C:\Radiance', '/usr/local/radiance',
              os.path.join(os.path.expanduser('~'), 'ladybug_tools', 'radiance')]:
        if d and os.path.isdir(os.path.join(d, 'bin')):
            return d
    sys.exit('Radiance not found: install it or set RADIANCE_PATH')


def lbt_python():
    p = os.environ.get('LBT_PYTHON')
    if p: return p
    base = os.path.join(os.path.expanduser('~'), 'ladybug_tools', 'python')
    for exe in ('python.exe', os.path.join('bin', 'python3'), os.path.join('bin', 'python')):
        if os.path.isfile(os.path.join(base, exe)):
            return os.path.join(base, exe)
    return sys.executable


def radiance_env():
    rad = radiance_dir(); env = os.environ.copy()
    lbt = os.path.dirname(lbt_python())
    env['PATH'] = os.pathsep.join([os.path.join(lbt, 'Scripts'), lbt, os.path.join(rad, 'bin'), env['PATH']])
    env['RAYPATH'] = '.' + os.pathsep + os.path.join(rad, 'lib')
    return env


def lux(r, g, b):
    """Photopic illuminance (lx) from Radiance RGB irradiance."""
    return 179 * (0.265 * r + 0.670 * g + 0.065 * b)


def occupancy(hoy):
    """Occupied hour: 8-18 on weekdays (day 0 of the year counted as Monday), as used by Honeybee."""
    d, h = divmod(int(hoy), 24)
    return 8 <= h < 18 and ((d + 1) % 7) < 5


def write_occupancy_csv(path):
    with open(path, 'w') as f:
        for h in range(8760): f.write('%d\n' % occupancy(h))
    return path


def read_epw(path):
    """Returns (lat, lon, tz, rows) with rows[(month, day, hour_ending)] = (DNI, DHI) in W/m2."""
    lines = open(path).read().splitlines(); loc = lines[0].split(',')
    rows = {}
    for l in lines[8:]:
        f = l.split(',')
        if len(f) > 15: rows[(int(f[1]), int(f[2]), int(f[3]))] = (float(f[14]), float(f[15]))
    return float(loc[6]), float(loc[7]), float(loc[8]), rows


def day_of_year(month, day):
    return sum([31, 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31][:month - 1]) + day


def sun_position(lat, lon, tz, month, day, hour):
    """NOAA solar position. hour = local standard time (decimal).
    Returns altitude (deg), azimuth west of south (deg) and the unit vector to the sun (x east, y north, z up)."""
    g = 2 * math.pi / 365 * (day_of_year(month, day) - 1 + (hour - 12) / 24)
    eot = 229.18 * (0.000075 + 0.001868 * math.cos(g) - 0.032077 * math.sin(g)
                    - 0.014615 * math.cos(2 * g) - 0.040849 * math.sin(2 * g))
    dec = (0.006918 - 0.399912 * math.cos(g) + 0.070257 * math.sin(g) - 0.006758 * math.cos(2 * g)
           + 0.000907 * math.sin(2 * g) - 0.002697 * math.cos(3 * g) + 0.00148 * math.sin(3 * g))
    ts = hour * 60 + eot + 4 * lon - 60 * tz
    ha = math.radians(ts / 4 - 180); la = math.radians(lat)
    alt = math.asin(math.sin(la) * math.sin(dec) + math.cos(la) * math.cos(dec) * math.cos(ha))
    az_s = math.atan2(math.sin(ha), math.cos(ha) * math.sin(la) - math.tan(dec) * math.cos(la))
    az_n = az_s + math.pi
    vec = (math.sin(az_n) * math.cos(alt), math.cos(az_n) * math.cos(alt), math.sin(alt))
    return math.degrees(alt), math.degrees(az_s), vec


def read_runs(path):
    """Run list: one run per line, fields separated by ';', '#' starts a comment."""
    return [[x.strip() for x in l.split(';')] for l in open(path) if l.strip() and not l.lstrip().startswith('#')]


class Log:
    def __init__(self, path):
        os.makedirs(os.path.dirname(path), exist_ok=True); self.f = open(path, 'a')

    def __call__(self, *a):
        s = time.strftime('%Y-%m-%d %H:%M:%S ') + ' '.join(str(x) for x in a)
        print(s, flush=True); self.f.write(s + '\n'); self.f.flush()
