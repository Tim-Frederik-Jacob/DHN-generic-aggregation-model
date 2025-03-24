import json
import os
# Define your directories with notes

# Define the directory for the JSON file
json_directory = r'h:\code\ma_jacob_tim\data'
json_file_path = os.path.join(json_directory, 'directories.json')
os.makedirs(json_directory, exist_ok=True)

directories = {
    "Original_simulation_results": r'data\Weil_am_Rhein\Simulation_Sadman\Simulation_data',
    "Original_simulation_network_data": r'data\Weil_am_Rhein\Simulation_Sadman\Network_data',
    "measurement_data": r'data\Weil_am_Rhein\measurement_data\unprepared_data',
    "prepared_measurement_data": r'data\Weil_am_Rhein\measurement_data\prepared_data',
    "preprocessed_Network_data": r'data\Weil_am_Rhein\preprocessed_network\Network_data',
    "preprocessed_simulation_data_full_day": r'data\Weil_am_Rhein\preprocessed_network\Simulation_data',
    "preprocessed_simulation_data_single_timestep": r'data\Weil_am_Rhein\preprocessed_network\Simulation_data\single_timestep',
    
    "aggregated_Network_data": r'data\Weil_am_Rhein\aggregated_Network\Network_data',
    "aggregated_Network_simulation_results_single_timstep": r'data\Weil_am_Rhein\aggregated_Network\Simulation_data\single_timestep',
    "aggregated_Network_simulation_results_full_day": r'data\Weil_am_Rhein\aggregated_Network\Simulation_data\full_day',
    

    "miminmal_example_aggregated_network_data": r'data\minimal example\aggregated_network_data',
    "miminmal_example_simulation_results": r'\data\minimal example\original_network_simulation_results'
    
}
# Write the directories to the JSON file
with open(json_file_path, 'w') as json_file:
    json.dump(directories, json_file, indent=4)