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
    
load_directory = directories['aggregated_Network_full_depth_simulation_results_full_day']
load_measurements_directory = directories['prepared_measurement_data']

pres_pump_massflow = pd.read_csv(os.path.join(load_directory, 'df_pump_massflow.csv'))
mass_pump_massflow = pd.read_csv(os.path.join(load_measurements_directory, 'producer_supply_flowrate_dec13.csv'))
consumer_massflow = pd.read_csv(os.path.join(load_directory, 'df_hex_mdot_from.csv'))
consumer_massflow['sum']= consumer_massflow.sum(axis=1)
mass_pump_massflow['sum']=mass_pump_massflow.iloc[:, 1:].sum(axis=1)-mass_pump_massflow["HZ_Römerstrasse"]
massflow = pd.DataFrame()
massflow['mass_pump']= mass_pump_massflow['sum']
massflow['pres_pump']= pres_pump_massflow
massflow['producer_sum'] = mass_pump_massflow['sum'] + pres_pump_massflow.iloc[:, 0]
massflow['consumer'] = consumer_massflow['sum']
massflow.index = range(0, len(massflow))


# Plotting
plt.figure(figsize=(10, 5))
plt.plot(massflow.index, massflow['pres_pump'], label='Pressure Pump mass flow', color='blue', marker='o')
plt.plot(massflow.index, massflow['consumer'], label='Total consumer mass flow ', color='orange', marker='s')
plt.plot(massflow.index, massflow['producer_sum'], label='Total producer mass flow', color='green', marker='^')

# Add a vertical line at timestep 34
plt.axvline(x=34, color='red', linestyle='--', label='Representative load state')

plt.title('massflowrates')
plt.xlabel('Timestep')
plt.ylabel('Massflow kg/s')
plt.legend()
plt.grid()
# Define the path to the plots directory
plots_directory = os.path.join(repo_dir, 'plots')

# Ensure the plots directory exists
if not os.path.exists(plots_directory):
    os.makedirs(plots_directory)

# Save the figure
plt.savefig(os.path.join(plots_directory, 'massflow_plot_full_agg.png')) 