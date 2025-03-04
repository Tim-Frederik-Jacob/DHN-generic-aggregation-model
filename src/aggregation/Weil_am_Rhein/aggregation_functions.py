import numpy as np
import networkx as nx
import sys
import pandas as pd
import math

EmpData_path= 'h:\code\ma_jacob_tim\data'
sys.path.append(EmpData_path)
import EmpData as ED

c_p = 4186 #J/kg·°C
T_ambient = 273.15 + 10 #°C
k=0.00002 # pipe roughness in m

def nikuradse(Re, k, d):
    # Calculate the friction factor using the Nikuradse method
    # This uses the empirical relationship for turbulent flow
    f = (1 /(-2 * np.log10((k / (3.71 * d))+(5.74/Re**0.9))))**2
    return f


def Volume(d, l):
    r = d / 2
    V = np.pi * (r ** 2) * l  # Volume of the cylinder
      # Calculate the radius from the diameter
    return V


def find_closest_node(G, target_node):
    # Get the position of the target node
    target_pos = G.nodes[target_node]['pos']
    
    closest_node = None
    closest_distance = float('inf')  # Initialize with infinity

    # Iterate through all nodes in the graph
    for node in G.nodes:
        if node != target_node:  # Skip the target node itself
            # Get the position of the current node
            current_pos = G.nodes[node]['pos']
            
            # Calculate the Euclidean distance
            distance = math.sqrt((current_pos[0] - target_pos[0]) ** 2 +
                                 (current_pos[1] - target_pos[1]) ** 2)
                                 
            # Update closest node if this distance is smaller
            if distance < closest_distance:
                closest_distance = distance
                closest_node = node

    return closest_node
############################################################################################################################
############################################                                 ###############################################
############################################   SERIAL AGGREGATION FUNCTION   ###############################################
############################################                                 ###############################################
############################################################################################################################



def serial_aggregation(G,C1_supply, C1_return, C2_supply, C2_return, C3_supply, C3_return):
    """
    performs serial Aggregation. C2 gets deleted. C1 , And C3 get updated to C1' and C3'
    
    input:
    :C1_supply , C1_return: Starting Nodes
    :C2_supply , C2_return: Middle Nodes (aggregated)
    :C3_supply , C3_return: End Nodes 
    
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
    l_new_supply = G[C1_supply][C2_supply]['length_m'] + G[C2_supply][C3_supply]['length_m']
    l_new_return = G[C2_return][C1_return]['length_m'] + G[C3_return][C2_return]['length_m']

    ### aggregated diameter
    d_new_supply = np.sqrt((G[C1_supply][C2_supply]['diameter_m']**2 * G[C1_supply][C2_supply]['length_m'] + G[C2_supply][C3_supply]['diameter_m']**2 * G[C2_supply][C3_supply]['length_m'])/(l_new_supply))
    d_new_return = np.sqrt((G[C2_return][C1_return]['diameter_m']**2 * G[C2_return][C1_return]['length_m'] + G[C3_return][C2_return]['diameter_m']**2 * G[C3_return][C2_return]['length_m'])/(l_new_return))

    ### aggregated massflows
    mdot_new_supply= (Volume(G[C1_supply][C2_supply]['diameter_m'],G[C1_supply][C2_supply]['length_m'])+ Volume(G[C2_supply][C3_supply]['diameter_m'],G[C2_supply][C3_supply]['length_m']))/((Volume(G[C1_supply][C2_supply]['diameter_m'] ,G[C1_supply][C2_supply]['length_m'])/G[C1_supply][C2_supply]['mdot'])+(Volume(G[C2_supply][C3_supply]['diameter_m'] ,G[C2_supply][C3_supply]['length_m'])/G[C2_supply][C3_supply]['mdot']))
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
    T_C3_return_new= G.nodes[C3_return]['T_k']+(G.nodes[C3_return]['T_k'] * total_sum_mdot_C3_return - total_sum_return)/(mdot_new_C3)

    #new aggregated Demand for C3
    Demand_C3_new=mdot_new_C3*c_p*(G.nodes[C3_supply]['T_k']-T_C3_return_new)

    #new aggregated Demand for C1
    Demand_C1_new= G[C1_supply][C1_return]['Demand']+G[C2_supply][C2_return]['Demand']+G[C3_supply][C3_return]['Demand']-Demand_C3_new   

    #New return temperature for C1
    T_C1_return_new= G.nodes[C1_supply]['T_k']-Demand_C1_new/(mdot_new_C1*c_p)


################################             NEW HEAT TRANSMISSION COEFFICIENT              ####################################

### because of the altered outlet_temp and massflows of the remaining consumers the outlet_temp in the remaining supply and return pipes needs to be regarded.
### by regarding the constraint, that the temperature and pressure at the node shouldnt change , the outlet temperature needs to change . that means we need to look at all incmoing massflows to our NOdes C1_supply and C1_return 

    T_return_returnpipe = (G[C2_return][C1_return]['return_temp']*G[C2_return][C1_return]['mdot'] + G[C1_supply][C1_return]['return_temp']*G[C1_supply][C1_return]['mdot'] - T_C1_return_new *mdot_new_C1)/(mdot_new_return)

    # heat transmission coeff:
    k_new_return= (c_p*mdot_new_return)/(np.pi *l_new_return*d_new_return)*np.log((G.nodes[C3_return]['T_k']-T_ambient)/(T_return_returnpipe-T_ambient))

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
    k_new_supply= (c_p*mdot_new_supply)/(np.pi *l_new_supply*d_new_supply)*np.log((G.nodes[C1_supply]['T_k']-T_ambient)/(T_return_supplypipe-T_ambient))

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
    f_add_supply=((G.nodes[C1_supply]['p_bar']-G.nodes[C3_supply]['p_bar'])*100000*np.pi**2*ED.rho_water(T_return_supplypipe)*1000*d_new_supply**4)/(8*mdot_new_supply**2)-l_new_supply/d_new_supply*f_supply_new
    f_add_return=((G.nodes[C3_return]['p_bar']-G.nodes[C1_return]['p_bar'])*100000*np.pi**2*ED.rho_water(T_return_returnpipe)*1000*d_new_return**4)/(8*mdot_new_return**2)-l_new_return/d_new_return*f_return_new
    

##################################                   NEW EDGE PARAMETERS                #######################################

    a_left= (Demand_C1_new-G[C1_supply][C1_return]['Demand'])/G[C2_supply][C2_return]['Demand']
    a_right= (Demand_C3_new-G[C3_supply][C3_return]['Demand'])/G[C2_supply][C2_return]['Demand']
   
    supply_edge_1_params = {
        'type': 'supply',     
        'length_m': l_new_supply ,   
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
        'length_m': l_new_return ,   
        'diameter_m':d_new_return , 
        'loss_coefficient': f_add_return,
        'alpha_w_per_m2k': k_new_return,
        'return_temp': T_return_returnpipe,
        'mdot':mdot_new_return ,  
        'reynolds': Re_return_new,    
        'f_add': f_add_supply       
    }
    
    C1_new_params = {
        'type': 'consumer', 
        'return_temp': T_C1_return_new, 
        'mdot': mdot_new_C1,
        'Demand': Demand_C1_new,
        'name' : G[C1_supply][C1_return]['name'],
        'aggregation_status': f"{G[C1_supply][C1_return]['aggregation_status']}+{a_left}*({G[C2_supply][C2_return]['aggregation_status']})"
    }
    
    C3_new_params = {
        'type': 'consumer',  
        'mdot': mdot_new_C3,
        'return_temp':T_C3_return_new,
        'Demand': Demand_C3_new,
        'name' : G[C3_supply][C3_return]['name'],
        'aggregation_status': f"{G[C3_supply][C3_return]['aggregation_status']}+{a_right}*({G[C2_supply][C2_return]['aggregation_status']})"
    }
    
    #Consumer_mapping.loc[count_con] = [G[C2_supply][C2_return]['type'], G[C1_supply][C1_return]['type'], G[C3_supply][C3_return]['type'], a_left ,a_right ]   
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
    
    return 



############################################################################################################################
############################################                                 ###############################################
############################################   BRANCH AGGREGATION FUNCTION   ###############################################
############################################                                 ###############################################
############################################################################################################################



def branch_aggregation(G, C1_supply, C1_return, C2_supply, C2_return, C3_supply, C3_return,delay_1,delay_2):
    """
    performs Branch aggregation of a branch with 1 leave.
    
    input:
    :delay 1: delaytime of the shorter branch 
    :delay 2: delay time of main brnach , that gets preserved
    :C1_supply , C1_return: Branch Nodes
    :C2_supply , C2_return: Leave Nodes (aggregated )
    :C3_supply , C3_return: Neighbor Nodes in Main Branch 
    
    output:
    :supply_edge_1_params
    :return_edge_2_params  
    :C1_new_params
    :C3_new_params
    :C1_new: C1 + apostrophe
    :C3_new: C3 + apostrophe
    """
############################################     NEW PIPE GEOMETRY        ############################################

    #new massflows
    mdot_new_p1 = G[C1_supply][C2_supply]['mdot'] + G[C1_supply][C3_supply]['mdot']
    mdot_new_p2 = G[C1_supply][C3_supply]['mdot'] 
    
    V_new_p1 = Volume(G[C1_supply][C2_supply]['diameter_m'],G[C1_supply][C2_supply]['length_m'])*(1+G[C1_supply][C3_supply]['mdot']/G[C1_supply][C2_supply]['mdot'])
    V_new_p2 = Volume(G[C1_supply][C3_supply]['diameter_m'],G[C1_supply][C3_supply]['length_m']) - Volume(G[C1_supply][C2_supply]['diameter_m'],G[C1_supply][C2_supply]['length_m']) * G[C1_supply][C3_supply]['mdot']/G[C1_supply][C2_supply]['mdot']
   
    l_new_p1 = G[C1_supply][C3_supply]['length_m'] * delay_1/delay_2
    l_new_p2 = G[C1_supply][C3_supply]['length_m'] * (1-delay_1/delay_2)
   
    d_new_p1 = np.sqrt(4*V_new_p1/(np.pi*G[C1_supply][C3_supply]['length_m']*(delay_1/delay_2)))
    d_new_p2 = np.sqrt(4*V_new_p2/(np.pi*G[C1_supply][C3_supply]['length_m']*(1-delay_1/delay_2)))
    

#################################      NEW HEAT TRANSMISSION COEFFICIENT         ##################################

    k_new_p1_supply= (c_p*mdot_new_p1)/(np.pi *l_new_p1*d_new_p1)*np.log((G.nodes[C1_supply]['T_k']-T_ambient)/(G.nodes[C2_supply]['T_k']-T_ambient))
    k_new_p2_supply= (c_p*mdot_new_p2)/(np.pi *l_new_p2*d_new_p2)*np.log((G.nodes[C2_supply]['T_k']-T_ambient)/(G[C1_supply][C3_supply]['return_temp']-T_ambient))
    k_new_p2_return= (c_p*mdot_new_p2)/(np.pi *l_new_p2*d_new_p2)*np.log((G.nodes[C2_return]['T_k']-T_ambient)/(G.nodes[C3_return]['T_k']-T_ambient))
    
    T_return_p1_return= (G[C2_return][C1_return]['return_temp']*G[C1_supply][C2_supply]['mdot']+G[C3_return][C1_return]['return_temp']*G[C1_supply][C3_supply]['mdot'])/(G[C1_supply][C2_supply]['mdot']+G[C1_supply][C3_supply]['mdot'])
    k_new_p1_return= (c_p*mdot_new_p1)/(np.pi *l_new_p1*d_new_p1)*np.log((G.nodes[C2_return]['T_k']-T_ambient)/(T_return_p1_return-T_ambient))
    

################################            NEW FRICTION FACTOR                 ###################################
    
    #### calculate new velocities and Reynolds
    v_new_p1_supply = 4*mdot_new_p1/(np.pi*ED.rho_water(G.nodes[C1_supply]['T_k'])*1000*d_new_p1**2)
    Re_new_p1_supply = v_new_p1_supply * d_new_p1/(ED.viscosity_water(G.nodes[C1_supply]['T_k']))*1000000
    
    v_new_p2_supply = 4*mdot_new_p2/(np.pi*ED.rho_water(G.nodes[C2_supply]['T_k'])*1000*d_new_p2**2)
    Re_new_p2_supply = v_new_p2_supply * d_new_p2/(ED.viscosity_water(G.nodes[C2_supply]['T_k']))*1000000
    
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
    f_add_p1_supply=((G.nodes[C1_supply]['p_bar']-G.nodes[C2_supply]['p_bar'])*100000*np.pi**2*ED.rho_water(G.nodes[C2_supply]['T_k'])*1000*d_new_p1**4)/(8*mdot_new_p1**2)-l_new_p1/d_new_p1*f_new_p1_supply
    f_add_p2_supply=((G.nodes[C2_supply]['p_bar']-G.nodes[C3_supply]['p_bar'])*100000*np.pi**2*ED.rho_water(G.nodes[C3_supply]['T_k'])*1000*d_new_p2**4)/(8*mdot_new_p2**2)-l_new_p2/d_new_p2*f_new_p2_supply
    f_add_p1_return=((G.nodes[C1_return]['p_bar']-G.nodes[C2_return]['p_bar'])*100000*np.pi**2*ED.rho_water(G.nodes[C2_return]['T_k'])*1000*d_new_p1**4)/(8*mdot_new_p1**2)-l_new_p1/d_new_p1*f_new_p1_return
    f_add_p2_return=((G.nodes[C2_return]['p_bar']-G.nodes[C3_return]['p_bar'])*100000*np.pi**2*ED.rho_water(G.nodes[C2_return]['T_k'])*1000*d_new_p2**4)/(8*mdot_new_p2**2)-l_new_p2/d_new_p2*f_new_p2_return
    

###############################              NEW GEODATA FOR NODES            ###########################################

    x_new_supply  = (G.nodes[C1_supply]['pos'][0] + (delay_1/(delay_2-delay_1))*G.nodes[C3_supply]['pos'][0])/(delay_2/(delay_2-delay_1))
    y_new_supply  = (G.nodes[C1_supply]['pos'][1] + (delay_1/(delay_2-delay_1))*G.nodes[C3_supply]['pos'][1])/(delay_2/(delay_2-delay_1))
    x_new_return  = (G.nodes[C1_return]['pos'][0] + (delay_1/(delay_2-delay_1))*G.nodes[C3_return]['pos'][0])/(delay_2/(delay_2-delay_1))
    y_new_return  = (G.nodes[C1_return]['pos'][1] + (delay_1/(delay_2-delay_1))*G.nodes[C3_return]['pos'][1])/(delay_2/(delay_2-delay_1))
    
    
    
    supply_edge_1_params = {
        'type': 'supply',     
        'length_m': l_new_p1 ,   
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
        'length_m': l_new_p2 ,   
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
        'length_m': l_new_p1 ,   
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
        'length_m': l_new_p2 ,   
        'diameter_m':d_new_p2 , 
        'loss_coefficient': f_add_p2_return,
        'alpha_w_per_m2k': k_new_p2_return,
        'return_temp': G.nodes[C2_return]['T_k'],
        'mdot':mdot_new_p2,  
        'reynolds': Re_new_p2_return,    
        'f_add': f_add_p2_return
    }
 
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
    return None

############################################################################################################################
############################################                                      ##########################################
############################################   SEGEMENTIAL AGGREGATION FUNCTION   ##########################################
############################################                                      ##########################################
############################################################################################################################


def segmential_aggregation(G,N1,N2,N3):
    """
    performs segementiel Aggregation. 
    
    input:
    N1 : Starting Node 
    N2 : Middle Node (aggregated)
    N3 : End node

    output:
    :edge_params
  
    """
    ### aggregated length
    l_new = G[N1][N2]['length_m'] + G[N2][N3]['length_m']
 
    ### aggregated diameter
    d_new = np.sqrt((G[N1][N2]['diameter_m']**2 * G[N1][N2]['length_m'] + G[N2][N3]['diameter_m']**2 * G[N2][N3]['length_m'])/(l_new))
   
    ### aggregated massflows
    mdot_new= (Volume(G[N1][N2]['diameter_m'],G[N1][N2]['length_m'])+ Volume(G[N2][N3]['diameter_m'],G[N2][N3]['length_m']))/((Volume(G[N1][N2]['diameter_m'] ,G[N1][N2]['length_m'])/G[N1][N2]['mdot'])+(Volume(G[N2][N3]['diameter_m'] ,G[N2][N3]['length_m'])/G[N2][N3]['mdot']))
   
    
    edge_params = {
        'type': G.nodes[N2]['type'],     
        'length_m': l_new,   
        'diameter_m':d_new, 
        'loss_coefficient': G[N2][N3]['loss_coefficient'],
        'alpha_w_per_m2k': G[N2][N3]['alpha_w_per_m2k'],
        'return_temp': G[N2][N3]['return_temp'],
        'mdot':mdot_new,  
             
    }
  # Remove the edges and add a new edge with aggregated parameters
    G.remove_edge(N1, N2)
    G.remove_edge(N2, N3)
    G.add_edge(N1, N3, **edge_params)
    
    # Remove the current node
    G.remove_node(N2)
    
    return  


def branch_node_aggregation(G,B_sup, C_sup):
    """
    #*replaces the branch node  it with the next succesive consumer node 
    the coordinates of the consumer node replaces the the branch node . This ensures that all brnach nodes all also consumer nodes for further aggregation process
    
    input:
    B_sup : Branch Node supply (remains)
    C_sup : Consumer Node supply (gets aggreagted)
    

    output:
    -
  
    """
    # set up mini network 
    for neighbor in G.successors(C_sup):
        if G[C_sup][neighbor]['type'] == 'consumer':
            C_ret= neighbor
    B_ret= find_closest_node(G,B_sup)
    C_sup_pred= list(G.predecessors(C_sup))[0]
    C_ret_succ= list(G.successors(C_ret))[0]
    
    consumer_edge_params = G[C_sup][C_ret]
    G.add_edge(B_sup, B_ret, **consumer_edge_params)

    new_sup_edge_params = {
        'type': G.nodes[C_sup]['type'],     
        'length_m': G[C_sup][B_sup]['length_m'] + G[C_sup_pred][C_sup]['length_m'],
        'diameter_m':(G[C_sup][B_sup]['diameter_m'] + G[C_sup_pred][C_sup]['diameter_m'])/2,
        'loss_coefficient':G[C_sup][B_sup]['loss_coefficient'],
        'alpha_w_per_m2k': (G[C_sup][B_sup]['alpha_w_per_m2k']+G[C_sup_pred][C_sup]['alpha_w_per_m2k'])/2,
        'return_temp': G[C_sup_pred][C_sup]['return_temp'],
        'mdot':G[C_sup_pred][C_sup]['mdot'],         
    }
    
    new_ret_edge_params = {
        'type': G.nodes[C_ret]['type'],     
        'length_m': G[B_ret][C_ret]['length_m'] + G[C_ret][C_ret_succ]['length_m'],
        'diameter_m':(G[B_ret][C_ret]['diameter_m'] + G[C_ret][C_ret_succ]['diameter_m'])/2,
        'loss_coefficient':G[B_ret][C_ret]['loss_coefficient'],
        'alpha_w_per_m2k': (G[B_ret][C_ret]['alpha_w_per_m2k']+G[C_ret][C_ret_succ]['alpha_w_per_m2k'])/2,
        'return_temp': G[C_ret][C_ret_succ]['return_temp'],
        'mdot':G[C_ret][C_ret_succ]['mdot'],  
    }
    
    G.remove_edge(C_sup_pred,C_sup)
    G.remove_edge(C_sup,B_sup)
    G.remove_edge(B_ret,C_ret)
    G.remove_edge(C_ret,C_ret_succ)
    G.remove_edge(C_sup,C_ret)
    G.add_edge(C_sup_pred, B_sup, **new_sup_edge_params)
    G.add_edge(B_ret, C_ret_succ, **new_ret_edge_params)   
    G.remove_node(C_sup)
    G.remove_node(C_ret)
    G.nodes[B_sup]['note']='consumer'
    G.nodes[B_ret]['note']='consumer'
    
    return  

