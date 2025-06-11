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
    
load_directory_calibrated = directories['preprocessed_simulation_data_full_day_winter']
load_measurements_directory = directories['prepared_measurement_data']
load_directory_low = directories['aggregated_Network_low_depth_simulation_results_winter']
load_directory_middle = directories['aggregated_Network_middle_depth_simulation_results_winter']
load_directory_full = directories['aggregated_Network_full_depth_simulation_results_winter']
load_directory_custom = directories['aggregated_Network_custom_depth_simulation_results_winter']



demand_calibration= pd.read_csv(os.path.join(load_measurements_directory, 'consumer_demand_dec13.csv'),encoding='ISO-8859-1')
demand_calibration['sum'] = demand_calibration.iloc[:, 1:].sum(axis=1)

demand_low= pd.read_csv(os.path.join(load_directory_low, 'demand_splitted.csv'))
demand_low['sum'] = demand_low.iloc[:, 1:].sum(axis=1)

demand_middle= pd.read_csv(os.path.join(load_directory_middle, 'demand_splitted.csv'))
demand_middle['sum'] = demand_middle.iloc[:, 1:].sum(axis=1)

demand_full= pd.read_csv(os.path.join(load_directory_full, 'demand_splitted.csv'))
demand_full['sum'] = demand_full.iloc[:, 1:].sum(axis=1)

# demand_custom= pd.read_csv(os.path.join(load_directory_custom, 'demand_splitted.csv'))
# demand_custom['sum'] = demand_custom.iloc[:, 1:].sum(axis=1)

plt.figure(figsize=(8, 6))
plt.plot(demand_calibration.index, demand_calibration['sum'], label='Demand original', color='green', marker='')
plt.plot(demand_low.index, demand_low['sum'], label='Demand splitted low', color='blue', marker='')
plt.plot(demand_middle.index, demand_middle['sum'], label='Demand splitted middle', color='red', marker='')
plt.plot(demand_full.index, demand_full['sum'], label='Demand splitted full', color='yellow', marker='')
#plt.plot(demand_custom.index, demand_custom['sum'], label='Demand splitted 15 percent', color='purple', marker='')

plt.axvline(x=34, color='red', linestyle='--', label='Representative load state')

plt.xlabel('t')
plt.ylabel('Demand [Watt]')
plt.xticks(ticks=[0, len(demand_calibration.index)-1], labels=['14.12.22 00:00', '14.12.22 23:45'])
plt.legend()
plt.grid()
# Define the path to the plots directory
plots_directory = os.path.join(repo_dir, 'plots')
# Save the figure
plt.savefig(os.path.join(plots_directory, 'demand_profile_winter_total.png')) 