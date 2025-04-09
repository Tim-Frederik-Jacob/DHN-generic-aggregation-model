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
    
load_directory_original_network = directories['preprocessed_simulation_data_full_day']
load_directory_aggr_network = directories['aggregated_Network_full_depth_simulation_results']

return_temp_original = pd.read_csv(os.path.join(load_directory_original_network, 'updated_df_junc_temp.csv'))
return_temp_aggr = pd.read_csv(os.path.join(load_directory_aggr_network, 'updated_df_junc_temp.csv'))


return_temp_aggr.columns = return_temp_aggr.iloc[0]
return_temp_aggr = return_temp_aggr[1:]

return_temp_original.columns = return_temp_original.iloc[0]
return_temp_original = return_temp_original[1:]

# Specify the junctions to compare
junctions = ['J408', 'J496', 'J494']

# Extract values for the specified junctions
aggr_values = return_temp_aggr[junctions].astype(float)
original_values = return_temp_original[junctions].astype(float)

# Calculate the differences
differences =  original_values.values - aggr_values.values 

# Create a new DataFrame for differences
differences_df = pd.DataFrame(differences, columns=junctions)

# Plot the differences
plt.figure(figsize=(10, 6))
junctions = ['J408', 'J496', 'J494']
labels = {
    'J408': 'Oil Boiler',
    'J496': 'Realschule',
    'J494': 'Gemeinschaftschule'  
}
for junction in junctions:
    plt.plot(differences_df.index, differences_df[junction], label=labels[junction]) 


plt.title('Difference in return temperature at the production Units - original vs. full aggregation depth')
plt.xlabel('Time Step')
plt.ylabel(r'$T_{original} - T_{aggregated}$')
plt.legend()
plt.grid()
plt.tight_layout()

# Define the path to the plots directory
plots_directory = os.path.join(repo_dir, 'plots')
# Save the figure
plt.savefig(os.path.join(plots_directory, 'return_temp difference.png')) 
