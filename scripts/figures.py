"""Paper figures from the result tables.

Fig. 8: DA and ASE by layer configuration in four climates  (results/annual_metrics.csv, tags '<CLIMATE>_<model>')
Fig. 9: sun in view at seat B, clear vs through the textile  (results/sun_in_view.csv)
Usage:  python scripts/figures.py      Output: results/figures/*.png. Requires numpy, pandas, matplotlib.
"""
import os
import numpy as np, pandas as pd, matplotlib
matplotlib.use('Agg'); import matplotlib.pyplot as plt
import os as _os, sys as _sys
_sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__)))
from common import RESULTS

OUT = os.path.join(RESULTS, 'figures'); os.makedirs(OUT, exist_ok=True)
plt.rcParams.update({'font.size': 9, 'axes.labelsize': 9, 'axes.titlesize': 9, 'legend.fontsize': 8, 'xtick.labelsize': 7,
                     'ytick.labelsize': 7, 'axes.spines.top': False, 'axes.spines.right': False, 'legend.frameon': False,
                     'xtick.direction': 'out', 'ytick.direction': 'out', 'axes.titlelocation': 'left', 'savefig.dpi': 400,
                     'savefig.bbox': 'tight'})
CFG = [('P15_BaseOptical_Model', 'Bare glazing'), ('P19X_GEN05_030_K1_MER-KINONLY', 'Textile only K1'),
       ('P19X_GEN05_030_K3_MER-KINONLY', 'Textile only K3'), ('P19X_GEN05_030_STA-ONLY', 'Backing only'),
       ('P19M_GEN05_030_K1_MER-OPQ', 'Façade K1'), ('P19M_GEN05_030_K2_MER-OPQ', 'Façade K2'), ('P19M_GEN05_030_K3_MER-OPQ', 'Façade K3')]
CL = [('STO', 'Stockholm', 'Stockholm'), ('TOR', 'Turin', 'Torino'), ('MAD', 'Madrid', 'Madrid'), ('NIC', 'Nicosia', 'Nicosia')]

# Fig. 8
m = pd.read_csv(os.path.join(RESULTS, 'annual_metrics.csv')).drop_duplicates('tag', keep='last').set_index('tag')
cols = ['#6baed6', '#3182bd', '#08519c', '#08306b']; x = np.arange(len(CFG))
fig, axs = plt.subplots(1, 2, figsize=(7.2, 2.9))
for ax, met, lab in [(axs[0], 'DA', 'DA$_{300}$ (% of occupied hours)'), (axs[1], 'ASE', 'ASE$_{1000,250}$ (% of floor area)')]:
    ax.axvspan(2.5, 6.45, color='0.94', zorder=0, lw=0)
    for (c, name, _), col in zip(CL, cols):
        ax.plot(x, [m.loc['%s_%s' % (c, k), met] for k, _ in CFG], '-o', color=col, ms=4, lw=1.2, label=name, zorder=3)
    ax.set_xticks(x); ax.set_xticklabels([l.replace(' ', '\n', 1) for _, l in CFG]); ax.set_ylabel(lab); ax.set_xlim(-0.45, 6.45)
axs[0].set_ylim(50, 93); axs[1].set_ylim(0, 62)
axs[0].set_title('The backing sets the daylight level'); axs[1].set_title('Moving the textile mainly cuts direct sun')
axs[0].legend(loc='lower left', handlelength=1.5)
axs[0].text(4.5, 91.5, 'with backing', ha='center', va='top', fontsize=7, color='0.35')
for ax, L in zip(axs, 'ab'): ax.text(-0.2, 1.06, L, transform=ax.transAxes, fontweight='bold', fontsize=10)
fig.tight_layout(w_pad=2.5); fig.savefig(os.path.join(OUT, 'fig8_layers_climates.png')); plt.close(fig)

# Fig. 9
t = pd.read_csv(os.path.join(RESULTS, 'sun_in_view.csv')).drop_duplicates(['weather', 'model', 'view'], keep='last')
fig, axs = plt.subplots(1, 4, figsize=(7.2, 3.1), sharey=True)
fig.subplots_adjust(left=0.15, right=0.99, bottom=0.17, top=0.74, wspace=0.10); y = np.arange(len(CFG))[::-1]
for ax, (c, name, key) in zip(axs, CL):
    s = t[t.weather.str.contains(key) & t.weather.str.contains('TMYx') & (t.view == 'B')].set_index('model')
    clear = np.array([s.loc[k, 'sun_clear_inview_pct'] for k, _ in CFG]); tex = np.array([s.loc[k, 'sun_textile_inview_pct'] for k, _ in CFG])
    ax.barh(y, clear, color='#b2182b', height=0.66, label='Sun seen clear')
    ax.barh(y, tex, left=clear, color='#f4a582', height=0.66, label='Sun seen through the textile')
    ax.axhline(3.5, color='0.6', lw=0.6, ls=(0, (2, 2))); ax.set_title(name); ax.set_xlim(0, 33); ax.set_xticks([0, 10, 20, 30])
axs[0].set_yticks(y); axs[0].set_yticklabels([l for _, l in CFG])
fig.text(0.57, 0.02, 'Hours with the sun in the field of view (% of occupied hours)', ha='center', fontsize=9)
h, l = axs[0].get_legend_handles_labels()
fig.legend(h, l, loc='upper left', bbox_to_anchor=(0.15, 0.905), ncol=2, handlelength=1.2)
fig.text(0.01, 0.975, 'Moving the textile filters the sun but does not hide it (window-facing seat B)', ha='left', va='top', fontsize=9)
fig.savefig(os.path.join(OUT, 'fig9_sun_in_view.png')); plt.close(fig)
print('->', OUT)
