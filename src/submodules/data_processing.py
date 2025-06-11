import pandas as pd
import os
import networkx as nx
from typing import Tuple, Dict ,Any

def pandapipes_to_networkx(load_directory: str) -> Tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """
    Converts pandapipes CSV files (config and simulation data) into DataFrames
    suitable for use with NetworkX. The CSV files must contain ONLY ONE Network state ( 1 timestep)

    Args:
        load_directory (str): Path to the directory containing pandapipes CSV files.

    Returns:
        Tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
            - nodes_data: DataFrame containing node information with columns such as
              ['name' (ID), 'type' (supply/return), 'note' (consumer, producer), 
              'x' (longitude), 'y' (latitude), 'T_K', 'p_bar'].
            - pipes_data: DataFrame containing pipe information with columns such as
              ['name' (ID), 'from_junction' (Node ID), 'to_junction' (Node ID),
              'length_km', 'diameter_m', 'k_mm' (pipe roughness, default 0.01),
              'friction_factor' (additional friction factor), 'qext_w' (Demand, 0 for actual pipes),
              'sections' (default 1), 'type' (supply/return),
              'alpha_w_per_m2k' (heat transfer coefficient), 'return_temp' (K), 'mdot'].
            - consumer_data: DataFrame containing consumer node data with columns such as
              ['from_junction' (Node ID), 'to_junction' (Node ID), 'name' (address),
              'qext_w' (Demand), 'mdot' (kg/s), 'return_temp' (K)].
    Note: 
    """
    #########################################################    node data    ########################################################################
    nodes_index_data = pd.read_csv(os.path.join(load_directory, 'df_junc_index.csv'))
    nodes_temp_data = pd.read_csv(os.path.join(load_directory, 'updated_df_junc_temp.csv'), skiprows=1).T
    nodes_prsr_data = pd.read_csv(os.path.join(load_directory, 'updated_df_junc_prsr.csv'), skiprows=1).T
    nodes_temp_data.columns = ['T_K'] 
    nodes_prsr_data.columns = ['p_bar']  
    nodes_geodata = pd.read_csv(os.path.join(load_directory, 'df_junc_geodata.csv'))
    nodes_data = pd.concat([nodes_index_data.reset_index(drop=True), 
                              nodes_geodata.reset_index(drop=True),
                              nodes_temp_data.reset_index(drop=True), 
                              nodes_prsr_data.reset_index(drop=True)], axis=1)
    nodes_data['name'] = nodes_data['name'].str.replace('J', '', regex=False)
    nodes_data['name'] = nodes_data['name'].astype(int)
    nodes_data = nodes_data[nodes_data['note'] != 'consumer intermediate']
    
    
    #########################################################    pipe data    ########################################################################
    
    pipes_index_data = pd.read_csv(os.path.join(load_directory, 'df_pipe_index.csv'))
    pipes_returntemp_data = pd.read_csv(os.path.join(load_directory, 'df_pipe_temp_to.csv')).T
    pipes_massflow_data = pd.read_csv(os.path.join(load_directory, 'df_pipe_massflow_from.csv')).T
    
    pipes_returntemp_data.columns = ['return_temp'] 
    pipes_massflow_data.columns = ['mdot']  
    
    pipes_data = pd.concat([pipes_index_data.reset_index(drop=True), 
                              pipes_returntemp_data.reset_index(drop=True), 
                              pipes_massflow_data.reset_index(drop=True)], axis=1)
    
    pipes_data['from_junction'] = pipes_data['from_junction'].astype(int)
    pipes_data['to_junction'] = pipes_data['to_junction'].astype(int)
    
    
    #########################################################    consumer data    ########################################################################
    heatexchanger_index_file_path = os.path.join(load_directory, 'df_hex_index.csv')
    heatexchanger_index = pd.read_csv(heatexchanger_index_file_path)
    consumer_name = heatexchanger_index['name']
    flowcontrol_index_file_path = os.path.join(load_directory, 'df_flow_control_index.csv')
    flowcontrol_index = pd.read_csv(flowcontrol_index_file_path)
    
    from_junction = flowcontrol_index['from_junction'].iloc[:-3]
    from_junction = from_junction.reset_index(drop=True)
    
    to_junction = heatexchanger_index['to_junction']
    to_junction = to_junction.reset_index(drop=True)
    
    consumer_demand_file_path = os.path.join(load_directory, 'df_hex_power.csv')
    consumer_demand = pd.read_csv(consumer_demand_file_path)  
    consumer_demand = consumer_demand.T
    consumer_demand = consumer_demand.iloc[:, 0]
    consumer_demand = consumer_demand.reset_index(drop=True)
    
    consumer_massflow_file_path = os.path.join(load_directory, 'df_flwctrl_mdot_from.csv')
    consumer_massflow = pd.read_csv(consumer_massflow_file_path)  
    consumer_massflow = consumer_massflow.T.iloc[:-3]# Get the first value
    consumer_massflow = consumer_massflow.iloc[:, 0]
    consumer_massflow = consumer_massflow.reset_index(drop=True)

    consumer_return_temp_file_path = os.path.join(load_directory, 'df_hex_temp_to.csv')
    consumer_return_temp = pd.read_csv(consumer_return_temp_file_path)  
    consumer_return_temp = consumer_return_temp.T
    consumer_return_temp = consumer_return_temp.iloc[:, 0]
    consumer_return_temp=consumer_return_temp.reset_index(drop=True)
# Create a dictionary to hold the data
    consumer_data_dict = {
        'from_junction': from_junction,
        'to_junction': to_junction,
        'name': consumer_name.reset_index(drop=True),  
        'qext_w': consumer_demand,
        'mdot': consumer_massflow,
        'return_temp': consumer_return_temp,
    }
    
    # Create the DataFrame
    consumer_data = pd.DataFrame(consumer_data_dict)


    
    return (nodes_data,pipes_data,consumer_data)


def networkx_to_pandapipes(G: nx.Graph, consumer_mapping: pd.DataFrame, save_directory: str) -> None:
    """
    Converts a NetworkX graph representing a pipe network into Pandapipes-compatible CSV files.

    Args:
        G (nx.Graph): NetworkX graph where edges represent pipes and nodes represent junctions.
            Edge attributes include pipe properties; consumer edges have type 'consumer'.
        consumer_mapping (pd.DataFrame): DataFrame mapping consumer names to their supply junction IDs.
            Important for load mapping during simulation.
        save_directory (str): Directory path where output CSV files will be saved.

    Returns:
        None: Saves three CSV files ('aggregated_pipe_data.csv', 'aggregated_node_data.csv', 
        'aggregated_consumer_data.csv') and the consumer mapping CSV to `save_directory`.
    """
    
    ## edges 

    aggregated_edge_data = []

    for u, v, attributes in G.edges(data=True):
        # Check if the edge type is not 'consumer'
        if attributes.get('type') != 'consumer':
            # dictionary for the edge data
            edge_info = {
                'from_junction': u,
                'to_junction': v,
                'type': attributes.get('type', None),  
                'length_km': attributes.get('length_m', None)/1000,
                'diameter_m': attributes.get('diameter_m', None),
                'loss_coefficient': attributes.get('loss_coefficient', None),
                'alpha_w_per_m2k': attributes.get('alpha_w_per_m2k', None),
                'return_temp': attributes.get('return_temp', None),
                'mdot': attributes.get('mdot', None),
                'note': attributes.get('note', None)

            }
            aggregated_edge_data.append(edge_info)  


    aggregated_pipe_data = pd.DataFrame(aggregated_edge_data)

    ### node data

    aggregated_node_data = []

    for node, attributes in G.nodes(data=True):
        # dictionary for the node data
        node_info = {
            'geo_ID': node,
            'p_bar': attributes.get('p_bar', None),
            'T_k': attributes.get('T_k', None),
            'type': attributes.get('type', None),
            'x': attributes['pos'][0] if 'pos' in attributes else None,
            'y': attributes['pos'][1] if 'pos' in attributes else None,
            'note': attributes.get('note', None)
            
        }
        aggregated_node_data.append(node_info)  


    aggregated_node_data = pd.DataFrame(aggregated_node_data)

    ### consumer data 

    consumer_edge_data = []

    for u, v, attributes in G.edges(data=True):
        # Check if the edge type is 'consumer'
        if attributes.get('type') == 'consumer':
            # dictionary for the consumer edge data
            edge_info = {
                'from_junction': u,
                'to_junction': v,
                'type': attributes.get('type', None),
                'Q_Watt': attributes.get('Demand', None),
                'mdot' : attributes.get('mdot', None),
                'name': attributes.get('name', None),
                'aggregation_status' : attributes.get('aggregation_status', None)
            }
            consumer_edge_data.append(edge_info) 

    aggregated_consumer_data = pd.DataFrame(consumer_edge_data)
    
    aggregated_pipe_data.to_csv(os.path.join(save_directory, 'aggregated_pipe_data.csv'), index=False)
    aggregated_node_data.to_csv(os.path.join(save_directory, 'aggregated_node_data.csv'), index=False)
    aggregated_consumer_data.to_csv(os.path.join(save_directory, 'aggregated_consumer_data.csv'), index=False)   
    consumer_mapping.to_csv(os.path.join(save_directory, 'consumer_mapping.csv'), index=False)
    
    return 

