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
season = 'summer'

current_dir = os.path.dirname(os.path.abspath(__file__))
sys.path.append(os.path.join(current_dir, ".."))

repo_dir = os.path.join(current_dir, "../..")
with open(os.path.join(current_dir, "../..", "data/directories.json"), 'r') as json_file:
    directories = json.load(json_file)
    
load_directory = directories[f'preprocessed_simulation_data_full_day_{season}']
supply_temp = pd.read_csv(os.path.join(load_directory, 'updated_df_junc_temp.csv'))


supply_temp.columns = supply_temp.iloc[0]  # Set the first row as the header
supply_temp = supply_temp[1:]  # Remove the first row from the DataFrame

supply_temp = supply_temp.astype(float) - 273.15
# Renaming the specified columns
supply_temp = supply_temp.rename(columns={
    'J493': 'CHP Plant',
    'J495': 'Gas Boiler',
    'J498': 'Oil/Biomass Plant'
})

# Reset index if needed
supply_temp.reset_index(drop=True, inplace=True)


plt.figure(figsize=(8, 6))

# Plot each of the renamed columns
plt.plot(supply_temp.index, supply_temp['CHP Plant'], label='CHP Plant', linewidth=1.5, color='green')
plt.plot(supply_temp.index, supply_temp['Gas Boiler'], label='Gas Boiler', linewidth=1, color='orange')
plt.plot(supply_temp.index, supply_temp['Oil/Biomass Plant'], label='Oil/Biomass Boiler*', linewidth=1.5, color='blue')

# Add vertical line at timestep 34
plt.axvline(x=34, color='red', linestyle='--', label='Time step for RLS')

plt.xlabel('t', fontsize=18, labelpad=1)
plt.ylabel('Temperature (°C)', fontsize=18)
time_steps_range = np.arange(len(supply_temp['Gas Boiler']))
x_ticks = list(range(0, len(time_steps_range), 20))

# Ensure the last index is included for the end time label
if x_ticks[-1] != len(time_steps_range) - 1:
    x_ticks.append(len(time_steps_range) - 1)

# Generate time labels (HH:MM)
x_labels = []
for i in x_ticks:
    hours = (i * 15) // 60
    minutes = (i * 15) % 60
    label = f"{hours:02d}:{minutes:02d}"
    x_labels.append(label)

# Set first and last labels with date
if season == 'winter':
    x_labels[0] = '14.12.22\n00:00'
    x_labels[-1] = '14.12.22\n23:45'
elif season == 'summer':
    x_labels[0] = '05.08.22\n00:00'
    x_labels[-1] = '05.08.22\n23:45'

# Apply ticks and labels
plt.xticks(ticks=x_ticks, labels=x_labels)

# Adjust label position for start and end
for label in plt.gca().get_xticklabels():
    if '00:00' in label.get_text() or '23:45' in label.get_text():
        label.set_y(label.get_position()[1] - 0.02)

# Hide the 0 and 0.0 y-tick labels
ax = plt.gca()
for label in ax.get_yticklabels():
    if label.get_text() == '0' or label.get_text() == '0.0':
        label.set_visible(False)

# Adjust axis line thickness
ax.spines['bottom'].set_linewidth(1.2)
ax.spines['left'].set_linewidth(1.2)
ax.spines['right'].set_linewidth(1.2)
ax.spines['top'].set_linewidth(1.2)

# Major and minor ticks
plt.tick_params(axis='both', which='major', length=7, width=1)
plt.tick_params(axis='both', which='minor', length=3, width=1)

# Set minor ticks on both top and bottom axes
plt.minorticks_on()

# Adjust the tick direction
plt.tick_params(axis='x', which='both', direction='in', top=True, bottom=True, length=5)

# Set the x and y limits
plt.xlim(time_steps_range[0], time_steps_range[-1])
plt.tick_params(axis='both', labelsize=14) 

# Add the legend
#plt.legend(fontsize=14, loc='lower right')

# Define the path for saving the plot
plots_directory = os.path.join(repo_dir, 'plots', 'simulation_inputs')

# Save the figure
plt.savefig(os.path.join(plots_directory, f'supply_temp_original_model_{season}.png'))
