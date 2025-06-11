### AUTHOR TIM JACOB ###


#* this code sets up a Graph from  the pandapipes simulation results of Weil am Rhein Network (Measurementdat from Dez 23)
#* a reduced Network is created with the following properties :
#* deleted demandless consumers, delete empty end of line pipes, in line placement of the consumers (short connection pipes from main pipe are aggregated), deleted Blind-nodes
#* NOTE: this algorithm doenst aggregate any consumers yet, its just for preparation for the following aggregation model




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
from aggregation_functions import segmential_aggregation

EmpData_path= 'h:\code\ma_jacob_tim\data'
sys.path.append(EmpData_path)
import EmpData as ED


json_directory = r'h:\code\ma_jacob_tim\data'
json_file_path = os.path.join(json_directory, 'directories.json')
with open(json_file_path, 'r') as json_file:
    directories = json.load(json_file)



load_directory = directories['initial_config_network_data']
save_directory = directories['preprocessed_Network_data']


pipes_file_path = os.path.join(load_directory, 'pipes_data.csv')
nodes_file_path = os.path.join(load_directory, 'nodes_data.csv')
consumer_file_path = os.path.join(load_directory, 'consumer_data.csv')

pipes_data = pd.read_csv(pipes_file_path)   
nodes_data = pd.read_csv(nodes_file_path)   
consumer_data = pd.read_csv(consumer_file_path)   

G = nx.DiGraph()

### Create nodes from nodes_data 
                      
for index, row in nodes_data.iterrows():
    G.add_node(row['geo_ID'], 
               p_bar=row['p_bar'],
               T_k=row['T_K'], 
               type=row['type'],
               pos=(row['x'],row['y']), 
               note = row['note'])
    

#### create supply/return  edges 
for index, row in pipes_data.iterrows():
    G.add_edge(row['from_junction'], row['to_junction'], 
               type=row['type'],
               length_m=row['length_km']*1000,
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
    
##############################  FUNCTIONS ############################# 


def plot_graph(G):
    # Create lists for node colors and sizes
    node_colors = []
    node_sizes = []
    edge_colors = []
    
    for u, v, data in G.edges(data=True):
        if data['type'] == 'supply':
            edge_colors.append('red')
        elif data['type'] == 'return':
            edge_colors.append('blue')
        elif data['type'] == 'consumer':
            edge_colors.append('orange')    
        else:
            edge_colors.append('gray')  # Default color for other types, if needed
            
    for node, data in G.nodes(data=True):
        if data['note'] == 'consumer':
            node_colors.append('orange')
            node_sizes.append(50) 
        elif isinstance(data['note'], str) and 'producer' in data['note'].lower() and 'intermediate' in data['note'].lower():
            node_colors.append('purple')
            node_sizes.append(50)  
        elif isinstance(data['note'], str) and 'producer' in data['note'].lower():
            node_colors.append('green')
            node_sizes.append(200) 
        else:
            node_colors.append('lightblue') 
            node_sizes.append(50)   

    # Draw the graph with specified edge colors and node attributes
    position = {node: data['pos'] for node, data in G.nodes(data=True)}
    nx.draw(G, position, with_labels=False, node_color=node_colors, node_size=node_sizes, font_size=12, edge_color=edge_colors)
    
    # Show the plot
    plt.show()

#################### START AGGREGATION PREPERATION PROCESS #######################
supply_nodes = [node for node, data in G.nodes(data=True) if data['type'] == 'supply']
H = G.subgraph(supply_nodes)
F = H.to_undirected()
plot_graph(F)
pre_total_sum = G.number_of_edges() + G.number_of_nodes()


############################################ SET FIXED NODES THAT CANT BE AGGREATED ##################################################################

fixed_nodes = []
for node, data in G.nodes(data=True):
    note = data['note']
    if isinstance(note, str) and 'producer' in note:
        fixed_nodes.append({**data, 'geo_ID': node})
fixed_node_ids = [item['geo_ID'] for item in fixed_nodes]


###  define bidrectional Line by marking the nodes between producers (direct path)

bidirectional_line_nodes  = [12, 170, 169, 13, 14, 171, 409, 321, 336, 412, 354, 443, 8, 166] #### these nodes are hardcoded, howeever they shouldnt change as those are geo-IDs
fixed_node_ids.extend(bidirectional_line_nodes)

### Create Subgraph with only supply nodes

supply_nodes = [node for node, data in G.nodes(data=True) if data['type'] == 'supply']

H = G.subgraph(supply_nodes)

#############################################     DELETE CONSUMER WITHOUT DATA      ###################################################################
empty_consumer_nodes = []

while True:
    nodes_to_remove = []  # List to store nodes to be removed

    for node in list(G.nodes()):  # Convert to list to avoid modifying the graph while iterating
        if G.degree(node) == 1 and node not in fixed_node_ids:
            nodes_to_remove.append(node)

    if not nodes_to_remove:
        break

    for node in nodes_to_remove:
        G.remove_node(node)  # Remove each node in the list

#############################################     DELETE SEGMENTS IN PIPES        #########################################################

segment_nodes = []

for node in G.nodes():
    # Check if the degree is 2
    if G.degree(node) == 2 and node not in fixed_node_ids:
        # Check if the node is not connected to any consumer edge in G
        is_connected_to_consumer = any(
            G.edges[edge]['type'] == 'consumer' for edge in G.edges(node)
        )
        if not is_connected_to_consumer:
            segment_nodes.append(node)
         
for node in segment_nodes:
    predecessors = list(G.predecessors(node))
    successors = list(G.successors(node))
    
    # Check if there is at least one predecessor and one successor
    if predecessors and successors:
        N1 = predecessors[0]  
        N2 = node             
        N3 = successors[0]    
        
        # Check if the types of the predecessor and successor are the same
        if G.nodes[N1]['type'] == G.nodes[N3]['type']:
            segmential_aggregation(G, N1, N2, N3)
            
         



####################################  #########     CHANGE DIRECTION OF EDGES WITH NEGATIVE MASSFLOW   #########################################################

for node in G.nodes():
    if G.degree(node) == 2 and len(list(G.predecessors(node))) == 2:
        # Get the incoming edges
        incoming_edges = list(G.in_edges(node))

        for u, v in incoming_edges:  # u is the predecessor, v is the node
            # Check if the 'mdot' attribute is negative
            if G[u][v]['mdot'] < 0:
                # Convert 'mdot' to positive
                G[u][v]['mdot'] = abs(G[u][v]['mdot'])
                
                G.add_edge(v, u, **G[u][v])  # Copy other edge attributes if needed
                # Remove the current edge
                G.remove_edge(u, v)


for node in G.nodes():
    if G.degree(node) == 2 and len(list(G.successors(node))) == 2:
        # Get the incoming edges
        incoming_edges = list(G.in_edges(node))

        for u, v in incoming_edges:  # u is the predecessor, v is the node
            # Check if the 'mdot' attribute is negative
            if G[u][v]['mdot'] < 0:
                # Convert 'mdot' to positive
                G[u][v]['mdot'] = abs(G[u][v]['mdot'])
                
                G.add_edge(v, u, **G[u][v])  # Copy other edge attributes if needed
                # Remove the current edge
                G.remove_edge(u, v)

 #############################  in_line_aggregation for consumer , deleting the supply/return Edges that are shorter than 50 m ##############################

supply_nodes = [node for node, data in G.nodes(data=True) if data['type'] == 'supply']

H = G.subgraph(supply_nodes)
consumer_branch_nodes = []
for node in H.nodes():
    if H.degree(node) == 3:

        successors = list(H.successors(node))
        
        if any(H.nodes[succ].get('note') == 'consumer' for succ in successors) and node not in fixed_nodes:
            consumer_branch_nodes.append(node)

for branch_node in consumer_branch_nodes:
  
    successors = list(H.successors(branch_node))
    C1_supply = branch_node
    C2_supply = None
    C3_supply = None

    consumer_nodes = [succ for succ in successors if H.nodes[succ].get('note') == 'consumer']
    non_consumer_nodes = [succ for succ in successors if H.nodes[succ].get('note') is None]

    if len(consumer_nodes) == 1:
        C2_supply = consumer_nodes[0] 
        if G[C1_supply][C2_supply]['length_m'] <= 50: 
            C2_return= list(G.successors(C2_supply))[0]
            C1_return =list(G.successors(C2_return))[0]
            consumer_attributes  = G[C2_supply][C2_return]
            G.remove_edge(C1_supply,C2_supply)
            G.remove_edge(C2_return,C1_return)
            G.remove_edge(C2_supply,C2_return)
            G.add_edge(C1_supply, C1_return, **consumer_attributes)
            G.remove_node(C2_supply)
            G.remove_node(C2_return)
            G.nodes[C1_supply]['note'] = ('consumer.1')
            G.nodes[C1_return]['note'] = ('consumer.1')
            
    elif len(consumer_nodes) == 0 or len(consumer_nodes) == 2:
        continue  
   

### change consumer nodes- note to consumer 

for node, data in G.nodes(data=True):
    if data.get('note') == 'consumer.1':
        G.nodes[node]['note'] = 'consumer'  # Change 'note' to 'consumer'
        G.nodes[node]['aggregation_status'] = 'in_line_aggregation'  # Add new attribute


#### delete consumers taht have always 0 demand over the whoel measurement data


# leave_nodes_to_delete = [40, 197 ,38, 194, 195, 37]
# for node in leave_nodes_to_delete:
#      G.remove_node(node)


total_sum = G.number_of_edges() + G.number_of_nodes()

print(f'aggregation preparation process already deleted {pre_total_sum - total_sum} elements \naggragation Depth is : [{str((1 - total_sum / pre_total_sum) * 100)[:5]}%]')




#! #################### SAVE NEW NETWORK DATA ################################


aggregated_edge_data = []

for u, v, attributes in G.edges(data=True):
    # Check if the edge type is not 'consumer'
    if attributes.get('type') != 'consumer':
        # dictionary for the edge data
        edge_info = {
            'from_junction': u,
            'to_junction': v,
            'type': attributes.get('type', None),  # Adjust if 'type' is stored differently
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
            'Q_Watt': attributes.get('Q_Watt', None),
            'mdot' : attributes.get('mdot', None),
            'name': attributes.get('name', None)
        }
        consumer_edge_data.append(edge_info) 

aggregated_consumer_data = pd.DataFrame(consumer_edge_data)

aggregated_pipe_data.to_csv(os.path.join(save_directory, 'aggregated_pipe_data.csv'), index=False)
aggregated_node_data.to_csv(os.path.join(save_directory, 'aggregated_node_data.csv'), index=False)
aggregated_consumer_data.to_csv(os.path.join(save_directory, 'aggregated_consumer_data.csv'), index=False)   







