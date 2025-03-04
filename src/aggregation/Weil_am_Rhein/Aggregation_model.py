##### Author Tim Jacob #####


#*
#* 
#* 
#* 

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
from collections import Counter
from aggregation_functions import serial_aggregation , branch_aggregation , segmential_aggregation, branch_node_aggregation
from data_processing import pandapipes_to_networkx, networkx_to_pandapipes

EmpData_path= 'h:\code\ma_jacob_tim\data'
sys.path.append(EmpData_path)
import EmpData as ED

json_directory = r'h:\code\ma_jacob_tim\data'
json_file_path = os.path.join(json_directory, 'directories.json')
with open(json_file_path, 'r') as json_file:
    directories = json.load(json_file)

load_directory = directories['preprocessed_simulation_data']
save_directory = directories['aggregated_Network_data']



time_step = 34  # this time step has the least demandless consumers (3 out of 58 consumers )
# TODO lastfall mit den meisten Consumern mit demand != 0 wählen 
# TODO function für daten einlesen und ausgabe


nodes_data,pipes_data,consumer_data = pandapipes_to_networkx(load_directory,time_step)


#!######################################       SET UP GRAPH FROM PP DATA       ######################################################


G = nx.DiGraph()

### Create nodes from nodes_data 
                      
for index, row in nodes_data.iterrows():
    G.add_node(row['name'], 
               p_bar=row['p_bar'],
               T_k=row['T_K'], 
               type=row['type'],
               pos=(row['x'],row['y']), 
               note=row.get('note', 'NaN'))
    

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
               note=row['name'])


#### create consumer edges 
for index, row in consumer_data.iterrows():
    G.add_edge(row['from_junction'], row['to_junction'], 
               type= 'consumer',
               return_temp=row['return_temp'],
               mdot=row['controlled_mdot_kg_per_s'],
               Demand=row['qext_w'],
               name=row['name'],
               aggregation_status= 'C'
               )


#!######################################       functions       ######################################################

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

    # Draw the graph with specified edge colors and node attributes
    position = {node: data['pos'] for node, data in G.nodes(data=True)}
    nx.draw(G, position, with_labels=True, node_color=node_colors, node_size=node_sizes, font_size=12, edge_color=edge_colors)
    
    # Show the plot
    plt.show()
    

def plot_graph_with_legend(G):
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
    blue_patch = plt.Line2D([0], [0], marker='o', color='w', label='Return pipes', markerfacecolor='blue', markersize=10)
    orange_patch = plt.Line2D([0], [0], marker='o', color='w', label='Consumer', markerfacecolor='orange', markersize=10)
    green_patch = plt.Line2D([0], [0], marker='o', color='w', label='Producer Nodes', markerfacecolor='green', markersize=10)

    plt.legend(handles=[red_patch, blue_patch, orange_patch, green_patch], loc='upper right')
    # Draw the graph with specified edge colors and node attributes
    position = {node: data['pos'] for node, data in G.nodes(data=True)}
    nx.draw(G, position, with_labels=False, node_color=node_colors, node_size=node_sizes, font_size=12, edge_color=edge_colors)
    
    # Show the plot
    plt.show()


#TODO define docstrings with standart PEP 257 and add - > return(param)
def Volume(d, l):
    r = d / 2
    V = np.pi * (r ** 2) * l  
    return V


def calculate_delay_time(G, node1, node2):
    
    diameter = G[node1][node2]['diameter_m']
    length = G[node1][node2]['length_km']*1000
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
        G: The graph in which to perform the search.
        target_node: The node to which the closest node should be found.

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
    scans the network and finds all branches_paths paths between branch_nodes and leave nodes 
    
    input
    H : Graph with only supply nodes 
    
    output
    
    """
    branch_nodes = [
    node for node in H.nodes 
    if (H.degree(node) >= 3 or 
        ('producer' in H.nodes[node].get('note', '') if isinstance(H.nodes[node].get('note'), str) else False))
    ]  # producer nodes also count as branch nodes 
    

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


### Consumer Mapping df
count_con = 0 
columns = ['agg_Consumer', 'left Consumer', 'right Consumer','a_left','a_right','left C_altered','right C_altered']
Consumer_mapping = pd.DataFrame(columns=columns)


# percentage_input = input("Please enter final aggregation Depth in % (e.g., 70 for 70%): ")

# # Convert the input to a float
# try:
#     percentage = float(percentage_input) / 100  # Convert to a decimal
# except ValueError:
#     print("Invalid input. Please enter a numeric value.")
#     percentage = 0.5  # Default
    
    
total_sum = G.number_of_edges() + G.number_of_nodes()
      
#!##########################################################################################################################################
#!#############################################                                     ########################################################
#!#############################################        AGGREGATION ALGORITHM        ########################################################
#!#############################################                                     ########################################################
#!##########################################################################################################################################

###  flags for priority order

prio_0 = False
prio_1 = False
prio_2 = False
prio_3 = False
prio_4 = False
prio_5 = False
prio_6 = False
prio_7 = False


trouble_nodes = [401 ,110]
while True:

###########################                  CREATE SUBGRAPH WITH ONLY SUPPLY NODES             ###################################


    aggregation_sum = G.number_of_edges() + G.number_of_nodes()
    
    # if (1 - aggregation_sum / total_sum) >= percentage:
    #     print(f'there are {aggregation_sum} components left in the system')
    #     break  # Exit the loop if the condition is met
    
    
    supply_nodes = [node for node, data in G.nodes(data=True) if data['type'] == 'supply']
    H = G.subgraph(supply_nodes)

    branch_paths, branch_leave_paths, branch_nodes, leave_nodes = find_branch_and_leave_paths(H)
    
    

#!#################################     PRIO 0: Delete Consumer with Demand = 0 (in the regarded timestep) ######################################## 
# TODO : Consumer mapping for deleted consumer with 0 demand   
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
            print('prio 0 done')
            prio_0 = True
            continue

#!#################################               PRIO 1: BRANCH AGGREGATION OF 1 LEAVE NODES           ########################################   
# in the aggregation Models developed by  E.Loewen (Fraunhofer UMISCHT) and Helge Larsen (univ. of Denmark) there are no branch nodes that arent consumer nodes. 
# The Weil am Rhein Grid has a seperate node for every new branch. In order to apply the (German) aggregation method, the branch nodes have to become consumer nodes. 
# This is achieved by first eliminating all Brnaches with on leave and in PRIO 2 relocate the next consumer to the brnach node 
    
    if not prio_1:
        prio_1_cond = False
        for leave_node in leave_nodes:
            branch_node = list(H.predecessors(leave_node))[0]
            if len(list(H.successors(branch_node))) == 2 and branch_node not in fixed_node_ids and branch_node not in trouble_nodes: 
               prio_1_cond = True
               C1_supply = branch_node
               print(C1_supply)
               leave_node_1 = list(H.successors(branch_node))[0]
               leave_node_2 = list(H.successors(branch_node))[1]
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
           
        if prio_1_cond:
           continue
        if not prio_1_cond:
           print('prio 1 done') 
           trouble_nodes.remove(110)
           prio_1 = True  
           continue


 
   
#!#################################               PRIO 2: RELOCATE CONSUMER TO BRANCH NODES          ########################################  
# this ensures that there is no more element in the network that is not a consumer node (except for producer paths)  
# it performs segmential aggregation like in 'Network_preparation' file
    if not prio_2:
        segment_nodes = []
        for node in G.nodes():
            # Check if the degree is 2
            if G.degree(node) == 2 and node not in fixed_node_ids:
                # Check if the node is not connected to any consumer edge in G
                if G.nodes[node]['note'] != 'consumer':
                    segment_nodes.append(node)
    
        for node in segment_nodes:
            N2 = node 
            N1 = list(G.predecessors(node))[0]
            N3 = list(G.successors(node))[0]
            edge_params = segmential_aggregation(G, N1, N2, N3)
            continue
    
        remaining_segment_nodes = [node for node in G.nodes() if G.degree(node) == 2 and node not in fixed_node_ids and G.nodes[node]['note'] != 'consumer']
        if not remaining_segment_nodes: 
            print('prio 2 done')
            prio_2 = True
     
#!#################################       PRIO 3: delete branch nodes that are not a consumer node    ########################################
# this works like PRIO 2 but for branch_nodes with leaves that have multiple consumers 
# it replaces the branch_node with no 'consumer' type with the next predecessor Consumer Node
    if not prio_3:
        prio_3_cond = False
        unfixed_branch_nodes = [node for node in branch_nodes if node not in fixed_node_ids and G.nodes[node].get('note') != 'consumer']
        
        for node in unfixed_branch_nodes:
            if G.nodes[node].get('note') != 'consumer':
                prio_3_cond = True
                B_sup = node
                print(B_sup)
                C_sup = list(G.predecessors(node))[0]
                branch_node_aggregation(G,B_sup, C_sup)
                break
            
        if prio_3_cond:
           continue
        if not prio_3_cond:
           print('prio 3 done')
           prio_3 = True 
           continue



#!#################################      PRIO 4: SERIAL-AGGREGATION OF PATH BETWEEN BRANCH NODES             #####################################

    if not prio_4:
        prio_4_cond = False  
        branch_paths_without_fixed_nodes=[]
        for branch_path in branch_paths:
            if branch_path and branch_path[0] in fixed_node_ids:    
                branch_paths_without_fixed_nodes.append(branch_path[1:])
            else:                                                   
                branch_paths_without_fixed_nodes.append(branch_path)
                
        for branch_path in branch_paths_without_fixed_nodes:
            if len(branch_path) >= 3 and sum(1 for node in branch_path if G.nodes[node].get('note') == 'consumer') >= 3:
                C1_supply = branch_path[0]  
                C2_supply = branch_path[1]  
                C3_supply = branch_path[2]  
                C1_return, C2_return, C3_return = serial_agg_mini_network(G, C1_supply, C2_supply, C3_supply)
                serial_aggregation(G, C1_supply, C1_return, C2_supply, C2_return, C3_supply, C3_return, Consumer_mapping, count_con)
    
                count_con += 1
                prio_4_cond = True 
                break
    
        if prio_4_cond:
           continue  
    
        if not prio_4_cond:
           print('prio 4 done') 
           prio_4 = True 
           continue
     
            
    
    
     
#!###################################       PRIO 5: SERIAL-AGGREGATION PATH BETWEEN BRANCH NODE AND LEAVE NODE           ################################

    if not prio_5:
        prio_5_cond = False 
        branch_leave_paths_without_fixed_nodes=[]
        for branch_leave_path in branch_leave_paths:
            if branch_leave_path and branch_leave_path[0] in fixed_node_ids:    
                branch_leave_paths_without_fixed_nodes.append(branch_leave_path[1:])
            else:                                                   
                branch_leave_paths_without_fixed_nodes.append(branch_leave_path)
        
        
        
        for leave_path in branch_leave_paths_without_fixed_nodes:
            if  len(leave_path) >= 3:
                
                C1_supply = leave_path[0]
                C2_supply = leave_path[1]
                C3_supply = leave_path[2]
                C1_return, C2_return, C3_return = serial_agg_mini_network(G, C1_supply, C2_supply, C3_supply)
                serial_aggregation(G, C1_supply, C1_return, C2_supply, C2_return, C3_supply, C3_return, Consumer_mapping, count_con)
                
                count_con += 1
                prio_5_cond = True 
                
        if prio_5_cond:
                continue  
        if not prio_5_cond:
            print('prio 5 done')
            prio_5 = True  
            continue
        
     
#!#################################         PRIO 6: BRANCH-AGGREGATiON OF BRANCH WITH 1 LEAVE            ############################################

    if not prio_6:  
        trouble_node = None   
        if prio_1:
           prio_1 = False
           prio_6 = True
           print('prio 6 done')
           
           
           
#!#################################         PRIO 7: SERIAL AGGERGATION AGAIN           ############################################

    if not prio_7:  
        trouble_node = None   
        if prio_5:
           prio_5 = False
           prio_7 = True    
           print('prio 7 done')       


    if prio_0 and prio_1 and prio_2 and prio_3 and prio_4 and prio_5 and prio_6 and prio_7:
        break    
    
plot_graph(H)

#!##########################################################        CONVERT NETWORK DATA           ###########################################################################

aggregated_pipe_data,aggregated_node_data,aggregated_consumer_data = networkx_to_pandapipes(G)

aggregated_pipe_data.to_csv(os.path.join(save_directory, 'aggregated_pipe_data.csv'), index=False)
aggregated_node_data.to_csv(os.path.join(save_directory, 'aggregated_node_data.csv'), index=False)
aggregated_consumer_data.to_csv(os.path.join(save_directory, 'aggregated_consumer_data.csv'), index=False)   



# TODO : check consumer massflows when they get aggregated and how this is passed into pp simulation 

##########################################################        CONSUMER MAPPING         ################################################################################

##if a consumer is altered in serial aggregation it is marked with a apostrophe.
##the corresponding equation with the lower order consumer is stored in the Consumer_mapping df. 
##the following algorithm tracks the final consumer down to its original consumer without an apostrophe (original consumer)

# Consumer_mapping['left_eq'] = Consumer_mapping['left Consumer'] + '+' +  (Consumer_mapping['a_left'].astype(str) + ' * ' + Consumer_mapping['agg_Consumer'])
# Consumer_mapping['right_eq'] = Consumer_mapping['right Consumer'] + '+' +  (Consumer_mapping['a_right'].astype(str) + ' * ' + Consumer_mapping['agg_Consumer'])
# mapping = Consumer_mapping.iloc[:, -4:]


# def replace_apostrophes(equation, mapping):
#     apostrophe_c_pattern = r'C\w*\'+'  # Matches C followed by any word character and one or more apostrophes
    
#     # Replace C's with apostrophes until none are left
#     while re.search(apostrophe_c_pattern, equation):
#         # Find Cs with apostrophes in the equation
#         matches = re.findall(apostrophe_c_pattern, equation)
#         #### checks if the found Cs are either in the left or right side and gets the lower order equation to insert in the global equation
        
#         for match in matches:
#             if match in mapping['left C_altered'].values:
#                 # Get the corresponding left equation
#                 equation_to_insert = mapping.loc[mapping['left C_altered'] == match, 'left_eq'].values[0]
#                 equation = equation.replace(match, f'({equation_to_insert})')
#             elif match in mapping['right C_altered'].values:
#                 # Get the corresponding right equation
#                 equation_to_insert = mapping.loc[mapping['right C_altered'] == match, 'right_eq'].values[0]
#                 equation = equation.replace(match, f'({equation_to_insert})')
    
#     return equation

# mapping = Consumer_mapping.iloc[:, -4:]

# #Check the last row entry of 'left_eq' for Cs with apostrophes
# last_row_index = len(mapping) - 1
# left_eq_last_row = mapping.at[last_row_index, 'left_eq']
# right_eq_last_row = mapping.at[last_row_index, 'right_eq']

# # Replace apostrophes in both left and right equations
# left_eq_final = replace_apostrophes(left_eq_last_row, mapping)
# right_eq_final = replace_apostrophes(right_eq_last_row, mapping)

# # Display the final equations after all substitutions
# # print(f"{C1_new} = {left_eq_final}")
# # print(f"{C3_new} = {right_eq_final}")

# #### save as textfile
# consumer_mapping_tf  = f"left consumer : {left_eq_final}\nright consumer : {right_eq_final}\npipes deleted: {count_pipe}"
# file_path = f'{save_directory}\\consumer_mapping.txt'
# with open(file_path, 'w') as file:
#     file.write(consumer_mapping_tf)




