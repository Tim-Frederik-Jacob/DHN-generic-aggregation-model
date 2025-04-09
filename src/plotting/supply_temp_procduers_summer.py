import matplotlib
import numpy as np
import pandas as pd
import sys
import os
import json
import matplotlib.pyplot as plt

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
    
load_directory = directories['preprocessed_simulation_data_full_day_summer']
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
plt.plot(supply_temp.index, supply_temp['CHP Plant'], label='CHP Plant')
plt.plot(supply_temp.index, supply_temp['Gas Boiler'], label='Gas Boiler')
plt.plot(supply_temp.index, supply_temp['Oil/Biomass Plant'], label='Oil/Biomass Plant')

# Adding labels and title
plt.xlabel('t')
plt.ylabel('Temperature (°C)')


# Adding the legend
plt.legend()  # Adding title for the legend

# Set y-axis ticks to display only 5 values
y_values = supply_temp[['CHP Plant', 'Gas Boiler', 'Oil/Biomass Plant']].values.flatten()
plt.xticks(ticks=[0, len(supply_temp)-1], labels=['04.08.22 00:00', '04.08.22 23:45'])
plt.grid(which='both', linestyle='--', linewidth=0.7) 
plt.minorticks_on()  # Enable minor ticks

# Set specific y-ticks for better alignment
plt.yticks([20,30,40,50,60,70,80,90])  # Set specific major ticks
plt.gca().yaxis.set_minor_locator(plt.MultipleLocator(10))  


plots_directory = os.path.join(repo_dir, 'plots')
# Save the figure
plt.savefig(os.path.join(plots_directory, 'supply_temp_original_model_summer.png')) 