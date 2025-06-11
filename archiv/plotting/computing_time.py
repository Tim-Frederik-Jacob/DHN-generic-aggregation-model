import matplotlib
import numpy as np
import pandas as pd
import sys
import os
import json
import matplotlib.pyplot as plt
import scienceplots

plt.style.use(['science','no-latex'])
plt.rcParams.update({
    "text.usetex": True,
    "font.family": "serif",  # Uses LaTeX's default serif font (Computer Modern)
})
matplotlib.use("pgf")
matplotlib.rcParams.update(
    {
        "pgf.texsystem": "pdflatex",
        "font.family": "serif",
        "text.usetex": True,
        "pgf.rcfonts": False,
    }
)


current_dir = os.path.dirname(os.path.abspath(__file__))
sys.path.append(os.path.join(current_dir, ".."))

repo_dir = os.path.join(current_dir, "../..")
with open(os.path.join(current_dir, "../..", "data/directories.json"), 'r') as json_file:
    directories = json.load(json_file)
    
columns = ['season', 'unprepared\n config', 'calibrated\n config', 'low depth\n(25 %)', 'middle depth\n(55%)', 'full depth\n(80.3%)']
times_winter = pd.DataFrame([
    ['winter', 743, 141, 112, 80, 44],
    ['summer', 716, 143, 113, 76, 45]
], columns=columns)

# Config labels
configs = columns[1:]
num_configs = len(configs)

# Values
winter_vals = times_winter.loc[times_winter['season'] == 'winter', configs].values.flatten()
summer_vals = times_winter.loc[times_winter['season'] == 'summer', configs].values.flatten()

# Bar positions: one per config, with offset for winter/summer bars
x = np.arange(num_configs)
bar_width = 0.1
offset = bar_width / 2

# Plot
fig, ax = plt.subplots(figsize=(14, 6))
ax.bar(x - offset, winter_vals, width=bar_width, color='black', label='Winter day')
ax.bar(x + offset, summer_vals, width=bar_width, color='red', label='Summer day')

# X-ticks: one per config
ax.set_xticks(x)
ax.set_xticklabels(configs, ha='center', fontsize=16)
ax.tick_params(axis='x', direction='out', pad=10)

# Axis & styling
ax.set_ylabel('Computational Time in pandapipes (s)', fontsize=18)
ax.set_ylim(0, max(winter_vals.max(), summer_vals.max()) * 1.15)
ax.spines['bottom'].set_linewidth(1.2)
ax.legend(fontsize=14)
plt.tick_params(axis='y', labelsize=18) 
# Save
plots_directory = os.path.join(repo_dir, 'plots', 'computing_time')
os.makedirs(plots_directory, exist_ok=True)
plt.tight_layout()
plt.savefig(os.path.join(plots_directory, 'computing_times.png'), dpi=300)
