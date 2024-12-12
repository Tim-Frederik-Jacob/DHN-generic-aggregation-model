import pandas as pd
import geopandas as gpd
import os

load_directory = r'h:\code\ma_jacob_tim\data\inputs\pp_simulation_Weil_am_Rhein'
save_directory = r'h:\code\ma_jacob_tim\data\inputs\networkx_Weil_amRhein'




############################################################          NODE DATA         ############################################################

##### raw node data
nodes_raw_file_path = os.path.join(load_directory, 'df_junc_index.csv')
nodes_raw = pd.read_csv(nodes_raw_file_path)  

##### raw geodata
geojson_file_path = os.path.join(load_directory, 'subnet_junctions.geojson')
nodes_geodata = gpd.read_file(geojson_file_path)

#### prepare raw node_data
nodes_raw['name'] = nodes_raw['name'].str.replace('J', '', regex=False)
#nodes_raw = nodes_raw[~nodes_raw['name'].str.contains('\.1|\.5')]
nodes_raw = nodes_raw.drop(columns=['type'])
nodes_raw[['ID', 'type']] = nodes_raw['name'].str.extract(r'(\d+)?\s*:\s*(.*)')
nodes_raw['ID'] = nodes_raw['ID'].fillna(nodes_raw['name'])
nodes_raw['type'] = nodes_raw['type'].apply(lambda x: 'return' if pd.notnull(x) and 'Rücklauf' in x else ('supply' if pd.notnull(x) and 'Vorlauf' in x else x))
nodes_raw = nodes_raw.drop(columns=['name'])
nodes_raw = nodes_raw.drop(columns=['height_m', 'in_service'])
nodes_raw = nodes_raw[['ID', 'type']]

#### prepare geodata and merge them into 1 df
nodes_geodata[['x', 'y']] = nodes_geodata['geometry'].apply(lambda geom: pd.Series([geom.x, geom.y]))

nodes_raw['ID'] = pd.to_numeric(nodes_raw['ID'], errors='coerce')
nodes_raw_filtered = nodes_raw[nodes_raw['ID'].notnull()]
nodes_raw_filtered['ID'] = nodes_raw_filtered['ID'].astype(int)
nodes_raw_geo = pd.merge(nodes_raw_filtered, nodes_geodata[['Junction_ID', 'x', 'y']], left_on='ID', right_on='Junction_ID', how='left')


################ this is hardcoded for producer , the coordinates are just fill ins
nodes_without_id_Data = {
    'ID' : [493,494,495,496,497,498],
    'p_bar' : [5.83345768584702,5.80332765284721,5.76427635271516,5.72938380786001,5.82579854919968,5.88208145937104],
    'T_k' : [376.318,376.411,376.381,376.413,376.062,374.942],
    # 'x' : [39635.0,39636.0,39637.0,39638.0,39639.0,39640],
    # 'y' : [5272388.0,5272387.0,5272386.0,5272385.0,5272384.0,5272383.0],
    'type': ['producer'] * 6
}
nodes_without_id = pd.DataFrame(nodes_without_id_Data)
# ID # type # x-coord # y-coord#
nodes_raw_geo = nodes_raw_geo.drop(columns=['Junction_ID'])


#node_pressure
nodes_pressure_file_path = os.path.join(load_directory, 'df_junc_prsr.csv')
nodes_pressure = pd.read_csv(nodes_pressure_file_path, skiprows=range(1, 30), nrows=1)  
nodes_pressure = nodes_pressure.T


#node_temp
nodes_temperature_file_path = os.path.join(load_directory, 'df_junc_temp.csv')
nodes_temperature = pd.read_csv(nodes_temperature_file_path, skiprows=range(1, 30), nrows=1)  
nodes_temperature = nodes_temperature.T

nodes_simulated = nodes_raw_geo
nodes_temperature=nodes_temperature.reset_index(drop=True)
nodes_simulated['T_k'] = nodes_temperature

nodes_pressure=nodes_pressure.reset_index(drop=True)
nodes_simulated['p_bar'] = nodes_pressure
nodes_simulated = pd.concat([nodes_simulated, nodes_without_id], axis=0)
nodes_simulated.to_csv(os.path.join(save_directory, 'nodes_simulated.csv'), index=False)
nodes_raw_geo.to_csv(os.path.join(save_directory, 'nodes_raw_geodata.csv'), index=False)

##################### nodes_simulated    ###########
#  ID    type              x             y         T_k      p_bar

############################################################          PIPE DATA         ############################################################

pipes_raw_file_path = os.path.join(load_directory, 'df_pipe_index.csv')
pipes_raw = pd.read_csv(pipes_raw_file_path)  

# Remove 'P' from the name column
# pipes_raw['name'] = pipes_raw['name'].str.replace('P', '', regex=False)

pipes_raw[['ID', 'type']] = pipes_raw['name'].str.extract(r'(\d+)?\s*:\s*(.*)')

# Fill 'ID' with the number or the original name if there's no number
pipes_raw['ID'] = pipes_raw['ID'].fillna(pipes_raw['name'])

# Set 'type' based on the condition
pipes_raw['type'] = pipes_raw['type'].apply(lambda x: 'return' if pd.notnull(x) and 'Rücklauf' in x else ('supply' if pd.notnull(x) and 'Vorlauf' in x else x))

# Drop the original 'name' column if no longer needed
pipes_raw = pipes_raw.drop(columns=['name','std_type', 'sections', 'in_service'])

#  from_junction  to_junction  length_km  diameter_m  k_mm  loss_coefficient  alpha_w_per_m2k  text_k  qext_w  type   ID #

###pipe massflow
pipes_mdot_file_path = os.path.join(load_directory, 'df_pipe_massflow_from.csv')
pipes_mdot = pd.read_csv(pipes_mdot_file_path, skiprows=range(1, 30), nrows=1)  
pipes_mdot = pipes_mdot.T

###pipe return_temp
pipes_return_temp_file_path = os.path.join(load_directory, 'df_pipe_temp_to.csv')
pipes_return_temp = pd.read_csv(pipes_return_temp_file_path, skiprows=range(1, 30), nrows=1)  
pipes_return_temp = pipes_return_temp.T
pipes_return_temp=pipes_return_temp.reset_index(drop=True)

pipes_simulated = pipes_raw
pipes_simulated['mdot'] = pipes_mdot
pipes_mdot=pipes_mdot.reset_index(drop=True)

pipes_simulated['return_temp'] = pipes_return_temp
pipes_simulated=pipes_simulated.drop(columns=['k_mm', 'qext_w'])

pipes_simulated.to_csv(os.path.join(save_directory, 'pipes_simulated.csv'), index=False)
############################################################          PRODUCER DATA         ############################################################




############################################################          CONSUMER DATA         ############################################################

heatexchanger_raw_file_path = os.path.join(load_directory, 'df_hex_index.csv')
heatexchanger_raw = pd.read_csv(heatexchanger_raw_file_path)
flowcontrol_raw_file_path = os.path.join(load_directory, 'flow_control.csv')
flowcontrol_raw = pd.read_csv(flowcontrol_raw_file_path)

# Merge the DataFrames to find matching rows
merged_df = pd.merge(heatexchanger_raw, flowcontrol_raw, 
                     left_on=['from_junction', 'to_junction'], 
                     right_on=['from_junction', 'to_junction'], 
                     how='inner')

# Remove matching rows from both DataFrames
heatexchanger_filtered = heatexchanger_raw[~heatexchanger_raw['to_junction'].isin(merged_df['to_junction'])]
flowcontrol_filtered = flowcontrol_raw[~flowcontrol_raw['from_junction'].isin(merged_df['from_junction'])]

# Create new DataFrame with 'from_junction' from flowcontrol_raw and 'to_junction' from heatexchanger_raw
consumer_raw = pd.DataFrame({
    'from_junction': flowcontrol_filtered['from_junction'],
    'to_junction': heatexchanger_filtered['to_junction'],
    'name': flowcontrol_filtered['name'],  # Preserve the 'name' column
    'controlled_mdot_kg_per_s': flowcontrol_filtered['controlled_mdot_kg_per_s'],
    'qext_w': heatexchanger_filtered['qext_w'],
    'loss_coefficient': heatexchanger_filtered['loss_coefficient'],
    'in_service': heatexchanger_filtered['in_service']
})

# Optionally, reset the index if needed
consumer_raw.reset_index(drop=True, inplace=True)
consumer_simulated = consumer_raw
consumer_return_temp_file_path = os.path.join(load_directory, 'df_hex_temp_to.csv')
consumer_return_temp = pd.read_csv(consumer_return_temp_file_path, skiprows=range(1, 30), nrows=1)  
consumer_return_temp = consumer_return_temp.T

consumer_return_temp=consumer_return_temp.reset_index(drop=True)
consumer_simulated['return_temp'] = consumer_return_temp
consumer_simulated=consumer_simulated.drop(columns=['loss_coefficient', 'in_service'])
consumer_simulated.to_csv(os.path.join(save_directory, 'consumer_simulated.csv'), index=False)







