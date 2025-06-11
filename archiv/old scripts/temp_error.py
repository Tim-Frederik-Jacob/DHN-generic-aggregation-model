import matplotlib
import numpy as np
import pandas as pd
import sys
import os
import json
import matplotlib.pyplot as plt
import scienceplots

plt.style.use(['science','no-latex'])
matplotlib.use("pgf")

plt.rcParams.update({
    "text.usetex": True,
    "font.family": "serif",  # Uses LaTeX's default serif font (Computer Modern)
})
matplotlib.rcParams.update(
    {
        "pgf.texsystem": "pdflatex",
        "font.family": "serif",
        "text.usetex": True,
        "pgf.rcfonts": False,
    }
)

current_dir = os.path.dirname(os.path.abspath(__file__))
sys.path.append(os.path.join(current_dir, ".."))

repo_dir = os.path.join(current_dir, "../..")
with open(os.path.join(current_dir, "../..", "data/directories.json"), 'r') as json_file:
    directories = json.load(json_file)
    
    

season = 'winter'

### J104 for bad point and J84 for bi-directional point
Node = 'J104'
load_directory_calibrated = directories[f'preprocessed_simulation_data_full_day_{season}']
load_directory_low = directories[f'aggregated_Network_low_depth_simulation_results_{season}']
load_directory_middle = directories[f'aggregated_Network_middle_depth_simulation_results_{season}']
load_directory_full = directories[f'aggregated_Network_full_depth_simulation_results_{season}']

load_directories = {
    'calib': load_directory_calibrated,
    'Low': load_directory_low,
    'Middle': load_directory_middle,
    'Full': load_directory_full
}


temp_ = {}
massflow_ = {}
for key, directory in load_directories.items():
    temp_[key] = pd.read_csv(os.path.join(directory, 'updated_df_junc_temp.csv'))
    

    
    
for key, directory in load_directories.items():
    temp_[key] = pd.read_csv(os.path.join(directory, 'updated_df_junc_temp.csv'))
    
    temp_[key].columns = temp_[key].iloc[0]  
    temp_[key] = temp_[key][1:]  
    temp_[key][Node] = pd.to_numeric(temp_[key][Node], errors='coerce')
    temp_[key]['error'] = abs(temp_['calib'][Node] - temp_[key][Node])

    
    
def plot_temperature_errors():
    plt.figure(figsize=(18, 6))

    if season =='winter' and Node == 'J84':
       y_threshold = 4
    if season =='summer' and Node == 'J84':
       y_threshold = 100
    if season =='winter' and Node == 'J104':
       y_threshold = 20
    if season =='summer' and Node == 'J104':
       y_threshold = 30
    # Plot the error for each aggregation level against 'calib'
    for key in ['Low', 'Middle', 'Full']:
        # Filter out points above the threshold
        filtered_data = temp_[key][temp_[key]['error'] <= y_threshold]
        plt.plot(filtered_data.index, filtered_data['error'],
                 label=f'{key} Aggregation Depth',
                 linestyle='solid',
                 linewidth = 1.5)  # Set line style

    plt.xlabel("t", fontsize=14)  # Adjust axis labels as needed
    plt.ylabel("Temperature error (K)", fontsize=14)

    # Customize x-ticks
    time_steps_range = np.arange(len(temp_['calib'][Node]))
    x_ticks = list(range(0, len(time_steps_range), 5))  # Ensure the first tick is 0
    x_labels = [f"{i}" for i in x_ticks]  # Corresponding tick labels (just indices for simplification)
    # Name the first tick based on the input for the season
    if season == 'winter':
        x_labels[0] = '14.12.22\n00:00'  
    elif season == 'summer':
        x_labels[0] = '05.08.22\n00:00'  
    # Name the last tick with 23:45 as the time
    x_ticks[-1] = len(time_steps_range) - 1  
    if season == 'winter':
        x_labels[-1] = '14.12.22\n23:45'  
    elif season == 'summer':
        x_labels[-1] = '05.08.22\n23:45'  
    plt.xlabel('t',fontsize=16)
    plt.xticks(ticks=x_ticks, labels=x_labels) 
    
    ax = plt.gca()
    for label in ax.get_yticklabels():
        if label.get_text() == '0' or label.get_text() == '0.0':
            label.set_visible(False)
    for label in ax.get_xticklabels():
        text = label.get_text()
        if text in ['14.12.22\n00:00', '14.12.22\n23:45', '05.08.22\n00:00', '05.08.22\n23:45']:
            label.set_fontsize(10)  # Smaller font
            label.set_y(label.get_position()[1] - 0.03)         
    ax.spines['bottom'].set_linewidth(1.2)
    ax.spines['left'].set_linewidth(1.2)
    ax.spines['right'].set_linewidth(1.2)
    ax.spines['top'].set_linewidth(1.2)
    plt.tick_params(axis='both', which='major', length=7, width=1)  
    plt.tick_params(axis='both', which='minor', length=4, width=1)
    plt.legend(fontsize = 14)
    # Save the figure
    plots_directory = os.path.join(repo_dir, 'plots', 'temp_error')
    if Node == 'J104':
        plt.savefig(os.path.join(plots_directory, f'temperature_errors_bad_point_{season}.png'))
    if Node == 'J84':
        plt.savefig(os.path.join(plots_directory, f'temperature_errors_bidirectional_point_{season}.png'))

    plt.close()

# Call the updated function
plot_temperature_errors()