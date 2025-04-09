##### Author Tim Jacob #####

import networkx as nx
import sys
import matplotlib.pyplot as plt
import numpy as np
import re
import pandas as pd
import matplotlib.pyplot as plt
import sympy as sp
import os
import osmnx as ox
import json
import math
import geopandas as gpd
from collections import Counter
from aggregation_functions import serial_aggregation , branch_aggregation , segmential_aggregation
from data_processing import pandapipes_to_networkx, networkx_to_pandapipes
#from plots import plot_graph



EmpData_path= 'h:\code\ma_jacob_tim\data'
sys.path.append(EmpData_path)
import EmpData as ED

current_dir = os.path.dirname(os.path.abspath(__file__))
repo_dir = os.path.join(current_dir, "../..")

with open(os.path.join(current_dir, "../../..", "data/directories.json"), 'r') as json_file:
    directories = json.load(json_file)

load_directory = directories['preprocessed_simulation_data_single_timestep']
save_directory = directories['aggregated_Network_data']


#!######################################       functions       ######################################################

def plot_graph(G):
    """
    Plots Graph with different Color settings and geodata from Nodes with a background image.

    Args:
        G (nx.Graph()): directed Graph
    """
    node_colors = []
    node_sizes = []
    edge_colors = []
    
    # Determine edge colors
    for u, v, data in G.edges(data=True):
        if data['type'] == 'supply':
            edge_colors.append('red')
        elif data['type'] == 'return':
            edge_colors.append('blue')
        elif data['type'] == 'consumer':
            edge_colors.append('orange')    
        else:
            edge_colors.append('gray')
    
    # Determine node colors and sizes
    for node, data in G.nodes(data=True):
        if data['note'] == 'consumer':
            node_colors.append('orange')
            node_sizes.append(350) 
        elif isinstance(data['note'], str) and 'producer' in data['note'].lower() and 'intermediate' in data['note'].lower():
            node_colors.append('purple')
            node_sizes.append(250)  
        elif isinstance(data['note'], str) and 'producer' in data['note'].lower():
            node_colors.append('green')
            node_sizes.append(700) 
        else:
            node_colors.append('lightblue') 
            node_sizes.append(250)  

    red_patch = plt.Line2D([0], [0], marker='o', color='w', label='Supply pipes', markerfacecolor='red', markersize=10)
    lightblue_patch = plt.Line2D([0], [0], marker='o', color='w', label='blind element', markerfacecolor='lightblue', markersize=10)
    blue_patch = plt.Line2D([0], [0], marker='o', color='w', label='Return pipes', markerfacecolor='blue', markersize=10)
    orange_patch = plt.Line2D([0], [0], marker='o', color='w', label='Consumer', markerfacecolor='orange', markersize=10)
    green_patch = plt.Line2D([0], [0], marker='o', color='w', label='Producer ', markerfacecolor='green', markersize=10)
    # 
    # plt.legend(handles=[red_patch, orange_patch, green_patch,lightblue_patch], loc='upper left')
    # Create position mapping
    pos = {node: data['pos'] for node, data in G.nodes(data=True)}
    
    # Overlay the NetworkX graph
    nx.draw(G, pos, with_labels=False, node_color=node_colors, node_size=100, font_size=12, edge_color=edge_colors)

    # Show the plot
    plt.show()

#TODO define docstrings with standart PEP 257 and add - > return(param)
def Volume(d, l):
    """ calculate volume of a pipe

    Args:
        d (float): diameter 
        l (float): length 

    Returns:
        Volume : float
    """
    
    r = d / 2
    V = np.pi * (r ** 2) * l  
    return V


def calculate_delay_time(G, node1, node2):
    """ calculate delay_time of a pipe 

    Args:
        :G: 
        :node1: pipe starting node
        :node2: pipe end node

    Returns:
        :delay_time(float): delay time in s
    """
    diameter = G[node1][node2]['diameter_m']
    length = G[node1][node2]['length_m']
    volume = Volume(diameter, length)
    temperature = G.nodes[node1]['T_k']
    rho_water = ED.rho_water(temperature)*1000
    mdot = G[node1][node2]['mdot']
    delay_time = volume * rho_water / mdot
    
    return delay_time

def find_closest_node(G, target_node):
    """
    Finds the closest node to the target_node that is of type 'return'.
    
    Args:
        :G: The graph in which to perform the search.
        :target_node: The node to which the closest node should be found.

    Returns:
        closest_node: The nearest node of type 'return' or None if none is found.
    """
    target_pos = G.nodes[target_node]['pos']
    closest_node = None
    closest_distance = float('inf')

    for node in G.nodes:
        if node != target_node:  
            current_pos = G.nodes[node]['pos']
            distance = math.sqrt((current_pos[0] - target_pos[0]) ** 2 +
                                 (current_pos[1] - target_pos[1]) ** 2)
            # Search for the next node that is of type 'return'
            if G.nodes[node]['type'] == 'return':
                if distance < closest_distance:
                    closest_distance = distance
                    closest_node = node
            # If the found node is of type 'supply', continue searching
            elif G.nodes[node]['type'] == 'supply':
                continue

    return closest_node
def branch_agg_mini_network(G,C2_supply,C3_supply):
    """
    sets up mini network for branch aggregation
    
    input:
    G : Graph
    C2 Supply : supply(consumer)-Node that gets aggregated (from brach into main line), this node lays on the brnach with smaller delay-time
    C3 Supply : supply(consumer)-Node that remains in the network

    output:
    C1_return : corresponding return node to C1_supply node (which is the branch node)
    C2_return : corr. return node to C2_supply
    C3_return : corr. return node to C3_supply
    """
    
    C1_return=None
    C2_return=None
    C3_return=None
    
    C2_return = list(G.successors(C2_supply))[0]        
    C1_return = list(G.successors(C2_return))[0]  
          
    for neighbor in G.predecessors(C1_return):
        if neighbor != C2_return:
            C3_return= neighbor
    
    
    C1_return = list(G.successors(C3_return))[0]
    
    
    
    return C1_return,C2_return,C3_return

def serial_agg_mini_network(G,C1_supply,C2_supply,C3_supply):
    """
    sets up mini network for serial aggregation by checking for neighbors 
    
    input:
    G : Graph
    C1_supply : First Supply Node 
    C2 Supply : middle supply Node ( gets aggregated)
    C3 Supply : Third supply Node

    output:
    C1_return : corresponding return node to C1_supply 
    C2_return : corr. return node to C2_supply
    C3_return : corr. return node to C3_supply
    """
    C1_return=None
    C2_return=None
    C3_return=None
    for neighbor in G.successors(C1_supply):    
        if G[C1_supply][neighbor]['type'] == 'consumer':
             C1_return= neighbor
    for neighbor in G.successors(C2_supply):   
        if G[C2_supply][neighbor]['type'] == 'consumer':
            C2_return= neighbor
    for neighbor in G.successors(C3_supply):
        if G[C3_supply][neighbor]['type'] == 'consumer':
            C3_return= neighbor
    
    
    return C1_return,C2_return,C3_return




def find_branch_and_leave_paths(H):
    """
    scans the supply network Graph to find:
    branch_nodes: all node that have multiple outgoing edges
    leave_nodes: all nodes taht are at the end of a line (degree ==1 )
    branch_paths (paths with no other brnaches between two branch nodes)
    branch_leave_paths: paths between branch_nodes and leave nodes 
    
    Args
    :H: Graph with only supply nodes 
    
    output
    :branch_paths (list): all consecutive nodes in a line between to branch nodes
    :branch_leave_paths (list):all consecutive nodes in a line between a leave and a branch node
    :branch_nodes (list): all branch Nodes 
    :leave_nodes (list): all leave nodes
    
    """
    branch_nodes = [
    node for node in H.nodes 
    if (H.degree(node) >= 3 or 
        ('producer' in H.nodes[node].get('note', '') if isinstance(H.nodes[node].get('note'), str) else False))
    ]  # producer nodes also count as branch nodes 
    branch_nodes.append(8)

    ### check network for end of line-nodes
    # producer nodes are not accounted as end-of-line
    leave_nodes = [
    node for node in H.nodes 
    if not list(H.successors(node)) and 'producer' not in H.nodes[node].get('note', '')
    ]
    
    branch_paths=[]  ### path between branch nodes without a leave node 
    branch_leave_paths=[]
   
    for branch_node in branch_nodes:
        for other_branch_node in branch_nodes:
            if branch_node != other_branch_node:
                paths = list(nx.all_simple_paths(H, source=branch_node, target=other_branch_node, cutoff=20))
                branch_paths.extend(paths)
                if all(H.nodes[node].get('note') == 'consumer' for path in paths for node in path):
                    branch_paths.extend(paths)
                    
        
        for end_node in leave_nodes:
            paths = list(nx.all_simple_paths(H, source=branch_node, target=end_node, cutoff=20))
            for path in paths:
                if sum(node in branch_nodes for node in path) <= 1:
                    branch_leave_paths.append(path)
                    
    branch_paths = [path for path in branch_paths if not any(node in branch_nodes for node in path[1:-1])] # Filter out paths that contain intermediate branch nodes          
        
    ## exclude all branch paths with the node 12 , which marks the node near real and Gemeinschaftsschule. (Those Paths shouldnt be regarded in aggregation process)                
    branch_paths = [path for path in branch_paths if 12 not in path] 
    branch_leave_paths = [path for path in branch_leave_paths if 12 not in path]
    
    return branch_paths, branch_leave_paths ,branch_nodes, leave_nodes



#!######################################       SET UP GRAPH FROM PP DATA       ######################################################

nodes_data,pipes_data,consumer_data = pandapipes_to_networkx(load_directory)

def create_network_graph(nodes_data, pipes_data, consumer_data):
    """
    Create a directed graph from node, pipe, and consumer data.

    Parameters:
    :nodes_data: 
    :pipes_data:
    :consumer_data: 

    Returns:
    :G(nx.DiGraph): The constructed directed graph.
    :consumer_mapping (df): updated consumer_mapping dataframe
    """
    G = nx.DiGraph()

    # Create nodes from nodes_data 
    for index, row in nodes_data.iterrows():
        G.add_node(row['name'], 
                   p_bar=row['p_bar'],
                   T_k=row['T_K'], 
                   type=row['type'],
                   pos=(row['x'], row['y']), 
                   note=row.get('note', 'NaN'))

    # Create supply/return edges 
    for index, row in pipes_data.iterrows():
        G.add_edge(row['from_junction'], row['to_junction'], 
                   type=row['type'],
                   length_m=row['length_km'] * 1000,
                   diameter_m=row['diameter_m'],
                   loss_coefficient=row['loss_coefficient'],
                   alpha_w_per_m2k=row['alpha_w_per_m2k'],
                   return_temp=row['return_temp'],
                   mdot=row['mdot'],
                   note=row['name'])

    # Create consumer edges 
    for index, row in consumer_data.iterrows():
        G.add_edge(row['from_junction'], row['to_junction'], 
                   type='consumer',
                   return_temp=row['return_temp'],
                   mdot=row['mdot'],
                   Demand=row['qext_w'],
                   name=row['name'],
                   aggregation_status=f"C{row['from_junction']}")

    # Create consumer mapping DataFrame
    consumer_mapping = pd.DataFrame(
        [(edge_data['name'], edge_data['aggregation_status']) 
         for _, _, edge_data in G.edges(data=True) 
         if edge_data['type'] == 'consumer'],
        columns=['name', 'aggregation_status']
    )

    return G, consumer_mapping

G, consumer_mapping = create_network_graph(nodes_data, pipes_data, consumer_data)

############################################ SET FIXED NODES THAT CANT BE AGGREATED ##################################################################

fixed_nodes = []
for node, data in G.nodes(data=True):
    note = data['note']
    if isinstance(note, str) and 'producer' in note:
        fixed_nodes.append({**data, 'geo_ID': node})
fixed_node_ids = [item['geo_ID'] for item in fixed_nodes]

###  define bidrectional Line by marking the nodes between producers (direct path)

bidirectional_line_nodes  = [12, 170, 169, 13, 14, 171, 409, 321, 336, 412, 354, 443, 8, 166, 353, 340]
fixed_node_ids.extend(bidirectional_line_nodes)
count_con = 0 



      
###########################################################################################################################################
##############################################                                     ########################################################
##############################################        AGGREGATION ALGORITHM        ########################################################
##############################################                                     ########################################################
###########################################################################################################################################

# percentage_input = input("Please enter final aggregation Depth in % (e.g., 70 for 70%): ")

# # Convert the input to a float
# try:
#     percentage = float(percentage_input) / 100  # Convert to a decimal
# except ValueError:
#     print("Invalid input. Please enter a numeric value.")
#     percentage = 0.5  # Default
    
# consumer_edges = [edge for edge in G.edges(data=True) if edge[2].get('type') == 'consumer']
# number_of_consumer_edges = len(consumer_edges)

###  flags for priority order
prio_0 = False
prio_1 = False
prio_2 = False
prio_3 = False
prio_4 = True

while True:

###########################                  CREATE SUBGRAPH WITH ONLY SUPPLY NODES             ###################################
   

    # consumer_edges = [edge for edge in G.edges(data=True) if edge[2].get('type') == 'consumer']
    # agg_number_of_consumer_edges = len(consumer_edges)
    # if (1 - agg_number_of_consumer_edges / number_of_consumer_edges) >= percentage:
    #        print(f'there are {agg_number_of_consumer_edges} consumer left in the system')
    #        break  
    
    
    supply_nodes = [node for node, data in G.nodes(data=True) if data['type'] == 'supply']

    H = G.subgraph(supply_nodes)

    branch_paths, branch_leave_paths, branch_nodes, leave_nodes = find_branch_and_leave_paths(H)
    
   

#!#################################     PRIO 0: Delete Consumer with Demand = 0 (in the regarded timestep) ########################################  
# delete all Consumers with a Demand = 0 , this can vary with each timestep that is chosen for aggregation Model 
    if not prio_0: 
        
        prio_0_cond= False
        exit_for_loop = False
        for node in H.nodes:
          if exit_for_loop:
             break
          if not exit_for_loop:
             if G.nodes[node]['note'] == 'consumer':
                 for neighbor in G.neighbors(node):
                     if G[node][neighbor]['type'] == 'consumer':
                        if G[node][neighbor].get('Demand', 0) == 0:
                            if H.degree(node) ==2:
                               prio_0_cond = True
                               N1 = list(H.predecessors(node))[0]
                               N2 = node 
                               N3 = list(H.successors(node))[0]
                               segmential_aggregation(G, N1, N2, N3)
                               N2_ret = neighbor 
                               N3_ret = list(G.successors(N2_ret))[0]
                               for neighbor in G.predecessors(N2_ret):
                                   if G[neighbor][N2_ret]['type'] == 'return':
                                        N1_ret= neighbor
                               segmential_aggregation(G, N1_ret, N2_ret, N3_ret)
                               exit_for_loop = True
                               break                            
        if prio_0_cond:
            continue
        if not prio_0_cond:
            prio_0 = True
            continue

#!#################################               PRIO 1: Set every branch node to a consumer node with demand = 0          ########################################   

    if not prio_1:
        prio_1_cond = False
        consumerless_branch_nodes = [node for node in branch_nodes if G.nodes[node].get('note') != 'consumer' and (not isinstance(G.nodes[node].get('note'), str) or 'producer' not in G.nodes[node].get('note'))]
        for node in consumerless_branch_nodes: 
            prio_1_cond = True
            return_node = find_closest_node(G,node)
            G.nodes[node]['note'] = 'consumer'
            G.nodes[return_node]['note'] = 'consumer'
            G.add_edge(node, return_node, 
               type= 'consumer',
               return_temp=G.nodes[return_node]['T_k'],
               mdot= 0,
               Demand=0,
               name= f'intermediate {node},{return_node}',
               aggregation_status= f'C{node}'
               )
            break 
        if prio_1_cond:
           continue
        if not prio_1_cond:
           
         
           prio_1 = True  
           continue


#!#################################      PRIO 2: BRANCH Aggregation of 2 leave end nodes         #####################################

    if not prio_2:
        prio_2_cond = False  
        end_of_line_nodes = [node for node in H.nodes if not list(H.successors(node))]
        branch_node_with_2_leaves = [ node for node in branch_nodes  if sum(1 for neighbor in H.neighbors(node) if neighbor in end_of_line_nodes) == 2]
        for node in branch_node_with_2_leaves:
            prio_2_cond = True
            C1_supply = node
            leave_node_1 = list(H.successors(node))[0]
            leave_node_2 = list(H.successors(node))[1]
            delay_1_check = calculate_delay_time(G, C1_supply, leave_node_1)  
            delay_2_check = calculate_delay_time(G, C1_supply, leave_node_2)  
                
            if delay_1_check < delay_2_check:
                delay_1 = delay_1_check 
                delay_2 = delay_2_check 
                C2_supply = leave_node_1
                C3_supply = leave_node_2
                C1_return = find_closest_node(G,C1_supply)
                C2_return = find_closest_node(G,C2_supply)
                C3_return = find_closest_node(G,C3_supply)
            else:
                delay_2 = delay_1_check 
                delay_1 = delay_2_check 
                C2_supply = leave_node_2
                C3_supply = leave_node_1
                C1_return = find_closest_node(G,C1_supply)
                C2_return = find_closest_node(G,C2_supply)
                C3_return = find_closest_node(G,C3_supply)
            branch_aggregation(G,C1_supply, C1_return, C2_supply, C2_return, C3_supply, C3_return,delay_1,delay_2)    
            break  ### jumps back to beginning of while loop      
    
        if prio_2_cond:
           continue  
    
        if not prio_2_cond:
           prio_2 = True 
           branch_paths, branch_leave_paths, branch_nodes, leave_nodes = find_branch_and_leave_paths(H)
           serial_paths = branch_paths + branch_leave_paths
           for branch_path in serial_paths: 
               if len(branch_path) >= 3 and sum(1 for node in branch_path if G.nodes[node].get('note') == 'consumer') >= 3:
                   prio_3 = False
 
           continue
#!#################################      PRIO 3: SERIAL-AGGREGATION OF All PATHS           #####################################

    if not prio_3:
        prio_3_cond = False  
        serial_paths = branch_paths + branch_leave_paths         
        for branch_path in serial_paths:
            if len(branch_path) >= 3 and sum(1 for node in branch_path if G.nodes[node].get('note') == 'consumer') >= 3:
                C1_supply = branch_path[0]  
                C2_supply = branch_path[1]  
                C3_supply = branch_path[2]  
                C1_return, C2_return, C3_return = serial_agg_mini_network(G, C1_supply, C2_supply, C3_supply)
                serial_aggregation(G, C1_supply, C1_return, C2_supply, C2_return, C3_supply, C3_return)
                count_con += 1
                prio_3_cond = True 
                break
    
        if prio_3_cond:
           continue  
    
        if not prio_3_cond:
           prio_3 = True
           
           prio_2 = False  
           continue
       
#!#################################      PRIO 4: BRANCH AGGREGATION INTO BIDIRECTIONAL LINE            #####################################

    if not prio_4: 
        prio_4_cond = False  
        end_of_line_nodes = [node for node in H.nodes if not list(H.successors(node))]
        for node in end_of_line_nodes:
            C1_supply = list(H.predecessors(node))[0]
            if len(list(H.successors(C1_supply))) == 2:
                prio_4_cond = True
                leave_node_1 = node
                leave_node_2 = [succ for succ in H.successors(C1_supply) if succ != node][0]
                delay_1_check = calculate_delay_time(G, C1_supply, leave_node_1)  
                delay_2_check = calculate_delay_time(G, C1_supply, leave_node_2)  
                if delay_1_check < delay_2_check:
                    delay_1 = delay_1_check 
                    delay_2 = delay_2_check 
                    C2_supply = leave_node_1
                    C3_supply = leave_node_2
                    C1_return = find_closest_node(G,C1_supply)
                    C2_return = find_closest_node(G,C2_supply)
                    C3_return = find_closest_node(G,C3_supply)
                else:
                    delay_2 = delay_1_check 
                    delay_1 = delay_2_check 
                    C2_supply = leave_node_2
                    C3_supply = leave_node_1
                    C1_return = find_closest_node(G,C1_supply)
                    C2_return = find_closest_node(G,C2_supply)
                    C3_return = find_closest_node(G,C3_supply)
                   
                branch_aggregation(G,C1_supply, C1_return, C2_supply, C2_return, C3_supply, C3_return,delay_1,delay_2)    
            break  ### jumps back to beginning of while loop        
        if prio_4_cond:
           continue  
       
        if not prio_4_cond:

           prio_4 = True
    
    
    
    
    
    if prio_0 and prio_1 and prio_2 and prio_3 and prio_4:
        break    
    
    


plot_graph(H)

###########################################################        CONVERT NETWORK DATA           ###########################################################################

aggregated_pipe_data,aggregated_node_data,aggregated_consumer_data = networkx_to_pandapipes(G)
#aggregated_consumer_data['delta_t'] = aggregated_consumer_data['Q_Watt'] / (aggregated_consumer_data['mdot'] * 4186)
aggregated_pipe_data.to_csv(os.path.join(save_directory, 'aggregated_pipe_data.csv'), index=False)
aggregated_node_data.to_csv(os.path.join(save_directory, 'aggregated_node_data.csv'), index=False)
aggregated_consumer_data.to_csv(os.path.join(save_directory, 'aggregated_consumer_data.csv'), index=False)   
consumer_mapping.to_csv(os.path.join(save_directory, 'consumer_mapping.csv'), index=False)

