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



mdot_calibration= pd.read_csv(os.path.join(load_measurements_directory, 'consumer_flowrate_dec13.csv'),encoding='ISO-8859-1')
mdot_calibration['sum'] = mdot_calibration.iloc[:, 1:].sum(axis=1)

mdot_low= pd.read_csv(os.path.join(load_directory_low, 'mdot_splitted.csv'))
mdot_low['sum'] = mdot_low.iloc[:, 1:].sum(axis=1)

mdot_middle= pd.read_csv(os.path.join(load_directory_middle, 'mdot_splitted.csv'))
mdot_middle['sum'] = mdot_middle.iloc[:, 1:].sum(axis=1)

mdot_full= pd.read_csv(os.path.join(load_directory_full, 'mdot_splitted.csv'))
mdot_full['sum'] = mdot_full.iloc[:, 1:].sum(axis=1)

plt.figure(figsize=(8, 6))
plt.plot(mdot_calibration.index, mdot_calibration['sum'], label='mdot profile dec13', color='green', marker='')
#plt.plot(mdot_low.index, mdot_low['sum'], label='mdot splitted low', color='blue', marker='')
#plt.plot(mdot_middle.index, mdot_middle['sum'], label='mdot splitted middle', color='red', marker='')
plt.plot(mdot_full.index, mdot_full['sum'], label='mdot splitted full', color='yellow', marker='')
plt.axvline(x=34, color='red', linestyle='--', label='Representative load state')
plt.xlabel('t')
plt.ylabel('kg/s')
plt.xticks(ticks=[0, len(mdot_calibration.index)-1], labels=['14.12.22 00:00', '14.12.22 23:45'])
plt.legend()
plt.grid()
# Define the path to the plots directory
plots_directory = os.path.join(repo_dir, 'plots')
# Save the figure
plt.savefig(os.path.join(plots_directory, 'massflow_profile_winter_total.png')) 