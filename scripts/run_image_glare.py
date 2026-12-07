"""Image-based glare on representative days (an eDGPs-type method; Wienold 2009, assessed in Wasilewski et al. 2022).

For each model and hour:
  * vertical illuminance at the eye, Ev, from rtrace -I with full interreflection (-ab 6), averaged over 32 repeats so
    that the jittered sun is integrated (Monte Carlo averaging);
  * glare sources from a 180-degree fisheye rendered with direct light only (rpict -ab 0, 1000 x 1000, sun disc resolved);
  * DGP from evalglare -i Ev -b 2000 (fixed 2000 cd/m2 source threshold).
The sun position is computed with the NOAA algorithm and passed to gendaylit -ang (gendaylit's internal solar
position differs by up to 1.3 degrees in altitude). One job = one model x one hour: one octree, one rtrace for the five
views (shared ambient cache), five images. Results are appended job by job; a re-launch skips completed jobs.

Usage:  python scripts/run_image_glare.py runs/<list>.txt [workers]   (run with the Ladybug Tools Python)
Run list lines:  model name ; weather file [; day of month, default 21]
Hours: occupied hours 8-18 (mid-hour, local standard time) of that day in every month, sun altitude > 0.5 deg.
Output: results/image_glare/image_glare.csv
"""
import os, sys, glob, math, subprocess, threading, time
from concurrent.futures import ThreadPoolExecutor
import os as _os, sys as _sys
_sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__)))  # find common.py
from common import MODELS, WEATHER, RESULTS, WORK, VIEWS, POINT_PARAMS, lbt_python, radiance_env, read_runs, read_epw, sun_position, lux, Log

REP = 32
IMG_PARAMS = '-ab 0 -dj 0 -dr 3 -ds 0.05 -dt 0.05 -dc 0.75 -ps 1 -pt 0 -x 1000 -y 1000'
SKYTAIL = ('\nskyfunc glow sky_glow 0 0 4 1 1 1 0\nsky_glow source sky 0 0 4 0 0 1 180\n'
           'skyfunc glow ground_glow 0 0 4 1 1 1 0\nground_glow source ground 0 0 4 0 0 -1 180\n')
runs = read_runs(sys.argv[1]); workers = int(sys.argv[2]) if len(sys.argv) > 2 else max(1, os.cpu_count() - 2)
out = os.path.join(RESULTS, 'image_glare'); os.makedirs(out, exist_ok=True)
W = os.path.join(WORK, 'image_glare'); os.makedirs(W, exist_ok=True)
log = Log(os.path.join(out, 'log.txt')); env = radiance_env(); lock = threading.Lock()


def scene_files(model):
    """Radiance scene of a model, written once with honeybee-radiance."""
    d = os.path.join(W, 'scenes', model)
    if not glob.glob(os.path.join(d, '**', 'envelope.rad'), recursive=True):
        os.makedirs(d, exist_ok=True)
        code = ('import sys\nfrom honeybee.model import Model\nfrom honeybee_radiance.writer import model_to_rad_folder\n'
                'model_to_rad_folder(Model.from_hbjson(sys.argv[1]), folder=sys.argv[2])')
        subprocess.run([lbt_python(), '-c', code, os.path.join(MODELS, model + '.hbjson'), d], check=True, env=env)
    root = os.path.dirname(os.path.dirname(glob.glob(os.path.join(d, '**', 'scene', 'envelope.rad'), recursive=True)[0]))
    fs = [os.path.join(root, a, b) for a, b in [('scene', 'envelope.mat'), ('scene', 'shades.mat'), ('aperture', 'aperture.mat'),
                                               ('scene', 'envelope.rad'), ('scene', 'shades.rad'), ('aperture', 'aperture.rad')]]
    return [f for f in fs if os.path.isfile(f)]


RES = os.path.join(out, 'image_glare.csv')
COLS = ['model', 'weather', 'month', 'day', 'hour', 'sun_alt', 'sun_az', 'dni', 'dhi', 'view', 'Ev_lx', 'Ev_sd_lx', 'dgp', 'dgi', 'ugr', 'status']
done = set()
if os.path.isfile(RES):
    for l in open(RES).read().splitlines()[1:]:
        f = l.split(',')
        if f[-1] == 'OK': done.add((f[0], f[1], f[2], f[3], f[4]))
else:
    open(RES, 'w').write(','.join(COLS) + '\n')

jobs = []
for f in runs:
    model, wea = f[:2]; day = int(f[2]) if len(f) > 2 else 21
    lat, lon, tz, wx = read_epw(os.path.join(WEATHER, wea)); files = scene_files(model)
    for m in range(1, 13):
        for h in range(8, 18):
            alt, az, vec = sun_position(lat, lon, tz, m, day, h + 0.5); dn, dh = wx[(m, day, h + 1)]
            if alt > 0.5 and dh > 0: jobs.append((model, wea, files, m, day, h + 0.5, alt, az, dn, dh))


def job(a):
    model, wea, files, m, d, hr, alt, az, dn, dh = a
    key = (model, wea, str(m), str(d), '%.1f' % hr)
    if key in done: return 0
    tag = '%s_%s_%02d%02d_%04.1f' % (model, os.path.splitext(wea)[0][:12], m, d, hr)
    wd = os.path.join(W, 'tmp', tag); os.makedirs(wd, exist_ok=True); t0 = time.time(); rows = []
    try:
        sky = subprocess.run(['gendaylit', '-ang', '%.4f' % alt, '%.4f' % az, '-W', str(dn), str(dh), '-O', '1'],
                             capture_output=True, text=True, env=env)
        skyf = os.path.join(wd, 'sky.rad'); open(skyf, 'w').write(sky.stdout + SKYTAIL)
        octf = os.path.join(wd, 'scene.oct')
        with open(octf, 'wb') as fo:
            subprocess.run(['oconv', skyf] + files, stdout=fo, stderr=subprocess.PIPE, env=env, cwd=wd, check=True)
        inp = ''.join('%g %g %g %g %g %g\n' % (VIEWS[v][0] + VIEWS[v][1]) * REP for v in VIEWS)
        rt = subprocess.run(['rtrace', '-I+', '-h', '-w'] + POINT_PARAMS.split() + ['-af', os.path.join(wd, 'amb.amb'), octf],
                            input=inp, capture_output=True, text=True, env=env, cwd=wd)
        vals = [lux(*map(float, l.split()[:3])) for l in rt.stdout.splitlines() if l.strip()]
        if len(vals) != REP * len(VIEWS): raise RuntimeError('rtrace returned %d values' % len(vals))
        for k, v in enumerate(VIEWS):
            s = vals[k * REP:(k + 1) * REP]; ev = sum(s) / REP; sd = math.sqrt(sum((x - ev) ** 2 for x in s) / (REP - 1))
            hdr = os.path.join(wd, v + '.hdr'); vp, vd = VIEWS[v]
            with open(hdr, 'wb') as fo:
                subprocess.run(['rpict', '-vta', '-vh', '180', '-vv', '180', '-vu', '0', '0', '1', '-vp'] + ['%g' % c for c in vp] +
                               ['-vd'] + ['%g' % c for c in vd] + IMG_PARAMS.split() + [octf], stdout=fo, stderr=subprocess.PIPE, env=env, cwd=wd)
            eg = subprocess.run(['evalglare', '-b', '2000', '-i', '%.2f' % ev, hdr], capture_output=True, text=True, env=env, cwd=wd)
            ln = [l for l in eg.stdout.splitlines() if l.startswith('dgp')]
            r = dict(zip([x.strip() for x in ln[0].split(':')[0].split(',')], ln[0].split(':')[1].split())) if ln else {}
            rows.append([model, wea, m, d, '%.1f' % hr, '%.3f' % alt, '%.3f' % az, dn, dh, v, '%.1f' % ev, '%.1f' % sd,
                         r.get('dgp', ''), r.get('dgi', ''), r.get('ugr', ''), 'OK' if 'dgp' in r else 'FAILED'])
    except Exception as e:
        rows = [[model, wea, m, d, '%.1f' % hr, '%.3f' % alt, '%.3f' % az, dn, dh, v] + [''] * 5 + ['FAILED'] for v in VIEWS]
        log(tag, 'FAILED', str(e)[:200])
    for g in glob.glob(os.path.join(wd, '*')): os.remove(g)
    os.rmdir(wd)
    with lock:
        with open(RES, 'a') as fo:
            for r in rows: fo.write(','.join(str(x) for x in r) + '\n')
    log(tag, '%.1f min' % ((time.time() - t0) / 60), ' '.join('%s=%s' % (r[9], r[12]) for r in rows))
    return 1


log('start: %d jobs, %d workers' % (len(jobs), workers))
with ThreadPoolExecutor(workers) as ex: n = sum(ex.map(job, jobs))
log('done: %d jobs run' % n)
