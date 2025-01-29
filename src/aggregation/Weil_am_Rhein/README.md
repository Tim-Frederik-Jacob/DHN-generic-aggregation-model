## Weil am Rhein DHN Aggregation Algorithm V0 

### Puropse 

the goal of this algorithm is to symplify the DHN network with the given 
simulation Data from the Pandpapipes Simulation (Version Oct 24 - Sadman Noor)

### Data preperation
First of all the pandapipoes Output needs to be ocnvertet to a networkx standart.
simulated and physical Data of the nodes, edges and consumers get converted. 

Node params:
{ID,type P_bar,T_k , pos(x,y),note}
note is set to 'consumer' if it is connected to a consumer edge

Edge params
{start_node, end_node. length_km, diameter_m , loss_coefficient, heat_transmission_coeff, type, note, mdot,return_temp}

consumer params
{start_node, end_node, name, controlled_mdot_kg,Deamnd,reutrn_temp}

The Data regarded is from a winterday on the 30st timestep.

the Data conversion file is called 'pandapipes to networkx_V1.py'



### aggregation of blind-elements and serial conversion 
since the orignial network contains almost 50% connection and blind nodes and pipes, that dont need a thermohydraulical aggergation algorithm .

the aggregation for 'cleaning' the network are: 

- delete consumer without data
- delete segment pipes ( degree = 2 and not connected to consumer)
- set consumer nodes in line : this means to delete the pipes connceting the main pipe to the buildings and set the consumer node in line . this is crucial for following aggregation steps .
- delete all consumer nodes that have a demand = 0 , and delete the segmented pipes
