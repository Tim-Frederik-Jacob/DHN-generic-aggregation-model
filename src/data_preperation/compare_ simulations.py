import pandas as pd
import numpy as np
import os
import json
import matplotlib.pyplot as plt

json_directory = r'h:\code\ma_jacob_tim\data'
json_file_path = os.path.join(json_directory, 'directories.json')
with open(json_file_path, 'r') as json_file:
    directories = json.load(json_file)

load_directory = directories['Original_simulation_results']
load_measurements_directory = directories['measurement_data']

pres_pump_massflow = pd.read_csv(os.path.join(load_directory, 'df_pump_massflow.csv'))
mass_pump_massflow = pd.read_csv(os.path.join(load_measurements_directory, 'producer_supply_flowrate_dec13.csv'))
consumer_massflow = pd.read_csv(os.path.join(load_directory, 'df_hex_mdot_from.csv'))
consumer_massflow['sum']= consumer_massflow.sum(axis=1)
mass_pump_massflow['sum']=mass_pump_massflow.iloc[:, 1:].sum(axis=1)
massflow = pd.DataFrame()
massflow['mass_pump']= mass_pump_massflow['sum']
massflow['pres_pump']= pres_pump_massflow
massflow['producer_sum'] = mass_pump_massflow['sum'] + pres_pump_massflow.iloc[:, 0]
massflow['consumer'] = consumer_massflow['sum']
massflow.index = range(0, len(massflow))

# Plotting
plt.figure(figsize=(10, 5))
plt.plot(massflow.index, massflow['pres_pump'], label='Pressure Pump', color='blue')
plt.plot(massflow.index, massflow['consumer'], label='Consumer_sum', color='orange')
plt.plot(massflow.index, massflow['producer_sum'], label='total_producer_sum', color='green')
plt.plot(massflow.index,mass_pump_massflow['sum'], label='massflow_producer_sum', color='black')
plt.title('massflowrates')
plt.xlabel('Timestep')
plt.ylabel('Massflow kg/s')
plt.legend()
plt.grid()
plt.show()