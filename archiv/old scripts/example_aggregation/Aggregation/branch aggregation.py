##### Author Tim Jacob #####

import networkx as nx
import matplotlib.pyplot as plt
import numpy as np
import re
import pandas as pd
import matplotlib.pyplot as plt
import sympy as sp
import sys
import os
import json


EmpData_path= 'h:\code\ma_jacob_tim\data'
sys.path.append(EmpData_path)
import EmpData as ED

json_directory = r'h:\code\ma_jacob_tim\data'
json_file_path = os.path.join(json_directory, 'directories.json')
with open(json_file_path, 'r') as json_file:
    directories = json.load(json_file)

load_directory = directories['miminmal_example_simulation_results']
save_directory = directories['miminmal_example_aggregated_network_data']
c_p = 4186 #J/kg·°C
T_ambient = 273.15 + 10 #°C

def Volume(d, l):
    r = d / 2
    V = np.pi * (r ** 2) * l  # Volume of the cylinder
      # Calculate the radius from the diameter
    return V
 
k=0.00002 # pipe roughness in m
def nikuradse(Re, k, d):
    # Calculate the friction factor using the Nikuradse method
    # This uses the empirical relationship for turbulent flow
    f = (1 /(-2 * np.log10((k / (3.71 * d))+(5.74/Re**0.9))))**2
    return f

###########################################################################################################################################
##############################################                                     ########################################################
##############################################    PREPARE DATA FROM PANDAPIPES     ########################################################
##############################################                                     ########################################################
###########################################################################################################################################

# Construct the file path
pipes_file_path = os.path.join(load_directory, 'pipes.csv')
nodes_file_path = os.path.join(load_directory, 'nodes.csv')
consumer_file_path = os.path.join(load_directory, 'consumer.csv')



#### pipe Data
pipes_data = pd.read_csv(pipes_file_path)   
pipes_data = pipes_data.drop(columns=['Unnamed: 0','std_type','text_k','qext_w','sections','in_service','type','p_from_bar','p_to_bar','t_from_k','mdot_to_kg_per_s','k_mm','vdot_norm_m3_per_s','v_mean_m_per_s'])
pipes_data.rename(columns={'name': 'type', 't_to_k': 'return_temp', 'mdot_from_kg_per_s':'mdot'}, inplace=True)

### Node Data
nodes_data = pd.read_csv(nodes_file_path)    
nodes_data = nodes_data.drop(columns=['Unnamed: 0'])
nodes_data = nodes_data.dropna(subset=['p_bar', 't_k'])


### Consumer Data

consumer_data=pd.read_csv(consumer_file_path)
consumer_data=consumer_data.drop(columns=['Unnamed: 0','v_mean_m_per_s','p_from_bar','p_to_bar','t_from_k','mdot_to_kg_per_s','vdot_norm_m3_per_s','reynolds','lambda'])
consumer_data.rename(columns={'qext_w': 'Demand', 't_to_k': 'return_temp', 'mdot_from_kg_per_s':'mdot'}, inplace=True)
consumer_data['start'] = consumer_data['start'].str.replace('j', '', regex=False)
consumer_data['end'] = consumer_data['end'].str.replace('j', '', regex=False)
consumer_data['type']='consumer'
consumer_data['start'] = consumer_data['start'].astype('Int64')
consumer_data['end'] = consumer_data['end'].astype('Int64')

#### create consumer mapping dataframe  #######
columns = ['agg_Consumer', 'left Consumer', 'right Consumer','a_left','a_right','left C_altered','right C_altered']
Consumer_mapping = pd.DataFrame(columns=columns)


def plot_graph(G):
    # Create lists for node colors and sizes
    node_colors = []
    node_sizes = []
    edge_colors = []
    
    # Initialize default node size
    default_node_size = 250

    for u, v, data in G.edges(data=True):
        edge_type = data.get('type', 'unknown')  # Default to 'unknown' if not found
        if edge_type == 'supply':
            edge_colors.append('red')
        elif edge_type == 'return':
            edge_colors.append('blue')
        elif edge_type == 'consumer':
            edge_colors.append('orange')    
        else:
            edge_colors.append('gray')  # Default color for other types
            
    for node, data in G.nodes(data=True):
        node_type = data.get('type', 'unknown')  # Default to 'unknown' if not found
        
        # Set node colors based on specific node IDs
        if node in [0, 12]:  # Check for node IDs 1 and 12
            node_colors.append('green')  # Mark as producer nodes
            node_sizes.append(700)  # Size for producer nodes
        elif node_type == 'consumer':
            node_colors.append('yellow')
            node_sizes.append(350) 
        elif 'producer' in node_type.lower():
            node_colors.append('green')  # General producer color
            node_sizes.append(700) 
        else:
            node_colors.append('lightblue') 
            node_sizes.append(default_node_size)  # Default size for other nodes

    # Ensure that node_sizes matches the number of nodes
    if len(node_sizes) != len(G.nodes()):
        node_sizes = [default_node_size] * len(G.nodes())

    # Draw the graph with specified edge colors and node attributes
    position = {node: data['pos'] for node, data in G.nodes(data=True)}
    nx.draw(G, position, with_labels=True, node_color=node_colors, node_size=node_sizes, font_size=12, edge_color=edge_colors)
    
    # Create legend
    red_patch = plt.Line2D([0], [0], marker='o', color='w', label='Supply pipes', markerfacecolor='red', markersize=10)
    blue_patch = plt.Line2D([0], [0], marker='o', color='w', label='Return pipes', markerfacecolor='blue', markersize=10)
    yellow_patch = plt.Line2D([0], [0], marker='o', color='w', label='Consumer', markerfacecolor='orange', markersize=10)
    green_patch = plt.Line2D([0], [0], marker='o', color='w', label='Producer Nodes', markerfacecolor='green', markersize=10)

    plt.legend(handles=[red_patch, blue_patch, yellow_patch, green_patch], loc='upper right')

    # Show the plot
    plt.show()
    
def plot_graph_without_legend(G):
    # Create lists for node colors and sizes
    node_colors = []
    node_sizes = []
    edge_colors = []
    
    # Initialize default node size
    default_node_size = 250

    for u, v, data in G.edges(data=True):
        edge_type = data.get('type', 'unknown')  # Default to 'unknown' if not found
        if edge_type == 'supply':
            edge_colors.append('red')
        elif edge_type == 'return':
            edge_colors.append('blue')
        elif edge_type == 'consumer':
            edge_colors.append('orange')    
        else:
            edge_colors.append('gray')  # Default color for other types
            
    for node, data in G.nodes(data=True):
        node_type = data.get('type', 'unknown')  # Default to 'unknown' if not found
        
        # Set node colors based on specific node IDs
        if node in [0, 12]:  # Check for node IDs 1 and 12
            node_colors.append('green')  # Mark as producer nodes
            node_sizes.append(700)  # Size for producer nodes
        elif node_type == 'consumer':
            node_colors.append('orange')
            node_sizes.append(350) 
        elif 'producer' in node_type.lower():
            node_colors.append('green')  # General producer color
            node_sizes.append(700) 
        else:
            node_colors.append('lightblue') 
            node_sizes.append(default_node_size)  # Default size for other nodes

    # Ensure that node_sizes matches the number of nodes
    if len(node_sizes) != len(G.nodes()):
        node_sizes = [default_node_size] * len(G.nodes())

    # Draw the graph with specified edge colors and node attributes
    position = {node: data['pos'] for node, data in G.nodes(data=True)}
    nx.draw(G, position, with_labels=True, node_color=node_colors, node_size=node_sizes, font_size=12, edge_color=edge_colors)

    # Show the plot (without a legend)
    plt.show()


##########################################################       CREATE GRAPH       ######################################################


G = nx.DiGraph()

### Create nodes from nodes_data 
                      
for index, row in nodes_data.iterrows():
    G.add_node(row['ID'], p_bar=row['p_bar'],T_k=row['t_k'], type=row['type'],pos=(row['x'],row['y']))
     

nodes_to_remove = [node for node, data in G.nodes(data=True) if data['type'] == 'consumer']
G.remove_nodes_from(nodes_to_remove)

### Create pipes from pipes_data 

###Supply/return edges
for index, row in pipes_data.iterrows():
    G.add_edge(row['from_junction'], row['to_junction'], 
               type=row['type'],
               length_km=row['length_km'],
               diameter_m=row['diameter_m'],
               loss_coefficient=row['loss_coefficient'],
               alpha_w_per_m2k=row['alpha_w_per_m2k'],
               return_temp=row['return_temp'],
               mdot=row['mdot'],
               reynolds=row['reynolds'],
               f_add=row['lambda'])
    
### consumer edges

for index, row in consumer_data.iterrows():
    G.add_edge(row['start'], row['end'], 
               type=row['type'],
               Consumer=row['Consumer'],
               return_temp=row['return_temp'],
               mdot=row['mdot'],
               Demand=row['Demand'])
          

plot_graph(G)

############################################################################################################################
############################################                                 ###############################################
############################################   BRANCH AGGREGATION FUNCTION   ###############################################
############################################                                 ###############################################
############################################################################################################################

def branch_aggregation(C1_supply, C1_return, C2_supply, C2_return, C3_supply, C3_return,delay_1,delay_2):
    """
    performs Branch aggregation of a branch with 1 leave.
    
    input:
    :delay 1: delaytime of the shorter branch 
    :delay 2: delay tiem of main brnach , that gets preserved
    :C1_supply , C1_return: Branch Nodes
    :C2_supply , C2_return: Leave Nodes (aggregated )
    :C1_supply , C3_return: Neighbor Nodes in Main Branch 
    
    output:
    :supply_edge_1_params
    :return_edge_2_params  
    :C1_new_params
    :C3_new_params
    :C1_new: C1 + apostrophe
    :C3_new: C3 + apostrophe
    :a_left: fraction of aggregated load added to left consumer
    :a_right: fraction of aggregated load added to right consumer
    """
############################################     NEW PIPE GEOMETRY        ############################################

    #new massflows
    mdot_new_p1 = G[C1_supply][C2_supply]['mdot'] + G[C1_supply][C3_supply]['mdot']
    mdot_new_p2 = G[C1_supply][C3_supply]['mdot'] 
    
    V_new_p1 = Volume(G[C1_supply][C2_supply]['diameter_m'],G[C1_supply][C2_supply]['length_km'])*(1+G[C1_supply][C3_supply]['mdot']/G[C1_supply][C2_supply]['mdot'])
    V_new_p2 = Volume(G[C1_supply][C3_supply]['diameter_m'],G[C1_supply][C3_supply]['length_km']) - Volume(G[C1_supply][C2_supply]['diameter_m'],G[C1_supply][C2_supply]['length_km']) * G[C1_supply][C3_supply]['mdot']/G[C1_supply][C2_supply]['mdot']
   
    l_new_p1 = G[C1_supply][C3_supply]['length_km'] * delay_1/delay_2
    l_new_p2 = G[C1_supply][C3_supply]['length_km'] * (1-delay_1/delay_2)
   
    d_new_p1 = np.sqrt(4*V_new_p1/(np.pi*G[C1_supply][C3_supply]['length_km']*(delay_1/delay_2)))
    d_new_p2 = np.sqrt(4*V_new_p2/(np.pi*G[C1_supply][C3_supply]['length_km']*(1-delay_1/delay_2)))
    

#################################      NEW HEAT TRANSMISSION COEFFICIENT         ##################################

    k_new_p1_supply= (c_p*mdot_new_p1)/(np.pi *l_new_p1*1000*d_new_p1)*np.log((G.nodes[C1_supply]['T_k']-T_ambient)/(G.nodes[C2_supply]['T_k']-T_ambient))
    k_new_p2_supply= (c_p*mdot_new_p2)/(np.pi *l_new_p2*1000*d_new_p2)*np.log((G.nodes[C2_supply]['T_k']-T_ambient)/(G[C1_supply][C3_supply]['return_temp']-T_ambient))
    k_new_p2_return= (c_p*mdot_new_p2)/(np.pi *l_new_p2*1000*d_new_p2)*np.log((G.nodes[C2_return]['T_k']-T_ambient)/(G.nodes[C3_return]['T_k']-T_ambient))
    
    T_return_p1_return= (G[C1_supply][C2_supply]['return_temp']*G[C1_supply][C2_supply]['mdot']+G[C1_supply][C3_supply]['return_temp']*G[C1_supply][C3_supply]['mdot'])/(G[C1_supply][C2_supply]['mdot']+G[C1_supply][C3_supply]['mdot'])
    k_new_p1_return= (c_p*mdot_new_p1)/(np.pi *l_new_p1*1000*d_new_p1)*np.log((G.nodes[C2_return]['T_k']-T_ambient)/(T_return_p1_return-T_ambient))

################################            NEW FRICTION FACTOR                 ###################################
    
    #### calculate new velocities and Reynolds
    v_new_p1_supply = 4*mdot_new_p1/(np.pi*ED.rho_water(G.nodes[C1_supply]['T_k'])*1000*d_new_p1**2)
    Re_new_p1_supply = v_new_p1_supply * d_new_p1/(ED.viscosity_water(G.nodes[C1_supply]['T_k']))*1000000
    
    v_new_p2_supply = 4*mdot_new_p2/(np.pi*ED.rho_water(G.nodes[C2_supply]['T_k'])*1000*d_new_p2**2)
    Re_new_p2_supply = v_new_p1_supply * d_new_p2/(ED.viscosity_water(G.nodes[C2_supply]['T_k']))*1000000
    
    v_new_p1_return = 4*mdot_new_p1/(np.pi*ED.rho_water(G.nodes[C1_return]['T_k'])*1000*d_new_p1**2)
    Re_new_p1_return = v_new_p1_return * d_new_p1/(ED.viscosity_water(G.nodes[C1_return]['T_k']))*1000000
    
    v_new_p2_return = 4*mdot_new_p2/(np.pi*ED.rho_water(G.nodes[C2_return]['T_k'])*1000*d_new_p2**2)
    Re_new_p2_return = v_new_p2_return * d_new_p2/(ED.viscosity_water(G.nodes[C2_return]['T_k']))*1000000
    #### new friction factor
    f_new_p1_supply= nikuradse(Re_new_p1_supply,k,d_new_p1)
    f_new_p2_supply= nikuradse(Re_new_p2_supply,k,d_new_p2)
    f_new_p1_return= nikuradse(Re_new_p1_return,k,d_new_p1)
    f_new_p2_return= nikuradse(Re_new_p2_return,k,d_new_p2)
    ###get the additional resistance
    f_add_p1_supply=((G.nodes[C1_supply]['p_bar']-G.nodes[C2_supply]['p_bar'])*100000*np.pi**2*ED.rho_water(G.nodes[C2_supply]['T_k'])*1000*d_new_p1**4)/(8*mdot_new_p1**2)-1000*l_new_p1/d_new_p1*f_new_p1_supply
    f_add_p2_supply=((G.nodes[C2_supply]['p_bar']-G.nodes[C3_supply]['p_bar'])*100000*np.pi**2*ED.rho_water(G.nodes[C3_supply]['T_k'])*1000*d_new_p2**4)/(8*mdot_new_p2**2)-1000*l_new_p2/d_new_p2*f_new_p2_supply
    f_add_p1_return=((G.nodes[C1_return]['p_bar']-G.nodes[C2_return]['p_bar'])*100000*np.pi**2*ED.rho_water(G.nodes[C2_return]['T_k'])*1000*d_new_p1**4)/(8*mdot_new_p1**2)-1000*l_new_p1/d_new_p1*f_new_p1_return
    f_add_p2_return=((G.nodes[C2_return]['p_bar']-G.nodes[C3_return]['p_bar'])*100000*np.pi**2*ED.rho_water(G.nodes[C2_return]['T_k'])*1000*d_new_p2**4)/(8*mdot_new_p2**2)-1000*l_new_p2/d_new_p2*f_new_p2_return
    

###############################              NEW GEODATA FOR NODES            ###########################################

    x_new_supply  = (G.nodes[C1_supply]['pos'][0] + (delay_1/(delay_2-delay_1))*G.nodes[C3_supply]['pos'][0])/(delay_2/(delay_2-delay_1))
    y_new_supply  = (G.nodes[C1_supply]['pos'][1] + (delay_1/(delay_2-delay_1))*G.nodes[C3_supply]['pos'][1])/(delay_2/(delay_2-delay_1))
    x_new_return  = (G.nodes[C1_return]['pos'][0] + (delay_1/(delay_2-delay_1))*G.nodes[C3_return]['pos'][0])/(delay_2/(delay_2-delay_1))
    y_new_return  = (G.nodes[C1_return]['pos'][1] + (delay_1/(delay_2-delay_1))*G.nodes[C3_return]['pos'][1])/(delay_2/(delay_2-delay_1))
    
    
    
    supply_edge_1_params = {
        'type': 'supply',     
        'length_km': l_new_p1 ,   
        'diameter_m':d_new_p2 , 
        'loss_coefficient':f_add_p1_supply,
        'alpha_w_per_m2k': k_new_p1_supply,
        'return_temp': G.nodes[C2_supply]['T_k'],
        'mdot':mdot_new_p1 ,  
        'reynolds': Re_new_p1_supply,    
        'f_add': f_add_p1_supply       
    }

    supply_edge_2_params = {
        'type': 'supply',      
        'length_km': l_new_p2 ,   
        'diameter_m':d_new_p2 , 
        'loss_coefficient': f_add_p2_supply,
        'alpha_w_per_m2k': k_new_p2_supply,
        'return_temp': G[C1_supply][C3_supply]['return_temp'],
        'mdot':mdot_new_p2,  
        'reynolds': Re_new_p2_supply,    
        'f_add': f_add_p2_supply      
    }

    return_edge_1_params = {
        'type': 'return',      
        'length_km': l_new_p1 ,   
        'diameter_m':d_new_p1 , 
        'loss_coefficient': f_add_p1_return,
        'alpha_w_per_m2k': k_new_p1_return,
        'return_temp': T_return_p1_return,
        'mdot':mdot_new_p1,  
        'reynolds': Re_new_p1_return,    
        'f_add': f_add_p1_return
    }

    return_edge_2_params = {
        'type': 'return',      
        'length_km': l_new_p2 ,   
        'diameter_m':d_new_p2 , 
        'loss_coefficient': f_add_p2_return,
        'alpha_w_per_m2k': k_new_p2_return,
        'return_temp': G.nodes[C2_return]['T_k'],
        'mdot':mdot_new_p2,  
        'reynolds': Re_new_p2_return,    
        'f_add': f_add_p2_return
    }
 

    return supply_edge_1_params, supply_edge_2_params , return_edge_1_params , return_edge_2_params , x_new_supply , y_new_supply, x_new_return,y_new_return

##########################################################################################################################################
###############################################                                 ##########################################################
###############################################   SERIAL AGGREGATION FUNCTION   ##########################################################
###############################################                                 ##########################################################
##########################################################################################################################################

def serial_aggregation(C1_supply, C1_return, C2_supply, C2_return, C3_supply, C3_return):
    """
    performs serial Aggregation. C2 gets deleted. C1 , And C3 get updated to C1' and C3'
    
    input:
    :C1_supply , C1_return: Branch Nodes
    :C2_supply , C2_return: Leave Nodes (aggregated )
    :C1_supply , C3_return: Neighbor Nodes in Main Branch 
    
        
    output:
    :supply_edge_1_params
    :return_edge_2_params  
    :C1_new_params
    :C3_new_params
    :C1_new: C1 + apostrophe
    :C3_new: C3 + apostrophe
    :a_left: fraction of aggregated load added to left consumer
    :a_right: fraction of aggregated load added to right consumer
    """
########################################            NEW PIPE GEOMETRY             ############################################  
    ### aggregated length
    l_new_supply = G[C1_supply][C2_supply]['length_km'] + G[C2_supply][C3_supply]['length_km']
    l_new_return = G[C2_return][C1_return]['length_km'] + G[C3_return][C2_return]['length_km']

    ### aggregated diameter
    d_new_supply = np.sqrt((G[C1_supply][C2_supply]['diameter_m']**2 * G[C1_supply][C2_supply]['length_km'] + G[C2_supply][C3_supply]['diameter_m']**2 * G[C2_supply][C3_supply]['length_km'])/(l_new_supply))
    d_new_return = np.sqrt((G[C2_return][C1_return]['diameter_m']**2 * G[C2_return][C1_return]['length_km'] + G[C3_return][C2_return]['diameter_m']**2 * G[C3_return][C2_return]['length_km'])/(l_new_return))

    ### aggregated massflows
    mdot_new_supply= (Volume(G[C1_supply][C2_supply]['diameter_m'],G[C1_supply][C2_supply]['length_km'])+ Volume(G[C2_supply][C3_supply]['diameter_m'],G[C2_supply][C3_supply]['length_km']))/((Volume(G[C1_supply][C2_supply]['diameter_m'] ,G[C1_supply][C2_supply]['length_km'])/G[C1_supply][C2_supply]['mdot'])+(Volume(G[C2_supply][C3_supply]['diameter_m'] ,G[C2_supply][C3_supply]['length_km'])/G[C2_supply][C3_supply]['mdot']))
    mdot_new_return = mdot_new_supply

    #New C1_Edge
    mdot_new_C1 = G[C1_supply][C1_return]['mdot'] + G[C1_supply][C2_supply]['mdot'] - mdot_new_supply

    #New C3_edge
    mdot_new_C3 = G[C3_supply][C3_return]['mdot'] - G[C3_return][C2_return]['mdot'] + mdot_new_return


##############################           NEW CONSUMER RERTURN_TEMP AND NEW DEMANDS            ###################################

    ### get all incmoing massflows and returntemperatures at C3_return###
    # Sum over 'massflow' and 'returntemp'
    sum_mdot_C3_return = 'mdot'
    sum_returntemp_C3_return = 'return_temp'

    # Initialize the sum variables
    total_sum_mdot_C3_return = 0
    total_sum_return = 0   ##### this sums over massflows and returntemperature because it is used as a sumproduct below

    # Iterate over all incoming edges of the specified node
    for predecessor in G.predecessors(C3_return):
        # Access the edge data
        aggregated_pipe_data = G[predecessor][C3_return]
        
        # Sum the specified 'massflow' parameter
        if sum_mdot_C3_return in aggregated_pipe_data:
            total_sum_mdot_C3_return += aggregated_pipe_data[sum_mdot_C3_return]
        
    ### sum over product of incoming massflows and return_temperatures
    total_sum_return = 0
    for predecessor in G.predecessors(C3_return):
        # Access the edge data
        aggregated_pipe_data = G[predecessor][C3_return]
        
        # Check if both parameters exist in the edge data
        if sum_mdot_C3_return in aggregated_pipe_data and sum_returntemp_C3_return in aggregated_pipe_data:
            total_sum_return += aggregated_pipe_data[sum_mdot_C3_return] * aggregated_pipe_data[sum_returntemp_C3_return]



    #New return temperature for C3
    T_C3_return_new= G.nodes[C3_return]['T_k'] +(G.nodes[C3_return]['T_k'] * total_sum_mdot_C3_return - total_sum_return)/(mdot_new_C3)

    #new aggregated Demand for C3
    Demand_C3_new=mdot_new_C3*c_p*(G.nodes[C3_supply]['T_k']-T_C3_return_new)

    #new aggregated Demand for C1
    Demand_C1_new=G[C1_supply][C1_return]['Demand']+G[C2_supply][C2_return]['Demand']+G[C3_supply][C3_return]['Demand']-Demand_C3_new   

    #New return temperature for C1
    T_C1_return_new= G.nodes[C1_supply]['T_k']-Demand_C1_new/(mdot_new_C1*c_p)


################################             NEW HEAT TRANSMISSION COEFFICIENT              ####################################

### because of the altered outlet_temp and massflows of the remaining consumers the outlet_temp in the remaining supply and return pipes needs to be regarded.
### by regarding the constraint, that the temperature and pressure at the node shouldnt change , the outlet temperature needs to change . that means we need to look at all incmoing massflows to our NOdes C1_supply and C1_return 

    T_return_returnpipe = (G[C2_return][C1_return]['return_temp']*G[C2_return][C1_return]['mdot'] + G[C1_supply][C1_return]['return_temp']*G[C1_supply][C1_return]['mdot'] - T_C1_return_new *mdot_new_C1)/(mdot_new_return)

    # heat transmission coeff:
    k_new_return= (c_p*mdot_new_return)/(np.pi *l_new_return*1000*d_new_return)*np.log((G.nodes[C3_return]['T_k']-T_ambient)/(T_return_returnpipe-T_ambient))

    #to get the returntemp for the supply pipe we need to regard all other massflows that flow into C3_supply 
    ### get all incmoing massflows and returntemperatures at C3_supply##
    sum_mdot_C3_supply = 'mdot'
    sum_returntemp_C3_supply = 'return_temp'
    # Initialize the sum variables
    total_sum_mdot_C3_supply = 0
    total_sum_returntemp_C3_supply = 0
    # Iterate over all incoming edges of the specified node

    for predecessor in G.predecessors(C3_supply):
        # Access the edge data_new_return
        aggregated_pipe_data = G[predecessor][C3_supply]
        
        # Sum the specified 'massflow' parameter
        if sum_mdot_C3_supply in aggregated_pipe_data:
            total_sum_mdot_C3_supply += aggregated_pipe_data[sum_mdot_C3_supply]
            

    total_sum_supply = 0
    for predecessor in G.predecessors(C3_supply):
        # Access the edge data
        aggregated_pipe_data = G[predecessor][C3_supply]
        
        # Check if both parameters exist in the edge data
        if sum_mdot_C3_return in aggregated_pipe_data and sum_returntemp_C3_supply in aggregated_pipe_data:
            total_sum_supply += aggregated_pipe_data[sum_mdot_C3_supply] * aggregated_pipe_data[sum_returntemp_C3_supply]


    T_return_supplypipe = G.nodes[C3_supply]['T_k']+(G.nodes[C3_supply]['T_k']*total_sum_mdot_C3_supply - total_sum_supply)/(mdot_new_supply)
    k_new_supply= (c_p*mdot_new_supply)/(np.pi *l_new_supply*1000*d_new_supply)*np.log((G.nodes[C1_supply]['T_k']-T_ambient)/(T_return_supplypipe-T_ambient))

###################################            NEW FRICTION FACTOR             #############################

### to satisfy the consraint, that the pressure at the nodes shouldnt , we need to adjust the friction factor 
### in order to do that we need some more equations frrm fluid mechanics 

### to get the reyonldsnumber we first need to get the fluid velocity in the aggregated pipe 

    v_supply_new = 4*mdot_new_supply/(np.pi*ED.rho_water(T_return_supplypipe)*1000*d_new_supply**2)
    Re_supply_new = v_supply_new * d_new_supply /(ED.viscosity_water(T_return_supplypipe))*1000000

    v_return_new = 4*mdot_new_return/(np.pi*ED.rho_water(T_return_returnpipe)*1000*d_new_return**2)
    Re_return_new = v_return_new * d_new_return /(ED.viscosity_water(T_return_returnpipe))*1000000
    
    k=0.00002 # pipe roughness in m
    def nikuradse(Re, k, d):
        # Calculate the friction factor using the Nikuradse method
        # This uses the empirical relationship for turbulent flow
        f = (1 /(-2 * np.log10((k / (3.71 * d))+(5.74/Re**0.9))))**2
        return f

    f_return_new= nikuradse(Re_return_new,k,d_new_return)
    f_supply_new= nikuradse(Re_supply_new,k,d_new_supply)
    
###get the additional resistance
    f_add_supply=((G.nodes[C1_supply]['p_bar']-G.nodes[C3_supply]['p_bar'])*100000*np.pi**2*ED.rho_water(T_return_supplypipe)*1000*d_new_supply**4)/(8*mdot_new_supply**2)-1000*l_new_supply/d_new_supply*f_supply_new
    f_add_return=((G.nodes[C3_return]['p_bar']-G.nodes[C1_return]['p_bar'])*100000*np.pi**2*ED.rho_water(T_return_returnpipe)*1000*d_new_return**4)/(8*mdot_new_return**2)-1000*l_new_return/d_new_return*f_return_new



##################################                   NEW EDGE PARAMETERS                #######################################

    a_left= (Demand_C1_new-G[C1_supply][C1_return]['Demand'])/G[C2_supply][C2_return]['Demand']
    a_right= (Demand_C3_new-G[C3_supply][C3_return]['Demand'])/G[C2_supply][C2_return]['Demand']
    C1_new = f"{G[C1_supply][C1_return]['Consumer']}'"
    C3_new = f"{G[C3_supply][C3_return]['Consumer']}'"
    
    supply_edge_1_params = {
        'type': 'supply',     
        'length_km': l_new_supply ,   
        'diameter_m':d_new_supply , 
        'loss_coefficient':f_add_supply ,
        'alpha_w_per_m2k': k_new_supply,
        'return_temp':T_return_supplypipe,
        'mdot':mdot_new_supply ,  
        'reynolds': Re_supply_new,    
        'f_add': f_add_supply        
    }

    return_edge_2_params = {
        'type': 'return',      
        'length_km': l_new_return ,   
        'diameter_m':d_new_return , 
        'loss_coefficient': f_add_return,
        'alpha_w_per_m2k': k_new_return,
        'return_temp': T_return_returnpipe,
        'mdot':mdot_new_supply ,  
        'reynolds': Re_return_new,    
        'f_add': f_add_supply       
    }

    C1_new_params = {
        'type': 'consumer', 
        'Consumer': C1_new ,
        'return_temp': T_C1_return_new, 
        'mdot': mdot_new_C1,
        'Demand': Demand_C1_new 
    }

    C3_new_params = {
        'type': 'consumer',  
        'Consumer': C3_new,  
        'mdot': mdot_new_C3,
        'return_temp':T_C3_return_new,
        'Demand': Demand_C3_new
    }
    
    return  supply_edge_1_params, return_edge_2_params , C1_new_params, C3_new_params,C1_new,C3_new, a_left, a_right

###########################################################################################################################################
#############################################                           ###################################################################
#############################################   AGGREGATION ALGORITHM   ###################################################################
#############################################                           ###################################################################
###########################################################################################################################################

count_con = 0   ### this counts whenever a consumer is deleted and is important for consumer Mapping
count_pipe= 0   ### this counts whenever the a pipesegment is deleted or added  (deleted :  + , added : - )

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
        
        supply_edge_1_params, return_edge_2_params , C1_new_params, C3_new_params,C1_new, C3_new, a_left, a_right = serial_aggregation(C1_supply,C1_return,C2_supply,C2_return,C3_supply,C3_return)
        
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
        
####################################                PRIO 2: SERIAL AGGREGATE PATH BETWEEN BRANCH NODE AND LEAVE NODE           ############################################

    elif any(len(path) >= 3 for path in branch_leave_paths):
        for path in branch_leave_paths:
            if len(path) >= 3:
               C1_supply = path[0]  # First item
               C2_supply = path[1]# Second item
               C3_supply = path[2] # Third item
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
        
        supply_edge_1_params, return_edge_2_params , C1_new_params, C3_new_params,C1_new, C3_new, a_left, a_right = serial_aggregation(C1_supply,C1_return,C2_supply,C2_return,C3_supply,C3_return)
        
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
        print(f"step{count_con}: k_new_return  = {G[C3_return][C1_return]['alpha_w_per_m2k']}")
        
        
##################################             PRIO 3: BRANCH AGGREGATE BRANCH WITH 1 LEAVE            ############################################

       
    elif branch_leave_paths and all(len(path) <= 2 for path in branch_leave_paths):
        plot_graph_without_legend(G)
        ### get branch node 
        for path in branch_leave_paths:
            check_branch_node=path[0]
            descendants  = nx.descendants(H,check_branch_node)
            
            if all(node not in descendants and H.degree(check_branch_node) == 3  for node in branch_nodes):
### check_branch_node has no other descendant branch node 
### this means there are 2 end of line branches 
    
                ## check which brnach has the smaller delay time (this branch is aggregated)
                successors = G.successors(check_branch_node)
                supply_successors = [node for node in successors if G.nodes[node]['type'] == 'supply']
                delay_1= Volume(G[check_branch_node][supply_successors[0]]['diameter_m'],G[check_branch_node][supply_successors[0]]['length_km']) * ED.rho_water(G.nodes[check_branch_node]['T_k']) / G[check_branch_node][supply_successors[0]]['mdot']
                delay_2= Volume(G[check_branch_node][supply_successors[1]]['diameter_m'],G[check_branch_node][supply_successors[1]]['length_km']) * ED.rho_water(G.nodes[check_branch_node]['T_k']) / G[check_branch_node][supply_successors[1]]['mdot']
                C1_supply=check_branch_node
                if delay_1 < delay_2:
                   C2_supply = supply_successors[0]
                   C3_supply = supply_successors[1]
                   
                else:
                   C2_supply = supply_successors[1]
                   C2_supply = supply_successors[0]
                
                for neighbor in G.successors(C1_supply):
                    if G[C1_supply][neighbor]['type'] == 'consumer':
                       C1_return= neighbor
                for neighbor in G.successors(C2_supply):
                    if G[C2_supply][neighbor]['type'] == 'consumer':
                       C2_return= neighbor
                for neighbor in G.successors(C3_supply):
                   if G[C3_supply][neighbor]['type'] == 'consumer':
                       C3_return= neighbor
                       
                ### perform branch_aggregation
                supply_edge_1_params, supply_edge_2_params , return_edge_1_params , return_edge_2_params , x_new_supply , y_new_supply, x_new_return, y_new_return = branch_aggregation(C1_supply, C1_return, C2_supply, C2_return, C3_supply, C3_return,delay_1,delay_2)
                
                ###update Network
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
                
                
            elif any(node in descendants and H.degree(check_branch_node) == 3 for node in branch_nodes):
                
### the branch needs to be aggregated between 2 branch nodes , it must be ensured, that the delay time of the 
### aggregated branch is shorter than the delaytime between the 2 branch_nodes

                descendants_1  = nx.descendants(G,check_branch_node)
                branch_node = next((node for node in branch_nodes if node in descendants_1),None) ##
                leave_node = next((node for node in descendants_1 if node in end_of_line_nodes), None)
                delay_1= Volume(G[check_branch_node][branch_node]['diameter_m'],G[check_branch_node][branch_node]['length_km']) * ED.rho_water(G.nodes[check_branch_node]['T_k']) / G[check_branch_node][branch_node]['mdot']
                delay_2= Volume(G[check_branch_node][leave_node]['diameter_m'],G[check_branch_node][leave_node]['length_km']) * ED.rho_water(G.nodes[check_branch_node]['T_k']) / G[check_branch_node][leave_node]['mdot']
                
                if (delay_2 < delay_1):
                   C1_supply=check_branch_node
                   C2_supply = leave_node
                   C3_supply = branch_node
               
                   
                   for neighbor in G.successors(C1_supply):
                       if G[C1_supply][neighbor]['type'] == 'consumer':
                          C1_return= neighbor
                   for neighbor in G.successors(C2_supply):
                       if G[C2_supply][neighbor]['type'] == 'consumer':
                          C2_return= neighbor
                   for neighbor in G.successors(C3_supply):
                      if G[C3_supply][neighbor]['type'] == 'consumer':
                          C3_return= neighbor
###### perform branch_aggregation ############
                   supply_edge_1_params, supply_edge_2_params , return_edge_1_params , return_edge_2_params , x_new_supply , y_new_supply, x_new_return, y_new_return = branch_aggregation(C1_supply, C1_return, C2_supply, C2_return, C3_supply, C3_return,delay_1,delay_2)
                   
                   ### update Network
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
                   
                else:
                   print("cannot aggregate the branch due to large delay time")
                   
            elif (H.degree(check_branch_node) > 3):
##### for branch_nodes with more than 1 branches 
                print("multiple branches found ...")  ########### NEEDS TO BE ADDED #######
                break
       

    elif not branch_leave_paths and len(branch_paths) < 3:
      
###############################            PRIO 4: SERIAL AGGREGATE BRANCHLESS NETWORK DOWN TO 2 CONSUMER         ############################################


        for node_id in supply_nodes:    # Check if there is at least one predecessor and one successor of type 'supply' and has a degree of 3
            predecessors = list(G.predecessors(node_id))
            successors = list(G.successors(node_id))
            has_consumer_predecessor = any(G.edges[pred, other]['type'] == 'consumer' and G.nodes[pred]['type']=='supply' for pred in predecessors for other in G.successors(pred) if other != node_id)
            has_consumer_successor = any(G.edges[succ, other]['type'] == 'consumer' and G.nodes[succ]['type']=='supply' for succ in successors for other in G.successors(succ) if other != node_id)
  
            if has_consumer_predecessor and has_consumer_successor:  
                C2_supply = node_id
                C1_supply = list(G.predecessors(C2_supply))[0]
                for neighbor in G.successors(C2_supply):
                    if G[C2_supply][neighbor]['type'] == 'supply':
                        C3_supply= neighbor
                for neighbor in G.successors(C1_supply):
                    if G[C1_supply][neighbor]['type'] == 'consumer':
                        C1_return= neighbor
                for neighbor in G.successors(C2_supply):
                    if G[C2_supply][neighbor]['type'] == 'consumer':
                        C2_return= neighbor
                for neighbor in G.successors(C3_supply):
                    if G[C3_supply][neighbor]['type'] == 'consumer':
                        C3_return= neighbor
                
                supply_edge_1_params, return_edge_2_params , C1_new_params, C3_new_params,C1_new, C3_new, a_left, a_right = serial_aggregation(C1_supply,C1_return,C2_supply,C2_return,C3_supply,C3_return)
                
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
                
        break
         
        
        
###############################################################################################################################################################################   
###################################################                                           #################################################################################
###################################################               DATA PREPERATION            #################################################################################
###################################################                                           #################################################################################
###############################################################################################################################################################################


##########################################################        CONSUMER MAPPING         ################################################################################

#if a consumer is altered in serial aggregation it is marked with a apostrophe.
#the corresponding equation with the lower order consumer is stored in the Consumer_mapping df. 
#the following algorithm tracks the final consumer down to its original consumer without an apostrophe (original consumer)

Consumer_mapping['left_eq'] = Consumer_mapping['left Consumer'] + '+' +  (Consumer_mapping['a_left'].astype(str) + ' * ' + Consumer_mapping['agg_Consumer'])
Consumer_mapping['right_eq'] = Consumer_mapping['right Consumer'] + '+' +  (Consumer_mapping['a_right'].astype(str) + ' * ' + Consumer_mapping['agg_Consumer'])
mapping = Consumer_mapping.iloc[:, -4:]


def replace_apostrophes(equation, mapping):
    apostrophe_c_pattern = r'C\w*\'+'  # Matches C followed by any word character and one or more apostrophes
    
    # Replace C's with apostrophes until none are left
    while re.search(apostrophe_c_pattern, equation):
        # Find Cs with apostrophes in the equation
        matches = re.findall(apostrophe_c_pattern, equation)
        #### checks if the found Cs are either in the left or right side and gets the lower order equation to insert in the global equation
        
        for match in matches:
            if match in mapping['left C_altered'].values:
                # Get the corresponding left equation
                equation_to_insert = mapping.loc[mapping['left C_altered'] == match, 'left_eq'].values[0]
                equation = equation.replace(match, f'({equation_to_insert})')
            elif match in mapping['right C_altered'].values:
                # Get the corresponding right equation
                equation_to_insert = mapping.loc[mapping['right C_altered'] == match, 'right_eq'].values[0]
                equation = equation.replace(match, f'({equation_to_insert})')
    
    return equation

mapping = Consumer_mapping.iloc[:, -4:]

#Check the last row entry of 'left_eq' for Cs with apostrophes
last_row_index = len(mapping) - 1
left_eq_last_row = mapping.at[last_row_index, 'left_eq']
right_eq_last_row = mapping.at[last_row_index, 'right_eq']

# Replace apostrophes in both left and right equations
left_eq_final = replace_apostrophes(left_eq_last_row, mapping)
right_eq_final = replace_apostrophes(right_eq_last_row, mapping)

# Display the final equations after all substitutions
# print(f"{C1_new} = {left_eq_final}")
# print(f"{C3_new} = {right_eq_final}")

#### save as textfile
consumer_mapping_tf  = f"left consumer : {left_eq_final}\nright consumer : {right_eq_final}\npipes deleted: {count_pipe}"
file_path = f'{save_directory}\\consumer_mapping.txt'
with open(file_path, 'w') as file:
    file.write(consumer_mapping_tf)
    
    
###########################################################        PLOT FINAL NETWORK             ###########################################################################

#### Plot of the final Graph
# position = {node: data['pos'] for node, data in G.nodes(data=True)}
# nx.draw(G, position, with_labels=True, node_color='lightblue', node_size=500, font_size=10)
# plt.show()
    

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

        }
        aggregated_edge_data.append(edge_info)  


aggregated_pipe_data = pd.DataFrame(aggregated_edge_data)

### node data

aggregated_node_data = []

for node, attributes in G.nodes(data=True):
    # dictionary for the node data
    node_info = {
        'ID': node,
        'p_bar': attributes.get('p_bar', None),
        't_k': attributes.get('T_k', None),
        'type': attributes.get('type', None),
        'x': attributes.get('x', None),
        'y': attributes.get('y', None)
        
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
            'mdot': attributes.get('mdot', None),
            'Demand': attributes.get('Demand', None)
        }
        consumer_edge_data.append(edge_info) 

aggregated_consumer_data = pd.DataFrame(consumer_edge_data)


aggregated_pipe_data.to_csv(os.path.join(save_directory, 'aggregated_pipe_data.csv'), index=False)
aggregated_node_data.to_csv(os.path.join(save_directory, 'aggregated_node_data.csv'), index=False)
aggregated_consumer_data.to_csv(os.path.join(save_directory, 'aggregated_consumer_data.csv'), index=False)   

plot_graph_without_legend(G)