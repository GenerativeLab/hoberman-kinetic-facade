"""Annual climate-based daylight (Honeybee recipe 'annual_daylight_enhanced', direct sun computed separately).

Usage:  python scripts/run_annual_daylight.py runs/<list>.txt [workers]
Run list lines:  tag ; model name (models/<name>.hbjson) ; weather file (weather/<file>.epw) [; Radiance parameters]
Outputs: results/annual_daylight/<tag>_grid_summary.csv and the metric files (da, cda, udi, ...).
"""
import os, sys, json, glob, shutil, subprocess, time
import os as _os, sys as _sys
_sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__)))  # find common.py
from common import MODELS, WEATHER, RESULTS, WORK, ANNUAL_PARAMS, lbt_python, radiance_env, read_runs, Log

runs = read_runs(sys.argv[1]); workers = int(sys.argv[2]) if len(sys.argv) > 2 else os.cpu_count()
out = os.path.join(RESULTS, 'annual_daylight'); os.makedirs(out, exist_ok=True)
log = Log(os.path.join(out, 'log.txt')); env = radiance_env()
for f in runs:
    tag, model, wea = f[:3]; params = f[3] if len(f) > 3 else ANNUAL_PARAMS
    pf = os.path.join(WORK, 'annual_daylight', tag); os.makedirs(pf, exist_ok=True)
    inp = os.path.join(pf, 'inputs.json')
    json.dump({'model': os.path.join(MODELS, model + '.hbjson'), 'wea': os.path.join(WEATHER, wea), 'north': 0,
               'radiance-parameters': params, 'thresholds': '-t 300 -lt 100 -ut 3000'}, open(inp, 'w'), indent=1)
    t0 = time.time()
    p = subprocess.run([lbt_python(), '-m', 'lbt_recipes', 'run', 'annual_daylight_enhanced', inp, '-p', pf, '-w', str(workers)],
                       env=env, capture_output=True, text=True)
    ok = p.returncode == 0 and 'looks :(' not in p.stdout + p.stderr
    open(os.path.join(out, tag + '_recipe_output.txt'), 'w').write(p.stdout[-8000:] + '\n---\n' + p.stderr[-8000:])
    for g in glob.glob(os.path.join(pf, '*', 'grid_summary.csv')): shutil.copy(g, os.path.join(out, tag + '_grid_summary.csv'))
    for g in glob.glob(os.path.join(pf, '*', 'metrics', '*', '*.*')):
        if not g.endswith('.json'):
            shutil.copy(g, os.path.join(out, '%s_%s_%s' % (tag, os.path.basename(os.path.dirname(g)), os.path.basename(g))))
    log(tag, model, wea, params, 'OK' if ok else 'FAILED', '%.1f min' % ((time.time() - t0) / 60))
