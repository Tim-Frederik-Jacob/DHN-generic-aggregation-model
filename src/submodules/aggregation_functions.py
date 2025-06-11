import numpy as np
import networkx as nx
import sys
import pandas as pd
import math
from typing import Any
import numpy as np


c_p = 4186 #J/kg·°C
T_ambient = 273.15 + 10 #K
k=0.00002 # pipe roughness in m

def nikuradse(Re: float, k: float, d: float) -> float:
    """
    Calculate the Darcy-Weisbach friction factor using the Nikuradse empirical formula
    for turbulent pipe flow with roughness.

    Args:
        Re (float): Reynolds number (dimensionless).
        k (float): Absolute roughness height of the pipe surface (same units as diameter).
        d (float): Internal diameter of the pipe (same units as k).

    Returns:
        float: Calculated friction factor (dimensionless).
    """
    f = (1 / (-2 * np.log10((k / (3.71 * d)) + (5.74 / Re**0.9))))**2
    return f

def volume_pipe(d: float, l: float) -> float:
    """
    Calculates the volume of a cylindrical pipe.

    Parameters
    ----------
    d : float
        Diameter of the pipe [same units as length].
    l : float
        Length of the pipe.

    Returns
    -------
    float
        Volume of the pipe (same units³ as input).
    """
    r = d / 2.0
    V = np.pi * (r ** 2) * l
    return V

def rho_water(T: float) -> float:
    """
    Returns the density of water (in g/cm³) at the temperature `T` (in Kelvin).
    
    This function uses a lookup table of empirical density values at specific temperatures.
    It selects the closest temperature entry in the table and returns the corresponding density.
    
    Parameters:
    -----------
    T : float
        Temperature in Kelvin.
        
    Returns:
    --------
    float
        Density of water in g/cm³ at the nearest available temperature.
    """
    density_table = {
        273.15: 0.9998, 275.15: 0.9996, 277.15: 0.9994, 279.15: 0.9992,
        281.15: 0.9990, 283.15: 0.9997, 285.15: 0.9988, 287.15: 0.9986,
        289.15: 0.9984, 291.15: 0.9982, 293.15: 0.9980, 295.15: 0.9978,
        297.15: 0.9976, 299.15: 0.9974, 301.15: 0.9972, 303.15: 0.9957,
        305.15: 0.9955, 307.15: 0.9953, 309.15: 0.9951, 311.15: 0.9949,
        313.15: 0.9922, 315.15: 0.9920, 317.15: 0.9918, 319.15: 0.9916,
        321.15: 0.9914, 323.15: 0.9881, 325.15: 0.9880, 327.15: 0.9878,
        329.15: 0.9876, 331.15: 0.9874, 333.15: 0.9832, 335.15: 0.9830,
        337.15: 0.9828, 339.15: 0.9826, 341.15: 0.9824, 343.15: 0.9784,
        345.15: 0.9782, 347.15: 0.9780, 349.15: 0.9778, 351.15: 0.9776,
        353.15: 0.9718, 355.15: 0.9716, 357.15: 0.9714, 359.15: 0.9712,
        361.15: 0.9710, 363.15: 0.9653, 365.15: 0.9651, 367.15: 0.9649,
        369.15: 0.9647, 371.15: 0.9645, 373.15: 0.9584,
    }
    nearest_temp = min(density_table.keys(), key=lambda x: abs(x - T))
    return density_table[nearest_temp]

def viscosity_water(T: float) -> float:
    """
    Returns the dynamic viscosity of water (in mPa·s) at the temperature `T` (in Kelvin).
    
    This function uses a lookup table of empirical viscosity values at specific temperatures.
    It selects the closest temperature entry in the table and returns the corresponding viscosity.
    
    Parameters:
    -----------
    T : float
        Temperature in Kelvin.
        
    Returns:
    --------
    float
        Viscosity of water in mPa·s at the nearest available temperature.
    """
    viscosity_table = {
        273.15: 1.792, 275.15: 1.798, 277.15: 1.795, 279.15: 1.791,
        281.15: 1.788, 283.15: 1.307, 285.15: 1.306, 287.15: 1.305,
        289.15: 1.304, 291.15: 1.303, 293.15: 1.002, 295.15: 1.002,
        297.15: 1.001, 299.15: 1.000, 301.15: 0.999, 303.15: 0.998,
        305.15: 0.997, 307.15: 0.996, 309.15: 0.995, 311.15: 0.994,
        313.15: 0.993, 315.15: 0.992, 317.15: 0.991, 319.15: 0.990,
        321.15: 0.989, 323.15: 0.988, 325.15: 0.987, 327.15: 0.986,
        329.15: 0.985, 331.15: 0.984, 333.15: 0.983, 335.15: 0.982,
        337.15: 0.981, 339.15: 0.980, 341.15: 0.979, 343.15: 0.978,
        345.15: 0.977, 347.15: 0.976, 349.15: 0.975, 351.15: 0.974,
        353.15: 0.973, 355.15: 0.972, 357.15: 0.971, 359.15: 0.970,
        361.15: 0.969, 363.15: 0.968, 365.15: 0.967, 367.15: 0.966,
        369.15: 0.965, 371.15: 0.964, 373.15: 0.963,
    }
    nearest_temp = min(viscosity_table.keys(), key=lambda x: abs(x - T))
    return viscosity_table[nearest_temp]


def serial_aggregation(G: nx.DiGraph,C1_supply: Any,C1_return: Any,C2_supply: Any,C2_return: Any,C3_supply: Any,C3_return: Any) -> None:
    """
    Performs serial aggregation of three consumers (C1, C2, C3) connected in series within a pipe network.
    Consumer C2 is aggregated into C1 and C3, with updated hydraulic and thermal properties assigned to C1 and C3.
    The NetworkX graph is modified in-place.

    Args:
        G (nx.DiGraph): The complete directed network graph representing the thermal/hydraulic network.
        C1_supply (Any): Node ID of the first consumer's supply node (remains after aggregation).
        C1_return (Any): Node ID of the first consumer's return node (remains after aggregation).
        C2_supply (Any): Node ID of the second consumer's supply node (to be aggregated).
        C2_return (Any): Node ID of the second consumer's return node (to be aggregated).
        C3_supply (Any): Node ID of the third consumer's supply node (remains after aggregation).
        C3_return (Any): Node ID of the third consumer's return node (remains after aggregation).

    Notes:
        - The function updates edge attributes such as length, diameter, mass flow rate, heat transfer coefficient, 
          and friction factor using fluid mechanics conservation laws.
        - Node and edge removals/additions preserve network connectivity and flow conservation.
        - The function uses global variables like c_p, ED, and T_ambient, which must be defined elsewhere.

    Returns:
        None: The NetworkX graph is updated within aggregation_main script.
    """
########################################            NEW PIPE GEOMETRY             ############################################  
    ### aggregated length
    l_new_supply = G[C1_supply][C2_supply]['length_m'] + G[C2_supply][C3_supply]['length_m']
    l_new_return = G[C2_return][C1_return]['length_m'] + G[C3_return][C2_return]['length_m']

    ### aggregated diameter
    d_new_supply = np.sqrt((G[C1_supply][C2_supply]['diameter_m']**2 * G[C1_supply][C2_supply]['length_m'] + G[C2_supply][C3_supply]['diameter_m']**2 * G[C2_supply][C3_supply]['length_m'])/(l_new_supply))
    d_new_return = np.sqrt((G[C2_return][C1_return]['diameter_m']**2 * G[C2_return][C1_return]['length_m'] + G[C3_return][C2_return]['diameter_m']**2 * G[C3_return][C2_return]['length_m'])/(l_new_return))

    ### aggregated massflows
    mdot_new_supply= (volume_pipe(G[C1_supply][C2_supply]['diameter_m'],G[C1_supply][C2_supply]['length_m'])+ volume_pipe(G[C2_supply][C3_supply]['diameter_m'],G[C2_supply][C3_supply]['length_m']))/((volume_pipe(G[C1_supply][C2_supply]['diameter_m'] ,G[C1_supply][C2_supply]['length_m'])/G[C1_supply][C2_supply]['mdot'])+(volume_pipe(G[C2_supply][C3_supply]['diameter_m'] ,G[C2_supply][C3_supply]['length_m'])/G[C2_supply][C3_supply]['mdot']))
    mdot_new_return = mdot_new_supply

   
    mdot_new_C1 = G[C1_supply][C1_return]['mdot'] + G[C1_supply][C2_supply]['mdot'] - mdot_new_supply
    mdot_new_C3 = G[C3_supply][C3_return]['mdot']  + mdot_new_return -  G[C3_return][C2_return]['mdot']


##############################           NEW CONSUMER RERTURN_TEMP AND NEW DEMANDS            ###################################

    ### get all incmoing massflows and returntemperatures at C3_return###
  
    total_sum_mdot_C3_return = 0
    total_sum_return = 0   ##### this sums over massflows and returntemperature because it is used as a sumproduct below

    for predecessor in G.predecessors(C3_return):
        # Check if the predecessor is not C3_supply
        if predecessor != C3_supply:
            total_sum_mdot_C3_return += G[predecessor][C3_return]['mdot']
    

    total_sum_return = 0
    for predecessor in G.predecessors(C3_return):
        if predecessor != C3_supply:
            total_sum_return += G[predecessor][C3_return]['mdot'] * G[predecessor][C3_return]['return_temp']
    


    #New return temperature for C3
    T_C3_return_new= G.nodes[C3_return]['T_k']+(G.nodes[C3_return]['T_k'] * total_sum_mdot_C3_return - total_sum_return)/(mdot_new_C3)

    #new aggregated Demand for C3
    Demand_C3_new= mdot_new_C3*c_p*(G.nodes[C3_supply]['T_k']-T_C3_return_new)

    #new aggregated Demand for C1
    Demand_C1_new= G[C1_supply][C1_return]['Demand']+G[C2_supply][C2_return]['Demand']+G[C3_supply][C3_return]['Demand']-Demand_C3_new   

    #New return temperature for C1
    T_C1_return_new= G.nodes[C1_supply]['T_k']-Demand_C1_new/(mdot_new_C1*c_p)


################################             NEW HEAT TRANSMISSION COEFFICIENT              ####################################

    T_return_returnpipe = (G[C2_return][C1_return]['return_temp']*G[C2_return][C1_return]['mdot'] + G[C1_supply][C1_return]['return_temp']*G[C1_supply][C1_return]['mdot'] - T_C1_return_new *mdot_new_C1)/(mdot_new_return)

    # heat transmission coeff:
    k_new_return= (c_p*mdot_new_return)/(np.pi *l_new_return*d_new_return)*np.log((G.nodes[C3_return]['T_k']-T_ambient)/(T_return_returnpipe-T_ambient))

    #to get the returntemp for the supply pipe we need to regard all other massflows that flow into C3_supply 
    ### get all incmoing massflows and returntemperatures at C3_supply##
    total_sum_mdot_C3_supply = 0
    for predecessor in G.predecessors(C3_supply):
        total_sum_mdot_C3_supply += G[predecessor][C3_supply]['mdot']
            

    total_sum_supply = 0
    for predecessor in G.predecessors(C3_supply):
        total_sum_supply +=  G[predecessor][C3_supply]['mdot'] *  G[predecessor][C3_supply]['return_temp']


    T_return_supplypipe = G.nodes[C3_supply]['T_k']+(G.nodes[C3_supply]['T_k']*total_sum_mdot_C3_supply - total_sum_supply)/(mdot_new_supply)
    k_new_supply= (c_p*mdot_new_supply)/(np.pi *l_new_supply*d_new_supply)*np.log((G.nodes[C1_supply]['T_k']-T_ambient)/(T_return_supplypipe-T_ambient))

###################################            NEW FRICTION FACTOR             #############################

### to satisfy the consraint, that the pressure at the nodes shouldnt , we need to adjust the friction factor 
### in order to do that we need some more equations frrm fluid mechanics 

### to get the reyonldsnumber we first need to get the fluid velocity in the aggregated pipe 

    v_supply_new = 4*mdot_new_supply/(np.pi*rho_water(T_return_supplypipe)*1000*d_new_supply**2)
    Re_supply_new = v_supply_new * d_new_supply /(viscosity_water(T_return_supplypipe))*1000000

    v_return_new = 4*mdot_new_return/(np.pi*rho_water(T_return_returnpipe)*1000*d_new_return**2)
    Re_return_new = v_return_new * d_new_return /(viscosity_water(T_return_returnpipe))*1000000
    
    k=0.00002 # pipe roughness in m
    def nikuradse(Re, k, d):
        # Calculate the friction factor using the Nikuradse method
        # This uses the empirical relationship for turbulent flow
        f = (1 /(-2 * np.log10((k / (3.71 * d))+(5.74/Re**0.9))))**2
        return f

    f_return_new= nikuradse(Re_return_new,k,d_new_return)
    f_supply_new= nikuradse(Re_supply_new,k,d_new_supply)
    
###get the additional resistance
    f_add_supply=((G.nodes[C1_supply]['p_bar']-G.nodes[C3_supply]['p_bar'])*100000*np.pi**2*rho_water(T_return_supplypipe)*1000*d_new_supply**4)/(8*mdot_new_supply**2)-l_new_supply/d_new_supply*f_supply_new
    f_add_return=((G.nodes[C3_return]['p_bar']-G.nodes[C1_return]['p_bar'])*100000*np.pi**2*rho_water(T_return_returnpipe)*1000*d_new_return**4)/(8*mdot_new_return**2)-l_new_return/d_new_return*f_return_new
    

##################################                   NEW EDGE PARAMETERS                #######################################
    if G[C2_supply][C2_return]['Demand'] != 0:
       a_left= (Demand_C1_new-G[C1_supply][C1_return]['Demand'])/G[C2_supply][C2_return]['Demand']
       a_right= (Demand_C3_new-G[C3_supply][C3_return]['Demand'])/G[C2_supply][C2_return]['Demand']
    else: 
       a_left=0
       a_right=0 
   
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
    #print(f'aggr.node : {C2_supply}, demand aggregated : {G[C2_supply][C2_return]["Demand"]} C1 Demand (ID:{C1_supply}): {Demand_C1_new}, C3 Demand  (ID:{C3_supply}): {Demand_C3_new} , a_left : {a_left}, a right: {a_right}')
    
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

def branch_aggregation( G: nx.Graph, C1_supply: Any, C1_return: Any, C2_supply: Any, C2_return: Any, C3_supply: Any, C3_return: Any, delay_1: float, delay_2: float) -> None:
    """
    Perform branch aggregation of a branch with one leaf node.
    
    The leaf node (delay_1) is reconnected within the main branch.
    
    Args:
        G (nx.Graph): The network graph containing nodes and edges.
        C1_supply (Any): Supply branch node identifier.
        C1_return (Any): Return branch node identifier.
        C2_supply (Any): Supply leaf node identifier.
        C2_return (Any): Return leaf node identifier.
        C3_supply (Any): Supply node adjacent to the supply branch node.
        C3_return (Any): Return node adjacent to the return branch node.
        delay_1 (float): Delay time of the shorter (leaf) branch.
        delay_2 (float): Delay time of the main branch.

    Returns:
        None: The NetworkX graph is updated within aggregation_main script.
    
    Notes:
        - new node postion of aggergated leaf node is based on delay-time proportions to maintin graphical structure 
        - The function uses global variables like c_p and T_ambient, which must be defined elsewhere.

    """

############################################     NEW PIPE GEOMETRY        ############################################

    #new massflows
    mdot_new_p1 = G[C1_supply][C2_supply]['mdot'] + G[C1_supply][C3_supply]['mdot']
    mdot_new_p2 = G[C1_supply][C3_supply]['mdot'] 
    
    V_new_p1 = volume_pipe(G[C1_supply][C2_supply]['diameter_m'],G[C1_supply][C2_supply]['length_m'])*(1+G[C1_supply][C3_supply]['mdot']/G[C1_supply][C2_supply]['mdot'])
    V_new_p2 = volume_pipe(G[C1_supply][C3_supply]['diameter_m'],G[C1_supply][C3_supply]['length_m']) - volume_pipe(G[C1_supply][C2_supply]['diameter_m'],G[C1_supply][C2_supply]['length_m']) * G[C1_supply][C3_supply]['mdot']/G[C1_supply][C2_supply]['mdot']
   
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
    v_new_p1_supply = 4*mdot_new_p1/(np.pi*rho_water(G.nodes[C1_supply]['T_k'])*1000*d_new_p1**2)
    Re_new_p1_supply = v_new_p1_supply * d_new_p1/(viscosity_water(G.nodes[C1_supply]['T_k']))*1000000
    
    v_new_p2_supply = 4*mdot_new_p2/(np.pi*rho_water(G.nodes[C2_supply]['T_k'])*1000*d_new_p2**2)
    Re_new_p2_supply = v_new_p2_supply * d_new_p2/(viscosity_water(G.nodes[C2_supply]['T_k']))*1000000
    
    v_new_p1_return = 4*mdot_new_p1/(np.pi*rho_water(G.nodes[C1_return]['T_k'])*1000*d_new_p1**2)
    Re_new_p1_return = v_new_p1_return * d_new_p1/(viscosity_water(G.nodes[C1_return]['T_k']))*1000000
    
    v_new_p2_return = 4*mdot_new_p2/(np.pi*rho_water(G.nodes[C2_return]['T_k'])*1000*d_new_p2**2)
    Re_new_p2_return = v_new_p2_return * d_new_p2/(viscosity_water(G.nodes[C2_return]['T_k']))*1000000
    #### new friction factor
    f_new_p1_supply= nikuradse(Re_new_p1_supply,k,d_new_p1)
    f_new_p2_supply= nikuradse(Re_new_p2_supply,k,d_new_p2)
    f_new_p1_return= nikuradse(Re_new_p1_return,k,d_new_p1)
    f_new_p2_return= nikuradse(Re_new_p2_return,k,d_new_p2)
    ###get the additional resistance
    f_add_p1_supply=((G.nodes[C1_supply]['p_bar']-G.nodes[C2_supply]['p_bar'])*100000*np.pi**2*rho_water(G.nodes[C2_supply]['T_k'])*1000*d_new_p1**4)/(8*mdot_new_p1**2)-l_new_p1/d_new_p1*f_new_p1_supply
    f_add_p2_supply=((G.nodes[C2_supply]['p_bar']-G.nodes[C3_supply]['p_bar'])*100000*np.pi**2*rho_water(G.nodes[C3_supply]['T_k'])*1000*d_new_p2**4)/(8*mdot_new_p2**2)-l_new_p2/d_new_p2*f_new_p2_supply
    f_add_p1_return=((G.nodes[C1_return]['p_bar']-G.nodes[C2_return]['p_bar'])*100000*np.pi**2*rho_water(G.nodes[C2_return]['T_k'])*1000*d_new_p1**4)/(8*mdot_new_p1**2)-l_new_p1/d_new_p1*f_new_p1_return
    f_add_p2_return=((G.nodes[C2_return]['p_bar']-G.nodes[C3_return]['p_bar'])*100000*np.pi**2*rho_water(G.nodes[C2_return]['T_k'])*1000*d_new_p2**4)/(8*mdot_new_p2**2)-l_new_p2/d_new_p2*f_new_p2_return
    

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


def segmential_aggregation(G: nx.Graph, N1: Any, N2: Any, N3: Any) -> None:
    """
    Performs segmential aggregation in a graph G by collapsing the segment (N1 -> N2 -> N3)
    into a single edge (N1 -> N3) with aggregated properties.
    

    Args:
        G (nx.Graph): The network graph.
        N1 (Any): The starting node of the segment.
        N2 (Any): The middle node to be aggregated and removed.
        N3 (Any): The ending node of the segment.

    Returns:
        None
    """
    ### aggregated length
    l_new = G[N1][N2]['length_m'] + G[N2][N3]['length_m']
 
    ### aggregated diameter
    d_new = np.sqrt((G[N1][N2]['diameter_m']**2 * G[N1][N2]['length_m'] + G[N2][N3]['diameter_m']**2 * G[N2][N3]['length_m'])/(l_new))
   
    ### aggregated massflows
    mdot_new= (volume_pipe(G[N1][N2]['diameter_m'],G[N1][N2]['length_m'])+ volume_pipe(G[N2][N3]['diameter_m'],G[N2][N3]['length_m']))/((volume_pipe(G[N1][N2]['diameter_m'] ,G[N1][N2]['length_m'])/G[N1][N2]['mdot'])+(volume_pipe(G[N2][N3]['diameter_m'] ,G[N2][N3]['length_m'])/G[N2][N3]['mdot']))
   
    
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

