# Author Tim jacob

import networkx as nx
import pandapipes as pp
import sys
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import sympy as sp
import os
import json
import math
import geopandas as gpd

current_dir = os.path.dirname(os.path.abspath(__file__))
repo_dir = os.path.join(current_dir, "../..")

with open(os.path.join(current_dir, "..", "data/directories.json"), 'r') as json_file:
    directories = json.load(json_file)
sys.path.extend([directories['simulation_files'], directories['aggregation_files'], directories['data_processing_files']])

from aggregation_functions import serial_aggregation , branch_aggregation
from data_processing import pandapipes_to_networkx, networkx_to_pandapipes

import Aggregation_model_WaR
import pp_simulation_final




def run_aggregation_script():
    
    #### Aggregation Depth input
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
#### Execute Aggregation       
    Aggregation_model_WaR.aggregation_main(load_directory_aggregation, aggregation_depth, plot=False)
    
    return input_depth
    
def run_simulation_script(input_depth,mode):
    """_summary_

    Args:
        input_depth (_type_): [low,middle,full,custom]
        mode (_str_) _ [calibration, validation]
        
    """
    season = input("enter 'winter' or 'summer': ").lower()   
    if mode == 'calibration':
        load_directory_simulation = directories['preprocessed_Network_data']
        save_directory_simulation = directories[f'preprocessed_simulation_data_full_day_{season}']
        pp_simulation_final.simulation_main_calibration(load_directory_simulation,save_directory_simulation,season)
        
    if mode == 'validation':
        input_depth = input("please enter 'low', 'middle', 'full' or 'custom' for default values: ").lower()

        if input_depth in ['low', 'middle', 'full','custom']:
            load_directory_simulation = directories[f'aggregated_Network_data_{input_depth}_depth']
            save_directory_simulation = directories[f'aggregated_Network_{input_depth}_depth_simulation_results_{season}']
        else:
            print('no input data')
            
        
        pp_simulation_final.simulation_main(load_directory_simulation, save_directory_simulation, season,input_depth)
    
if __name__ == "__main__":
    
    input_depth  = run_aggregation_script()
    run_simulation_script(input_depth, mode ='calibration')