##### Author Tim Jacob #####

import networkx as nx
import matplotlib.pyplot as plt
import numpy as np
import re
import pandas as pd
import matplotlib.pyplot as plt
import sympy as sp
import os
import EmpData as ED

common_directory = r'h:\code\ma_jacob_tim\data\inputs'
c_p = 4186 #J/kg·°C
T_ambient = 273.15 + 10 #°C


######################## prepare Data from Pandpapipes #################

# Construct the file path
pipes_file_path = os.path.join(common_directory, 'pipes.csv')
nodes_file_path = os.path.join(common_directory, 'nodes.csv')
consumer_file_path = os.path.join(common_directory, 'consumer.csv')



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


#### create consumer mapping dataframe
columns = ['agg_Consumer', 'left Consumer', 'right Consumer','a_left','a_right','left C_altered','right C_altered']
Consumer_mapping = pd.DataFrame(columns=columns)
####################### Create  Graph ########################



# Create a new graph
G = nx.DiGraph()


############ Create nodes from nodes_data #############
                      
for index, row in nodes_data.iterrows():
        G.add_node(row['ID'], type='', p_bar=row['p_bar'], T_k=row['t_k'], x=row['x'],y=row['y'])
     

## supply Nodes    
for start_id in consumer_data['start']:
    G.nodes[start_id]['type'] = 'supply'
   
## return nodes 
for end_id in consumer_data['end']:
    G.nodes[end_id]['type'] = 'return'

### deletes every Node that serve as assistance nodes in pandpaipes to model a consumer
nodes_to_remove = range(7, 12)  
G.remove_nodes_from(nodes_to_remove)


########### Create pipes from pipes_data ####################

###Supply/return edges
for index, row in pipes_data.iterrows():
    G.add_edge(row['from_junction'], row['to_junction'], 
               type=['type'],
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
          

### this checks every node if a node is connected to a consumer , if not it gets the type 'undefined'

for node in G.nodes:
    # Check if the node has any outgoing edges of type 'consumer'
    if not any(G[node][nbr]['type'] == 'consumer' for nbr in G.successors(node)):
        # If not, set the node type to 'undefined'
        G.nodes[node]['type'] = 'undefined'


# ####### Draw the graph

# fixed_position_a = (-1, 1)  # Fixed position (x, y)
# fixed_position_b = (-0.5, 1)
# fixed_position_b_2 = (0, 1)
# fixed_position_b_3 = (0.5, 1)
# fixed_position_3 = (1, 1)
# fixed_position_c = (1.5, 1)
# fixed_position_d = (-1, -1)

# plt.figure(figsize=(10, 6))  # Set the figure size
# pos = nx.circular_layout(G)  # Use a layout for the graph
# pos[0] = fixed_position_a
# pos[1] = fixed_position_b
# pos[2] = fixed_position_b_2
# pos[3] = fixed_position_b_3
# pos[4] = fixed_position_3
# pos[5] = fixed_position_c
# pos[12] = fixed_position_d
# # Draw nodes with labels
# nx.draw(G, pos, with_labels=True, node_size=2000, node_color='lightblue', font_size=10, font_weight='bold')

# # Draw edges with labels
# edge_labels = nx.get_edge_attributes(G, 'name')  # Get edge names for labels
# nx.draw_networkx_edge_labels(G, pos, edge_labels=edge_labels)

# # Show the plot
# plt.title("Graph of the aggregated District Heating Network")
# plt.xlabel("X-axis")
# plt.ylabel("Y-axis")
# plt.grid()
# plt.show()

############################################SERIAL AGGREGATION TEST ALGORITHM##############################################

count = 0 ### variable that counts the aggergastionsteps


while True:    ##### this waits for the break command when there is no more node left to aggregate 
   
##################################### Check if the node type is 'supply' and has a degree of 3  ##########################
    supply_nodes = [node_id for node_id in G.nodes if G.nodes[node_id]['type'] == 'supply']   # all nodes with type supply
    
    # Find nodes of type 'supply' with both a predecessor and a successor of type 'supply'
    aggregate_node_supply = [] ### here all possible nodes that can be aggergated are stored 

    for node_id in supply_nodes:    # Check if there is at least one predecessor and one successor of type 'supply' and has a degree of 3
        predecessors = list(G.predecessors(node_id))
        successors = list(G.successors(node_id))
        
        has_supply_predecessor = any(G.nodes[pred]['type'] == 'supply' for pred in predecessors)
        has_supply_successor = any(G.nodes[succ]['type'] == 'supply' for succ in successors)
        
        if has_supply_predecessor and has_supply_successor and G.degree(node_id) == 3:
            aggregate_node_supply.append(node_id)
    aggregate_node_supply = [int(x) for x in aggregate_node_supply]
    # If there are not more supply nodes to aggregate left, break the loop
    if not aggregate_node_supply:
        break
    

    ### following loop is the aggergation process where the first node in aggregate_node_supply gets aggregated and deleted at the end of each step
    ### until all nodes in the list are gone
    for node in aggregate_node_supply:
      
        
######################### Start serial Aggregation #########################################
    ### first we setup a substitutional network that consists of the aggregate node , 
    ### its return node connected via the consumer pipe and the neighbor supply nodes and their return nodes respectively
    
    
    ## get the the aggregated return node 
        aggregate_node_return = []
        for node in aggregate_node_supply:
            # Check neighbors of the current aggregate node
            for neighbor in G.neighbors(node):
                # Check if the edge connecting to the neighbor is of type 'consumer'
                if G.has_edge(node, neighbor) and G[node][neighbor]['type'] == 'consumer':
                    aggregate_node_return.append(neighbor)  # Append the connected node ID


    ##  get the Incoming neighbor
        incoming_neighbors = []
        # Iterate over the aggregate supply nodes
        for node in aggregate_node_supply:
            # Check all incoming edges
            for predecessor in G.predecessors(node):
                incoming_neighbors.append(predecessor)  # Append the incoming neighbor node ID

    ##  get the Outgoing neighbor 
        outgoing_neighbors_supply = []
        for node in aggregate_node_supply:
            for successor in G.successors(node):
                outgoing_neighbors_supply.append(successor)  # Append the outgoing neighbor node ID

    ## Incoming neighbors of the return node
        incoming_neighbors_return = []
        for node in aggregate_node_return:
            for predecessor in G.predecessors(node):
                incoming_neighbors_return.append(predecessor)  # Append the incoming neighbor node ID

    ## Outgoing neighbors of the return node
        outgoing_neighbors_return = []
        for node in aggregate_node_return:
            for successor in G.successors(node):
                outgoing_neighbors_return.append(successor)  # Append the outgoing neighbor node ID

######### All 6 Nodes for Serial Aggregation Process have been identified #######
## the sub_network now consists of 3 consumers with  their nodes and edges ###

    #ID of the Nodes 
        C1_supply=incoming_neighbors[0]
        C2_supply=aggregate_node_supply[0]
        C3_supply=outgoing_neighbors_supply[0]
        C1_return=outgoing_neighbors_return[0]
        C2_return=aggregate_node_return[0]
        C3_return=incoming_neighbors_return[0]


################# calculate  new parameters ####################
### The calculations used are based on the methodologies outlined in 'Achim Loewn , Entwicklung eines Verfahrens zur Aggregation komplexer Fernwärmenetze

        def Volume(d, l):
            r = d / 2  # Calculate the radius from the diameter
            V = np.pi * (r ** 2) * l  # Volume of the cylinder
            return V

        ### aggregated length
        l_new_supply = G[C1_supply][C2_supply]['length_km'] + G[C2_supply][C3_supply]['length_km']
        l_new_return = G[C2_return][C1_return]['length_km'] + G[C3_return][C2_return]['length_km']

        ### aggregated diameter
        d_new_supply = np.sqrt((G[C1_supply][C2_supply]['diameter_m']**2 * G[C1_supply][C2_supply]['length_km'] + G[C2_supply][C3_supply]['diameter_m']**2 * G[C2_supply][C3_supply]['length_km'])/(l_new_supply))
        d_new_return = np.sqrt((G[C2_return][C1_return]['diameter_m']**2 * G[C2_return][C1_return]['length_km'] + G[C3_return][C2_return]['diameter_m']**2 * G[C3_return][C2_return]['length_km'])/(l_new_return))

        ### aggregated massflows
        mdot_new_supply= (Volume(G[C1_supply][C2_supply]['diameter_m'], G[C1_supply][C2_supply]['length_km'])+Volume(G[C2_supply][C3_supply]['diameter_m'], G[C2_supply][C3_supply]['length_km']))/((Volume(G[C1_supply][C2_supply]['diameter_m'] , G[C1_supply][C2_supply]['length_km'])/G[C1_supply][C2_supply]['mdot'])+(Volume(G[C2_supply][C3_supply]['diameter_m'] , G[C2_supply][C3_supply]['length_km'])/G[C2_supply][C3_supply]['mdot']))
        mdot_new_return = mdot_new_supply

        #New C1_Edge
        mdot_new_C1 = G[C1_supply][C1_return]['mdot'] + G[C1_supply][C2_supply]['mdot'] - mdot_new_supply

        #New C3_edge
        mdot_new_C3 = G[C3_supply][C3_return]['mdot'] - G[C3_return][C2_return]['mdot'] + mdot_new_return


####new return Temperatures at altered consumers to calculate the new Demands#####

        ### get all incmoing massflows and returntemperatures at C3_return###
        # Sum over 'massflow' and 'returntemp'

        # Parameters to sum over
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


        ### calculate new heat transmission coefficient
            # because of the altered outlet_temp and massflows of the remaining consumers the outlet_temp in the remaining supply and return pipes needs to be regarded.
            # by regarding the constraint, that the temperature and pressure at the node shouldnt change , the outlet temperature needs to change . that means we need to look at all incmoing massflows to our NOdes C1_supply and C1_return 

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

        #### calculate new friction factor
        # to satisfy the consraint, that the pressure at the nodes shouldnt , we need to adjust the friction factor 
        # in order to do that we need some more equations frrm fluid mechanics 

        ## to get the reyonldsnumber we first need to get the fluid velocity in the aggregated pipe 
        ##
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



 ###### define new Edge parameters ###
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
            'return_temp':T_return_supplypipe ,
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
            'return_temp':T_C1_return_new,
            'Demand': Demand_C3_new
        }

 #####  mapping of the demand ######
        ### creates a df that stores the mapping 
        
        ### fractions of the aggergated demand that tranfers to C1 (a1) or C3 (a2)
      
        Consumer_mapping.loc[count] = [G[C2_supply][C2_return]['Consumer'], G[C1_supply][C1_return]['Consumer'], G[C3_supply][C3_return]['Consumer'], a_left ,a_right ,C1_new ,C3_new]
        
        print(f"step {count+1}")
        count += 1
                
        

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
        
        del aggregate_node_supply[0]  
        

        #print(f"k_return : {k_new_return},   k_supply : {k_new_supply}")
        #print(f"f_return : {f_add_return},   f_supply : {f_add_supply}")
     ### end of aggergation step ... continue with next node 



# ####### Draw the graph
# fixed_position_a = (-1, 1)  # Fixed position (x, y)
# fixed_position_b = (0, 1)
# fixed_position_c = (1, 1)
# fixed_position_d = (-1, -1)

# plt.figure(figsize=(10, 6))  # Set the figure size
# pos = nx.circular_layout(G)  # Use a layout for the graph
# pos[0] = fixed_position_a
# pos[1] = fixed_position_b
# pos[5] = fixed_position_c
# pos[12] = fixed_position_d
# # Draw nodes with labels
# nx.draw(G, pos, with_labels=True, node_size=2000, node_color='lightblue', font_size=10, font_weight='bold')

# # Draw edges with labels
# edge_labels = nx.get_edge_attributes(G, 'name')  # Get edge names for labels
# nx.draw_networkx_edge_labels(G, pos, edge_labels=edge_labels)

# # Show the plot
# plt.title("Graph of the aggregated District Heating Network")
# plt.xlabel("X-axis")
# plt.ylabel("Y-axis")
# plt.grid()
# plt.show()


aggregated_edge_data = []

for u, v, attributes in G.edges(data=True):
    # Check if the edge type is not 'consumer'
    if attributes.get('type') != 'consumer':
        # Create a dictionary for the edge data
        edge_info = {
            'from_junction': u,
            'to_junction': v,
            'type': attributes.get('type', None),  # Adjust if 'type' is stored differently
            'length_km': attributes.get('length_km', None),
            'diameter_m': attributes.get('diameter_m', None),
            'loss_coefficient': attributes.get('loss_coefficient', None),
            'alpha_w_per_m2k': attributes.get('alpha_w_per_m2k', None),

        }
        aggregated_edge_data.append(edge_info)  # Append to the list

# Create a DataFrame from the list of edge data
aggregated_pipe_data = pd.DataFrame(aggregated_edge_data)

aggregated_node_data = []

# Iterate through the nodes in the graph
for node, attributes in G.nodes(data=True):
    # Create a dictionary for the node data
    node_info = {
        'ID': node,
        'p_bar': attributes.get('p_bar', None),
        't_k': attributes.get('T_k', None),
        'type': attributes.get('type', None),
        'x': attributes.get('x', None),
        'y': attributes.get('y', None)
        
    }
    aggregated_node_data.append(node_info)  # Append to the list

# Create a DataFrame from the list of node data
aggregated_node_data = pd.DataFrame(aggregated_node_data)

consumer_edge_data = []

# Iterate through the edges in the graph
for u, v, attributes in G.edges(data=True):
    # Check if the edge type is 'consumer'
    if attributes.get('type') == 'consumer':
        # Create a dictionary for the edge data
        edge_info = {
            'from_junction': u,
            'to_junction': v,
            'type': attributes.get('type', None),
            'mdot': attributes.get('mdot', None),
            'Demand': attributes.get('Demand', None)
        }
        consumer_edge_data.append(edge_info)  # Append to the list

# Create a DataFrame from the list of consumer edge data
aggregated_consumer_data = pd.DataFrame(consumer_edge_data)

aggregated_pipe_data.to_csv(os.path.join(common_directory, 'aggregated_pipe_data.csv'), index=False)
aggregated_node_data.to_csv(os.path.join(common_directory, 'aggregated_node_data.csv'), index=False)

aggregated_consumer_data.to_csv(os.path.join(common_directory, 'aggregated_consumer_data.csv'), index=False)

Consumer_mapping['left_eq'] = Consumer_mapping['left Consumer'] + '+' +  (Consumer_mapping['a_left'].astype(str) + ' * ' + Consumer_mapping['agg_Consumer'])
Consumer_mapping['right_eq'] = Consumer_mapping['right Consumer'] + '+' +  (Consumer_mapping['a_right'].astype(str) + ' * ' + Consumer_mapping['agg_Consumer'])
mapping = Consumer_mapping.iloc[:, -4:]

print(mapping)

#### mapping algorithm ######

# Function to replace C's with apostrophes in an equation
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

# Step 1: Check the last row entry of 'left_eq' for Cs with apostrophes
last_row_index = len(mapping) - 1
left_eq_last_row = mapping.at[last_row_index, 'left_eq']
right_eq_last_row = mapping.at[last_row_index, 'right_eq']

# Replace apostrophes in both left and right equations
left_eq_final = replace_apostrophes(left_eq_last_row, mapping)
right_eq_final = replace_apostrophes(right_eq_last_row, mapping)

# Display the final equations after all substitutions
print(f"{C1_new} = {left_eq_final}")
print(f"{C3_new} = {right_eq_final}")



