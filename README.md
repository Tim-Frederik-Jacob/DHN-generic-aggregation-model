#  Generic Reduction Method for Radial Multi-Producer District Heating Networks Using Topological Aggregation -  Master's Thesis by Tim Jacob

## Table of Contents


1. **Setup**

2. **Overview**

3. **Simulation properties and settings**

4. **Aggregation setup**

5. **data handling**

6. **Code execution and settings**




## 1 SETUP
```
python version:  python=3.10.13
```
install all the dependencies from the requirements.txt file
```
pip install -r requirements.txt
```


## 2. Overview
This repository implements the setup, aggregation, and simulation of a Multi-Producer District Heating Network (DHN) using (mainly) the `pandapipes` and `networkx` Python packages. The code is specifically tailored for the Weil am Rhein network based on measurement data for winter and summer days.

While some node IDs for production units and bi-directional lines are hardcoded, the methodology can theoretically be applied to any radial network setup simulated with pandapipes.

____
The readme file is structured into the following sections:
- Section 1: Setup instructions for required libraries
- Sections 3 & 4: Details on simulation properties and aggregation setup
- Section 5: Data handling for network, aggregation, and simulation files
- Section 6: Instructions for running the main code
- Section 7: Model Limitations and necessary hard-coded data is mentioned 


## 3. Simulation properties and settings
**Input**\
The simulation uses measurement data for a full winter and summer day. Inputs include spatial data, addresses, mass flow at production and consumer sides, supply temperatures for all producers, initial pressure (at the pressure pump), and pressure lift. Input data can be found in 
```
\data\Weil_am_Rhein\measurement_data\prepared_data
```
For aggregated networks, two functions in the `simulation_final` script map load and mass flow to preserve the same inputs as in the original configuration. Mapping information is available in:
 
```
\data\Weil_am_Rhein\aggregated_Network\input_depth\Network_data\conusmer_mapping.csv
```
**Simulation Types**

The User can set the type of simulation in the main file for type of simulation. These can be 
- `calibration`: Full-day winter/summer simulation for the original model.
- `validation`: Full-day winter/summer simulation for aggregated networks based on the chosen input depth.
- `RLS`: Single-timestep simulation for the original network, with results stored in the `single_time_step` folder under `prepared_network_configuration`.

When starting the simulation, the user can enter either `winter` or `summer` to simulate high or low load scenarios.


**Settings**

- Mass flow at production side matches mass flow at consumer side; supply temperature at consumer side is a free variable.
- Mass flow at the pressure pump is the free variable to compensate for inaccuracies due to thermal storage and incorrect consumer locations.
- The pressure pump is located at the producer with the highest thermal power output (Oil/Biomass for winter day, CHP for summer day).
- Additional friction due to bends or valves is not considered.

**Output**

Outputs are separated CSV files with values for 96 time steps, containing all relevant data for aggregation and validation (see Section 5). A post-processing function assigns the correct junction IDs to all pressure and temperature values. These files are named `updated_df_junc_prsr.csv` and `updated_df_junc_temp.csv`. Pipe IDs are not reassigned because the aggregation algorithm uses start and end nodes to assign edges.

A post-processing function for delay-time evaluation stores all shortest paths between producers and selected consumer nodes not aggregated at full depth. For the original configuration, these paths are stored in:
 ```
\data\Weil_am_Rhein\prepared_network\Simulation_data\full_day_winter\shortest_paths.txt
 ```
For reduced networks, the function `find_delaytime_paths` is used. Delay-time evaluation is implemented in the `plotting_main` file.

##  4. Aggregation Setup
**Input**

Input for aggregation function are data from representative load state found in
```
\data\Weil_am_Rhein\prepared_network\Simulation_data\single_timestep
```
There are two functions in `data_processing.py` that read in pandapipes CSV files and create networkx graphs and vice versa.

The User can enter the following input_depths. 
- 'low': 25% depth 
- 'middle': 50% depth
- 'full': maximum possible depth with the condition, that bi-directional line can not be branch aggregated based on delay-time of branches
- any percentage number: any number between 0 and 80%. the result for custom depth are stored in 
```
\data\Weil_am_Rhein\aggregated_Network\custom
```

**Network Preparation for Aggregation**

The aggregation algorithm has some distinct conditions that need to be fullfilled to work. This pre-shapes the network configuration and alters the orignial GIS-data, deletes short pipes and blind nodes.
This Network preparation was done manually and is not manifested in a script or functions. The preparation steps are however well defined and can be applied for further MP-DHN.

The following steps for algorithm conditions, as described in the Thesis, must be executed to create the calibrated network configuration ready for aggregation :

- Step 1 - delete House-connections pipes (<50 m length). This sets consumer in the main line, which is a crucial condition for serial aggregation\
- Step 2 - delete all consumers with no data and the corresponding pipes\
- Step 3 - delete all blind Nodes that have a degree of 2 and no consumer connected. \This can be done by using segmential_aggregation(G: nx.Graph, N1: Any, N2: Any, N3: Any) function in aggregation_functions file\
- Step 4 - Set a consumer Edge to every intersetcion node with a demand/flowrate = 0 

**Algorithm**

The alogrithm is defined by two main aggregation functions called serial_aggregation and branch_aggregation in `aggregation_functiony.py`. The algorithm prioritizes serial aggregation over branch aggregation. Whenever branch aggregation happens it jumps back via priority flags to serial aggregation. The main aggregation algorithm is located in `Aggregation_model_WaR.py`

The Algorithm scans and depicts all important paths and nodes after every step. It is not designed to be computationally efficient in the first place. It stops after desired input_depth is reached

## 5. Data handling
All directories are defined in the **directories.json** file in the `\data` folder. The whole data is stored in the `\Weil_am_Rhein` folder and consists of either network data for simulation input (`\network_data`) or simulated data (`\simulation_data`) for different network configurations:

1. **Initial configruation data**

   Initial configuration data can be found in `\Weil_am_Rhein\initial_configuration`
   the preprcoessing steps to achieve calibrated conifugration was done in a seperate file called 'network_preparation' in the archive. This is was not generalized and preparing a different network for aggregation algorithm has to be done manually as mentionted in Section 2.
   
2. **prepared network data (calibrated network data)**

   Network configruation data for the prepared DHN ready for aggregation, with the steps for preparation already executed as described in section 2.
   The aggeration algorithm uses the data from the `\Simulation_data\single_timestep` for simulated calibration data as well as the network data from `\network_data` for network setup 
   
   The representative load state is stored in the `\single_timestep` folder for calibrated configuration

2. **measurement data (simulation input)**

    the measurement_data is the input for all simulation files that can be executed in `measurement_data\prepared_data` this project. The winter day is marked with the day _dec13 and the summer day is _aug4. This data was modified such, that RLS (timestep 34 for winter day) has a homogenous load profile for all consumers. All other time-steps are based on measurement data

3. **aggregated network data (Results)**

    the aggregated network data is where all the results can be found from aggregation model. The results are stored based on the users input. custom is a depth that is not pre-determined. `\network_data` contains  information about physical properties and consumer mapping . The simulation results are stored in winter or summer folder. 
    ```
    aggregated_Network/
    ├── custom/
    │   └── Network_data
    │   └── Simulation_data
    │        └── full_day_summer
    │        └── full_day_winter
    ├── full/
    │   └── Network_data
    │   └── Simulation_data
    │        └── full_day_summer
    │        └── full_day_winter
    ├── middle/
    │   └── Network_data
    │   └── Simulation_data
    │        └── full_day_summer
    │        └── full_day_winter
    └── low/
        └── Network_data
        └── Simulation_data
             └── full_day_summer
             └── full_day_winter 
    ```
## 6. Main code
All submodules and relevant functions used in this repo can be found in `\src\submodules`. 

The main code is separated into three main scripts: `aggregation_main.py`, `simulation_main.py` and `plotting_main.py`. 
Since there are not too many possible configuration, a configuration-file is not necessary and the settings can be done via variable-input in `main.py`. The possible settings are:
- create network plot after aggregation (Bool)
   ```
   aggregation_main.aggregation_main(load_directory_aggregation, aggregation_depth, plot=True)

- set simulation type to validation,calibration or RLS via
   ```
   run_simulation_script(input_depth, mode ='validation')
   ```
   Note: Validation is the main mode since calibrated model and RLS are just needed once.
- enter input_depth after starting script
- enter 'winter' or 'summer' after aggregation-script. This simulates the previously aggregated simulation and stores the output in the corresponding folder

There automatically generated Plots for heat loss , pressure drop and delay-time evaluation. This requires scienceplots from matplotlib.\
Plots are stored in  `\plots\post_thesis`




