import pandas as pd
import numpy as np
import os
import json
import matplotlib.pyplot as plt
import sys



current_dir = os.path.dirname(os.path.abspath(__file__))
sys.path.append(os.path.join(current_dir, ".."))

repo_dir = os.path.join(current_dir, "../..")
with open(os.path.join(current_dir, "../..", "data/directories.json"), 'r') as json_file:
    directories = json.load(json_file)
    
save_directory = directories['prepared_measurement_data']

# demand_file_path = os.path.join(repo_dir, directories['measurement_data'], 'consumer_demand_proportional_split_dec13.csv')
# demand_extend_file_path = os.path.join(repo_dir, directories['measurement_data'], 'dotQ.csv')
# supply_temp_file_path = os.path.join(repo_dir, directories['measurement_data'], 'consumer_sup_temp_dec13.csv')
# supply_temp_extend_file_path = os.path.join(repo_dir, directories['measurement_data'], 'supply_temp.csv')
# return_temp_file_path = os.path.join(repo_dir, directories['measurement_data'], 'consumer_rtn_temp_dec13.csv')
# return_temp_extend_file_path = os.path.join(repo_dir, directories['measurement_data'], 'return_temp.csv')

# demand_data = pd.read_csv(demand_file_path)   
# demand_extend_data = pd.read_csv(demand_extend_file_path)  
# demand_extend_data = demand_extend_data.drop(demand_data.index[-1]).reset_index(drop=True)
# supply_temp_data = pd.read_csv(supply_temp_file_path)   
# supply_temp_extend_data = pd.read_csv(supply_temp_extend_file_path) 
# supply_temp_extend_data = supply_temp_extend_data.drop(supply_temp_data.index[-1]).reset_index(drop=True)  
# return_temp_data = pd.read_csv(return_temp_file_path)   
# return_temp_extend_data = pd.read_csv(return_temp_extend_file_path)   
# return_temp_extend_data = return_temp_extend_data.drop(return_temp_data.index[-1]).reset_index(drop=True)  

# demand_data = demand_data.drop(demand_data.index[-1])
# demand_data = demand_data.reset_index(drop=True)

# demand_extend_data = demand_extend_data.reset_index(drop=True)
# demand_prepared = pd.concat([demand_data, demand_extend_data], ignore_index=False ,axis = 1)
# demand_prepared.to_csv(os.path.join(save_directory, "demand_prepared.csv"), index=False)


# supply_temp_data = supply_temp_data.reset_index(drop=True)
# supply_temp_extend_data = supply_temp_extend_data.reset_index(drop=True)
# supply_temp_prepared = pd.concat([supply_temp_data, supply_temp_extend_data], ignore_index=False ,axis = 1)
# supply_temp_prepared.to_csv(os.path.join(save_directory, "supply_temp_prepared.csv"), index=False)

# return_temp_data = return_temp_data.reset_index(drop=True)
# return_temp_extend_data = return_temp_extend_data.reset_index(drop=True)
# return_temp_prepared = pd.concat([return_temp_data, return_temp_extend_data], ignore_index=False ,axis = 1)
# return_temp_prepared.to_csv(os.path.join(save_directory, "return_temp_prepared.csv"), index=False)

demand_prepared_file_path = os.path.join(repo_dir, directories['prepared_measurement_data'], 'demand_prepared.csv')
demand_prepared = pd.read_csv(demand_prepared_file_path)   
supply_temp_prepared_file_path = os.path.join(repo_dir, directories['prepared_measurement_data'], 'supply_temp_prepared.csv')
supply_temp_prepared = pd.read_csv(supply_temp_prepared_file_path)
return_temp_prepared_file_path = os.path.join(repo_dir, directories['prepared_measurement_data'], 'return_temp_prepared.csv')
return_temp_prepared = pd.read_csv(return_temp_prepared_file_path)

timestamps = demand_prepared.iloc[:, 0]  
mdot_values = demand_prepared.iloc[:, 1:].values * 1000 / (
    (supply_temp_prepared.iloc[:, 1:].values - return_temp_prepared.iloc[:, 1:].values) * 4186
)
mdot_prepared = pd.DataFrame(mdot_values)
mdot_prepared.insert(0, 'Timestamp', timestamps)
mdot_prepared.to_csv(os.path.join(save_directory, "mdot_prepared.csv"), index=False)