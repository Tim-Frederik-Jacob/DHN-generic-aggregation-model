##### Author Tim Jacob #####


#### this code sets up a Graph from  the pandapipes simulation results of Weil am Rhein Network from Sadman Noors MastersThesis results (Dez24)
#### The Graph should contain detailled information about the types of the nodes and edges of the network. Since the pandapipes results are lacking some crucial infromation for analyzing the Graph 
#### the Data gets prepared for Networkx. With that some Graph analysis is performed such , that aggregation algorithm on SubGraphs can be carried out later on

import networkx as nx
import sys
import matplotlib.pyplot as plt
import numpy as np
import re
import pandas as pd
import matplotlib.pyplot as plt
import sympy as sp
import os
from aggregation_functions import serial_aggregation , branch_aggregation , segmential_aggregation



load_directory = r'h:\code\ma_jacob_tim\data\inputs\networkx_Weil_amRhein'
save_directory = r'h:\code\ma_jacob_tim\data\inputs\Weil_am_Rhein'


###########################################################################################################################################
##############################################                                     ########################################################
##############################################    PREPARE DATA FROM PANDAPIPES     ########################################################
##############################################                                     ########################################################
###########################################################################################################################################

pipes_file_path = os.path.join(load_directory, 'pipes_data.csv')
nodes_file_path = os.path.join(load_directory, 'nodes_data.csv')
consumer_file_path = os.path.join(load_directory, 'consumer_data.csv')

pipes_data = pd.read_csv(pipes_file_path)   
nodes_data = pd.read_csv(nodes_file_path)   
consumer_data = pd.read_csv(consumer_file_path)   



#######################################       SET UP GRAPH FROM PP DATA       ######################################################

G = nx.DiGraph()

### Create nodes from nodes_data 
                      
for index, row in nodes_data.iterrows():
    G.add_node(row['geo_ID'], p_bar=row['p_bar'],T_k=row['T_K'], type=row['type'],pos=(row['x'],row['y']), note = row['note'])
    

#### create supply/return  edges 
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
    
    




###########################################################################################################################################
##############################################                                     ########################################################
##############################################        AGGREGATION ALGORITHM        ########################################################
##############################################                                     ########################################################
###########################################################################################################################################


count_con = 0   ### this counts whenever a consumer is deleted and is important for consumer Mapping
count_pipe= 0   ### this counts whenever the a pipesegment is deleted or added  (deleted : + , added : - )


#### create consumer mapping dataframe  #######
columns = ['agg_Consumer', 'left Consumer', 'right Consumer','a_left','a_right','left C_altered','right C_altered']
Consumer_mapping = pd.DataFrame(columns=columns)

supply_nodes = [node for node, data in G.nodes(data=True) if data['type'] == 'supply']

H = G.subgraph(supply_nodes)

#############################################     DELETE SEGMENTS IN PIPES        #########################################################

segment_nodes = []

for node in G.nodes():
    # Check if the degree is 2
    if G.degree(node) == 2:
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
        N1 = predecessors[0]  # First predecessor
        N2 = node             # Current node
        N3 = successors[0]    # First successor
        
        # Check if the types of the predecessor and successor are the same
        if G.nodes[N1]['type'] == G.nodes[N3]['type']:
            edge_params = segmential_aggregation(G, N1, N2, N3)
            
            # Remove the edges and add a new edge with aggregated parameters
            G.remove_edge(N1, N2)
            G.remove_edge(N2, N3)
            G.add_edge(N1, N3, **edge_params)
            
            # Remove the current node
            G.remove_node(N2)
            count_pipe += 2


#############################################           PLOT            ############################################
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
        edge_colors.append('yellow')    
    else:
        edge_colors.append('gray')  # Default color for other types, if needed
        
        
for node, data in G.nodes(data=True):
    if data['note'] == 'consumer':
        node_colors.append('yellow')
        node_sizes.append(250)  # Size for consumer nodes
    elif data['note'] == 'producer':
        node_colors.append('green')
        node_sizes.append(700)  # Size for producer nodes (4 times larger than consumer)
    else:
        node_colors.append('lightblue')  # Default color for other nodes
        node_sizes.append(250)  # Default size for other nodes

# Draw the graph with specified edge colors and node attributes
position = {node: data['pos'] for node, data in G.nodes(data=True)}
nx.draw(G, position, with_labels=True, node_color=node_colors, node_size=node_sizes, font_size=10, edge_color=edge_colors)

# Show the plot
plt.show()




while True:

###########################                  CREATE SUBGRAPH WITH ONLY SUPPLY NODES             ###################################

    supply_nodes = [node for node, data in G.nodes(data=True) if data['type'] == 'supply']
    H = G.subgraph(supply_nodes)

    ### first we check the network for branch nodes
    branch_nodes = [node for node in H.nodes if H.degree(node) >= 3]

    ### check network for end of line-nodes

    end_of_line_nodes = [node for node in H.nodes if not list(H.successors(node))]

    # Store paths
    branch_paths=[]  ### path between brnach nodes without a leave node 
    branch_leave_paths=[]
    # Loop through branch nodes
    for branch_node in branch_nodes:
        # All simple paths between branch nodes
        for other_branch_node in branch_nodes:
            if branch_node != other_branch_node:
                paths = list(nx.all_simple_paths(H, source=branch_node, target=other_branch_node, cutoff=10))
                branch_paths.extend(paths)

        # All simple paths between branch nodes and end of line nodes
        for end_node in end_of_line_nodes:
            paths = list(nx.all_simple_paths(H, source=branch_node, target=end_node, cutoff=10))
            for path in paths:
                # Check if the path contains more than one branch node
                if sum(node in branch_nodes for node in path) <= 1:
                    branch_leave_paths.append(path)
    
    ##################################               PRIO 1: SERIAL AGGREGATE PATH BETWEEN BRANCH NODES             ########################################
    
    if any(len(branch_path) >= 3 for branch_path in branch_paths):
        for branch_path in branch_paths:
            if len(branch_path) >= 3:
               C1_supply = branch_path[0]  # First item
               C2_supply = branch_path[1]  # Second item
               C3_supply = branch_path[2]  # Third item
               break  

        for neighbor in G.successors(C1_supply):
            
                if G[C1_supply][neighbor]['type'] == 'consumer':
                   C1_return= neighbor
        for neighbor in G.successors(C2_supply):
             
                if G[C2_supply][neighbor]['type'] == 'consumer':
                   C2_return= neighbor
        for neighbor in G.successors(C3_supply):
    
                if G[C3_supply][neighbor]['type'] == 'consumer':
                   C3_return= neighbor
        
        supply_edge_1_params, return_edge_2_params , C1_new_params, C3_new_params,C1_new, C3_new, a_left, a_right = serial_aggregation(G,C1_supply,C1_return,C2_supply,C2_return,C3_supply,C3_return)
        
        Consumer_mapping.loc[count_con] = [G[C2_supply][C2_return]['Consumer'], G[C1_supply][C1_return]['Consumer'], G[C3_supply][C3_return]['Consumer'], a_left ,a_right ,C1_new ,C3_new]   
        ### remove aggregated edges 
        G.remove_edge(C1_supply,C2_supply)
        G.remove_edge(C2_supply,C3_supply)
        G.remove_edge(C3_return,C2_return)
        G.remove_edge(C2_return,C1_return)
        G.remove_edge(C1_supply,C1_return)
        G.remove_edge(C3_supply,C3_return)

        # Create new edges with parameters
        G.add_edge(C1_supply, C3_supply, **supply_edge_1_params)
        G.add_edge(C3_return, C1_return, **return_edge_2_params)
        G.add_edge(C1_supply, C1_return, **C1_new_params)
        G.add_edge(C3_supply, C3_return, **C3_new_params)
        G.remove_node(C2_supply)
        G.remove_node(C2_return)
                
        count_con += 1
        count_pipe += 2
    
    
    break
    






