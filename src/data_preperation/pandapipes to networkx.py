#### AUTHOR Tim Jacob  #####


import pandas as pd
import geopandas as gpd
import os
import networkx as nx
import matplotlib.pyplot as plt
import numpy as np

load_directory = r'h:\code\ma_jacob_tim\data\inputs\pp_simulation_Weil_am_Rhein'
save_directory = r'h:\code\ma_jacob_tim\data\inputs\networkx_Weil_amRhein'

####### TIMESTEP regarded is on Dez 13 - line 30 in CSV files ##########


############################################################          NODE DATA         ############################################################

##### raw node data
nodes_raw_file_path = os.path.join(load_directory, 'df_junc_index.csv')
nodes_raw = pd.read_csv(nodes_raw_file_path)  
nodes_raw = nodes_raw.drop(columns=['type'])
nodes_raw[['geo_ID', 'type']] = nodes_raw['name'].str.split(' : ', expand=True)
nodes_raw['type'] = nodes_raw['type'].apply(lambda x: 'return' if pd.notnull(x) and 'Rücklauf' in x else ('supply' if pd.notnull(x) and 'Vorlauf' in x else x))
nodes_raw = nodes_raw.drop(columns=['tfluid_k','pn_bar','height_m', 'in_service'])

##### raw geodata
geojson_file_path = os.path.join(load_directory, 'subnet_junctions.geojson')
nodes_geodata = gpd.read_file(geojson_file_path)
nodes_geodata[['x','y']] = nodes_geodata['geometry'].apply(lambda geom: pd.Series([geom.x, geom.y]))


#### Node results
nodes_pressure_file_path = os.path.join(load_directory, 'df_junc_prsr.csv')
nodes_pressure = pd.read_csv(nodes_pressure_file_path, skiprows=range(1, 30), nrows=1)  
nodes_pressure = nodes_pressure.T
nodes_pressure=nodes_pressure.reset_index(drop=True)

nodes_temperature_file_path = os.path.join(load_directory, 'df_junc_temp.csv')
nodes_temperature = pd.read_csv(nodes_temperature_file_path, skiprows=range(1, 30), nrows=1)  
nodes_temperature = nodes_temperature.T
nodes_temperature=nodes_temperature.reset_index(drop=True)

nodes_data = nodes_raw
nodes_data = nodes_data.drop(columns=['name'])
nodes_data['p_bar'] = nodes_pressure
nodes_data['T_K'] = nodes_temperature
nodes_data['x'] = nodes_geodata['x']
nodes_data['y'] = nodes_geodata['y']
nodes_data.insert(0, 'ID', range(1, len(nodes_data) + 1))
nodes_data['geo_ID'] = nodes_data['geo_ID'].str.replace('J', '', regex=False)
nodes_data['geo_ID'] = nodes_data['geo_ID'].astype('float')
nodes_data['ID'] = nodes_data['ID'].astype('float')
nodes_data['note'] = ''
intermediate_nodes  = nodes_data.iloc[-3:]
nodes_data=nodes_data.iloc[:447]
nodes_data = pd.concat([nodes_data, intermediate_nodes])


for index, row in nodes_data.iterrows():
    if row['p_bar'] < 7.0:
        nodes_data.at[index, 'type'] = 'return'  # Set 'type' to 'return'
    elif row['p_bar'] > 7.0:
        nodes_data.at[index, 'type'] = 'supply'  # Set 'type' to 'supply'


############################################################          PRODUCER DATA      ##########################################################

### adds producer data as it needs some more intermediate nodes for proper simulation 
producer_data = [
    {'geo_ID': 493, 'note': 'producer GS', 'x': 396495.93835753424, 'y': 5272202.336295676},
    {'geo_ID': 494, 'note': 'producer GS', 'x': 396496.41745174385, 'y': 5272202.36750116},
    {'geo_ID': 495, 'note': 'producer RS', 'x': 396567.2927407374, 'y': 5272220.741561157},
    {'geo_ID': 496, 'note': 'producer RS', 'x': 396566.78523168166, 'y': 5272220.705664395},
    {'geo_ID': 497, 'note': 'producer OIL', 'x': 396519.203, 'y': 5272672.832 },
    {'geo_ID': 498, 'note': 'producer OIL',  'x': 396517.290, 'y': 5272674.247},
    {'geo_ID': 493.5, 'note': 'producer GS intermediate', 'x': 396496.18, 'y': 5272202.36},
    {'geo_ID': 495.5, 'note': 'producer RS Intermediate', 'x': 396567.05, 'y': 5272220.73},
    {'geo_ID': 320.5, 'note': 'producer OIL Intermediate', 'x': 396516.76, 'y': 5272672.26}
]
for item in producer_data:
    nodes_data.loc[nodes_data['geo_ID'] == item['geo_ID'], 'note'] = item['note']
    nodes_data.loc[nodes_data['geo_ID'] == item['geo_ID'], 'x'] = item['x']
    nodes_data.loc[nodes_data['geo_ID'] == item['geo_ID'], 'y'] = item['y']

# those nodes shouldnt be aggregated but arent connected to a producer component directly
geo_id_mapping = {
    493.5: 499,
    495.5: 500,
    320.5: 501
}

nodes_data['geo_ID'] = nodes_data['geo_ID'].replace(geo_id_mapping)
nodes_data.loc[nodes_data['geo_ID']==320,'note'] = 'producer intermediate'
nodes_data.loc[nodes_data['geo_ID']==408,'note'] = 'producer intermediate'
nodes_data['geo_ID'] = nodes_data['geo_ID'].astype(int)
############################################################          PIPES DATA         ############################################################

###pipe massflow
pipes_mdot_file_path = os.path.join(load_directory, 'df_pipe_massflow_from.csv')
pipes_mdot = pd.read_csv(pipes_mdot_file_path, skiprows=range(1, 30), nrows=1)  
pipes_mdot = pipes_mdot.T
pipes_mdot=pipes_mdot.reset_index(drop=True)

###pipe return_temp
pipes_return_temp_file_path = os.path.join(load_directory, 'df_pipe_temp_to.csv')
pipes_return_temp = pd.read_csv(pipes_return_temp_file_path, skiprows=range(1, 30), nrows=1)  
pipes_return_temp = pipes_return_temp.T
pipes_return_temp=pipes_return_temp.reset_index(drop=True)


pipes_raw_file_path = os.path.join(load_directory, 'df_pipe_index.csv')
pipes_raw = pd.read_csv(pipes_raw_file_path)  

# Remove 'P' from the name column
# pipes_raw['name'] = pipes_raw['name'].str.replace('P', '', regex=False)

pipes_raw[['note', 'type']] = pipes_raw['name'].str.extract(r'(\d+)?\s*:\s*(.*)')

# Fill 'note' with the original name only if it doesn't contain a number
pipes_raw['note'] = pipes_raw.apply(
    lambda row: row['name'] if pd.isnull(row['note']) or not str(row['note']).isdigit() else row['note'],
    axis=1
)

# Set 'type' based on the condition
pipes_raw['type'] = pipes_raw['type'].apply(lambda x: 'return' if pd.notnull(x) and 'Rücklauf' in x else ('supply' if pd.notnull(x) and 'Vorlauf' in x else x))

# Drop the original 'name' column if no longer needed
pipes_raw = pipes_raw.drop(columns=['name','std_type', 'sections', 'in_service','k_mm','qext_w'])

#  from_junction  to_junction  length_km  diameter_m  k_mm  loss_coefficient  alpha_w_per_m2k  text_k  qext_w  type   ID #

# pipes_raw['from_junction_ID'] = pipes_raw['from_junction'].apply(get_id_from_geo_id)
# pipes_raw['to_junction_ID'] = pipes_raw['to_junction'].apply(get_id_from_geo_id)

### pipe massflow
pipes_mdot_file_path = os.path.join(load_directory, 'df_pipe_massflow_from.csv')
pipes_mdot = pd.read_csv(pipes_mdot_file_path, skiprows=range(1, 30), nrows=1)  
pipes_mdot = pipes_mdot.T
pipes_mdot=pipes_mdot.reset_index(drop=True)

###pipe return_temp
pipes_return_temp_file_path = os.path.join(load_directory, 'df_pipe_temp_to.csv')
pipes_return_temp = pd.read_csv(pipes_return_temp_file_path, skiprows=range(1, 30), nrows=1)  
pipes_return_temp = pipes_return_temp.T
pipes_return_temp=pipes_return_temp.reset_index(drop=True)


pipes_data = pipes_raw
pipes_data['mdot'] = pipes_mdot
pipes_data['return_temp'] = pipes_return_temp


##### some of the pipes have opposite directions and a negative massflow, this needs to be fixed 

for index, row in pipes_data.iterrows():
    if row['mdot'] < 0:
        # Switch from_junction and to_junction
        pipes_data.at[index, 'from_junction'], pipes_data.at[index, 'to_junction'] = row['to_junction'], row['from_junction']
        # Update mdot to be positive
        pipes_data.at[index, 'mdot'] = abs(row['mdot'])



###############################################################        CONSUMER              #########################################


pipes_data.to_csv(os.path.join(save_directory, 'pipes_data.csv'), index=False)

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

consumer_raw.reset_index(drop=True, inplace=True)
consumer_data = consumer_raw
consumer_return_temp_file_path = os.path.join(load_directory, 'df_hex_temp_to.csv')
consumer_return_temp = pd.read_csv(consumer_return_temp_file_path, skiprows=range(1, 30), nrows=1)  
consumer_return_temp = consumer_return_temp.T

consumer_return_temp=consumer_return_temp.reset_index(drop=True)
consumer_data['return_temp'] = consumer_return_temp
consumer_data=consumer_data.drop(columns=['loss_coefficient', 'in_service'])


# Identify geo_IDs with empty 'x' values
nodes_without_pos = nodes_data[nodes_data['x'].isnull()]['geo_ID'].tolist()




###########################################################################################################################################
#############################################                           ###################################################################
#############################################     NETWORKX ANALYSIS     ###################################################################
#############################################                           ###################################################################
###########################################################################################################################################



#######################################       SET UP GRAPH FROM PP DATA       ######################################################

G = nx.DiGraph()

### Create nodes from nodes_data 
                      
for index, row in nodes_data.iterrows():
    G.add_node(row['geo_ID'], p_bar=row['p_bar'],T_k=row['T_K'], type=row['type'],pos=(row['x'],row['y']), note = row['note'])
    

#### create supply/return an intersection edges 
for index, row in pipes_data.iterrows():
    G.add_edge(row['from_junction'], row['to_junction'], 
               type=row['type'],
               length_km=row['length_km'],
               diameter_m=row['diameter_m'],
               loss_coefficient=row['loss_coefficient'],
               alpha_w_per_m2k=row['alpha_w_per_m2k'],
               return_temp=row['return_temp'],
               mdot=row['mdot'],
               note=row['note'])


#### create consumer edges 
for index, row in consumer_data.iterrows():
    G.add_edge(row['from_junction'], row['to_junction'], 
               type= 'consumer',
               return_temp=row['return_temp'],
               mdot=row['controlled_mdot_kg_per_s'],
               Q_Watt=row['qext_w'],
               name=row['name'])
    


#######################################      UPDATE GEOPOSITION OF NODES       ######################################################
nodes_without_pos = nodes_data[nodes_data['x'].isnull()]['geo_ID'].tolist()
for node in nodes_without_pos:
    predecessors = list(G.predecessors(node))
    successors = list(G.successors(node))
    neighbors = predecessors + successors
    if neighbors:
        # Get positions of neighbor nodes that are not empty
        neighbor_positions = [G.nodes[neighbor]['pos'] for neighbor in neighbors if G.nodes[neighbor].get('pos')]

        if neighbor_positions:
            # Calculate the mean position
            mean_position = np.mean(neighbor_positions, axis=0)
            G.nodes[node]['pos'] = mean_position + 3
            # Update nodes_data DataFrame with new x and y positions
            nodes_data.loc[nodes_data['geo_ID'] == node, 'x'] = mean_position[0]  # Update x position
            nodes_data.loc[nodes_data['geo_ID'] == node, 'y'] = mean_position[1]  # Update y position

 
#######################################       UPDATE CONSUMER NODES       ######################################################

for index, row in consumer_data.iterrows():
    G.add_edge(row['from_junction'], row['to_junction'], 
               type='consumer',
               return_temp=row['return_temp'],
               mdot=row['controlled_mdot_kg_per_s'],
               Q_Watt=row['qext_w'],
               name=row['name'])

    # Update the 'note' attribute of the 'from_junction' node
    G.nodes[row['from_junction']]['note'] = 'consumer'
    
    # Update the 'note' attribute of the 'to_junction' node
    G.nodes[row['to_junction']]['note'] = 'consumer'

    # Update the nodes_data DataFrame for 'from_junction'
    nodes_data.loc[nodes_data['geo_ID'] == row['from_junction'], 'note'] = 'consumer'
    
    # Update the nodes_data DataFrame for 'to_junction'
    nodes_data.loc[nodes_data['geo_ID'] == row['to_junction'], 'note'] = 'consumer'
    
edge_types = {}
for u, v, data in G.edges(data=True):
    from_node_type = G.nodes[u].get('type')
    to_node_type = G.nodes[v].get('type')
    
    # Determine the edge type based on connected nodes
    if from_node_type == 'supply' or to_node_type == 'supply':
        edge_type = 'supply'
    elif from_node_type == 'return' or to_node_type == 'return':
        edge_type = 'return'
    else:
        edge_type = None  # or some default value if needed

    # Assign the type to the edge
    G.edges[u, v]['type'] = edge_type
    edge_types[(u, v)] = edge_type  # Store the edge type for updating DataFrame

# Update the pipes_data DataFrame with the edge types
pipes_data['type'] = pipes_data.apply(lambda row: edge_types.get((row['from_junction'], row['to_junction']), None), axis=1)



nodes_data.to_csv(os.path.join(save_directory, 'nodes_data.csv'), index=False)
pipes_data.to_csv(os.path.join(save_directory, 'pipes_data.csv'), index=False)
consumer_data.to_csv(os.path.join(save_directory, 'consumer_data.csv'), index=False)


