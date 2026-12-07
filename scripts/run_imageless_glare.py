"""Annual imageless glare (Honeybee recipe 'imageless_annual_glare', Radiance dcglare) at the five views A-E.

Usage:  python scripts/run_imageless_glare.py runs/<list>.txt [workers]
Run list lines:  tag ; model name ; weather file [; Radiance parameters]
Run with the Ladybug Tools Python (it imports honeybee and honeybee-radiance).
Outputs: work/imageless_glare/<tag>/.../results/glare_views.dgp (5 views x sun-up hours) and a log in results/.
"""
import os, sys, json, subprocess, time
from honeybee.model import Model
from honeybee_radiance.sensorgrid import SensorGrid
import os as _os, sys as _sys
_sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__)))  # find common.py
from common import MODELS, WEATHER, RESULTS, WORK, VIEWS, GLARE_PARAMS, lbt_python, radiance_env, read_runs, write_occupancy_csv, Log

runs = read_runs(sys.argv[1]); workers = int(sys.argv[2]) if len(sys.argv) > 2 else os.cpu_count()
out = os.path.join(RESULTS, 'imageless_glare'); os.makedirs(out, exist_ok=True)
log = Log(os.path.join(out, 'log.txt')); env = radiance_env()
w = os.path.join(WORK, 'imageless_glare'); os.makedirs(w, exist_ok=True)
sch = write_occupancy_csv(os.path.join(w, 'occupancy_8_18_weekdays.csv'))
for f in runs:
    tag, model, wea = f[:3]; params = f[3] if len(f) > 3 else GLARE_PARAMS
    m = Model.from_hbjson(os.path.join(MODELS, model + '.hbjson'))
    # five views as one sensor grid; with fewer sensors than CPUs per grid the recipe can write an empty grid, hence
    # min-sensor-count 5 and cpu-count 1
    m.properties.radiance.add_sensor_grid(SensorGrid.from_position_and_direction(
        'glare_views', [p for p, _ in VIEWS.values()], [d for _, d in VIEWS.values()]))
    hb = m.to_hbjson(model + '_glare_views', w)
    pf = os.path.join(w, tag); os.makedirs(pf, exist_ok=True); inp = os.path.join(pf, 'inputs.json')
    json.dump({'model': hb, 'wea': os.path.join(WEATHER, wea), 'north': 0, 'radiance-parameters': params, 'schedule': sch,
               'glare-threshold': 0.4, 'grid-filter': 'glare_views', 'min-sensor-count': 5, 'cpu-count': 1}, open(inp, 'w'), indent=1)
    t0 = time.time()
    p = subprocess.run([lbt_python(), '-m', 'lbt_recipes', 'run', 'imageless_annual_glare', inp, '-p', pf, '-w', str(workers)],
                       env=env, capture_output=True, text=True)
    ok = p.returncode == 0 and 'looks :(' not in p.stdout + p.stderr   # the recipe can exit 0 after a failed step
    open(os.path.join(out, tag + '_recipe_output.txt'), 'w').write(p.stdout[-8000:] + '\n---\n' + p.stderr[-8000:])
    log(tag, model, wea, params, 'OK' if ok else 'FAILED', '%.1f min' % ((time.time() - t0) / 60))
