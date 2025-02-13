import json
import os
# Define your directories with notes

# Define the directory for the JSON file
json_directory = r'h:\code\ma_jacob_tim\data'
json_file_path = os.path.join(json_directory, 'directories.json')
os.makedirs(json_directory, exist_ok=True)

directories = {
    "Original_simulation_results": r'h:\code\ma_jacob_tim\data\Weil_am_Rhein\Simulation_Sadman\Simulation_data',
    "Original_simulation_network_data": r'h:\code\ma_jacob_tim\data\Weil_am_Rhein\Simulation_Sadman\Network_data',
    "measurement_data": r'h:\code\ma_jacob_tim\data\Weil_am_Rhein\Simulation_Sadman\measurement_data',
    
    
    "preprocessed_Network_data": r'h:\code\ma_jacob_tim\data\Weil_am_Rhein\preprocessed_network\Network_data',
    "preprocessed_simulation_data": r'h:\code\ma_jacob_tim\data\Weil_am_Rhein\preprocessed_network\Simulation_data',
    
    "aggregated_Network_data": r'h:\code\ma_jacob_tim\data\Weil_am_Rhein\aggregated_Network\Network_data',
    
    
    
    
    
    "miminmal_example_network_data": r'h:\code\ma_jacob_tim\data\inputs\networkx_Weil_amRhein\agg_50_percent',
    "miminmal_example_simulation_results": r'h:\code\ma_jacob_tim\data\inputs\networkx_Weil_amRhein\agg_50_percent'
    
    
    
}

# Write the directories to the JSON file
with open(json_file_path, 'w') as json_file:
    json.dump(directories, json_file, indent=4)