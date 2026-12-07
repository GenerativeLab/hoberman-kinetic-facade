"""Direct-sun sampling check at one hour: each workplane sensor is traced REPEATS times in one rtrace call.
The indirect part comes from the ambient cache (identical each time) while the jittered sun (-dj 1.0) is re-sampled,
so the mean over repeats is the expected illuminance and the first sample shows the single-run noise.

Usage:  python scripts/direct_sun_sampling.py <model> <weather.epw> <month> <day> <hour_mid> [repeats]
        (run with the Ladybug Tools Python; hour_mid is local standard time, e.g. 12.5)
Output: results/direct_sun_sampling/<model>_<month><day>_<hour>.csv (sensor, first sample, mean, SD in lx)
"""
import os, sys, glob, subprocess, statistics
import os as _os, sys as _sys
_sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__)))  # find common.py
from common import MODELS, WEATHER, RESULTS, WORK, POINT_PARAMS, lbt_python, radiance_env, read_epw, sun_position, lux

model, wea, m, d, hr = sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4]), float(sys.argv[5])
REP = int(sys.argv[6]) if len(sys.argv) > 6 else 32
env = radiance_env(); wd = os.path.join(WORK, 'direct_sun_sampling', model); os.makedirs(wd, exist_ok=True)
if not glob.glob(os.path.join(wd, '**', 'envelope.rad'), recursive=True):
    code = ('import sys\nfrom honeybee.model import Model\nfrom honeybee_radiance.writer import model_to_rad_folder\n'
            'model_to_rad_folder(Model.from_hbjson(sys.argv[1]), folder=sys.argv[2])')
    subprocess.run([lbt_python(), '-c', code, os.path.join(MODELS, model + '.hbjson'), wd], check=True, env=env)
root = os.path.dirname(os.path.dirname(glob.glob(os.path.join(wd, '**', 'scene', 'envelope.rad'), recursive=True)[0]))
files = [f for f in (os.path.join(root, a, b) for a, b in [('scene', 'envelope.mat'), ('scene', 'shades.mat'), ('aperture', 'aperture.mat'),
         ('scene', 'envelope.rad'), ('scene', 'shades.rad'), ('aperture', 'aperture.rad')]) if os.path.isfile(f)]
pts = [l for l in open(glob.glob(os.path.join(root, 'grid', '*.pts'))[0]) if l.strip()]
lat, lon, tz, wx = read_epw(os.path.join(WEATHER, wea)); alt, az, _ = sun_position(lat, lon, tz, m, d, hr)
dn, dh = wx[(m, d, int(hr - 0.5) + 1)]
sky = subprocess.run(['gendaylit', '-ang', '%.4f' % alt, '%.4f' % az, '-W', str(dn), str(dh), '-O', '1'], capture_output=True, text=True, env=env).stdout
skyf = os.path.join(wd, 'sky.rad'); open(skyf, 'w').write(sky + '\nskyfunc glow sky_glow 0 0 4 1 1 1 0\nsky_glow source sky 0 0 4 0 0 1 180\n'
                                       'skyfunc glow ground_glow 0 0 4 1 1 1 0\nground_glow source ground 0 0 4 0 0 -1 180\n')
octf = os.path.join(wd, 'scene.oct')
with open(octf, 'wb') as f: subprocess.run(['oconv', skyf] + files, stdout=f, env=env, check=True)
p = subprocess.run(['rtrace', '-I', '-h'] + POINT_PARAMS.split() + [octf], input=''.join(l for l in pts for _ in range(REP)),
                   capture_output=True, text=True, env=env)
v = [lux(*map(float, l.split()[:3])) for l in p.stdout.splitlines() if l.strip()]
out = os.path.join(RESULTS, 'direct_sun_sampling'); os.makedirs(out, exist_ok=True)
fn = os.path.join(out, '%s_%02d%02d_%04.1f.csv' % (model, m, d, hr))
with open(fn, 'w') as f:
    f.write('sensor,first_sample_lx,mean_lx,sd_over_repeats_lx\n')
    for i in range(len(pts)):
        s = v[i * REP:(i + 1) * REP]; f.write('%d,%.3f,%.3f,%.3f\n' % (i, s[0], statistics.mean(s), statistics.pstdev(s)))
print('->', fn)
