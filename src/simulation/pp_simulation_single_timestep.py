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
import time
import matplotlib.pyplot as plt
import sys
from tqdm import tqdm



current_dir = os.path.dirname(os.path.abspath(__file__))
sys.path.append(os.path.join(current_dir, ".."))

repo_dir = os.path.join(current_dir, "../..")
with open(os.path.join(current_dir, "../..", "data/directories.json"), 'r') as json_file:
    directories = json.load(json_file)
    
save_directory = directories['preprocessed_simulation_data_single_timestep']
### aggregated data 

pipes_file_path = os.path.join(repo_dir, directories['preprocessed_Network_data'], 'aggregated_pipe_data.csv')
nodes_file_path = os.path.join(repo_dir, directories['preprocessed_Network_data'], 'aggregated_node_data.csv')
consumer_file_path = os.path.join(repo_dir, directories['preprocessed_Network_data'], 'aggregated_consumer_data.csv')

pipes_data = pd.read_csv(pipes_file_path)   
junction_data = pd.read_csv(nodes_file_path)   
consumer_data = pd.read_csv(consumer_file_path)   

### measured data 

supply_temp_prod_file_path = os.path.join(directories['measurement_data'], 'producer_supply_temperature_dec13.csv')
mdot_prod_file_path = os.path.join(directories['measurement_data'], 'producer_supply_flowrate_dec13.csv')
mdot_cons_file_path = os.path.join(directories['measurement_data'], 'consumer_flowrate_proportional_split_extended.csv')
df_customer_power_file_path = os.path.join(directories['measurement_data'], 'consumer_demand_proportional_split_extended.csv')
consumer_supply_temp_file_path = os.path.join(directories['measurement_data'], 'consumer_sup_temp_extended.csv')

supply_temp_prod = pd.read_csv(supply_temp_prod_file_path)
mdot_prod = pd.read_csv(mdot_prod_file_path).replace(0, 0.0001).round(4) #replaced 0 flowrate instances with 0.0001 to avoid simulation error
mdot_cons = (pd.read_csv(mdot_cons_file_path).rename(columns=lambda x: x.replace('ß', 'ss')).fillna(0).replace(0, 0.0001).round(4)) #same as before
df_customer_power = (pd.read_csv(df_customer_power_file_path).rename(columns=lambda x: x.replace('ß', 'ss')).fillna(0)) # filled empty cells with 0
df_consumer_supply_temp = (pd.read_csv(consumer_supply_temp_file_path).rename(columns=lambda x: x.replace('ß', 'ss')).fillna(0)) # filled empty cells with 0

total_time_steps = 1

#%%  Functions
pressure_directory =directories['Original_simulation_results']
pressure_data = pd.read_csv(f'{pressure_directory}\\updated_df_junc_prsr.csv' ,usecols=[445,446],skiprows=1)



def build_pp_net(pipes, junctions, customer_power, time_step ,supply_pressure, pressure_lift):

    """
    build_pp_net is the main function which defines all the components and creates the network in Pandapipes

    ' Args
    
    :pipes: pipe data (from_junction,to_junction,type,length_km,diameter_m,loss_coefficient,alpha_w_per_m2k)
    :nodes: node data (ID,p_bar,t_k,type,x,y)
    :customer_power:
    
    """


    global net

    no_mdot_data = []
    total_consumer =0

    net = pp.create_empty_network(fluid="water") #Define the network with the heating fluid

    # Fixing water properties to specific magnitudes    
    pp.get_fluid(net).add_property('heat_capacity',pp.FluidPropertyConstant(4186), overwrite=True, warn_on_duplicates=False)
    pp.get_fluid(net).add_property('density',pp.FluidPropertyConstant(1000), overwrite=True, warn_on_duplicates=False)
    pp.get_fluid(net).add_property('viscosity',pp.FluidPropertyConstant(0.001002), overwrite=True, warn_on_duplicates=False)
    
    
#######################################################################################################################################################
#######################################           JUNCTIONS               #############################################################################
#######################################################################################################################################################

    T_init = 273.15 + 10 #Initial junction temperature

    for Junction_ID, p_bar, T_k, x, y, pipetype, note in junction_data[['geo_ID', 'p_bar', 'T_k', 'x', 'y', 'type', 'note']].itertuples(index=False):
    
         junct_name = 'J' + str(Junction_ID)
         
         pp.create_junction(net, pn_bar=1.0, tfluid_k=T_init, name=junct_name, index=Junction_ID, geodata=(x, y) ,type = pipetype ,note =note)
         
#######################################################################################################################################################
#######################################              PIPES                #############################################################################
#######################################################################################################################################################
    t_amb = 273.15 + 10 # Initial pipe ambient (ground) temperature
    
    for from_junct, to_junct,type,length_km,diameter_m,loss_coefficient,heat_transfer_coef,note\
            in pipes_data[[ 'from_junction','to_junction', 'type','length_km','diameter_m','loss_coefficient','alpha_w_per_m2k','note']].apply(tuple, axis=1):
        
        
        pp.create_pipe_from_parameters(net, from_junction = from_junct, to_junction= to_junct, length_km= length_km, diameter_m=diameter_m,
                                        k_mm=0.01,loss_coefficient=loss_coefficient, sections=1, alpha_w_per_m2k=heat_transfer_coef, text_k=t_amb, 
                                        name=note, type=type)
    
#######################################################################################################################################################
#######################################              CONSUMER             #############################################################################
#######################################################################################################################################################
    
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
                                to_junction=to_junct, controlled_mdot_kg_per_s=mdot,#diameter_m=25e-3, 
                                control_active= True, in_service=True, name=address) # creating consumer flow control

        
    for from_junct,to_junct,address in consumer_data[['intermediate_junction','to_junction','name']].apply(tuple, axis=1):
       
        if address in df_customer_power.columns:
            demand = (df_customer_power[address].iloc[time_step])*1000
        else:
            demand = 0   
        pp.create_heat_exchanger(net, from_junction=from_junct,
                                to_junction=to_junct, #diameter_m=25e-3,
                                qext_w=demand, loss_coefficient=0, name=address) # consumer hex creation

 


#######################################################################################################################################################
#######################################              PRODUCER              ############################################################################
#######################################################################################################################################################

    sup_idx = [493,495,320] # Supply junctions #!hard coded !config
    inter_idx=[499,500,501] # intermediate junctions
    rtn_idx = [494,496,408] # Return junctions of the producers
    plants = ['Gemeinschaftschule','Real Schule','Oil Boiler'] 
    Prsr_supplier_bar = [5,5,5] # Initial supply pressure of the mass pump of producers
    
    for idx, (sup_idx,inter_idx, rtn_idx, plant, prsr) in enumerate(zip(sup_idx,inter_idx, rtn_idx, plants, Prsr_supplier_bar), start=1):
        mdot = mdot_prod[plant].iloc[time_step]  #Producer mass flow rate from the measurement data
        t_supply = supply_temp_prod[plant].iloc[time_step] #Producer supply temperature from the measurement data
        print(plant, mdot,  t_supply)

        prod_pump = pp.create_circ_pump_const_mass_flow(net, return_junction = rtn_idx, flow_junction= inter_idx ,
                                                  p_flow_bar = prsr, mdot_flow_kg_per_s = mdot, t_flow_k=t_supply, type ='pt',
                                                   name=plant) # circulation pump mass creation
        flwctrl_prod_idx = pp.create_flow_control(net, from_junction=inter_idx,
                                            to_junction=sup_idx, controlled_mdot_kg_per_s=mdot,
                                            diameter_m=25e-3, control_active= True,
                                            in_service=True, name=plant) # flow control creation
   
    t_supply_buffer = supply_temp_prod['HZ_Römerstrasse'].iloc[time_step] #biomass boiler supply temperature
    
    buffer_pump = pp.create_circ_pump_const_pressure(net, return_junction= 497, flow_junction= 498, p_flow_bar= supply_pressure, plift_bar=pressure_lift, t_flow_k= t_supply_buffer,
                                                name='Romerstrasse_buffer_pump', in_service=True) # creating pressure pump
    


        
def run_simulation(time_step):  
    """
    runs pandapipes pipeflow for give time_step
    
    'Args
    :time_step:
    
    """
    try:
        print("Starting pipeflow simulation...")
        # Run the pipeflow simulation
        pp.pipeflow(net, iter=50, mode='all')
        print("Pipeflow simulation completed.")
        
        # Calculate the differential pressure
        last_successful_diff_prsr = net.res_junction.loc[145]['p_bar'] - net.res_junction.loc[302]['p_bar']
     
        # Generate results for the current time step
        result_sim(time_step)
        
        return last_successful_diff_prsr
    except Exception as e:
        print(f"Error in run_simulation: {e}")
        raise  # Ensure the exception is raised to be caught in the main loop


def result_sim(time_step):
    """
    creates results dataframe within every time_step
    
    Args:
    :time_step:
    """
    global save_directory
    
    # Ensure save_directory exists
    if not os.path.exists(save_directory):
        os.makedirs(save_directory)

    # Mapping DataFrame variables to their result locations and corresponding CSV paths
    results_mapping = {
        'df_junc_temp': ('res_junction', 't_k', os.path.join(save_directory, 'df_junc_temp.csv')),
        'df_junc_prsr': ('res_junction', 'p_bar', os.path.join(save_directory, 'df_junc_prsr.csv')),
        'df_pipe_massflow_from': ('res_pipe', 'mdot_from_kg_per_s', os.path.join(save_directory, 'df_pipe_massflow_from.csv')),
        'df_pipe_massflow_to': ('res_pipe', 'mdot_to_kg_per_s', os.path.join(save_directory, 'df_pipe_massflow_to.csv')),
        'df_pipe_temp_from': ('res_pipe', 't_from_k', os.path.join(save_directory, 'df_pipe_temp_from.csv')),
        'df_pipe_temp_to': ('res_pipe', 't_to_k', os.path.join(save_directory, 'df_pipe_temp_to.csv')),
        'df_pipe_prsr_from': ('res_pipe', 'p_from_bar', os.path.join(save_directory, 'df_pipe_prsr_from.csv')),
        'df_pipe_prsr_to': ('res_pipe', 'p_to_bar', os.path.join(save_directory, 'df_pipe_prsr_to.csv')),
        'df_hex_mdot_from': ('res_heat_exchanger', 'mdot_from_kg_per_s', os.path.join(save_directory, 'df_hex_mdot_from.csv')),
        'df_hex_mdot_to': ('res_heat_exchanger', 'mdot_to_kg_per_s', os.path.join(save_directory, 'df_hex_mdot_to.csv')),
        'df_hex_power': ('res_heat_exchanger', 'qext_w', os.path.join(save_directory, 'df_hex_power.csv')),
        'df_hex_temp_from': ('res_heat_exchanger', 't_from_k', os.path.join(save_directory, 'df_hex_temp_from.csv')),
        'df_hex_temp_to': ('res_heat_exchanger', 't_to_k', os.path.join(save_directory, 'df_hex_temp_to.csv')),
        'df_flwctrl_mdot_from': ('res_flow_control', 'mdot_from_kg_per_s', os.path.join(save_directory, 'df_flwctrl_mdot_from.csv')),
        'df_flwctrl_mdot_to': ('res_flow_control', 'mdot_to_kg_per_s', os.path.join(save_directory, 'df_flwctrl_mdot_to.csv')),
        'df_flwctrl_prsr_from': ('res_flow_control', 'p_from_bar', os.path.join(save_directory, 'df_flwctrl_prsr_from.csv')),
        'df_flwctrl_prsr_to': ('res_flow_control', 'p_to_bar', os.path.join(save_directory, 'df_flwctrl_prsr_to.csv')),
        'df_pump_massflow': ('res_circ_pump_pressure', 'mdot_flow_kg_per_s', os.path.join(save_directory, 'df_pump_massflow.csv')),

    }

    # Transposing the results for easier location access
    res_junction = net.res_junction.T
    res_pipe = net.res_pipe.T
    res_hex = net.res_heat_exchanger.T
    res_flwctrl = net.res_flow_control.T
    res_pump = net.res_circ_pump_pressure.T
    
    # Mapping the result DataFrames for easier referencing
    result_dfs = {
        'res_junction': res_junction,
        'res_pipe': res_pipe,
        'res_heat_exchanger': res_hex,
        'res_flow_control': res_flwctrl,
        'res_circ_pump_pressure': res_pump
    }

    # Iterate over the mapping, update the corresponding DataFrames, and save to CSV
    for df_name, (result_key, field_name, csv_path) in results_mapping.items():
        result_df = result_dfs[result_key]
        series_data = result_df.loc[field_name]  # Get the series data

        if globals()[df_name].empty:
            # If DataFrame is empty, initialize it with column names based on the length of the series
            num_cols = len(series_data)
            col_names = list(range(num_cols))
            globals()[df_name] = pd.DataFrame(columns=col_names)

        # Check if the row for the current time step already exists
        if time_step in globals()[df_name].index:
            # Overwrite the existing row
            globals()[df_name].loc[time_step] = series_data.values
        else:
            # Append the series as a new row to the DataFrame
            new_row = pd.DataFrame([series_data.values], columns=globals()[df_name].columns, index=[time_step])
            globals()[df_name] = pd.concat([globals()[df_name], new_row])

     
        
        # Save to CSV
        try:
            globals()[df_name].to_csv(csv_path, index=False)
        except Exception as e:
            print(f"Error saving {df_name}: {e}")

    # Save the index DataFrames for components
    try:
        pd.DataFrame(net.junction).to_csv(os.path.join(save_directory, 'df_junc_index.csv'), index=False)
        pd.DataFrame(net.pipe).to_csv(os.path.join(save_directory, 'df_pipe_index.csv'), index=False)
        pd.DataFrame(net.heat_exchanger).to_csv(os.path.join(save_directory, 'df_hex_index.csv'), index=False)
    except Exception as e:
        print(f"Error saving component index files: {e}")



#%% Other variables for result extraction

# Dataframe list to create the result csv files 
df_names_list = ['df_junc_prsr','df_junc_temp', 'df_pipe_massflow_from', 'df_pipe_massflow_to', 'df_pipe_temp_from', 'df_pipe_temp_to',
                'df_pipe_prsr_from', 'df_pipe_prsr_to', 'df_hex_mdot_from', 'df_hex_mdot_to', 
                'df_hex_power', 'df_hex_temp_from', 'df_hex_temp_to', 'df_flwctrl_mdot_from', 'df_flwctrl_mdot_to', 'df_flwctrl_prsr_from',
                'df_flwctrl_prsr_to','df_pump_massflow']

dataframes = dataframes = [pd.DataFrame() for _ in range(len(df_names_list))]
df_junc_prsr,df_junc_temp, df_pipe_massflow_from, df_pipe_massflow_to, df_pipe_temp_from, df_pipe_temp_to,\
    df_pipe_prsr_from, df_pipe_prsr_to, df_hex_mdot_from, df_hex_mdot_to, df_hex_power, df_hex_temp_from, df_hex_temp_to, \
    df_flwctrl_mdot_from, df_flwctrl_mdot_to, df_flwctrl_prsr_from,df_flwctrl_prsr_to, df_pump_massflow  = dataframes        

#######################################################################################################################################################
###############################################           Final Execution            ##################################################################
#######################################################################################################################################################

time_step = 34
    # Initialize variables for each time step
cond = False  # Condition to check if the simulation has converged
attempt_count = 0  # Counter for the number of attempts to run the simulation
max_attempts = 1  # Maximum number of attempts to run the simulation
sup_prsr = pressure_data.iloc[time_step, 1] 
prsr_lift = pressure_data.iloc[time_step, 1] - pressure_data.iloc[time_step, 0] 
final_successful_valve_pos = None  # Variable to store the final successful valve position
last_successful_diff_prsr = None  # Variable to store the last successful differential pressure

# Build the network for the current time step
build_pp_net(pipes_data, junction_data, df_customer_power, time_step, sup_prsr, prsr_lift)
last_successful_diff_prsr = run_simulation(time_step)


#######################################################################################################################################################
###############################################           Data postprocessing         #################################################################
#######################################################################################################################################################

# links Pandapipes ID to the junction results (temperature & pressure) for better data analyzing

df_junc_index = pd.read_csv(f'{save_directory}\\df_junc_index.csv')
df_junc_temp = pd.read_csv(f'{save_directory}\\df_junc_temp.csv', header=None)
df_junc_prsr = pd.read_csv(f'{save_directory}\\df_junc_prsr.csv', header=None)

junction_names = df_junc_index['name'].values
df_junc_temp = pd.DataFrame(np.vstack([junction_names, df_junc_temp.values]), 
                            index=['name'] + df_junc_temp.index.tolist(), 
                            columns=df_junc_temp.columns)
df_junc_prsr = pd.DataFrame(np.vstack([junction_names, df_junc_prsr.values]), 
                             index=['name'] + df_junc_prsr.index.tolist(), 
                             columns=df_junc_prsr.columns)
df_junc_prsr = df_junc_prsr.drop(index=[0])
df_junc_temp = df_junc_temp.drop(index=0)

df_junc_temp.to_csv(f'{save_directory}\\updated_df_junc_temp.csv', index=False)
df_junc_prsr.to_csv(f'{save_directory}\\updated_df_junc_prsr.csv', index=False)

df_junction_geodata = net.junction_geodata
df_junction_geodata.to_csv(f'{save_directory}\\df_junc_geodata.csv', index=False)

df_flow_control_index = net.flow_control
df_flow_control_index.to_csv(f'{save_directory}\\df_flow_control_index.csv', index=False)


#######################################################################################################################################################
###############################################           Plot             ############################################################################
#######################################################################################################################################################

# plot.simple_plot(net, plot_sinks=True, plot_sources=True,
#                      sink_size=0, source_size=0, valve_size=0, pump_size= 0.03, pump_color='green', flow_control_size=0.03,flow_control_color='red',
#                      heat_exchanger_color='black', heat_exchanger_size=0.03,
#                      junction_size=0.01)


