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

EmpData_path= 'h:\code\ma_jacob_tim\data'
sys.path.append(EmpData_path)
import EmpData as ED


load_directory = r'h:\code\ma_jacob_tim\data\inputs\networkx_Weil_amRhein'
save_directory = r'h:\code\ma_jacob_tim\data\inputs\networkx_Weil_amRhein\agg_50_percent'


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


def Volume(d, l):
    r = d / 2
    V = np.pi * (r ** 2) * l  # Volume of the cylinder
      # Calculate the radius from the diameter
    return V


def calculate_delay_time(G, node1, node2):
    # Berechnung des Volumens
    diameter = G[node1][node2]['diameter_m']
    length = G[node1][node2]['length_km']*1000
    volume = Volume(diameter, length)
    
    # Abrufen der Temperatur des Knotens
    temperature = G.nodes[node1]['T_k']
    
    # Berechnung der Dichte des Wassers
    rho_water = ED.rho_water(temperature)*1000
    
    # Abrufen des Massendurchflusses
    mdot = G[node1][node2]['mdot']
    
    # Berechnung der Verzögerungszeit
    delay_time = volume * rho_water / mdot
    
    return delay_time
#######################################       SET UP GRAPH FROM PP DATA       ######################################################


#### IMPORTANT : PIPE AND NODE DATA IS FROM TIMESTEP 30 IN THE DATAFRAME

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
    

############################################           PLOT            ############################################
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

pre_total_sum = G.number_of_edges() + G.number_of_nodes()


########################################################################################################################################################
#######################################                                                  ###############################################################
#######################################        NETWORK PREPERATION FOR AGGERGATION      ###############################################################
#######################################                                                  ###############################################################
########################################################################################################################################################


count_con = 0   ### this counts whenever a consumer is deleted and is important for consumer Mapping
count_pipe= 0   ### this counts whenever the a pipesegment is deleted or added  (deleted : + , added : - )

############################################ SET FIXED NODES THAT CANT BE AGGREATED ##################################################################
### all nodes marked as producers 
# Create a list to store the filtered nodes
fixed_nodes = []

# Iterate through the nodes in the graph
for node, data in G.nodes(data=True):
    note = data['note']
    if isinstance(note, str) and 'producer' in note:
        fixed_nodes.append({**data, 'geo_ID': node})
fixed_node_ids = [item['geo_ID'] for item in fixed_nodes]




### Consumer Mapping df

columns = ['agg_Consumer', 'left Consumer', 'right Consumer','a_left','a_right','left C_altered','right C_altered']
Consumer_mapping = pd.DataFrame(columns=columns)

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

    if not nodes_to_remove:  # If there are no more nodes to remove, exit the loop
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



#############################################     CHANGE DIRECTION OF EDGES WITH NEGATIVE MASSFLOW   #########################################################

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

############################################ SET CONSUMER NODES IN LINE ############################################################################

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
        
 #############################  in_line_aggregation for consumer , deleting the supply/return Edges that are shorter than 200 m ##############################
 
        C2_supply = consumer_nodes[0]  # One consumer node found
        if G[C1_supply][C2_supply]['length_km'] <= 0.02: 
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
            count_pipe +=2
            
                    
    elif len(consumer_nodes) == 2:
        continue
######################################    BRANCH AGGREGATION IF THERE ARE 2 END OF LINE CONSUMERS ###############################################################

        delay_1_check = calculate_delay_time(G, C1_supply, consumer_nodes[0])  # Delay to first consumer
        delay_2_check = calculate_delay_time(G, C1_supply, consumer_nodes[1])  # Delay to second consumer
#### deletet 
        if delay_1_check < delay_2_check:
            delay_1 = delay_1_check 
            delay_2 = delay_2_check 
            C2_supply = consumer_nodes[0]
            C3_supply = consumer_nodes[1]
            C2_return= list(G.successors(C2_supply))[0]
            C3_return =list(G.successors(C3_supply))[0]
            C1_return =list(G.successors(C2_return))[0]
        else:
            delay_2 = delay_1_check 
            delay_1 = delay_2_check 
            C2_supply = consumer_nodes[1]
            C3_supply = consumer_nodes[0]
            C2_return= list(G.successors(C2_supply))[0]
            C3_return =list(G.successors(C3_supply))[0]
            C1_return =list(G.successors(C2_return))[0]
            
            
        supply_edge_1_params, supply_edge_2_params , return_edge_1_params , return_edge_2_params , x_new_supply , y_new_supply, x_new_return, y_new_return = branch_aggregation(G,C1_supply, C1_return, C2_supply, C2_return, C3_supply, C3_return,delay_1,delay_2)
 
        G.remove_edge(C1_supply,C2_supply)
        G.remove_edge(C1_supply,C3_supply)
        G.remove_edge(C3_return,C1_return)
        G.remove_edge(C2_return,C1_return)
        
        G.nodes[C2_supply]['pos'] = (x_new_supply,y_new_supply)
        G.nodes[C2_return]['pos'] = (x_new_return,y_new_return)
        
        G.add_edge(C1_supply, C2_supply, **supply_edge_1_params)
        G.add_edge(C2_supply, C3_supply, **supply_edge_2_params)
        G.add_edge(C2_return, C1_return, **return_edge_1_params)
        G.add_edge(C3_return, C2_return, **return_edge_2_params)
        
    elif len(consumer_nodes) == 0:
        # Exit the loop if no successor has 'note' consumer
        continue  # or use break if you want to exit the loop entirely
   
####### change consumer nodes-note to consumer 

for node, data in G.nodes(data=True):
    if data.get('note') == 'consumer.1':
        G.nodes[node]['note'] = 'consumer'  # Change 'note' to 'consumer'
        G.nodes[node]['aggregation_status'] = 'in_line_aggregation'  # Add new attribute


############################################           PLOT            ############################################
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
        edge_colors.append('gray')
        
        
for node, data in G.nodes(data=True):
    if data['note'] == 'consumer':
        node_colors.append('yellow')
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

#############################################          SET AGGREGATION DEPTH         ############################################



total_sum = G.number_of_edges() + G.number_of_nodes()

print(f'aggregation preparation process already deleted {pre_total_sum - total_sum} elements \naggragation Depth is : [{str((1 - total_sum / pre_total_sum) * 100)[:5]}%]')

# percentage_input = input("Please enter final aggregation Depth in % (e.g., 70 for 70%): ")

# # Convert the input to a float
# try:
#     percentage = float(percentage_input) / 100  # Convert to a decimal
# except ValueError:
#     print("Invalid input. Please enter a numeric value.")
#     percentage = 0.5  # Default to 0 if input is invalid
    
    
    


    

      
###########################################################################################################################################
##############################################                                     ########################################################
##############################################        AGGREGATION ALGORITHM        ########################################################
##############################################                                     ########################################################
###########################################################################################################################################



# while True:

# ###########################                  CREATE SUBGRAPH WITH ONLY SUPPLY NODES             ###################################


#     aggregation_sum = G.number_of_edges() + G.number_of_nodes()
#     if (1 - aggregation_sum / total_sum) >= percentage:
#         print(f'there are {aggregation_sum} components left in the system')
#         break  # Exit the loop if the condition is met
    
    
    
#     supply_nodes = [node for node, data in G.nodes(data=True) if data['type'] == 'supply']
    
#     supply_nodes = [node for node, data in G.nodes(data=True) if data['type'] == 'supply']
#     H = G.subgraph(supply_nodes)

#     ### first we check the network for branch nodes
#     branch_nodes = [node for node in H.nodes if H.degree(node) >= 3]

#     ### check network for end of line-nodes

#     end_of_line_nodes = [node for node in H.nodes if not list(H.successors(node))]

#     # Store paths
#     branch_paths=[]  ### path between brnach nodes without a leave node 
#     branch_leave_paths=[]
#     # Loop through branch nodes
#     for branch_node in branch_nodes:
#         # All simple paths between branch nodes
#         for other_branch_node in branch_nodes:
#             if branch_node != other_branch_node:
#                 paths = list(nx.all_simple_paths(H, source=branch_node, target=other_branch_node, cutoff=10))
#                 branch_paths.extend(paths)

#         # All simple paths between branch nodes and end of line nodes
#         for end_node in end_of_line_nodes:
#             paths = list(nx.all_simple_paths(H, source=branch_node, target=end_node, cutoff=10))
#             for path in paths:
#                 # Check if the path contains more than one branch node
#                 if sum(node in branch_nodes for node in path) <= 1:
#                     branch_leave_paths.append(path)
    
# ##################################               PRIO 1: SERIAL AGGREGATE PATH BETWEEN BRANCH NODES             ########################################
    
#     if any(len(branch_path) >= 3 for branch_path in branch_paths):
#         for branch_path in branch_paths:
#             if len(branch_path) >= 3:
#                C1_supply = branch_path[0]  # First item
#                C2_supply = branch_path[1]  # Second item
#                C3_supply = branch_path[2]  # Third item
#                break  

#         for neighbor in G.successors(C1_supply):
            
#                 if G[C1_supply][neighbor]['type'] == 'consumer':
#                    C1_return= neighbor
#         for neighbor in G.successors(C2_supply):
             
#                 if G[C2_supply][neighbor]['type'] == 'consumer':
#                    C2_return= neighbor
#         for neighbor in G.successors(C3_supply):
    
#                 if G[C3_supply][neighbor]['type'] == 'consumer':
#                    C3_return= neighbor
        
#         supply_edge_1_params, return_edge_2_params , C1_new_params, C3_new_params,C1_new, C3_new, a_left, a_right = serial_aggregation(G,C1_supply,C1_return,C2_supply,C2_return,C3_supply,C3_return)
        
#         Consumer_mapping.loc[count_con] = [G[C2_supply][C2_return]['Consumer'], G[C1_supply][C1_return]['Consumer'], G[C3_supply][C3_return]['Consumer'], a_left ,a_right ,C1_new ,C3_new]   
#         ### remove aggregated edges 
#         G.remove_edge(C1_supply,C2_supply)
#         G.remove_edge(C2_supply,C3_supply)
#         G.remove_edge(C3_return,C2_return)
#         G.remove_edge(C2_return,C1_return)
#         G.remove_edge(C1_supply,C1_return)
#         G.remove_edge(C3_supply,C3_return)

#         # Create new edges with parameters
#         G.add_edge(C1_supply, C3_supply, **supply_edge_1_params)
#         G.add_edge(C3_return, C1_return, **return_edge_2_params)
#         G.add_edge(C1_supply, C1_return, **C1_new_params)
#         G.add_edge(C3_supply, C3_return, **C3_new_params)
#         G.remove_node(C2_supply)
#         G.remove_node(C2_return)
                
#         count_con += 1
#         count_pipe += 2
        
# ####################################                PRIO 2: SERIAL AGGREGATE PATH BETWEEN BRANCH NODE AND LEAVE NODE           ############################################

#     elif any(len(path) >= 3 for path in branch_leave_paths):
#         for path in branch_leave_paths:
#             if len(path) >= 3:
#                C1_supply = path[0]  # First item
#                C2_supply = path[1]# Second item
#                C3_supply = path[2] # Third item
#                break  
       
#         for neighbor in G.successors(C1_supply):
#             if G[C1_supply][neighbor]['type'] == 'consumer':
#                 C1_return= neighbor
                
#         for neighbor in G.successors(C2_supply):
#               if G[C2_supply][neighbor]['type'] == 'consumer':
#                 C2_return= neighbor
                
#         for neighbor in G.successors(C3_supply):
#                if G[C3_supply][neighbor]['type'] == 'consumer':
#                 C3_return= neighbor
        
#         supply_edge_1_params, return_edge_2_params , C1_new_params, C3_new_params,C1_new, C3_new, a_left, a_right = serial_aggregation(G,C1_supply,C1_return,C2_supply,C2_return,C3_supply,C3_return)
        
#         Consumer_mapping.loc[count_con] = [G[C2_supply][C2_return]['Consumer'], G[C1_supply][C1_return]['Consumer'], G[C3_supply][C3_return]['Consumer'], a_left ,a_right ,C1_new ,C3_new]   
#                 ### remove aggregated edges 
#         G.remove_edge(C1_supply,C2_supply)
#         G.remove_edge(C2_supply,C3_supply)
#         G.remove_edge(C3_return,C2_return)
#         G.remove_edge(C2_return,C1_return)
#         G.remove_edge(C1_supply,C1_return)
#         G.remove_edge(C3_supply,C3_return)

#         # Create new edges with parameters
#         G.add_edge(C1_supply, C3_supply, **supply_edge_1_params)
#         G.add_edge(C3_return, C1_return, **return_edge_2_params)
#         G.add_edge(C1_supply, C1_return, **C1_new_params)
#         G.add_edge(C3_supply, C3_return, **C3_new_params)
#         G.remove_node(C2_supply)
#         G.remove_node(C2_return)
                
#         count_con += 1
#         count_pipe += 2
#         print(f"step{count_con}: k_new_return  = {G[C3_return][C1_return]['alpha_w_per_m2k']}")
        
        
# ##################################             PRIO 3: BRANCH AGGREGATE BRANCH WITH 1 LEAVE            ############################################

       
#     elif branch_leave_paths and all(len(path) <= 2 for path in branch_leave_paths):
#         ### get branch node 
#         for path in branch_leave_paths:
#             check_branch_node=path[0]
#             descendants  = nx.descendants(H,check_branch_node)
            
#             if all(node not in descendants and H.degree(check_branch_node) == 3  for node in branch_nodes):
# ### check_branch_node has no other descendant branch node 
# ### this means there are 2 end of line branches 
    
#                 ## check which brnach has the smaller delay time (this branch is aggregated)
#                 successors = G.successors(check_branch_node)
#                 supply_successors = [node for node in successors if G.nodes[node]['type'] == 'supply']
#                 delay_1= Volume(G[check_branch_node][supply_successors[0]]['diameter_m'],G[check_branch_node][supply_successors[0]]['length_km']) * ED.rho_water(G.nodes[check_branch_node]['T_k']) / G[check_branch_node][supply_successors[0]]['mdot']
#                 delay_2= Volume(G[check_branch_node][supply_successors[1]]['diameter_m'],G[check_branch_node][supply_successors[1]]['length_km']) * ED.rho_water(G.nodes[check_branch_node]['T_k']) / G[check_branch_node][supply_successors[1]]['mdot']
#                 C1_supply=check_branch_node
#                 if delay_1 < delay_2:
#                    C2_supply = supply_successors[0]
#                    C3_supply = supply_successors[1]
                   
#                 else:
#                    C2_supply = supply_successors[1]
#                    C2_supply = supply_successors[0]
                
#                 for neighbor in G.successors(C1_supply):
#                     if G[C1_supply][neighbor]['type'] == 'consumer':
#                        C1_return= neighbor
#                 for neighbor in G.successors(C2_supply):
#                     if G[C2_supply][neighbor]['type'] == 'consumer':
#                        C2_return= neighbor
#                 for neighbor in G.successors(C3_supply):
#                    if G[C3_supply][neighbor]['type'] == 'consumer':
#                        C3_return= neighbor
                       
#                 ### perform branch_aggregation
#                 supply_edge_1_params, supply_edge_2_params , return_edge_1_params , return_edge_2_params , x_new_supply , y_new_supply, x_new_return, y_new_return = branch_aggregation(G, C1_supply, C1_return, C2_supply, C2_return, C3_supply, C3_return,delay_1,delay_2)
                
#                 ###update Network
#                 G.remove_edge(C1_supply,C2_supply)
#                 G.remove_edge(C1_supply,C3_supply)
#                 G.remove_edge(C3_return,C1_return)
#                 G.remove_edge(C2_return,C1_return)
                
#                 G.nodes[C2_supply]['pos'] = (x_new_supply,y_new_supply)
#                 G.nodes[C2_return]['pos'] = (x_new_return,y_new_return)
               
#                 G.add_edge(C1_supply, C2_supply, **supply_edge_1_params)
#                 G.add_edge(C2_supply, C3_supply, **supply_edge_2_params)
#                 G.add_edge(C2_return, C1_return, **return_edge_1_params)
#                 G.add_edge(C3_return, C2_return, **return_edge_2_params)
                
                
#             elif any(node in descendants and H.degree(check_branch_node) == 3 for node in branch_nodes):
                
# ### the branch needs to be aggregated between 2 branch nodes , it must be ensured, that the delay time of the 
# ### aggregated branch is shorter than the delaytime between the 2 branch_nodes

#                 descendants_1  = nx.descendants(G,check_branch_node)
#                 branch_node = next((node for node in branch_nodes if node in descendants_1),None) ##
#                 leave_node = next((node for node in descendants_1 if node in end_of_line_nodes), None)
#                 delay_1= Volume(G[check_branch_node][branch_node]['diameter_m'],G[check_branch_node][branch_node]['length_km']) * ED.rho_water(G.nodes[check_branch_node]['T_k']) / G[check_branch_node][branch_node]['mdot']
#                 delay_2= Volume(G[check_branch_node][leave_node]['diameter_m'],G[check_branch_node][leave_node]['length_km']) * ED.rho_water(G.nodes[check_branch_node]['T_k']) / G[check_branch_node][leave_node]['mdot']
                
#                 if (delay_2 < delay_1):
#                    C1_supply=check_branch_node
#                    C2_supply = leave_node
#                    C3_supply = branch_node
               
                   
#                    for neighbor in G.successors(C1_supply):
#                        if G[C1_supply][neighbor]['type'] == 'consumer':
#                           C1_return= neighbor
#                    for neighbor in G.successors(C2_supply):
#                        if G[C2_supply][neighbor]['type'] == 'consumer':
#                           C2_return= neighbor
#                    for neighbor in G.successors(C3_supply):
#                       if G[C3_supply][neighbor]['type'] == 'consumer':
#                           C3_return= neighbor
# ###### perform branch_aggregation ############
#                    supply_edge_1_params, supply_edge_2_params , return_edge_1_params , return_edge_2_params , x_new_supply , y_new_supply, x_new_return, y_new_return = branch_aggregation(G,C1_supply, C1_return, C2_supply, C2_return, C3_supply, C3_return,delay_1,delay_2)
                   
#                    ### update Network
#                    G.remove_edge(C1_supply,C2_supply)
#                    G.remove_edge(C1_supply,C3_supply)
#                    G.remove_edge(C3_return,C1_return)
#                    G.remove_edge(C2_return,C1_return)
                   
#                    G.nodes[C2_supply]['pos'] = (x_new_supply,y_new_supply)
#                    G.nodes[C2_return]['pos'] = (x_new_return,y_new_return)
                   
#                    G.add_edge(C1_supply, C2_supply, **supply_edge_1_params)
#                    G.add_edge(C2_supply, C3_supply, **supply_edge_2_params)
#                    G.add_edge(C2_return, C1_return, **return_edge_1_params)
#                    G.add_edge(C3_return, C2_return, **return_edge_2_params)
                   
#                 else:
#                    print("cannot aggregate the branch due to large delay time")
                   
#             elif (H.degree(check_branch_node) > 3):
# ##### for branch_nodes with more than 1 branches 
#                 print("multiple branches found ...")  ########### NEEDS TO BE ADDED #######
#                 break
       

#     elif not branch_leave_paths and len(branch_paths) < 3:
      
# ###############################            PRIO 4: SERIAL AGGREGATE BRANCHLESS NETWORK DOWN TO 2 CONSUMER         ############################################


#         for node_id in supply_nodes:    # Check if there is at least one predecessor and one successor of type 'supply' and has a degree of 3
#             predecessors = list(G.predecessors(node_id))
#             successors = list(G.successors(node_id))
#             has_consumer_predecessor = any(G.edges[pred, other]['type'] == 'consumer' and G.nodes[pred]['type']=='supply' for pred in predecessors for other in G.successors(pred) if other != node_id)
#             has_consumer_successor = any(G.edges[succ, other]['type'] == 'consumer' and G.nodes[succ]['type']=='supply' for succ in successors for other in G.successors(succ) if other != node_id)
  
#             if has_consumer_predecessor and has_consumer_successor:  
#                 C2_supply = node_id
#                 C1_supply = list(G.predecessors(C2_supply))[0]
#                 for neighbor in G.successors(C2_supply):
#                     if G[C2_supply][neighbor]['type'] == 'supply':
#                         C3_supply= neighbor
#                 for neighbor in G.successors(C1_supply):
#                     if G[C1_supply][neighbor]['type'] == 'consumer':
#                         C1_return= neighbor
#                 for neighbor in G.successors(C2_supply):
#                     if G[C2_supply][neighbor]['type'] == 'consumer':
#                         C2_return= neighbor
#                 for neighbor in G.successors(C3_supply):
#                     if G[C3_supply][neighbor]['type'] == 'consumer':
#                         C3_return= neighbor
                
#                 supply_edge_1_params, return_edge_2_params , C1_new_params, C3_new_params,C1_new, C3_new, a_left, a_right = serial_aggregation(G,C1_supply,C1_return,C2_supply,C2_return,C3_supply,C3_return)
                
#                 Consumer_mapping.loc[count_con] = [G[C2_supply][C2_return]['Consumer'], G[C1_supply][C1_return]['Consumer'], G[C3_supply][C3_return]['Consumer'], a_left ,a_right ,C1_new ,C3_new]   
#                 ### remove aggregated edges 
#                 G.remove_edge(C1_supply,C2_supply)
#                 G.remove_edge(C2_supply,C3_supply)
#                 G.remove_edge(C3_return,C2_return)
#                 G.remove_edge(C2_return,C1_return)
#                 G.remove_edge(C1_supply,C1_return)
#                 G.remove_edge(C3_supply,C3_return)

#                 # Create new edges with parameters
#                 G.add_edge(C1_supply, C3_supply, **supply_edge_1_params)
#                 G.add_edge(C3_return, C1_return, **return_edge_2_params)
#                 G.add_edge(C1_supply, C1_return, **C1_new_params)
#                 G.add_edge(C3_supply, C3_return, **C3_new_params)
#                 G.remove_node(C2_supply)
#                 G.remove_node(C2_return)

#                 count_con += 1
                
#         break
         
       
        
# ###############################################################################################################################################################################   
# ###################################################                                           #################################################################################
# ###################################################               DATA PREPERATION            #################################################################################
# ###################################################                                           #################################################################################
# ###############################################################################################################################################################################

# ##########################################################        PLOT        ################################################################################


# node_colors = []
# node_sizes = []
# edge_colors = []
# for u, v, data in G.edges(data=True):
#     if data['type'] == 'supply':
#         edge_colors.append('red')
#     elif data['type'] == 'return':
#         edge_colors.append('blue')
#     elif data['type'] == 'consumer':
#         edge_colors.append('yellow')    
#     else:
#         edge_colors.append('gray')  # Default color for other types, if needed
        
        
# for node, data in G.nodes(data=True):
#     if data['note'] == 'consumer':
#         node_colors.append('yellow')
#         node_sizes.append(250)  # Size for consumer nodes
#     elif data['note'] == 'producer':
#         node_colors.append('green')
#         node_sizes.append(700)  # Size for producer nodes (4 times larger than consumer)
#     else:
#         node_colors.append('lightblue')  # Default color for other nodes
#         node_sizes.append(250)  # Default size for other nodes



# # Draw the graph with specified edge colors and node attributes
# position = {node: data['pos'] for node, data in G.nodes(data=True)}
# nx.draw(G, position, with_labels=True, node_color=node_colors, node_size=node_sizes, font_size=10, edge_color=edge_colors)
# # Show the plot
# plt.show()   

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
    
    
# ###########################################################        PLOT FINAL NETWORK             ###########################################################################

# #### Plot of the final Graph
# # position = {node: data['pos'] for node, data in G.nodes(data=True)}
# # nx.draw(G, position, with_labels=True, node_color='lightblue', node_size=500, font_size=10)
# # plt.show()
    

###########################################################        CONVERT NETWORK DATA           ###########################################################################

### edges 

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
            'Q_Watt': attributes.get('Q_Watt', None),
            'mdot' : attributes.get('mdot', None),
            'name': attributes.get('name', None)
        }
        consumer_edge_data.append(edge_info) 

aggregated_consumer_data = pd.DataFrame(consumer_edge_data)

aggregated_pipe_data.to_csv(os.path.join(save_directory, 'aggregated_pipe_data.csv'), index=False)
aggregated_node_data.to_csv(os.path.join(save_directory, 'aggregated_node_data.csv'), index=False)
aggregated_consumer_data.to_csv(os.path.join(save_directory, 'aggregated_consumer_data.csv'), index=False)   







