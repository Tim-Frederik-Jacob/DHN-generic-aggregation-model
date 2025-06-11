import numpy as np
import matplotlib
import pandas as pd
import sys
import os
import json
import matplotlib.pyplot as plt
import networkx as nx
import scienceplots

current_dir = os.path.dirname(os.path.abspath(__file__))
sys.path.append(os.path.join(current_dir, ".."))

repo_dir = os.path.join(current_dir, "../..")
with open(os.path.join(current_dir, "../..", "data/directories.json"), 'r') as json_file:
    directories = json.load(json_file)


plt.style.use(['science','no-latex'])
plt.rcParams.update({
    "text.usetex": True,
    "font.family": "serif",  # Uses LaTeX's default serif font (Computer Modern)
})

matplotlib.use("pgf")
matplotlib.rcParams.update(
    {
        "pgf.texsystem": "pdflatex",
        "font.family": "serif",
        "text.usetex": True,
        "pgf.rcfonts": False,
    }
)


rho_water = 1000
Production_side_A = 320 
Production_side_B = 12   
C1 = 104
C2 = 84
C3 = 38
season = 'winter'
load_directory_calibrated = directories[f'preprocessed_simulation_data_full_day_{season}']
load_directory_low = directories[f'aggregated_Network_low_depth_simulation_results_{season}']
load_directory_middle = directories[f'aggregated_Network_middle_depth_simulation_results_{season}']
load_directory_full = directories[f'aggregated_Network_full_depth_simulation_results_{season}']

load_directories = {
    'original': load_directory_calibrated,
    # 'Low': load_directory_low,
    # 'Middle': load_directory_middle,
    # 'Full': load_directory_full
}

shortest_paths = {}
final_path_dfs = {}


for key, directory in load_directories.items():
    df_pipe_index_file = os.path.join(directory, 'df_pipe_index.csv')
    pipe_index = pd.read_csv(df_pipe_index_file, index_col=0)
    
    
    pipe_index['Volume'] = (np.pi * (pipe_index['diameter_m'] ** 2) / 4) * (pipe_index['length_km'] * 1000)

    from_junctions = pipe_index['from_junction']
    to_junctions = pipe_index['to_junction']
    from_junctions_df = from_junctions.to_frame().T  
    to_junctions_df = to_junctions.to_frame().T   
    from_junctions_df.reset_index(drop=True, inplace=True)
    to_junctions_df.reset_index(drop=True, inplace=True)
    
    pipe_massflow_file = os.path.join(directory, 'df_pipe_massflow_from.csv')
    pipe_massflows = pd.read_csv(pipe_massflow_file)
    
    from_junctions_df.columns = pipe_massflows.columns
    to_junctions_df.columns = pipe_massflows.columns
    volume_df = pd.DataFrame([pipe_index['Volume'].values], columns=pipe_massflows.columns)
    combined_pipe_massflows = pd.concat([from_junctions_df, to_junctions_df, volume_df, pipe_massflows], ignore_index=True)
    combined_pipe_massflows.iloc[3:] = combined_pipe_massflows.iloc[3:].where(abs(combined_pipe_massflows.iloc[3:]) >= 0.1, np.nan)
    combined_pipe_massflows.iloc[3:] = 1 / combined_pipe_massflows.iloc[3:]
    combined_pipe_massflows.iloc[3:] *= rho_water
    volume_values = combined_pipe_massflows.iloc[2]
    combined_pipe_massflows.iloc[3:] = combined_pipe_massflows.iloc[3:].multiply(volume_values, axis=1)

    combined_pipe_massflows = combined_pipe_massflows.drop(index=2)
    combined_pipe_massflows.reset_index(drop=True, inplace=True)
    
    combined_pipe_massflows.iloc[0] = combined_pipe_massflows.iloc[0].astype(int)  
    combined_pipe_massflows.iloc[1] = combined_pipe_massflows.iloc[1].astype(int)  

    shortest_paths_file = os.path.join(directory, 'shortest_paths.txt')
    
    with open(shortest_paths_file, 'r') as file:
        for line in file:
            path_key, path_str = line.strip().split(': ')
            path = eval(path_str)
            shortest_paths[path_key] = path
            
            path_tuples = [[path[i], path[i + 1]] for i in range(len(path) - 1)]

            path_dataframes = []
            
            ### finds path touples in the pipe indexes and filters out all pipes that lay along the path 
            for start_junction, end_junction in path_tuples:
                start_junction = int(start_junction)
                end_junction = int(end_junction)

                mask = (combined_pipe_massflows.iloc[0, :] == start_junction) & (combined_pipe_massflows.iloc[1, :] == end_junction)

                filtered_df = combined_pipe_massflows.loc[:, mask].copy()  

            #### checks if the revers touble is found. becuase of bidirectionality the start/end junction is reversed.
                if filtered_df.empty:
                    inverse_mask = (combined_pipe_massflows.iloc[0, :] == end_junction) & (combined_pipe_massflows.iloc[1, :] == start_junction)
                    filtered_df = combined_pipe_massflows.loc[:, inverse_mask].copy()  
                    if not filtered_df.empty:
                        filtered_df.iloc[2:] *= -1  
                if not filtered_df.empty:
                    path_dataframes.append(filtered_df)


            if path_dataframes:  
                final_path_df = pd.concat(path_dataframes, axis=1)  #
                path_name = f"{path_key}_{key}"  
                final_path_dfs[path_name] = final_path_df  




for path_name, final_path_df in final_path_dfs.items():

    row_sums = final_path_df.iloc[2:].sum(axis=1)  
    has_negative = (final_path_df.iloc[2:] < 0).any(axis=1)  #

    final_path_df['Row_Sum'] = np.nan  
    final_path_df.loc[2:, 'Row_Sum'] = np.where(has_negative, np.nan, row_sums.values)  


plots_directory = os.path.join(repo_dir, 'plots', 'delay_times')
os.makedirs(plots_directory, exist_ok=True)  


line_styles = ['-', '--', '-.', ':']  # List of different line styles

for path_key in shortest_paths.keys():
    plt.figure(figsize=(18, 6)) 
    for i, key in enumerate(load_directories.keys()):
        df_key_name = f"{path_key}_{key}"
        
        if df_key_name in final_path_dfs:
            final_path_df = final_path_dfs[df_key_name]
            time_steps = final_path_df.index[2:]  # Ensure to capture the correct index
            time_steps_range = np.arange(len(final_path_df['Row_Sum'].iloc[2:]))  # Create a range for x-axis

            if key == 'original':
                plt.plot(time_steps_range, final_path_df['Row_Sum'].iloc[2:]/60, label=f'Original Network', linestyle=line_styles[i % len(line_styles)],linewidth=1.5)
            else:
                plt.plot(time_steps_range, final_path_df['Row_Sum'].iloc[2:]/60, label=f'{key} aggregation depth', linestyle=line_styles[i % len(line_styles)],linewidth=1.5)
    
    plt.xlabel("t", fontsize=14)  # Adjust axis labels as needed
    plt.ylabel(f"Total Delay-Time (min)", fontsize=14)
    time_steps_range = np.arange(len( time_steps))
    x_ticks = list(range(0, len(time_steps_range), 20))

    if x_ticks[-1] != len(time_steps_range) - 1:
        x_ticks.append(len(time_steps_range) - 1)
    
    # Generate time labels (HH:MM)
    x_labels = []
    for i in x_ticks:
        hours = (i * 15) // 60
        minutes = (i * 15) % 60
        label = f"{hours:02d}:{minutes:02d}"
        x_labels.append(label)
    
    # Set first and last labels with date
    if season == 'winter':
        x_labels[0] = '14.12.22\n00:00'
        x_labels[-1] = '14.12.22\n23:45'
    elif season == 'summer':
        x_labels[0] = '05.08.22\n00:00'
        x_labels[-1] = '05.08.22\n23:45'
    
    # Apply ticks and labels
    plt.xticks(ticks=x_ticks, labels=x_labels)
    
    # Adjust label position for start and end
    for label in plt.gca().get_xticklabels():
        if '00:00' in label.get_text() or '23:45' in label.get_text():
            label.set_y(label.get_position()[1] - 0.02)
    
    # Hide the 0 and 0.0 y-tick labels
    ax = plt.gca()
    for label in ax.get_yticklabels():
        if label.get_text() == '0' or label.get_text() == '0.0':
            label.set_visible(False)
    
    # Adjust axis line thickness
    ax.spines['bottom'].set_linewidth(1.2)
    ax.spines['left'].set_linewidth(1.2)
    ax.spines['right'].set_linewidth(1.2)
    ax.spines['top'].set_linewidth(1.2)
    
    # Major and minor ticks
    plt.tick_params(axis='both', which='major', length=7, width=1)
    plt.tick_params(axis='both', which='minor', length=3, width=1)
    
    # Set minor ticks on both top and bottom axes
    plt.minorticks_on()
    
    # Adjust the tick direction
    plt.tick_params(axis='x', which='both', direction='in', top=True, bottom=True, length=5)
    
    # Set the x and y limits
    plt.xlim(time_steps_range[0], time_steps_range[-1])


    #plt.legend(fontsize=14)  # Show legend

    # Save the plot using the path_key only
    plot_filename = os.path.join(plots_directory, f"{path_key}_{season}_calib.png")  # Save using path_key only
    plt.savefig(plot_filename)
    plt.close()  # Close the figure to free memory
    
    print(f"Saved plot for {path_key} at {plot_filename}")