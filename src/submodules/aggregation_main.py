##### Author Tim Jacob #####

import networkx as nx
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import sympy as sp
import os
import json
import math
import geopandas as gpd
from aggregation_functions import serial_aggregation , branch_aggregation , rho_water, viscosity_water
from data_processing import pandapipes_to_networkx, networkx_to_pandapipes
from typing import Any, List, Tuple, Optional

current_dir = os.path.dirname(os.path.abspath(__file__))
repo_dir = os.path.join(current_dir, "../..")

with open(os.path.join(current_dir, "../..", "data/directories.json"), 'r') as json_file:
    directories = json.load(json_file)

load_directory = directories['preprocessed_simulation_data_single_timestep']


#!######################################       functions       ######################################################

def plot_graph(G: nx.Graph) -> None:
    """
    Plots Graph with different Color settings and geodata from Nodes 

    Args:
        G (nx.Graph()):  Graph (can be directed or undirected)
    """
    node_colors = []
    node_sizes = []
    edge_colors = []
    
    #  edge colors
    for u, v, data in G.edges(data=True):
        if data['type'] == 'supply':
            edge_colors.append('red')
        elif data['type'] == 'return':
            edge_colors.append('blue')
        elif data['type'] == 'consumer':
            edge_colors.append('orange')    
        else:
            edge_colors.append('gray')
    
    # node colors and sizes
    for node, data in G.nodes(data=True):
        if data['note'] == 'consumer':
            node_colors.append('orange')
            node_sizes.append(70) 
        elif isinstance(data['note'], str) and 'producer' in data['note'].lower() and 'intermediate' in data['note'].lower():
            node_colors.append('purple')
            node_sizes.append(70)  
        elif isinstance(data['note'], str) and 'producer' in data['note'].lower():
            node_colors.append('green')
            node_sizes.append(200) 
        else:
            node_colors.append('lightblue') 
            node_sizes.append(70)  
            
    # legend
    red_patch = plt.Line2D([0], [0], marker='o', color='w', label='Supply pipes', markerfacecolor='red', markersize=10)
    lightblue_patch = plt.Line2D([0], [0], marker='o', color='w', label='blind element', markerfacecolor='lightblue', markersize=10)
    blue_patch = plt.Line2D([0], [0], marker='o', color='w', label='Return pipes', markerfacecolor='blue', markersize=10)
    orange_patch = plt.Line2D([0], [0], marker='o', color='w', label='Consumer', markerfacecolor='orange', markersize=10)
    green_patch = plt.Line2D([0], [0], marker='o', color='w', label='Producer ', markerfacecolor='green', markersize=10) 
    plt.legend(handles=[red_patch, orange_patch, green_patch,lightblue_patch], loc='upper left')
    pos = {node: data['pos'] for node, data in G.nodes(data=True)}
    nx.draw(G, pos, with_labels=False, node_color=node_colors, node_size=node_sizes, font_size=12, edge_color=edge_colors)
    plt.show()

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

def calculate_delay_time(G: nx.DiGraph,node1: Any, node2: Any) -> float:
    """
    Calculates the delay time of a pipe between two nodes.

    Parameters
    ----------
    G : nx.DiGraph
        The graph containing the network. Edges should have 'diameter_m', 'length_m', and 'mdot'.
        Nodes should have 'T_k' (temperature).
    node1 : Any
        The starting node of the pipe.
    node2 : Any
        The end node of the pipe.

    Returns
    -------
    float
        Delay time of the pipe in seconds.
    """
    diameter = G[node1][node2]['diameter_m']
    length = G[node1][node2]['length_m']
    volume = volume_pipe(diameter, length)
    temperature = G.nodes[node1]['T_k']
    
    water_density = rho_water(temperature) * 1000  # kg/m³
    mdot = G[node1][node2]['mdot']  # kg/s

    delay_time = volume * water_density/ mdot

    return delay_time

def find_closest_node(G: nx.Graph, target_node: Any) -> Optional[Any]:
    """
    Finds the closest node of type 'return' to the target node based on geospatial data.

    This is useful for setting up sub-networks, particularly when handling branch nodes with multiple branches (>3).

    Parameters
    ----------
    G : nx.Graph
        The graph containing the nodes and their positions. Nodes should have 'pos' (coordinates) and 'type' attributes.
    target_node : Any
        The target node to which the closest 'return' node is to be found.

    Returns
    -------
    Optional[Any]
        The closest node of type 'return', or None if no such node is found.
    """
    target_pos = G.nodes[target_node].get('pos', (0, 0))
    closest_node = None
    closest_distance = float('inf')

    for node in G.nodes:
        if node != target_node:
            current_pos = G.nodes[node].get('pos', (0, 0))
            distance = math.sqrt((current_pos[0] - target_pos[0]) ** 2 +
                                 (current_pos[1] - target_pos[1]) ** 2)
            # Search for the next node of type 'return'
            if G.nodes[node].get('type') == 'return':
                if distance < closest_distance:
                    closest_distance = distance
                    closest_node = node
            # If the found node is of type 'supply', continue searching
            elif G.nodes[node].get('type') == 'supply':
                continue

    return closest_node

def branch_agg_mini_network(G: nx.DiGraph,C2_supply: Any,) -> Tuple[Optional[Any], Optional[Any], Optional[Any]]:
    """
    Sets up a mini network for branch aggregation by identifying return nodes.

    Parameters
    ----------
    G : nx.DiGraph
        The directed graph representing the network.
    C2_supply : node
        Supply (consumer) node that gets aggregated (from the branch into the main line).
        This node lies on the branch with smaller delay-time.
    Returns
    -------
    tuple
        A tuple (C1_return, C2_return, C3_return) containing:
        - C1_return: The corresponding return node to the branch node.
        - C2_return: The corresponding return node to the C2_supply node.
        - C3_return: The corresponding return node to the C3_supply node.
        Each element is either a node or None if not found.
    """
    C1_return = None
    C2_return = None
    C3_return = None

    # Find the successor of C2_supply
    successors_C2 = list(G.successors(C2_supply))
    if successors_C2:
        C2_return = successors_C2[0]
    else:
        return None, None, None  # no C2_return found

    # Find the successor of C2_return (branch node)
    successors_C2_return = list(G.successors(C2_return))
    if successors_C2_return:
        C1_return = successors_C2_return[0]
    else:
        return None, C2_return, None  # no C1_return found

    # Find the predecessor of C1_return that is not C2_return
    for neighbor in G.predecessors(C1_return):
        if neighbor != C2_return:
            C3_return = neighbor
            break

    # Find the successor of C3_return
    if C3_return is not None:
        successors_C3_return = list(G.successors(C3_return))
        if successors_C3_return:
            C1_return = successors_C3_return[0]
        else:
            C1_return = None  # no successor found

    return C1_return, C2_return, C3_return

def serial_agg_mini_network(G: nx.DiGraph, C1_supply: Any, C2_supply: Any, C3_supply: Any) -> Tuple[Optional[Any], Optional[Any], Optional[Any]]:
    """
    Sets up a mini network for serial aggregation by checking for neighboring consumer nodes.

    Parameters
    ----------
    G : nx.DiGraph
        The graph representing the network.
    C1_supply : node
        First supply node.
    C2_supply : node
        Middle supply node (gets aggregated).
    C3_supply : node
        Third supply node.

    Returns
    -------
    Tuple[Optional[Any], Optional[Any], Optional[Any]]
        A tuple of (C1_return, C2_return, C3_return), where each is the corresponding
        return (consumer) node to the respective supply node, or None if not found.
    """
    def find_consumer_neighbor(node):
        for neighbor in G.successors(node):
            if G[node][neighbor].get('type') == 'consumer':
                return neighbor
        return None

    C1_return = find_consumer_neighbor(C1_supply)
    C2_return = find_consumer_neighbor(C2_supply)
    C3_return = find_consumer_neighbor(C3_supply)

    return C1_return, C2_return, C3_return

def find_branch_and_leave_paths(H: nx.DiGraph) -> Tuple[List[List[Any]], List[List[Any]], List[Any], List[Any]]:
    """
    Scans the supply-network-graph to find:

    - branch_nodes: All nodes that have multiple outgoing edges (degree >= 3) or are producers.
    - leave_nodes: All nodes that are at the end of a line (no outgoing edges).
    - branch_paths: Paths between branch nodes (no branches in between).
    - branch_leave_paths: Paths between branch nodes and leave nodes.

    Parameters
    ----------
    H : nx.DiGraph
        Directed graph with only supply nodes.

    Returns
    -------
    branch_paths : List[List[Any]]
        All consecutive nodes in a line between branch nodes (no intermediate branches).
    branch_leave_paths : List[List[Any]]
        All consecutive nodes in a line between branch and leave nodes.
    branch_nodes : List[Any]
        All branch nodes.
    leave_nodes : List[Any]
        All leave nodes.
    """
    # Identify branch nodes: degree >= 3 or producers
    branch_nodes = [
        node for node in H.nodes
        if H.degree(node) >= 3 or (
            isinstance(H.nodes[node].get('note'), str)
            and 'producer' in H.nodes[node]['note']
        )
    ]

    #! NOTE: Hardcoded addition of node 8 as a branch node (DHN Weil am Rhein specific). This node comes right after prodcution side and marks the aggergation end of that section
    if 8 not in branch_nodes:
        branch_nodes.append(8)

    # Identify leave nodes: no successors and not a producer
    leave_nodes = [
        node for node in H.nodes
        if not list(H.successors(node))
        and 'producer' not in H.nodes[node].get('note', '')
    ]

    # Find branch-branch paths
    branch_paths = []
    for source in branch_nodes:
        for target in branch_nodes:
            if source != target:
                paths = list(nx.all_simple_paths(H, source=source, target=target, cutoff=20))
                for path in paths:
                    if not any(node in branch_nodes for node in path[1:-1]):
                        branch_paths.append(path)

    # Find branch-leave paths
    branch_leave_paths = []
    for branch_node in branch_nodes:
        for leave_node in leave_nodes:
            paths = list(nx.all_simple_paths(H, source=branch_node, target=leave_node, cutoff=20))
            for path in paths:
                if sum(node in branch_nodes for node in path) <= 1:
                    branch_leave_paths.append(path)

    # Filter out paths containing node 12 (project-specific)
    branch_paths = [path for path in branch_paths if 12 not in path]
    branch_leave_paths = [path for path in branch_leave_paths if 12 not in path]

    # Sort branch_paths to handle paths starting with node 8 last (project-specific)
    branch_paths = sorted(branch_paths, key=lambda p: (p[0] == 8, p))

    return branch_paths, branch_leave_paths, branch_nodes, leave_nodes


def create_network_graph(nodes_data: pd.DataFrame, pipes_data: pd.DataFrame,consumer_data: pd.DataFrame) -> Tuple[nx.DiGraph, pd.DataFrame]:
    """
    Create a directed graph from node, pipe, and consumer data.

    Parameters:
    ----------
    nodes_data : pd.DataFrame
        DataFrame containing node data.
    pipes_data : pd.DataFrame
        DataFrame containing pipe data.
    consumer_data : pd.DataFrame
        DataFrame containing consumer data.

    Returns:
    -------
    Tuple[nx.DiGraph, pd.DataFrame]
        A tuple containing:
            - The constructed directed graph.
            - The consumer mapping DataFrame to store mapping data after each aggregation step.
    """
    G = nx.DiGraph()
    # Create nodes from nodes_data 
    for index, row in nodes_data.iterrows():
        G.add_node(row['name'], 
                   p_bar=row['p_bar'],
                   T_k=row['T_K'], 
                   type=row['type'],
                   pos=(row['x'], row['y']), 
                   note=row.get('note', 'NaN'))

    # Create supply/return edges 
    for index, row in pipes_data.iterrows():
        G.add_edge(row['from_junction'], row['to_junction'], 
                   type=row['type'],
                   length_m=row['length_km'] * 1000,
                   diameter_m=row['diameter_m'],
                   loss_coefficient=row['loss_coefficient'],
                   alpha_w_per_m2k=row['alpha_w_per_m2k'],
                   return_temp=row['return_temp'],
                   mdot=row['mdot'],
                   note=row['name'])

    # Create consumer edges 
    for index, row in consumer_data.iterrows():
        G.add_edge(row['from_junction'], row['to_junction'], 
                   type='consumer',
                   return_temp=row['return_temp'],
                   mdot=row['mdot'],
                   Demand=row['qext_w'],
                   name=row['name'],
                   aggregation_status=f"C{row['from_junction']}")

    # Create consumer mapping DataFrame
    consumer_mapping = pd.DataFrame(
        [(edge_data['name'], edge_data['aggregation_status']) 
         for _, _, edge_data in G.edges(data=True) 
         if edge_data['type'] == 'consumer'],
        columns=['name', 'aggregation_status']
    )
    F = G.to_undirected()
    supply_nodes = [node for node, data in G.nodes(data=True) if data['type'] == 'supply']
    
    H = F.subgraph(supply_nodes)
    Production_side_A = 320
    Production_side_B = 12
    C1 = 104
    C2 = 353
    C3 = 327
    #plot_graph(H)
    paths = {
        'A_C1': nx.shortest_path(H, Production_side_A, C1),
        'A_C2': nx.shortest_path(H, Production_side_A, C2),
        'A_C3': nx.shortest_path(H, Production_side_A, C3),
        'B_C1': nx.shortest_path(H, Production_side_B, C1),
        'B_C2': nx.shortest_path(H, Production_side_B, C2),
        'B_C3': nx.shortest_path(H, Production_side_B, C3)
    }
    
    output_file_path = os.path.join(directories['preprocessed_simulation_data_full_day_winter'], 'shortest_paths.txt')
    
    # Save the paths to the text file
    with open(output_file_path, 'w') as file:
        for key, path in paths.items():
            file.write(f"{key}: {path}\n")
    return G, consumer_mapping


def run_algorithm(percentage: float, G: nx.DiGraph) -> None:
    """
    Performs aggregation algorithm by priority order.

    Parameters:
    ----------
    percentage : float
        Aggregation depth (percentage).
    G : nx.DiGraph
        Directed graph representing the network.

    Returns:
    -------
    None
    """
    ########## PRIO 0 set a consumer to every branch node ######################
    
    supply_nodes = [node for node, data in G.nodes(data=True) if data['type'] == 'supply']

    H = G.subgraph(supply_nodes)
    
    branch_paths, branch_leave_paths, branch_nodes, leave_nodes = find_branch_and_leave_paths(H)
    consumerless_branch_nodes = [node for node in branch_nodes if G.nodes[node].get('note') != 'consumer' and (not isinstance(G.nodes[node].get('note'), str) or 'producer' not in G.nodes[node].get('note'))]
    for node in consumerless_branch_nodes: 
        return_node = find_closest_node(G,node)
        G.nodes[node]['note'] = 'consumer'
        G.nodes[return_node]['note'] = 'consumer'
        G.add_edge(node, return_node, 
           type= 'consumer',
           return_temp=G.nodes[return_node]['T_k'],
           mdot= 0,
           Demand=0,
           name= f'intermediate {node},{return_node}',
           aggregation_status= f'C{node}'
           )
        
    consumer_edges = [edge for edge in G.edges(data=True) if edge[2].get('type') == 'consumer']
    consumer_edges_with_0_demand = [edge for edge in G.edges(data=True) if edge[2].get('Demand') == 0]
    number_of_consumers = len(consumer_edges)-len(consumer_edges_with_0_demand)
    
    

    prio_1 = False # Branch Aggregation
    prio_2 = False # serial aggergation 
    count_con = 0 
    
    while True:
    ############################## START AGGREAGATION ALGORITHM ######################################
       
        consumer_edges = [edge for edge in G.edges(data=True) if edge[2].get('type') == 'consumer']
        consumer_edges_with_0_demand = [edge for edge in G.edges(data=True) if edge[2].get('Demand') == 0]
        agg_number_of_consumers = len(consumer_edges)-len(consumer_edges_with_0_demand)
        if (1 - agg_number_of_consumers / number_of_consumers) >= percentage:
               print(f'agg.depth : {1 - agg_number_of_consumers / number_of_consumers} there are {agg_number_of_consumers} consumer left in the system')
               break  
        
        
        supply_nodes = [node for node, data in G.nodes(data=True) if data['type'] == 'supply']
    
        H = G.subgraph(supply_nodes)
    
        branch_paths, branch_leave_paths, branch_nodes, leave_nodes = find_branch_and_leave_paths(H)
        

    
    
    ##################################      PRIO 1: BRANCH Aggregation of 2 leave end nodes         #####################################
     
        if not prio_1:
            prio_1_cond = False  
            end_of_line_nodes = [node for node in H.nodes if not list(H.successors(node))]
            branch_node_with_2_leaves = [ node for node in branch_nodes  if sum(1 for neighbor in H.neighbors(node) if neighbor in end_of_line_nodes) == 2]
            for node in branch_node_with_2_leaves:
                prio_1_cond = True
                C1_supply = node
                leave_node_1 = list(H.successors(node))[0]
                leave_node_2 = list(H.successors(node))[1]
                delay_1_check = calculate_delay_time(G, C1_supply, leave_node_1)  
                delay_2_check = calculate_delay_time(G, C1_supply, leave_node_2)  
                    
                if delay_1_check < delay_2_check:
                    delay_1 = delay_1_check 
                    delay_2 = delay_2_check 
                    C2_supply = leave_node_1
                    C3_supply = leave_node_2
                    C1_return = find_closest_node(G,C1_supply)
                    C2_return = find_closest_node(G,C2_supply)
                    C3_return = find_closest_node(G,C3_supply)
                else:
                    delay_2 = delay_1_check 
                    delay_1 = delay_2_check 
                    C2_supply = leave_node_2
                    C3_supply = leave_node_1
                    C1_return = find_closest_node(G,C1_supply)
                    C2_return = find_closest_node(G,C2_supply)
                    C3_return = find_closest_node(G,C3_supply)
                branch_aggregation(G,C1_supply, C1_return, C2_supply, C2_return, C3_supply, C3_return,delay_1,delay_2)    
                break  ### jumps back to beginning of while loop      
        
            if prio_1_cond:
               continue  
        
            if not prio_1_cond:
               prio_1 = True 
               branch_paths, branch_leave_paths, branch_nodes, leave_nodes = find_branch_and_leave_paths(H)
               serial_paths = branch_paths + branch_leave_paths
               for branch_path in serial_paths: 
                   if len(branch_path) >= 3 and sum(1 for node in branch_path if G.nodes[node].get('note') == 'consumer') >= 3:
                       prio_2 = False
     
               continue
    ##################################      PRIO 2: SERIAL-AGGREGATION OF All PATHS           #####################################
    
        if not prio_2:
            prio_2_cond = False  
            serial_paths = branch_paths + branch_leave_paths         
            for branch_path in serial_paths:
                if len(branch_path) >= 3 and sum(1 for node in branch_path if G.nodes[node].get('note') == 'consumer') >= 3:
                    C1_supply = branch_path[0]  
                    C2_supply = branch_path[1]  
                    C3_supply = branch_path[2]  
                    C1_return, C2_return, C3_return = serial_agg_mini_network(G, C1_supply, C2_supply, C3_supply)
                    serial_aggregation(G, C1_supply, C1_return, C2_supply, C2_return, C3_supply, C3_return)
                    count_con += 1
                    prio_2_cond = True 
                    break
        
            if prio_2_cond:
               continue  
        
            if not prio_2_cond:
               prio_2 = True
               prio_1 = False  
               continue
        
        
        if  prio_1 and prio_2:
            print(f' max agg.depth reached ({(1 - agg_number_of_consumers / number_of_consumers)*100:.1f}%), there are {agg_number_of_consumers} consumer left in the system')
           
            break    
    ### convert netwrok data


import pandas as pd
import networkx as nx
from typing import Optional

def calculate_paths(G: nx.Graph,
    use_defaults: bool = True,
    Production_side_A: Optional[int] = None,
    Production_side_B: Optional[int] = None,
    C1: Optional[int] = None,
    C2: Optional[int] = None,
    C3: Optional[int] = None
) -> pd.DataFrame:
    """
    Calculate shortest paths from production sides to consumer nodes. This is for supply path only.
    """

    if use_defaults:
        Production_side_A = 320
        Production_side_B = 12
        C1 = 104
        C2 = 353
        C3 = 327
    else:
        if None in [Production_side_A, Production_side_B, C1, C2, C3]:
            raise ValueError(
                "If use_defaults is False, all node IDs must be provided."
            )

    # Convert to undirected graph
    F = G.to_undirected()

    # Filter nodes of type 'supply'
    supply_nodes = [node for node, data in G.nodes(data=True) if data.get('type') == 'supply']

    # Create subgraph of supply nodes
    H = F.subgraph(supply_nodes)

    # Calculate shortest paths
    paths = {
        'A_C1': nx.shortest_path(H, Production_side_A, C1),
        'A_C2': nx.shortest_path(H, Production_side_A, C2),
        'A_C3': nx.shortest_path(H, Production_side_A, C3),
        'B_C1': nx.shortest_path(H, Production_side_B, C1),
        'B_C2': nx.shortest_path(H, Production_side_B, C2),
        'B_C3': nx.shortest_path(H, Production_side_B, C3)
    }

    # Convert paths to strings for a single-column DataFrame
    paths_str = {k: ','.join(map(str, v)) for k, v in paths.items()}
    delay_time_paths = pd.DataFrame.from_dict(paths_str, orient='index', columns=['Path'])

    return delay_time_paths


def aggregation_main(load_directory: str, aggregation_depth: float, plot: bool) -> pd.DataFrame:
    """
    Main function to aggregate the network graph based on the specified aggregation depth.
    Returns shortest paths of reduced network for delay-time evaluations

    Parameters
    ----------
    load_directory : str
        Directory containing the input network data.
    aggregation_depth : float
        Aggregation depth (e.g., 0.25, 0.55, 1.0) that controls the level of aggregation.
    plot : bool
        Whether to plot the graph after aggregation.

    Returns
    -------
    pd.DataFrame 
    DataFrame containing shortest paths between production sides and consumers. 
    """
    
    ### load data to networkx
    nodes_data, pipes_data, consumer_data = pandapipes_to_networkx(load_directory)
    ### Create Graph
    G, consumer_mapping = create_network_graph(nodes_data, pipes_data, consumer_data)
    ### Run Algorithm
    run_algorithm(aggregation_depth, G)
    ### save network data as csv
    if aggregation_depth == 0.25:
        save_directory = directories['aggregated_Network_data_low_depth']
    elif aggregation_depth == 0.55:
        save_directory = directories['aggregated_Network_data_middle_depth']
    elif aggregation_depth == 1.0:
        save_directory = directories['aggregated_Network_data_full_depth']
    else: 
        save_directory=  directories['aggregated_Network_data_custom_depth']
    networkx_to_pandapipes(G, consumer_mapping, save_directory)
    ### plot Graph if plot_graph is True
    if plot:
       supply_nodes = [node for node, data in G.nodes(data=True) if data['type'] == 'supply']
       H = G.subgraph(supply_nodes)
       F = H.to_undirected()
       plot_graph(F)
    delay_time_paths= calculate_paths(G,use_defaults=True)
    return delay_time_paths


if __name__ == "__main__":
    input_depth = input("Please enter custom aggregation Depth in % (e.g., 70 for 70%) or 'low', 'middle', 'full' for default values: ").lower()

    if input_depth == 'low':
        aggregation_depth = 0.25
    elif input_depth == 'middle':
        aggregation_depth = 0.55
    elif input_depth == 'full':
        aggregation_depth = 1.0
    else:
        try:
            aggregation_depth = float(input_depth) / 100
            input_depth = 'custom'
        except ValueError:
            print("Invalid input. Please enter a numeric value or 'low', 'middle', 'full'.")
    load_directory_aggregation = directories['preprocessed_simulation_data_single_timestep']
    delay_time_paths=aggregation_main(load_directory_aggregation, aggregation_depth, plot=True)
    print(delay_time_paths)
