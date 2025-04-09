# generic topoligcal simplification of decentralzied District heating networks for optimal operation  (Master Thesis by Tim Jacob) 

## general overview


1. **setup**

2. **data handling**

3. **main code**

4. **plotting**

5. **additional files and features**


## 1 SETUP
```
python version :  python=3.10.13
```
install all the dependencies from the requirements.txt file
```
pip install -r requirements.txt
```

## 2 Data handling
all directories are defined in the **directories.json** file in the \data folder. The whole data is stored in the \Weil_am_Rhein folder and consists of 
1. **preprocessed network data (calibrated network data)**
    the aggeration algorithm uses the  data from the \Simulation_data\single_timestep for  simulated calibration data as well as the network data from \network_data for network setup

2. **measurement data (simulation input)**
    the measurement_data is the input for all simulation files that can be executed in this project. The winter day is marked with the day _dec13 and the summer day is _aug4.

3. **aggregated network data (Results)**
    the aggregated network data is where all the results can be found from aggregation model. The results are stored based on the the users input. custom is a depth that is not pre-determined. \network_data contains  information about physical properties and consumer mapping . The simulation results are stored in winter or summer folder. 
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
## 3 main code

all main scripts can be exectued in the main_file. There are some exceptions that are explained in section 5. 

The main code runs the aggregation algorithm with the desired input depth. there is a preset for 'low','middle', or 'full' for the networks used in the result section of the thesis. If the user enters a alternative depth the result will be stored in the 'custom' folder. The user must enter 'custom' for simulation in that case.

network plot can be turned on with plot=True
```
Aggregation_model_WaR.aggregation_main(load_directory_aggregation, aggregation_depth, plot=False)
```
simulation is in validation mode per default but can be set to 'calibration' to simulate the calibrated network again

```
run_simulation_script(input_depth, mode ='validation')
```
For simulation the user can choose between summer and winter and which network should be simulated


## 4 plotting

## 5 additional features and scripts