import networkx as nx
import sys
import matplotlib.pyplot as plt
import numpy as np
import re
import pandas as pd
import matplotlib.pyplot as plt
import sympy as sp
import os
import json
import math

json_directory = r'h:\code\ma_jacob_tim\data'
json_file_path = os.path.join(json_directory, 'directories.json')
with open(json_file_path, 'r') as json_file:
    directories = json.load(json_file)


def pandapipes_to_networkx(load_directory,time_step):
    ### node data
    nodes_index_data = pd.read_csv(os.path.join(load_directory, 'df_junc_index.csv'))
    nodes_temp_data = pd.read_csv(os.path.join(load_directory, 'updated_df_junc_temp.csv'), skiprows=range(1, time_step), nrows=1).T
    nodes_prsr_data = pd.read_csv(os.path.join(load_directory, 'updated_df_junc_prsr.csv'), skiprows=range(1, time_step), nrows=1).T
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
    
    
    ### pipe data
    pipes_index_data = pd.read_csv(os.path.join(load_directory, 'df_pipe_index.csv'))
    pipes_returntemp_data = pd.read_csv(os.path.join(load_directory, 'df_pipe_temp_to.csv'), skiprows=range(1, time_step), nrows=1).T
    pipes_massflow_data = pd.read_csv(os.path.join(load_directory, 'df_pipe_massflow_from.csv'), skiprows=range(1, time_step), nrows=1).T
    
    pipes_returntemp_data.columns = ['return_temp'] 
    pipes_massflow_data.columns = ['mdot']  
    
    pipes_data = pd.concat([pipes_index_data.reset_index(drop=True), 
                              pipes_returntemp_data.reset_index(drop=True), 
                              pipes_massflow_data.reset_index(drop=True)], axis=1)
    
    pipes_data['from_junction'] = pipes_data['from_junction'].astype(int)
    pipes_data['to_junction'] = pipes_data['to_junction'].astype(int)
    
    
    ### consumer data 
    heatexchanger_raw_file_path = os.path.join(load_directory, 'df_hex_index.csv')
    heatexchanger_raw = pd.read_csv(heatexchanger_raw_file_path)
    flowcontrol_raw_file_path = os.path.join(load_directory, 'df_flow_control_index.csv')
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
    consumer_data=consumer_data.iloc[:-3]
    
    return (nodes_data,pipes_data,consumer_data)


def networkx_to_pandapipes(G):
    
        ## edges 

    aggregated_edge_data = []

    for u, v, attributes in G.edges(data=True):
        # Check if the edge type is not 'consumer'
        if attributes.get('type') != 'consumer':
            # dictionary for the edge data
            edge_info = {
                'from_junction': u,
                'to_junction': v,
                'type': attributes.get('type', None),  # Adjust if 'type' is stored differently
                'length_km': attributes.get('length_km', None),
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
                'name': attributes.get('name', None)
            }
            consumer_edge_data.append(edge_info) 

    aggregated_consumer_data = pd.DataFrame(consumer_edge_data)
    
    return aggregated_pipe_data,aggregated_node_data,aggregated_consumer_data
