#### AUTHOR Tim Jacob  #####
import pandas as pd
import geopandas as gpd
import os
import networkx as nx
import matplotlib.pyplot as plt
import numpy as np

load_directory = r'h:\code\ma_jacob_tim\data\outputs\Weil_am_Rhein\Simulation_agg_V0'
save_directory = r'h:\code\ma_jacob_tim\data\outputs\Weil_am_Rhein\Simulation_agg_V0\result_plot'
load_directory_measurements = r'h:\code\ma_jacob_tim\data\inputs\pp_simulation_Weil_am_Rhein'
save_directory_measurements = r'h:\code\ma_jacob_tim\data\inputs\pp_simulation_Weil_am_Rhein'

# Load the DataFrames
df_junc_index = pd.read_csv(f'{load_directory}\\df_junc_index.csv')
df_junc_temp = pd.read_csv(f'{load_directory}\\df_junc_temp.csv', header=None)
df_junc_prsr = pd.read_csv(f'{load_directory}\\df_junc_prsr.csv', header=None)

# Extract the names from df_junc_index
junction_names = df_junc_index['name'].values

# Insert the names as the first row in df_junc_temp
df_junc_temp = pd.DataFrame(np.vstack([junction_names, df_junc_temp.values]), 
                            index=['name'] + df_junc_temp.index.tolist(), 
                            columns=df_junc_temp.columns)

# Insert the names as the first row in df_junc_prsrs
df_junc_prsr = pd.DataFrame(np.vstack([junction_names, df_junc_prsr.values]), 
                             index=['name'] + df_junc_prsr.index.tolist(), 
                             columns=df_junc_prsr.columns)

# Delete the first and third rows (index 0 and 2, respectively)
df_junc_temp = df_junc_temp.drop(index=[0])
df_junc_prsr = df_junc_prsr.drop(index=[0])

# Save the updated DataFrames without the deleted rows
df_junc_temp.to_csv(f'{save_directory}\\updated_df_junc_temp.csv', index=False)
df_junc_prsr.to_csv(f'{save_directory}\\updated_df_junc_prsr.csv', index=False)

################ update measurements data
# # Load the DataFrames
# df_junc_index = pd.read_csv(f'{load_directory_measurements}\\df_junc_index.csv')
# df_junc_temp = pd.read_csv(f'{load_directory_measurements}\\df_junc_temp.csv', header=None)
# df_junc_prsr = pd.read_csv(f'{load_directory_measurements}\\df_junc_prsr.csv', header=None)

# df_junc_index['name'] = df_junc_index['name'].astype(str).str.split(' : ').str[0]
# # Extract the names from df_junc_index
# junction_names = df_junc_index['name'].values
# df_junc_temp[0] = df_junc_temp[0].astype(str).str.split(' : ').str[0]
# # Insert the names as the first row in df_junc_temp
# df_junc_temp = pd.DataFrame(np.vstack([junction_names, df_junc_temp.values]), 
#                             index=['name'] + df_junc_temp.index.tolist(), 
#                             columns=df_junc_temp.columns)

# # Insert the names as the first row in df_junc_prsrs
# df_junc_prsr = pd.DataFrame(np.vstack([junction_names, df_junc_prsr.values]), 
#                              index=['name'] + df_junc_prsr.index.tolist(), 
#                              columns=df_junc_prsr.columns)

# # Delete the first and third rows (index 0 and 2, respectively)
# df_junc_temp = df_junc_temp.drop(index=[0])
# df_junc_prsr = df_junc_prsr.drop(index=[0])
# # Save the updated DataFrames without the deleted rows
# df_junc_temp.to_csv(f'{save_directory_measurements}\\updated_df_junc_temp.csv', index=False)
# df_junc_prsr.to_csv(f'{save_directory_measurements}\\updated_df_junc_prsr.csv', index=False)
