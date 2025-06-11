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
import ast
import geopandas as gpd
import matplotlib.pyplot as plt
import matplotlib
from matplotlib.patches import Patch
import scienceplots

plt.style.use(['science', 'no-latex'])
matplotlib.use("pgf")
plt.rcParams.update({
    "text.usetex": True,
    "font.family": "serif",
})
matplotlib.rcParams.update({
    "pgf.texsystem": "pdflatex",
    "font.family": "serif",
    "text.usetex": True,
    "pgf.rcfonts": False,
})


current_dir = os.path.dirname(os.path.abspath(__file__))
repo_dir = os.path.join(current_dir, "../..")

with open(os.path.join(current_dir, "..", "data/directories.json"), 'r') as json_file:
    directories = json.load(json_file)
submodules_dir = os.path.join(current_dir, "submodules")
sys.path.append(submodules_dir)

import plotting_main
import aggregation_main
import simulation_main

import aggregation_functions
import data_processing
from aggregation_functions import serial_aggregation, branch_aggregation
from data_processing import pandapipes_to_networkx, networkx_to_pandapipes

def run_aggregation_script() -> str | None:
    """
    Performs aggregation of calibrated network configuration.
    Input depth is reffered to # of consumers before and after aggregation.
    If the depth input is a percentage value, data will be stored in 'custom' directory.

    Returns
    -------
    str | None
        The chosen aggregation depth label ('low', 'middle', 'full', or 'custom'), or None if invalid input.
    """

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
    delay_time_paths= aggregation_main.aggregation_main(load_directory_aggregation, aggregation_depth, plot=False)
    
    return input_depth, delay_time_paths
    
def run_simulation_script(input_depth: str, mode: str):
    """
    Run the simulation script in either 
     - calibration mode (original network) 
     - validation mode (reduced network config) based on the input depth from aggregation_function 
     - RLS mode, for 1 timestep to create representative load state (default is time-step 34 on winter day as used in the thesis but input can be any timestep between 0 - 96)
    Season input runs  the script either for 13.12.2022 input data or 04.08.2022 

    Parameters
    ----------
    input_depth : str
        The aggregation depth setting. Options: 'low', 'middle', 'full', 'custom'.
    mode : str
        The simulation mode. Options: 'calibration'  'validation' or 'RLS.
        
    Returns
    -------
    None
    """
    season = input("enter 'winter' or 'summer': ").lower()   
    if mode == 'calibration':
        load_directory_simulation = directories['preprocessed_Network_data']
        save_directory_simulation = directories[f'preprocessed_simulation_data_full_day_{season}']
        simulation_main.simulation_calibration(load_directory_simulation,save_directory_simulation,season)
        
    if mode == 'validation':
        if input_depth in ['low', 'middle', 'full','custom']:
            load_directory_simulation = directories[f'aggregated_Network_data_{input_depth}_depth']
            save_directory_simulation = directories[f'aggregated_Network_{input_depth}_depth_simulation_results_{season}']
        else:
            print('no input data') 
        simulation_main.simulation_main(load_directory_simulation, save_directory_simulation, season, input_depth)
    if mode == 'RLS':
        time_step= input("enter time-step (0-96), or default").lower()
        if time_step == 'default':
            time_step= 34
        load_directory_simulation = directories['preprocessed_Network_data']
        save_directory_simulation = directories['preprocessed_simulation_data_single_timestep']
        simulation_main.simulation_RLS_single_timestep(load_directory_simulation,save_directory_simulation,season,time_step)
        
    return season, save_directory_simulation

def plot_results(season, save_directory_simulation, input_depth, delay_time_paths) -> None:
    """
    Generates and saves plots analyzing heat loss, pressure drop, and delay times right after simulation.
    All plots are absolute values of the recent reduced network and the original network.
    All plotting functions can be found in plotting_main
    Dataframe for shortest network paths for every redcued configuration are created in aggregation script (function - find_delaytime_paths) 
    the exact nodes for start and end point can be adjusted there. The paths for original network paths are found in a txt-file in drectories['preprocessed_simulation_data_full_day_winter']

    Parameters:
        season (str): The simulation season (e.g., 'summer', 'winter').
        save_directory_simulation (str): The directory path where generated plots will be saved.
        input_depth (float): The depth parameter used in the simulations (affects the plots).
        delay_time_paths (dict): A dictionary containing paths (of aggregated netowrk) to delay time data needed for plotting.

    Returns:
        None: This function performs side effects (saving plots) but does not return a value.
    """
    calibrated_dir = directories[f'preprocessed_simulation_data_full_day_{season}']
    plotting_main.analyze_heat_loss_by_producer(calibrated_dir, save_directory_simulation, input_depth, season, repo_dir)
    plotting_main.analyze_pressure_drop(calibrated_dir, save_directory_simulation, input_depth, season, repo_dir)
    plotting_main.analyze_delay_times(calibrated_dir,save_directory_simulation, input_depth, delay_time_paths, season,repo_dir ) 
    
if __name__ == "__main__":
    input_depth, delay_times_paths  = run_aggregation_script()
    season,save_directory_simulation = run_simulation_script(input_depth, mode ='validation') ### set 'validation','calibration' or 'RLS' here
    plot_results(season,save_directory_simulation,input_depth, delay_times_paths)
    
    
