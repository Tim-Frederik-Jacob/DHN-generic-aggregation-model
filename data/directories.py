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
    
    "unprepared_measurement_data": r'data\Weil_am_Rhein\measurement_data\unprepared_data',
    "prepared_measurement_data": r'data\Weil_am_Rhein\measurement_data\prepared_data',
    "summer_measurement_data": r'data\Weil_am_Rhein\measurement_data\summer_day_data',
    
    "preprocessed_Network_data": r'data\Weil_am_Rhein\preprocessed_network\Network_data',
    "preprocessed_simulation_data_single_timestep": r'data\Weil_am_Rhein\preprocessed_network\Simulation_data\single_timestep',
    "preprocessed_simulation_data_full_day_winter": r'data\Weil_am_Rhein\preprocessed_network\Simulation_data\full_day_winter',
    "preprocessed_simulation_data_full_day_summer": r'data\Weil_am_Rhein\preprocessed_network\Simulation_data\full_day_summer',
    
    #### low depth ####
    "aggregated_Network_data_low_depth": r'data\Weil_am_Rhein\aggregated_Network\low\Network_data',
    "aggregated_Network_low_depth_simulation_results_winter": r'data\Weil_am_Rhein\aggregated_Network\low\Simulation_data\full_day_winter',
    "aggregated_Network_low_depth_simulation_results_summer": r'data\Weil_am_Rhein\aggregated_Network\low\Simulation_data\full_day_summer',
    
    #### middle depth ####
    "aggregated_Network_data_middle_depth": r'data\Weil_am_Rhein\aggregated_Network\middle\Network_data',
    "aggregated_Network_middle_depth_simulation_results_winter": r'data\Weil_am_Rhein\aggregated_Network\middle\Simulation_data\full_day_winter',
    "aggregated_Network_middle_depth_simulation_results_summer": r'data\Weil_am_Rhein\aggregated_Network\middle\Simulation_data\full_day_summer',
    
    #### full depth ####
    "aggregated_Network_data_full_depth": r'data\Weil_am_Rhein\aggregated_Network\full\Network_data',
    "aggregated_Network_full_depth_simulation_results_single_timstep": r'data\Weil_am_Rhein\aggregated_Network\full\Simulation_data\single_timestep',
    "aggregated_Network_full_depth_simulation_results_winter": r'data\Weil_am_Rhein\aggregated_Network\full\Simulation_data\full_day_winter',
    "aggregated_Network_full_depth_simulation_results_summer": r'data\Weil_am_Rhein\aggregated_Network\full\Simulation_data\full_day_summer',
    
    #### custom depth ####
    
    "aggregated_Network_data_custom_depth": r'data\Weil_am_Rhein\aggregated_Network\custom\Network_data',
    "aggregated_Network_custom_depth_simulation_results_winter": r'data\Weil_am_Rhein\aggregated_Network\custom\Simulation_data_winter',
    "aggregated_Network_custom_depth_simulation_results_summer": r'data\Weil_am_Rhein\aggregated_Network\custom\Simulation_data_summer',


    "miminmal_example_aggregated_network_data": r'data\minimal example\aggregated_network_data',
    "miminmal_example_simulation_results": r'data\minimal example\original_network_simulation_results',
    
    
    "simulation_files": r'src\simulation',
    "aggregation_files":  r'src\aggregation',
    "data_processing_files": r'src\data_preperation',
    "plots": r'\plots',
    "empirical_data": r'\data',


    
}
# Write the directories to the JSON file
with open(json_file_path, 'w') as json_file:
    json.dump(directories, json_file, indent=4)