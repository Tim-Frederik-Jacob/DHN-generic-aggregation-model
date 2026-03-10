import matplotlib
import numpy as np
import pandas as pd
import sys
import os
import json
import matplotlib.pyplot as plt
import scienceplots

plt.style.use(['science','no-latex'])
matplotlib.use("pgf")

plt.rcParams.update({
    "text.usetex": True,
    "font.family": "serif",  # Uses LaTeX's default serif font (Computer Modern)
})
matplotlib.rcParams.update(
    {
        "pgf.texsystem": "pdflatex",
        "font.family": "serif",
        "text.usetex": True,
        "pgf.rcfonts": False,
    }
)
season = 'winter'

current_dir = os.path.dirname(os.path.abspath(__file__))
sys.path.append(os.path.join(current_dir, ".."))

repo_dir = os.path.join(current_dir, "../..")
with open(os.path.join(current_dir, "../..", "data/directories.json"), 'r') as json_file:
    directories = json.load(json_file)
    
load_directory = directories[f'preprocessed_simulation_data_full_day_{season}']

load_measurements_directory = directories['prepared_measurement_data']


pres_pump_massflow = pd.read_csv(os.path.join(load_directory, 'df_pump_massflow.csv'))
if season =='summer':
   mass_pump_massflow = pd.read_csv(os.path.join(load_measurements_directory, 'producer_supply_flowrate_aug4.csv'))
if season =='winter':
   mass_pump_massflow = pd.read_csv(os.path.join(load_measurements_directory, 'producer_supply_flowrate_dec13.csv'))
consumer_massflow = pd.read_csv(os.path.join(load_directory, 'df_hex_mdot_from.csv'))
consumer_massflow['sum']= consumer_massflow.sum(axis=1)
if season =='summer':
    mass_pump_massflow['sum']=mass_pump_massflow.iloc[:, 1:].sum(axis=1)-mass_pump_massflow["Gemeinschaftschule"]
    
if season =='winter': 
    mass_pump_massflow['sum']=mass_pump_massflow.iloc[:, 1:].sum(axis=1)-mass_pump_massflow["HZ_Römerstrasse"]
    
massflow = pd.DataFrame()
massflow['mass_pump']= mass_pump_massflow['sum']
massflow['pres_pump']= pres_pump_massflow 
if season == 'summer':
    massflow['pres_pump'] = (massflow['pres_pump'] - mass_pump_massflow["Gemeinschaftschule"]).clip(lower=0)
if season == 'winter': 
    massflow['pres_pump'] = (massflow['pres_pump'] - mass_pump_massflow["HZ_Römerstrasse"]).clip(lower=0)

massflow['producer_sum'] = mass_pump_massflow['sum'] + pres_pump_massflow.iloc[:, 0]
massflow['consumer'] = consumer_massflow['sum']


massflow.index = range(0, len(massflow))


# Plotting

plt.figure(figsize=(18, 6))

# Define the order of stacking
stack_order = ['Real Schule', 'Gemeinschaftschule', 'HZ_Römerstrasse', 'Oil Boiler']
colors = ['orange', 'blue', 'red', 'green']
labels = ['Gas Boiler', 'CHP', 'Biomasse Kessel', 'Oil Boiler']

# Initialize the bottom for stacking
bottom = np.zeros(len(mass_pump_massflow))

# Stacked area plots with increased transparency
for col, color, label in zip(stack_order, colors, labels):
    top = bottom + mass_pump_massflow[col]
    plt.fill_between(massflow.index, bottom, top, label=label, color=color, alpha=0.3)
    bottom = top  # Update bottom for next layer

# Add pressure pump on top with the same transparency
top = bottom + massflow['pres_pump']
if season =='winter':
    plt.fill_between(massflow.index, bottom, top, label='Druckpumpe (bei Biomasse Kessel)', color='purple', alpha=0.3)
if season =='summer':
    plt.fill_between(massflow.index, bottom, top, label='Pressure Pump (CHP Plant)', color='purple', alpha=0.3)
plt.plot(
    massflow.index,
    top,
    label='Verbraucher gesamt',
    color='grey',
    linewidth=2.0,
    linestyle='-'
)
         
#plt.plot(massflow.index, massflow['producer_sum'], label='Producer Total\nConsumer Total ', color='green', marker='',linewidth=1.5)

# Add a vertical line at timestep 34
plt.axvline(x=34, color='red', linestyle='--', label='Zeitschritt für Auslegungspunkt')
plt.xlabel('t',fontsize=18)
plt.ylabel('Massendurchfluss (kg/s)',fontsize=18)
time_steps_range = np.arange(len( massflow['pres_pump']))
# X-axis ticks: every 20th timestep = every 5 hours
# X-axis ticks: every 20th timestep = every 5 hours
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

ax = plt.gca()
for label in ax.get_yticklabels():
    if label.get_text() == '0' or label.get_text() == '0.0':
        label.set_visible(False)
        
ax.spines['bottom'].set_linewidth(1.2)
ax.spines['left'].set_linewidth(1.2)
ax.spines['right'].set_linewidth(1.2)
ax.spines['top'].set_linewidth(1.2)
plt.tick_params(axis='both', which='major', length=7, width=1)  

# Minor ticks on both axes with length 3 for every timestep
plt.tick_params(axis='both', which='minor', length=3, width=1)

# Set the minor ticks for both top and bottom axes (every timestep)
plt.minorticks_on()  # Enable minor ticks

# Apply the changes to the x-axis specifically (top and bottom)
plt.tick_params(axis='x', which='both', direction='in', top=True, bottom=True, length=5)
plt.xlim(massflow.index[0], massflow.index[-1])
plt.ylim(bottom=0)
if season == 'winter':
   plt.legend(fontsize=14, loc='upper center', bbox_to_anchor=(0.592, 1.0),ncol=2)
plt.tick_params(axis='both', labelsize=14) 
#plt.grid()
# Define the path to the plots directory
plots_directory = os.path.join(current_dir)
# Save the figure
print(repo_dir)
plt.savefig(os.path.join(plots_directory, f'massflow_plot_original_model_{season}.png')) 