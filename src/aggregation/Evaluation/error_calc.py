import os
import pandas as pd
os.chdir(os.path.dirname(__file__))


common_directory = r'h:\code\ma_jacob_tim\data\inputs'


nodes_file_path = os.path.join(common_directory, 'nodes.csv')
agg_nodes_file_path = os.path.join(common_directory, 'nodes_aggr.csv')

node_data=pd.read_csv(nodes_file_path)   
agg_node_data=pd.read_csv(agg_nodes_file_path)   

T_err_node1_supply=  (1 - node_data['t_k'].iloc[1] / agg_node_data['t_k'].iloc[1])*100
p_err_node1_supply=  (1 - node_data['t_k'].iloc[1] / agg_node_data['t_k'].iloc[1])*100

T_err_node2_supply=  (1 - node_data['t_k'].iloc[5] / agg_node_data['t_k'].iloc[2])*100
p_err_node2_supply=  (1 - node_data['p_bar'].iloc[5] / agg_node_data['p_bar'].iloc[2])*100

T_err_node2_return=  (1 - node_data['t_k'].iloc[17] / agg_node_data['t_k'].iloc[5])*100
p_err_node2_return=  (1 - node_data['p_bar'].iloc[17] / agg_node_data['p_bar'].iloc[5])*100

T_err_node1_return=  (1 - node_data['t_k'].iloc[13] / agg_node_data['t_k'].iloc[4])*100
p_err_node1_return=  (1 - node_data['p_bar'].iloc[13] / agg_node_data['p_bar'].iloc[4])*100

print(f"error rates at nodes (%) \n Node1_supply --- T:{T_err_node1_supply}, P:{p_err_node1_supply}  \n Node2_supply --- T:{T_err_node2_supply}, P:{p_err_node2_supply} \n Node2_return --- T:{T_err_node2_return}, P:{p_err_node2_return} \n Node1_return --- T:{T_err_node1_return}, P:{p_err_node1_supply}")

