#Author : Tim Jacob

import pandapipes as pp
import pandapipes.plotting as plot
import os
import pandas as pd
os.chdir(os.path.dirname(__file__))


common_directory = r'h:\code\ma_jacob_tim\data\inputs\simulation'


########################################################## Junction ###################################################################
t_init = 273.15+ 10 #k
p_init = 1 #bar

net = pp.create_empty_network(fluid= 'water')

pp.get_fluid(net).add_property('heat_capacity',pp.FluidPropertyConstant(4186), overwrite=True, warn_on_duplicates=False)
pp.get_fluid(net).add_property('density',pp.FluidPropertyConstant(1000), overwrite=True, warn_on_duplicates=False)
pp.get_fluid(net).add_property('viscosity',pp.FluidPropertyConstant(0.001002), overwrite=True, warn_on_duplicates=False)


#we try to set a simple network here to implement the aggregation process of serial pipes. it contains of a supply line and a return line with 1 producer and 2 consumers

# Create the first row of junctions (y = 2) --> supply line 
for i in range(6):
  globals()[f'j{i}'] = pp.create_junction(net, pn_bar=p_init, tfluid_k=t_init, geodata=(i, 2), type='supply')

# Create the second row of junctions (y = 1) --->  consumer line
for i in range(6):
  globals()[f'j{i + 6}'] = pp.create_junction(net, pn_bar=p_init, tfluid_k=t_init, geodata=(i, 1),type='consumer')
  
  # Create the second row of junctions (y = 0) --->  return line
for i in range(6):
  globals()[f'j{i + 12}'] = pp.create_junction(net, pn_bar=p_init, tfluid_k=t_init, geodata=(i, 0), type='return')
  
### branch consumers

j18 = pp.create_junction(net, pn_bar=p_init, tfluid_k=t_init, geodata=(2.5, 5), type='supply')
j19 = pp.create_junction(net, pn_bar=p_init, tfluid_k=t_init, geodata=(2.5, 4), type='consumer')
j20 = pp.create_junction(net, pn_bar=p_init, tfluid_k=t_init, geodata=(2.5, 3), type='return')

j21 = pp.create_junction(net, pn_bar=p_init, tfluid_k=t_init, geodata=(3.5, 5), type='supply')
j22 = pp.create_junction(net, pn_bar=p_init, tfluid_k=t_init, geodata=(3.5, 4), type='consumer')
j23 = pp.create_junction(net, pn_bar=p_init, tfluid_k=t_init, geodata=(3.5, 3), type='return')

j24 = pp.create_junction(net, pn_bar=p_init, tfluid_k=t_init, geodata=(4.5, -1), type='supply')
j25 = pp.create_junction(net, pn_bar=p_init, tfluid_k=t_init, geodata=(4.5, -2), type='consumer')
j26 = pp.create_junction(net, pn_bar=p_init, tfluid_k=t_init, geodata=(4.5, -3), type='return')

j27 = pp.create_junction(net, pn_bar=p_init, tfluid_k=t_init, geodata=(6, 2), type='supply')
j28 = pp.create_junction(net, pn_bar=p_init, tfluid_k=t_init, geodata=(6, 1), type='consumer')
j29 = pp.create_junction(net, pn_bar=p_init, tfluid_k=t_init, geodata=(6, 0), type='return')


  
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
cons_hex_1 = pp.create_heat_exchanger(net, from_junction= j1, to_junction= j7, diameter_m= 0.05, qext_w= 1000000)
cons_fc_1 = pp.create_flow_control(net, from_junction= j7, to_junction= j13, controlled_mdot_kg_per_s=5.5631 , diameter_m= 0.05)
#C2
cons_hex_2 = pp.create_heat_exchanger(net, from_junction= j2, to_junction= j8, diameter_m= 0.05, qext_w= 800000)
cons_fc_2 = pp.create_flow_control(net, from_junction= j8, to_junction= j14, controlled_mdot_kg_per_s=5.5631 , diameter_m= 0.05)
#C3
cons_hex_3 = pp.create_heat_exchanger(net, from_junction= j3, to_junction= j9, diameter_m= 0.05, qext_w= 930000)
cons_fc_3 = pp.create_flow_control(net, from_junction= j9, to_junction= j15, controlled_mdot_kg_per_s=5.5631 , diameter_m= 0.05)
#C4
cons_hex_4 = pp.create_heat_exchanger(net, from_junction= j4, to_junction= j10, diameter_m= 0.05, qext_w= 1200000)
cons_fc_4 = pp.create_flow_control(net, from_junction= j10, to_junction= j16, controlled_mdot_kg_per_s=5.5631 , diameter_m= 0.05)
#C5
cons_hex_5 = pp.create_heat_exchanger(net, from_junction= j5, to_junction= j11, diameter_m= 0.05, qext_w= 1013050)
cons_fc_5 = pp.create_flow_control(net, from_junction= j11, to_junction= j17, controlled_mdot_kg_per_s=5.5631 , diameter_m= 0.05)

#C6
cons_hex_6 = pp.create_heat_exchanger(net, from_junction= j18, to_junction= j19, diameter_m= 0.05, qext_w= 958285)
cons_fc_6 = pp.create_flow_control(net, from_junction= j19, to_junction= j20, controlled_mdot_kg_per_s=5.5631 , diameter_m= 0.05)

#C7
cons_hex_7 = pp.create_heat_exchanger(net, from_junction= j21, to_junction= j22, diameter_m= 0.05, qext_w= 958285)
cons_fc_7 = pp.create_flow_control(net, from_junction= j22, to_junction= j23, controlled_mdot_kg_per_s=5.5631 , diameter_m= 0.05)

#C8
cons_hex_8 = pp.create_heat_exchanger(net, from_junction= j24, to_junction= j25, diameter_m= 0.05, qext_w= 958285)
cons_fc_8 = pp.create_flow_control(net, from_junction= j25, to_junction= j26, controlled_mdot_kg_per_s=5.5631 , diameter_m= 0.05)

#C9
cons_hex_8 = pp.create_heat_exchanger(net, from_junction= j27, to_junction= j28, diameter_m= 0.05, qext_w= 958285)
cons_fc_8 = pp.create_flow_control(net, from_junction= j28, to_junction= j29, controlled_mdot_kg_per_s=5.5631 , diameter_m= 0.05)



############################################ pipes ###########################################################################

friction = 0.01
alpha = 0.5

#supply pipes
pipe0 = pp.create_pipe_from_parameters(net, from_junction= j0, to_junction= j1, length_km = 0.2, diameter_m= 0.25, k_mm= friction,sections=1, alpha_w_per_m2k= alpha, text_k= t_init, name= 'supply')
pipe1 = pp.create_pipe_from_parameters(net, from_junction= j1, to_junction= j2, length_km = 0.1, diameter_m= 0.25, k_mm= friction,sections=1, alpha_w_per_m2k= alpha, text_k= t_init, name= 'supply')
pipe2 = pp.create_pipe_from_parameters(net, from_junction= j2, to_junction= j3, length_km = 0.15, diameter_m= 0.25, k_mm= friction,sections=1, alpha_w_per_m2k= alpha, text_k= t_init, name= 'supply')
pipe3 = pp.create_pipe_from_parameters(net, from_junction= j3, to_junction= j4, length_km = 0.25, diameter_m= 0.25, k_mm= friction,sections=1, alpha_w_per_m2k= alpha, text_k= t_init, name= 'supply')
pipe4 = pp.create_pipe_from_parameters(net, from_junction= j4, to_junction= j5, length_km = 0.3, diameter_m= 0.25, k_mm= friction,sections=1, alpha_w_per_m2k= alpha, text_k= t_init, name= 'supply')
pipe10 = pp.create_pipe_from_parameters(net, from_junction= j1, to_junction= j18, length_km = 0.3, diameter_m= 0.25, k_mm= friction,sections=1, alpha_w_per_m2k= alpha, text_k= t_init, name= 'supply')
pipe11 = pp.create_pipe_from_parameters(net, from_junction= j18, to_junction= j21, length_km = 0.3, diameter_m= 0.25, k_mm= friction,sections=1, alpha_w_per_m2k= alpha, text_k= t_init, name= 'supply')
pipe12 = pp.create_pipe_from_parameters(net, from_junction= j3, to_junction= j24, length_km = 0.2, diameter_m= 0.25, k_mm= friction,sections=1, alpha_w_per_m2k= alpha, text_k= t_init, name= 'supply')
pipe13 = pp.create_pipe_from_parameters(net, from_junction= j5, to_junction= j27, length_km = 0.3, diameter_m= 0.25, k_mm= friction,sections=1, alpha_w_per_m2k= alpha, text_k= t_init, name= 'supply')

#return pipes
pipe5 = pp.create_pipe_from_parameters(net, from_junction= j17, to_junction= j16, length_km = 0.2, diameter_m= 0.25, k_mm= friction,sections=1, alpha_w_per_m2k= alpha, text_k= t_init, name= 'return')
pipe6 = pp.create_pipe_from_parameters(net, from_junction= j16, to_junction= j15, length_km = 0.1, diameter_m= 0.25, k_mm= friction, sections=1,alpha_w_per_m2k= alpha, text_k= t_init, name= 'return')
pipe7 = pp.create_pipe_from_parameters(net, from_junction= j15, to_junction= j14, length_km = 0.15, diameter_m= 0.25, k_mm= friction, sections=1,alpha_w_per_m2k= alpha, text_k= t_init, name= 'return')
pipe8 = pp.create_pipe_from_parameters(net, from_junction= j14, to_junction= j13, length_km = 0.25, diameter_m= 0.25, k_mm= friction,sections=1, alpha_w_per_m2k= alpha, text_k= t_init, name= 'return')
pipe9 = pp.create_pipe_from_parameters(net, from_junction= j13, to_junction= j12, length_km = 0.3, diameter_m= 0.25, k_mm= friction,sections=1, alpha_w_per_m2k= alpha, text_k= t_init, name= 'return')
pipe14 = pp.create_pipe_from_parameters(net,from_junction= j20, to_junction= j13, length_km = 0.3, diameter_m= 0.25, k_mm= friction,sections=1, alpha_w_per_m2k= alpha, text_k= t_init, name= 'return')
pipe15 = pp.create_pipe_from_parameters(net,from_junction= j23, to_junction= j20, length_km = 0.3, diameter_m= 0.25, k_mm= friction,sections=1, alpha_w_per_m2k= alpha, text_k= t_init, name= 'return')
pipe16 = pp.create_pipe_from_parameters(net,from_junction= j26, to_junction= j15, length_km = 0.2, diameter_m= 0.25, k_mm= friction,sections=1, alpha_w_per_m2k= alpha, text_k= t_init, name= 'return')
pipe17 = pp.create_pipe_from_parameters(net,from_junction= j29, to_junction= j17, length_km = 0.3, diameter_m= 0.25, k_mm= friction,sections=1, alpha_w_per_m2k= alpha, text_k= t_init, name= 'return')

######################################################################################################################

# plot.simple_plot(net, plot_flow_control = True, plot_valve =True,
#                      valve_size=1, pump_size= 0.5, 
#                      flow_control_size=0.5, heat_exchanger_color='black', 
#                      heat_exchanger_size=0.35, pump_color= 'black',
#                      flow_control_color = 'black', junction_size=0.5)


pp.pipeflow(net,mode= 'all')

#print(net.res_junction)
#print(net.res_pipe)


##################################### Results #########################################################################

result_junction = net.res_junction
junction_geodata = net.junction_geodata
junction_type = net.junction.iloc[:,5]
setup_pipes=net.pipe
result_pipes = net.res_pipe
result_main_pump = net.res_circ_pump_pressure
result_consumer_hex = net.res_heat_exchanger
result_flowcontrol = net.res_flow_control



# common_directory = r'../../Results/minimal_example/'

# result_junction.to_csv(os.path.join(common_directory, 'junctions_PS3.csv'))
# result_pipes.to_csv(os.path.join(common_directory, 'pipes_PS3.csv'))
# result_main_pump.to_csv(os.path.join(common_directory, 'main_pump_PS3.csv'))
# result_consumer_hex.to_csv(os.path.join(common_directory, 'consumer_hex_PS3.csv')) 


consumer_data = []
def add_consumer(consumer_id, from_junction, to_junction_fc):
    """
    Function to add a consumer's data to the consumer_data list.
    
    Parameters:
    consumer_id (str): The ID of the consumer (e.g., 'C1').
    from_junction (str): The starting junction of the heat exchanger.
    to_junction_fc (str): The ending junction of the flow control.
    """
    consumer_data.append({
        'Consumer': consumer_id,
        'start': from_junction,  # from_junction of heat exchanger
        'end': to_junction_fc     # to_junction of flow control
    })

# Adding Consumers lines for aggregation file to detect the 
add_consumer('C1', 'j1', 'j13')
add_consumer('C2', 'j2', 'j14')
add_consumer('C3', 'j3', 'j15')
add_consumer('C4', 'j4', 'j16')
add_consumer('C5', 'j5', 'j17')
add_consumer('C6', 'j18','j20')
add_consumer('C7', 'j21','j23')
add_consumer('C8', 'j24','j26')
add_consumer('C9', 'j27','j29')

# Create a DataFrame from the consumer data with specified column names
df_consumers = pd.DataFrame(consumer_data)

result_consumer= pd.concat([df_consumers,result_consumer_hex ], axis=1)


# add ID Column for nodes
result_junction['ID'] = result_junction.index
result_junction = pd.concat([result_junction, junction_geodata,junction_type], axis=1)
# Display the updated DataFrame
#print(result_junction)

print(junction_geodata)
# pipes_data = pd.concat([setup_pipes, result_pipes], axis=1)
# pipes_data.to_csv(os.path.join(common_directory, 'pipes.csv'))
# result_junction.to_csv(os.path.join(common_directory, 'nodes.csv'))
# result_consumer.to_csv(os.path.join(common_directory, 'consumer.csv'))















