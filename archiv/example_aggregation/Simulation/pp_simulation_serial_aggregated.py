#####Author : Tim Jacob #####

import pandapipes as pp
import pandapipes.plotting as plot
import os
import pandas as pd
os.chdir(os.path.dirname(__file__))


common_directory = r'h:\code\ma_jacob_tim\data\inputs'


##### prepare Data from aggregated network#####
# Construct the file path
pipes_file_path = os.path.join(common_directory, 'aggregated_pipe_data.csv')
nodes_file_path = os.path.join(common_directory, 'aggregated_node_data.csv')
consumer_file_path = os.path.join(common_directory, 'aggregated_consumer_data.csv')

aggregated_node_data=pd.read_csv(nodes_file_path)   
aggregated_pipe_data=pd.read_csv(pipes_file_path)   
aggregated_consumer_data=pd.read_csv(consumer_file_path)   

########################################################## Junction ###################################################################
t_init = 273.15+ 10 #k
p_init = 1 #bar

net = pp.create_empty_network(fluid= 'water')

pp.get_fluid(net).add_property('heat_capacity',pp.FluidPropertyConstant(4186), overwrite=True, warn_on_duplicates=False)
pp.get_fluid(net).add_property('density',pp.FluidPropertyConstant(1000), overwrite=True, warn_on_duplicates=False)
pp.get_fluid(net).add_property('viscosity',pp.FluidPropertyConstant(0.001002), overwrite=True, warn_on_duplicates=False)




############# create junctions #######################
# Create junctions for all IDs in the aggregated_node_data DataFrame
for i, row in aggregated_node_data.iterrows():
    junction_name = int(row["ID"]) # Use the ID directly as the variable name
    globals()[f'j{junction_name}'] = pp.create_junction(net, pn_bar=p_init, tfluid_k=t_init, geodata=(row['x'], row['y']))

for i in range(2):
  globals()[f'j{i+6}'] = pp.create_junction(net, pn_bar=p_init, tfluid_k=t_init, geodata=(i+1, 1))
############################## Producers ###############################################################


########## create producer ###########

PS1 = pp.create_circ_pump_const_pressure(net, return_junction= j12, flow_junction= j0, p_flow_bar= 6.98, plift_bar= 4, t_flow_k = 376.15)

# mdot_PS3 = 7.4592


################################## consumer ####################################################################

'''
temperature difference between supply and return pipe of each consumer, delT = 40 K
heat demand, Q = 1013050 W per consumer, 
thus from Q = mdot * cp* delT 
mdot= 5.5631 kg/s per consumer. (assuming cp = 4186 kJ/kg.K)

'''


#C1
cons_hex_1 = pp.create_heat_exchanger(net, from_junction= j1, to_junction= j6, diameter_m= 0.05, qext_w= aggregated_consumer_data['Demand'].iloc[0])
cons_fc_1 = pp.create_flow_control(net, from_junction= j6, to_junction= j13, controlled_mdot_kg_per_s=aggregated_consumer_data['mdot'].iloc[0] , diameter_m= 0.05)
#C2
cons_hex_2 = pp.create_heat_exchanger(net, from_junction= j5, to_junction= j7, diameter_m= 0.05,qext_w= aggregated_consumer_data['Demand'].iloc[1])
cons_fc_2 = pp.create_flow_control(net, from_junction= j7, to_junction= j17, controlled_mdot_kg_per_s=aggregated_consumer_data['mdot'].iloc[1] , diameter_m= 0.05)




################################# end of line bypass valve ################################################

vlv_dynamics = {
        "act_dynamics": "fo",  # Instantaneous, fo, so, l
        "act_dead_time": 0,
        "time_const_s": 3,
        "gain": 1,
    }

vlv = pp.create_dynamic_valve(net, from_junction=j5, to_junction=j7, std_type="linear",
                                                Kv_max=1.1, actual_pos=0.5, in_service=True, name='Bypass valve',
                                                **vlv_dynamics)


############################################ pipes ###########################################################################

friction = 0.01
alpha = 0.5

#supply pipes
pipe0 = pp.create_pipe_from_parameters(net, from_junction= j0, to_junction= j1, length_km = 0.2, diameter_m= 0.25, k_mm= friction,sections=1, alpha_w_per_m2k= alpha, text_k= t_init, name= 'supply')
pipe1 = pp.create_pipe_from_parameters(net, from_junction= j1, to_junction= j5, length_km = 0.8, diameter_m= 0.25, k_mm= friction ,loss_coefficient= aggregated_pipe_data['loss_coefficient'].iloc[1],sections=1, alpha_w_per_m2k= aggregated_pipe_data['alpha_w_per_m2k'].iloc[1], text_k= t_init, name= 'supply')

#return pipes
pipe2 = pp.create_pipe_from_parameters(net, from_junction= j17, to_junction= j13, length_km = 0.7, diameter_m= 0.25, k_mm= friction, loss_coefficient= aggregated_pipe_data['loss_coefficient'].iloc[3], sections=1, alpha_w_per_m2k= aggregated_pipe_data['alpha_w_per_m2k'].iloc[3], text_k= t_init, name= 'return')
pipe3 = pp.create_pipe_from_parameters(net, from_junction= j13, to_junction= j12, length_km = 0.3, diameter_m= 0.25, k_mm= friction, sections=1,alpha_w_per_m2k= alpha, text_k= t_init, name= 'return')


# plot.simple_plot(net, plot_flow_control = True, plot_valve =True,
#                      valve_size=1, pump_size= 0.5, 
#                      flow_control_size=0.5, heat_exchanger_color='black', 
#                      heat_exchanger_size=0.35, pump_color= 'black',
#                      flow_control_color = 'black', junction_size=0.5)

pp.pipeflow(net,mode= 'all')


result_junction = net.res_junction
setup_pipes=net.pipe
result_pipes = net.res_pipe
result_main_pump = net.res_circ_pump_pressure
result_consumer_hex = net.res_heat_exchanger
result_flowcontrol = net.res_flow_control





# Display the updated DataFrame
#print(result_junction)

result_junction.to_csv(os.path.join(common_directory, 'nodes_aggr.csv'))


