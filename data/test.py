##### Author Tim Jacob #####


#*
#* 
#* 
#* 

import networkx as nx
import sys
import matplotlib.pyplot as plt
import numpy as np
import re
import pandas as pd
import matplotlib.pyplot as plt
import sympy as sp
import os
import json


json_directory = r'h:\code\ma_jacob_tim\data'
json_file_path = os.path.join(json_directory, 'directories.json')
with open(json_file_path, 'r') as json_file:
    directories = json.load(json_file)

load_directory = directories['preprocessed_simulation_data']
save_directory = directories['measurement_data']

demand_path= os.path.join(load_directory, 'df_hex_power.csv')
mdot_path= os.path.join(load_directory, 'df_flwctrl_mdot_from.csv')
demand = pd.read_csv(demand_path)  
mdot = pd.read_csv(mdot_path)  


delta_T = demand / (mdot * 4186)

delta_T.to_csv(os.path.join(load_directory, 'delta_T.csv'), index=False)
