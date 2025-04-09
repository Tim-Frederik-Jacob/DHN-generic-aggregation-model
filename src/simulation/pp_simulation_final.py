# Author:  Sadman Noor / Tim Jacob

#%%Libraries
import pandapipes as pp
from pandapipes.component_models import Pipe
import json
import pandas as pd
from pandapipes import networks
import numpy as np
from shapely.geometry import MultiPoint, LineString, Point
import pandapipes.plotting as plot
import os
import re
import time
import matplotlib.pyplot as plt
import sys
import warnings
from tqdm import tqdm

warnings.filterwarnings("ignore", category=FutureWarning)


current_dir = os.path.dirname(os.path.abspath(__file__))
sys.path.append(os.path.join(current_dir, ".."))

repo_dir = os.path.join(current_dir, "../..")
with open(os.path.join(current_dir, "../..", "data/directories.json"), 'r') as json_file:
    directories = json.load(json_file)
    
### aggregated data 

def load_data_to_pandapipes(load_directory_simulation,date):
    #TODO: finish docstring
    
    """_summary_ : loads aggregated network data and consumer input (demand & flowrate) and poducer_input (supply_temp, power output, flow rate)

    Args:
        load_directory_simulation (_type_): _description_
        date (_str_): either 08/04/2022 for summer day or 13/12/2022 for winterday 

    Returns:
       pipes_data (_type_): _description_
       junction_data (_type_): _description_
       consumer_data (_type_): _description_
       supply_temp_prod (_type_): _description_
       mdot_prod (_type_): _description_
       mdot_cons (_type_): _description_
       consumer_demand_original (_type_): _description_

    """
    pipes_file_path = os.path.join(load_directory_simulation, 'aggregated_pipe_data.csv')
    nodes_file_path = os.path.join(load_directory_simulation, 'aggregated_node_data.csv')
    consumer_file_path = os.path.join(load_directory_simulation, 'aggregated_consumer_data.csv')
    
    pipes_data = pd.read_csv(pipes_file_path)   
    junction_data = pd.read_csv(nodes_file_path)   
    consumer_data = pd.read_csv(consumer_file_path)   
    
    
    ### measured data 
    supply_temp_prod_file_path = os.path.join(directories['prepared_measurement_data'], f'producer_supply_temperature_{date}.csv')
    mdot_prod_file_path = os.path.join(directories['prepared_measurement_data'], f'producer_supply_flowrate_{date}.csv')
    mdot_cons_file_path = os.path.join(directories['prepared_measurement_data'], f'consumer_flowrate_{date}.csv')
    consumer_demand_original_file_path = os.path.join(directories['prepared_measurement_data'], f'consumer_demand_{date}.csv')
    
    
    supply_temp_prod = pd.read_csv(supply_temp_prod_file_path)
    mdot_prod = pd.read_csv(mdot_prod_file_path).replace(0, 0.0001).round(4) #replaced 0 flowrate instances with 0.0001 to avoid simulation error
    mdot_cons = (pd.read_csv(mdot_cons_file_path, encoding='ISO-8859-1').rename(columns=lambda x: x.replace('ß', 'ss')).fillna(0).replace(0, 0.0001).round(4)) #same as before
    consumer_demand_original = (pd.read_csv(consumer_demand_original_file_path, encoding='ISO-8859-1').rename(columns=lambda x: x.replace('ß', 'ss')).fillna(0)) # filled empty cells with 0
    
    return pipes_data, junction_data, consumer_data, supply_temp_prod, mdot_prod, mdot_cons, consumer_demand_original


def load_shifting(consumer_data,consumer_demand_original,input_depth):
    #TODO: ADD DOCSTRING
    
    consumer_mapping = pd.read_csv(os.path.join(directories[f'aggregated_Network_data_{input_depth}_depth'], 'consumer_mapping.csv'))
    
    name_row = consumer_data['name'].tolist()  # Get the values in the 'name' column
    
    # Extract the first column from consumer_demand_original
    first_column = consumer_demand_original.iloc[:, 0]
    
    # Create a new DataFrame
    demand_splitted= pd.DataFrame(columns=name_row)
    
    # Set the first column as the first column of the new DataFrame
    demand_splitted.insert(0, consumer_demand_original.columns[0], first_column)
        
    name_to_status_mapping = dict(zip(consumer_mapping['name'], consumer_mapping['aggregation_status']))
    
    # Replace the column names in consumer_demand_original using the mapping
    consumer_demand_original.columns = [name_to_status_mapping.get(col, col) for col in consumer_demand_original.columns]
    
    for index, row in consumer_data.iterrows():
        # Get the name for the current row
        name = row['name']
        
        # Get the aggregation status (formula)
        formula = row['aggregation_status']
        
        # Initialize a list to store calculated values
        demand_values = []
        
        # Iterate through each timestep
        for i in range(len(consumer_demand_original)):
            # Start with the original formula
            current_formula = formula
            
            # Find all C# references in the formula using regex
            c_numbers = re.findall(r'C\d+', current_formula)
            
            # Replace each C# reference with its value or 0 if not found
            for c_num in c_numbers:
                if c_num in consumer_demand_original.columns:
                    # Get the value from consumer_demand_original for the current timestep
                    value = consumer_demand_original.iloc[i][c_num]
                    # Replace C# with its actual value
                    current_formula = current_formula.replace(c_num, str(value))
                else:
                    # Replace with 0 if the C# reference does not exist
                    current_formula = current_formula.replace(c_num, '0')
            
            try:
                # Evaluate the modified formula for the current timestep
                demand_value = eval(current_formula)
            except Exception as e:
                print(f"Error evaluating formula at index {index}, timestep {i}: {e}")
                demand_value = 0  # Fallback value in case of an error
                
            demand_values.append(demand_value)
        
        # Fill the respective column in demand_splitted
        demand_splitted[name] = demand_values
    return demand_splitted



def mdot_shifting(consumer_data,mdot_cons,input_depth):
    #TODO: ADD DOCSTRING
    consumer_mapping = pd.read_csv(os.path.join(directories[f'aggregated_Network_data_{input_depth}_depth'], 'consumer_mapping.csv'))
    
    name_row = consumer_data['name'].tolist()  # Get the values in the 'name' column
    
    # Extract the first column from mdot_cons
    first_column = mdot_cons.iloc[:, 0]
    
    # Create a new DataFrame
    mdot_splitted= pd.DataFrame(columns=name_row)
    
    # Set the first column as the first column of the new DataFrame
    mdot_splitted.insert(0, mdot_cons.columns[0], first_column)
        
    name_to_status_mapping = dict(zip(consumer_mapping['name'], consumer_mapping['aggregation_status']))
    
    # Replace the column names in mdot_cons using the mapping
    mdot_cons.columns = [name_to_status_mapping.get(col, col) for col in mdot_cons.columns]
    
    for index, row in consumer_data.iterrows():
        # Get the name for the current row
        name = row['name']
        
        # Get the aggregation status (formula)
        formula = row['aggregation_status']
        
        # Initialize a list to store calculated values
        mdot_values = []
        
        # Iterate through each timestep
        for i in range(len(mdot_cons)):
            # Start with the original formula
            current_formula = formula
            
            # Find all C# references in the formula using regex
            c_numbers = re.findall(r'C\d+', current_formula)
            
            # Replace each C# reference with its value or 0 if not found
            for c_num in c_numbers:
                if c_num in mdot_cons.columns:
                    # Get the value from mdot_cons for the current timestep
                    value = mdot_cons.iloc[i][c_num]
                    # Replace C# with its actual value
                    current_formula = current_formula.replace(c_num, str(value))
                else:
                    # Replace with 0 if the C# reference does not exist
                    current_formula = current_formula.replace(c_num, '0')
            
            try:
                # Evaluate the modified formula for the current timestep
                mdot_value = eval(current_formula)
            except Exception as e:
                print(f"Error evaluating formula at index {index}, timestep {i}: {e}")
                mdot_value = 0  # Fallback value in case of an error
                
            mdot_values.append(mdot_value)
        
        # Fill the respective column in demand_splitted
        mdot_splitted[name] = mdot_values
    return mdot_splitted

#%%  Functions


def build_pp_net(pipes_data, junction_data, consumer_data,consumer_demand_original, mdot_cons, supply_temp_prod, mdot_prod, time_step, supply_pressure, pressure_lift):

    """
    * build_pp_net is the main function which defines all the components and creates the network in Pandapipes

    ' Parameters
    :param df_geo_pipes: All the pipe information (except the newly created perpendicular pipes) of the Weil am Rhein network
    :type df_geo_pipes: pandas Dataframe 

    :param df_geo_junctions: All the junction information (except the newly created perpendicular pipes junctions) of the Weil am Rhein network
    :type df_geo_junctions: pandas Dataframe 
    
    :param time_step: current time step, necessary for updating massflow and demand

    :param consumer_demand_original: The load profile data of the consumers
    :type consumer_demand_original: pandas Dataframe 

    :param time_step: Current timestep/ Iterator in the timeseries simulation
    :type time_step: int

    ' Return
    :param net: Network
    :type net:

    """

    global net


    net = pp.create_empty_network(fluid="water") #Define the network with the heating fluid

    # Fixing water properties to specific magnitudes    
    pp.get_fluid(net).add_property('heat_capacity',pp.FluidPropertyConstant(4186), overwrite=True, warn_on_duplicates=False)
    pp.get_fluid(net).add_property('density',pp.FluidPropertyConstant(1000), overwrite=True, warn_on_duplicates=False)
    pp.get_fluid(net).add_property('viscosity',pp.FluidPropertyConstant(0.001002), overwrite=True, warn_on_duplicates=False)

    #######################################  Junctions  #############################################################################

    T_init = 273.15 + 10 #Initial junction temperature

    for Junction_ID, p_bar, T_k, x, y, pipetype, note in junction_data[['geo_ID', 'p_bar', 'T_k', 'x', 'y', 'type', 'note']].itertuples(index=False):
    
         junct_name = 'J' + str(Junction_ID)
         
         pp.create_junction(net, pn_bar=1.0, tfluid_k=T_init, name=junct_name, index=Junction_ID, geodata=(x, y) ,type = pipetype ,note =note)
         
    ####################################   Network's default pipes   ##############################################################

    t_amb = 273.15 + 10 # Initial pipe ambient (ground) temperature
    
    for from_junct, to_junct,type,length_km,diameter_m,loss_coefficient,heat_transfer_coef,note\
            in pipes_data[[ 'from_junction','to_junction', 'type','length_km','diameter_m','loss_coefficient','alpha_w_per_m2k','note']].apply(tuple, axis=1):
        
        
        pp.create_pipe_from_parameters(net, from_junction = from_junct, to_junction= to_junct, length_km= length_km, diameter_m=diameter_m,
                                        k_mm=0.01,loss_coefficient=loss_coefficient, sections=1, alpha_w_per_m2k=heat_transfer_coef, text_k=t_amb, 
                                        name=note, type=type)
    

    ######################## Consumer heat exchanger and flow control  ############################################

    consumer_data['intermediate_junction'] = range(600, 600 + len(consumer_data))

    positions = junction_data.set_index('geo_ID')[['x', 'y']].to_dict(orient='index')

    # Function to calculate the mean positions
    def calculate_intermediate_position(row):
        
        """ calculates intermediate position of start and end node of a consumer. 
        intermediate junction is the end of flow_control and beginning of heat_exchanger
    
        Args:
            :row: consumer_data row

        Returns:
            :x,y: long,lat
        """
        from_pos = positions.get(row['from_junction'])
        to_pos = positions.get(row['to_junction'])

        if from_pos and to_pos:
            # Calculate the mean of x and y
            intermediate_x = (from_pos['x'] + to_pos['x']) / 2
            intermediate_y = (from_pos['y'] + to_pos['y']) / 2
            return pd.Series([intermediate_x, intermediate_y])
        return pd.Series([None, None])

    consumer_data[['intermediate_x', 'intermediate_y']] = consumer_data.apply(calculate_intermediate_position, axis=1)
    
    intermediate_junctions = consumer_data[['intermediate_junction', 'intermediate_x', 'intermediate_y']].copy()
    intermediate_junctions.columns = ['ID', 'x', 'y']
    for Junction_ID, x, y in intermediate_junctions[['ID','x', 'y']].itertuples(index=False):
        
            junct_name = 'J' + str(Junction_ID)
        
            pp.create_junction(net, pn_bar=1.0, tfluid_k=T_init, name=junct_name, index=Junction_ID, geodata=(x, y), note='consumer intermediate')
         

    for from_junct, to_junct, address in consumer_data[['from_junction', 'intermediate_junction','name']].apply(tuple, axis=1):

        if address in mdot_cons.columns:
            mdot = mdot_cons[address].iloc[time_step]
        else:
            mdot = 0.0001
        pp.create_flow_control(net, from_junction=from_junct,
                                to_junction=to_junct, controlled_mdot_kg_per_s=mdot,
                                control_active= True, in_service=True, name=address) # creating consumer flow control

        
    for from_junct,to_junct,address in consumer_data[['intermediate_junction','to_junction','name']].apply(tuple, axis=1):
       
        if address in consumer_demand_original.columns:
            demand = (consumer_demand_original[address].iloc[time_step])*1000 #in Watts
        else:
            demand = 0   
        pp.create_heat_exchanger(net, from_junction=from_junct,
                                to_junction=to_junct,
                                qext_w=demand, loss_coefficient=0, name=address) # consumer hex creation

 

    #! #! nur für wichtige Kommentare und Anmerkungen!
    #!############################################## Production plant  ######################################################################################

    sup_idx = [493,495,320] # Supply junctions #!hard coded !config
    inter_idx=[499,500,501] # intermediate junctions
    rtn_idx = [494,496,408] # Return junctions of the producers
    plants = ['Gemeinschaftschule','Real Schule','Oil Boiler'] 
    Prsr_supplier_bar = [5,5,5] # Initial supply pressure of the mass pump of these producers
    
    for idx, (sup_idx,inter_idx, rtn_idx, plant, prsr) in enumerate(zip(sup_idx,inter_idx, rtn_idx, plants, Prsr_supplier_bar), start=1):
        mdot = mdot_prod[plant].iloc[time_step] #Producer mass flow rate from the measurement data
        t_supply = supply_temp_prod[plant].iloc[time_step] #Producer supply temperature from the measurement data
        print(plant, mdot,  t_supply)

        prod_pump = pp.create_circ_pump_const_mass_flow(net, return_junction = rtn_idx, flow_junction= inter_idx ,
                                                  p_flow_bar = prsr, mdot_flow_kg_per_s = mdot, t_flow_k=t_supply, type ='pt',
                                                   name=plant) # circulation pump mass creation
        flwctrl_prod_idx = pp.create_flow_control(net, from_junction=inter_idx,
                                            to_junction=sup_idx, controlled_mdot_kg_per_s=mdot,
                                             control_active= True,
                                            in_service=True, name=plant) # flow control creation
   
    t_supply_buffer = supply_temp_prod['HZ_Römerstrasse'].iloc[time_step] #biomass boiler supply temperature
    buffer_pump = pp.create_circ_pump_const_pressure(net, return_junction= 497, flow_junction= 498, p_flow_bar= supply_pressure, plift_bar=pressure_lift, t_flow_k= t_supply_buffer,
                                                name='Romerstrasse_buffer_pump', in_service=True) # creating pressure pump
    

def build_aggr_pp_net(pipes_data, junction_data, consumer_data,supply_temp_prod, mdot_prod, time_step, demand_splitted, mdot_splitted,supply_pressure, pressure_lift):
 #TODO change DOCSTRINGS
    """
    
    * build_aggr_pp_net is the main function which defines all the components and creates the network in Pandapipes

    ' Parameters
    :param df_geo_pipes: All the pipe information (except the newly created perpendicular pipes) of the Weil am Rhein network
    :type df_geo_pipes: pandas Dataframe 

    :param df_geo_junctions: All the junction information (except the newly created perpendicular pipes junctions) of the Weil am Rhein network
    :type df_geo_junctions: pandas Dataframe 
    
    :param time_step: current time step, necessary for updating massflow and demand

    :param consumer_demand_original: The load profile data of the consumers
    :type consumer_demand_original: pandas Dataframe 

    :param time_step: Current timestep/ Iterator in the timeseries simulation
    :type time_step: int

    ' Return
    :param net: Network
    :type net:

    """

    global net


    net = pp.create_empty_network(fluid="water") #Define the network with the heating fluid

    # Fixing water properties to specific magnitudes    
    pp.get_fluid(net).add_property('heat_capacity',pp.FluidPropertyConstant(4186), overwrite=True, warn_on_duplicates=False)
    pp.get_fluid(net).add_property('density',pp.FluidPropertyConstant(1000), overwrite=True, warn_on_duplicates=False)
    pp.get_fluid(net).add_property('viscosity',pp.FluidPropertyConstant(0.001002), overwrite=True, warn_on_duplicates=False)

    #######################################  Junctions  #############################################################################

    T_init = 273.15 + 10 #Initial junction temperature

    for Junction_ID, p_bar, T_k, x, y, pipetype, note in junction_data[['geo_ID', 'p_bar', 'T_k', 'x', 'y', 'type', 'note']].itertuples(index=False):
    
         junct_name = 'J' + str(Junction_ID)
         
         pp.create_junction(net, pn_bar=1.0, tfluid_k=T_init, name=junct_name, index=Junction_ID, geodata=(x, y) ,type = pipetype ,note =note)
         
    ####################################   Network's default pipes   ##############################################################

    t_amb = 273.15 + 10 # Initial pipe ambient (ground) temperature
    
    for from_junct, to_junct,type,length_km,diameter_m,loss_coefficient,heat_transfer_coef,note\
            in pipes_data[[ 'from_junction','to_junction', 'type','length_km','diameter_m','loss_coefficient','alpha_w_per_m2k','note']].apply(tuple, axis=1):
        
        
        pp.create_pipe_from_parameters(net, from_junction = from_junct, to_junction= to_junct, length_km= length_km, diameter_m=diameter_m,
                                        k_mm=0.01,loss_coefficient=loss_coefficient, sections=1, alpha_w_per_m2k=heat_transfer_coef, text_k=t_amb, 
                                        name=note, type=type)
    

    ######################## Consumer heat exchanger and flow control  ############################################

    consumer_data['intermediate_junction'] = range(600, 600 + len(consumer_data))

    positions = junction_data.set_index('geo_ID')[['x', 'y']].to_dict(orient='index')

    # Function to calculate the mean positions
    def calculate_intermediate_position(row):
        
        """ calculates intermediate position of start and end node of a consumer. 
        intermediate junction is the end of flow_control and beginning of heat_exchanger
    
        Args:
            :row: consumer_data row

        Returns:
            :x,y: long,lat
        """
        from_pos = positions.get(row['from_junction'])
        to_pos = positions.get(row['to_junction'])

        if from_pos and to_pos:
            # Calculate the mean of x and y
            intermediate_x = (from_pos['x'] + to_pos['x']) / 2
            intermediate_y = (from_pos['y'] + to_pos['y']) / 2
            return pd.Series([intermediate_x, intermediate_y])
        return pd.Series([None, None])

    consumer_data[['intermediate_x', 'intermediate_y']] = consumer_data.apply(calculate_intermediate_position, axis=1)
    
    intermediate_junctions = consumer_data[['intermediate_junction', 'intermediate_x', 'intermediate_y']].copy()
    intermediate_junctions.columns = ['ID', 'x', 'y']
    for Junction_ID, x, y in intermediate_junctions[['ID','x', 'y']].itertuples(index=False):
        
            junct_name = 'J' + str(Junction_ID)
        
            pp.create_junction(net, pn_bar=1.0, tfluid_k=T_init, name=junct_name, index=Junction_ID, geodata=(x, y), note='consumer intermediate')
         

    for from_junct, to_junct, address in consumer_data[['from_junction', 'intermediate_junction','name']].apply(tuple, axis=1):

        if address in mdot_splitted.columns:
            mdot = mdot_splitted[address].iloc[time_step]
        else:
            mdot = 0.0001
        pp.create_flow_control(net, from_junction=from_junct,
                                to_junction=to_junct, controlled_mdot_kg_per_s=mdot,
                                control_active= True, in_service=True, name=address) # creating consumer flow control

        
    for from_junct,to_junct,address in consumer_data[['intermediate_junction','to_junction','name']].apply(tuple, axis=1):
       
        if address in demand_splitted.columns:
            demand = (demand_splitted[address].iloc[time_step])*1000 #in Watts
        else:
            demand = 0   
        pp.create_heat_exchanger(net, from_junction=from_junct,
                                to_junction=to_junct,
                                qext_w=demand, loss_coefficient=0, name=address) # consumer hex creation

 


    ############################################### Production plant  ######################################################################################

    sup_idx = [493,495,320] # Supply junctions #!hard coded !config
    inter_idx=[499,500,501] # intermediate junctions
    rtn_idx = [494,496,408] # Return junctions of the producers
    plants = ['Gemeinschaftschule','Real Schule','Oil Boiler'] 
    Prsr_supplier_bar = [5,5,5] # Initial supply pressure of the mass pump of these producers
    
    for idx, (sup_idx,inter_idx, rtn_idx, plant, prsr) in enumerate(zip(sup_idx,inter_idx, rtn_idx, plants, Prsr_supplier_bar), start=1):
        mdot = mdot_prod[plant].iloc[time_step] #Producer mass flow rate from the measurement data
        t_supply = supply_temp_prod[plant].iloc[time_step] #Producer supply temperature from the measurement data
        print(plant, mdot,  t_supply)

        prod_pump = pp.create_circ_pump_const_mass_flow(net, return_junction = rtn_idx, flow_junction= inter_idx ,
                                                  p_flow_bar = prsr, mdot_flow_kg_per_s = mdot, t_flow_k=t_supply, type ='pt',
                                                   name=plant) # circulation pump mass creation
        flwctrl_prod_idx = pp.create_flow_control(net, from_junction=inter_idx,
                                            to_junction=sup_idx, controlled_mdot_kg_per_s=mdot,
                                             control_active= True,
                                            in_service=True, name=plant) # flow control creation
   
    t_supply_buffer = supply_temp_prod['HZ_Römerstrasse'].iloc[time_step] #biomass boiler supply temperature
    buffer_pump = pp.create_circ_pump_const_pressure(net, return_junction= 497, flow_junction= 498, p_flow_bar= supply_pressure, plift_bar=pressure_lift, t_flow_k= t_supply_buffer,
                                                name='Romerstrasse_buffer_pump', in_service=True) # creating pressure pump
        
def run_simulation(time_step, dataframes,save_directory_simulation):  
    #TODO: EDIT DOCSTRING
    """

    ' Parameters
    :param time_step: Current timestep/ Iterator in the timeseries simulation
    :type time_step: int

    """
    try:
        pp.pipeflow(net, iter=50, mode='sequential')
        result_sim(time_step, dataframes,save_directory_simulation)
        
    except Exception as e:
        print(f"Error in run_simulation: {e}")
        raise  # Ensure the exception is raised to be caught in the main loop


def result_sim(time_step, dataframes,save_directory_simulation):
        #TODO: EDIT DOCSTRING
    """
    Creates results dataframe within every time_step.
    
    Args:
    :time_step: Current time step for results.
    :dataframes: Dictionary of DataFrames to update.
    """

    # Mapping DataFrame variables to their result locations and corresponding CSV paths
    results_mapping = {
        'df_junc_temp': ('res_junction', 't_k', os.path.join(save_directory_simulation, 'df_junc_temp.csv')),
        'df_junc_prsr': ('res_junction', 'p_bar', os.path.join(save_directory_simulation, 'df_junc_prsr.csv')),
        'df_pipe_massflow_from': ('res_pipe', 'mdot_from_kg_per_s', os.path.join(save_directory_simulation, 'df_pipe_massflow_from.csv')),
        'df_pipe_massflow_to': ('res_pipe', 'mdot_to_kg_per_s', os.path.join(save_directory_simulation, 'df_pipe_massflow_to.csv')),
        'df_pipe_temp_from': ('res_pipe', 't_from_k', os.path.join(save_directory_simulation, 'df_pipe_temp_from.csv')),
        'df_pipe_temp_to': ('res_pipe', 't_outlet_k', os.path.join(save_directory_simulation, 'df_pipe_temp_to.csv')),
        'df_pipe_prsr_from': ('res_pipe', 'p_from_bar', os.path.join(save_directory_simulation, 'df_pipe_prsr_from.csv')),
        'df_pipe_prsr_to': ('res_pipe', 'p_to_bar', os.path.join(save_directory_simulation, 'df_pipe_prsr_to.csv')),
        'df_hex_mdot_from': ('res_heat_exchanger', 'mdot_from_kg_per_s', os.path.join(save_directory_simulation, 'df_hex_mdot_from.csv')),
        'df_hex_mdot_to': ('res_heat_exchanger', 'mdot_to_kg_per_s', os.path.join(save_directory_simulation, 'df_hex_mdot_to.csv')),
        'df_hex_power': ('heat_exchanger', 'qext_w', os.path.join(save_directory_simulation, 'df_hex_power.csv')),
        'df_hex_temp_from': ('res_heat_exchanger', 't_from_k', os.path.join(save_directory_simulation, 'df_hex_temp_from.csv')),
        'df_hex_temp_to': ('res_heat_exchanger', 't_outlet_k', os.path.join(save_directory_simulation, 'df_hex_temp_to.csv')),
        'df_flwctrl_mdot_from': ('res_flow_control', 'mdot_from_kg_per_s', os.path.join(save_directory_simulation, 'df_flwctrl_mdot_from.csv')),
        'df_flwctrl_mdot_to': ('res_flow_control', 'mdot_to_kg_per_s', os.path.join(save_directory_simulation, 'df_flwctrl_mdot_to.csv')),
        'df_flwctrl_prsr_from': ('res_flow_control', 'p_from_bar', os.path.join(save_directory_simulation, 'df_flwctrl_prsr_from.csv')),
        'df_flwctrl_prsr_to': ('res_flow_control', 'p_to_bar', os.path.join(save_directory_simulation, 'df_flwctrl_prsr_to.csv')),
        'df_pump_massflow': ('res_circ_pump_pressure', 'mdot_from_kg_per_s', os.path.join(save_directory_simulation, 'df_pump_massflow.csv')),
    }

    # Transposing the results for easier location access
    res_junction = net.res_junction.T
    res_pipe = net.res_pipe.T
    res_hex = net.res_heat_exchanger.T
    hex = net.heat_exchanger.T
    res_flwctrl = net.res_flow_control.T
    res_pump = net.res_circ_pump_pressure.T
    
    # Mapping the result DataFrames for easier referencing
    result_dfs = {
        'res_junction': res_junction,
        'res_pipe': res_pipe,
        'res_heat_exchanger': res_hex,
        'heat_exchanger': hex,
        'res_flow_control': res_flwctrl,
        'res_circ_pump_pressure': res_pump
    }

    # Iterate over the mapping, update the corresponding DataFrames, and save to CSV
    for df_name, (result_key, field_name, csv_path) in results_mapping.items():
        result_df = result_dfs[result_key]
        series_data = result_df.loc[field_name]  # Get the series data

        # Check if the DataFrame is empty, if so, initialize it
        if dataframes[df_name].empty:
            num_cols = len(series_data)
            col_names = list(range(num_cols))
            dataframes[df_name] = pd.DataFrame(columns=col_names)

        # Check if the row for the current time step already exists
        if time_step in dataframes[df_name].index:
            # Overwrite the existing row
            dataframes[df_name].loc[time_step] = series_data.values
        else:
            # Append the series as a new row to the DataFrame
            new_row = pd.DataFrame([series_data.values], columns=dataframes[df_name].columns, index=[time_step])
            dataframes[df_name] = pd.concat([dataframes[df_name], new_row])

        # Save to CSV
        try:
            dataframes[df_name].to_csv(csv_path, index=False)
        except Exception as e:
            print(f"Error saving {df_name}: {e}")
    try:
        pd.DataFrame(net.junction).to_csv(os.path.join(save_directory_simulation, 'df_junc_index.csv'), index=False)
        pd.DataFrame(net.pipe).to_csv(os.path.join(save_directory_simulation, 'df_pipe_index.csv'), index=False)
        pd.DataFrame(net.heat_exchanger).to_csv(os.path.join(save_directory_simulation, 'df_hex_index.csv'), index=False)
    except Exception as e:
        print(f"Error saving component index files: {e}")

##########################################################      data post-processing      ###########################################

def data_post_processing(net,mdot_splitted,demand_splitted,save_directory_simulation):
    #TODO: ADD DOCSTRING
    # Load the DataFrames
    df_junc_index = pd.read_csv(f'{save_directory_simulation}\\df_junc_index.csv')
    df_junc_temp = pd.read_csv(f'{save_directory_simulation}\\df_junc_temp.csv', header=None)
    df_junc_prsr = pd.read_csv(f'{save_directory_simulation}\\df_junc_prsr.csv', header=None)
    
    # Extract the names from df_junc_index
    junction_names = df_junc_index['name'].values
    
    # Insert the names as the first row in df_junc_temp
    df_junc_temp = pd.DataFrame(np.vstack([junction_names, df_junc_temp.values]), 
                                index=['name'] + df_junc_temp.index.tolist(), 
                                columns=df_junc_temp.columns)
    
    # Insert the names as the first row in df_junc_prsrs
    df_junc_prsr = pd.DataFrame(np.vstack([junction_names, df_junc_prsr.values]), 
                                 index=['name'] + df_junc_prsr.index.tolist(), 
                                 columns=df_junc_prsr.columns)
    
    df_junc_prsr = df_junc_prsr.drop(index=[0])
    df_junc_temp = df_junc_temp.drop(index=0)
    
    
    
    df_junc_temp.to_csv(f'{save_directory_simulation}\\updated_df_junc_temp.csv', index=False)
    df_junc_prsr.to_csv(f'{save_directory_simulation}\\updated_df_junc_prsr.csv', index=False)
    
    df_junction_geodata = net.junction_geodata
    df_junction_geodata.to_csv(f'{save_directory_simulation}\\df_junc_geodata.csv', index=False)
    
    df_flow_control_index = net.flow_control
    df_flow_control_index.to_csv(f'{save_directory_simulation}\\df_flow_control_index.csv', index=False)
    
       
    if mdot_splitted is not None:
        mdot_splitted.to_csv(f'{save_directory_simulation}\\mdot_splitted.csv', index=False)
    
    if demand_splitted is not None:
        demand_splitted.to_csv(f'{save_directory_simulation}\\demand_splitted.csv', index=False)


def simulation_main(load_directory_simulation,save_directory_simulation,season,input_depth):
    #TODO: ADD DOCSTRING
    if season == 'winter':
        date= 'dec13'
    if season == 'summer':
        date = 'aug4'
    # Load necessary data
    pipes_data, junction_data, consumer_data, supply_temp_prod, mdot_prod, mdot_cons, consumer_demand_original = load_data_to_pandapipes(load_directory_simulation,date)
    
    # create new load and mass flow profiles from consumer mapping 
    mdot_splitted = mdot_shifting(consumer_data, mdot_cons,input_depth)
    demand_splitted = load_shifting(consumer_data, consumer_demand_original,input_depth)
     
    print(f'{consumer_data['Q_Watt'].iloc[0] - demand_splitted['Otto-Boll-Strasse_11'].iloc[34]*1000}')
    pressure_directory =directories['prepared_measurement_data']
    pressure_data = pd.read_csv(f'{pressure_directory}\\pressure_input_{date}.csv',skiprows=1)
    
    total_time_steps = len(consumer_demand_original)
    
    ### creates csv directory 
    df_names_list = [
        'df_junc_prsr', 'df_junc_temp', 'df_pipe_massflow_from', 'df_pipe_massflow_to',
        'df_pipe_temp_from', 'df_pipe_temp_to', 'df_pipe_prsr_from', 'df_pipe_prsr_to',
        'df_hex_mdot_from', 'df_hex_mdot_to', 'df_hex_power', 'df_hex_temp_from',
        'df_hex_temp_to', 'df_flwctrl_mdot_from', 'df_flwctrl_mdot_to',
        'df_flwctrl_prsr_from', 'df_flwctrl_prsr_to', 'df_pump_massflow'
    ]
    dataframes = {df_name: pd.DataFrame() for df_name in df_names_list} 
    

    start_time = time.time()
    for time_step in tqdm(range(0, total_time_steps), desc="Simulation Progress"):
        supply_pressure = pressure_data.iloc[time_step, 1] 
        pressure_lift = pressure_data.iloc[time_step, 1] - pressure_data.iloc[time_step, 0] 
        
        build_aggr_pp_net(pipes_data, junction_data, consumer_data,supply_temp_prod, mdot_prod, time_step, demand_splitted, mdot_splitted,supply_pressure,pressure_lift)
        run_simulation(time_step, dataframes,save_directory_simulation) 

    end_time = time.time()
    time_taken = end_time - start_time
    minutes = int(time_taken // 60)
    seconds = time_taken % 60
    print(f"Total time taken for the simulation: {minutes} minutes and {seconds:.2f} seconds")
    data_post_processing(net,mdot_splitted,demand_splitted,save_directory_simulation)
    
def simulation_main_calibration(load_directory_simulation,save_directory_simulation,season):
    #TODO: ADD DOCSTRING
    if season == 'winter':
        date= 'dec13'
    if season == 'summer':
        date = 'aug4'
    pipes_data, junction_data, consumer_data, supply_temp_prod, mdot_prod, mdot_cons, consumer_demand_original = load_data_to_pandapipes(load_directory_simulation,date)
   
    ### input for pressur pump 
    pressure_directory =directories['prepared_measurement_data']
    pressure_data = pd.read_csv(f'{pressure_directory}\\pressure_input_{date}.csv',skiprows=1)
    
    total_time_steps = len(consumer_demand_original)
    
    ### creates csv directory 
    df_names_list = [
        'df_junc_prsr', 'df_junc_temp', 'df_pipe_massflow_from', 'df_pipe_massflow_to',
        'df_pipe_temp_from', 'df_pipe_temp_to', 'df_pipe_prsr_from', 'df_pipe_prsr_to',
        'df_hex_mdot_from', 'df_hex_mdot_to', 'df_hex_power', 'df_hex_temp_from',
        'df_hex_temp_to', 'df_flwctrl_mdot_from', 'df_flwctrl_mdot_to',
        'df_flwctrl_prsr_from', 'df_flwctrl_prsr_to', 'df_pump_massflow'
    ]
    dataframes = {df_name: pd.DataFrame() for df_name in df_names_list} 
    

    start_time = time.time()
    for time_step in tqdm(range(0, total_time_steps), desc="Simulation Progress"):
        supply_pressure = pressure_data.iloc[time_step, 1] 
        pressure_lift = pressure_data.iloc[time_step, 1] - pressure_data.iloc[time_step, 0] 
        
        build_pp_net(pipes_data, junction_data, consumer_data,consumer_demand_original, mdot_cons, supply_temp_prod, mdot_prod, time_step,supply_pressure,pressure_lift)
        run_simulation(time_step, dataframes,save_directory_simulation) 

    end_time = time.time()
    time_taken = end_time - start_time
    minutes = int(time_taken // 60)
    seconds = time_taken % 60
    print(f"Total time taken for the simulation: {minutes} minutes and {seconds:.2f} seconds")
    mdot_splitted= None
    demand_splitted=None
    data_post_processing(net,mdot_splitted, demand_splitted, save_directory_simulation)
    
    
    


if __name__ == "__main__":
    simulation_type = input("Enter 1 for calibration and 2 for validation simulation: ")
    season = input("enter 'winter' or 'summer': ").lower()
    if simulation_type =='1':
        load_directory_simulation = directories['preprocessed_Network_data']
        save_directory_simulation = directories[f'preprocessed_simulation_data_full_day_{season}']
        simulation_main_calibration(load_directory_simulation,save_directory_simulation,season)
        
    if simulation_type == '2':
        input_depth = input("please enter 'low', 'middle', 'full' or 'custom' for default values: ").lower()
        if input_depth in ['low', 'middle', 'full','custom']:
            
            load_directory_simulation = directories[f'aggregated_Network_data_{input_depth}_depth']
            save_directory_simulation = directories[f'aggregated_Network_{input_depth}_depth_simulation_results_{season}']
            
            simulation_main(load_directory_simulation, save_directory_simulation, season,input_depth)
        else:
            print('no input data')
            
