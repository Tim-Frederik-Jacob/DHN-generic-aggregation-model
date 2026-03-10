import numpy as np
import matplotlib
import pandas as pd
import sys
import os
import json
import matplotlib.pyplot as plt
import networkx as nx
import math
import scienceplots
from matplotlib.patches import Patch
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

season = 'winter'
load_directory_calibrated = directories[f'preprocessed_simulation_data_full_day_{season}']
load_directory_low = directories[f'aggregated_Network_low_depth_simulation_results_{season}']
load_directory_middle = directories[f'aggregated_Network_middle_depth_simulation_results_{season}']
load_directory_full = directories[f'aggregated_Network_full_depth_simulation_results_{season}']

load_directories = {
    'original': load_directory_calibrated,
    'Low': load_directory_low,
    'Middle': load_directory_middle,
    'Full': load_directory_full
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

from matplotlib.patches import Patch

color_from_a   = (252/255, 182/255, 213/255, 0.1)  # soft pink
color_from_b   = (179/255, 225/255, 239/255, 0.2)  # soft light blue
color_avg_ab   = (183/255, 255/255, 224/255, 0.2)  # soft pale green

# Full opacity colors for the legend
color_from_a_legend   = (252/255, 182/255, 213/255, 1.0)  # soft pink, fully opaque
color_from_b_legend   = (179/255, 225/255, 239/255, 1.0)  # soft light blue, fully opaque
color_avg_ab_legend   = (183/255, 255/255, 224/255, 1.0)  # soft pale green, fully opaque

for path_name, final_path_df in final_path_dfs.items():
    row_sums = final_path_df.iloc[2:].sum(axis=1)
    has_negative = (final_path_df.iloc[2:] < 0).any(axis=1)
    final_path_df['Row_Sum'] = np.nan
    final_path_df.loc[2:, 'Row_Sum'] = np.where(has_negative, np.nan, row_sums.values)

plots_directory = os.path.join(repo_dir, 'plots', 'delay_times')
os.makedirs(plots_directory, exist_ok=True)

line_styles = ['-', '--', '-.', ':']


for path_key_base in ['A_C1', 'B_C1', 'A_C2', 'B_C2', 'A_C3', 'B_C3']:
    if not path_key_base.startswith('A_'):
        continue

    base_name = path_key_base[2:]
    paired_path_A = f"A_{base_name}"
    paired_path_B = f"B_{base_name}"

    plt.figure(figsize=(18, 6))
    line_handles = []

    for i, agg_key in enumerate(load_directories.keys()):
        df_key_A = f"{paired_path_A}_{agg_key}"
        df_key_B = f"{paired_path_B}_{agg_key}"

        if df_key_A not in final_path_dfs or df_key_B not in final_path_dfs:
            continue

        df_A = final_path_dfs[df_key_A]
        df_B = final_path_dfs[df_key_B]

        delay_A = df_A['Row_Sum'].iloc[2:] / 60
        delay_B = df_B['Row_Sum'].iloc[2:] / 60

        mask_A = delay_A.notna()
        mask_B = delay_B.notna()
        both = mask_A & mask_B
        only_A = mask_A & ~mask_B
        only_B = mask_B & ~mask_A
        no_data_mask = ~(mask_A | mask_B)

        final_delay = delay_A.combine_first(delay_B)
        final_delay[both] = (delay_A[both] + delay_B[both]) / 2
        final_delay = final_delay.interpolate(limit_direction='both')
        
        time_steps_range = np.arange(len(final_delay))
        ax = plt.gca()

        def highlight_regions(mask, color_rgba):
            active = False
            start_idx = 0
            for idx, val in enumerate(mask):
                if val and not active:
                    start_idx = idx
                    active = True
                elif not val and active:
                    ax.axvspan(start_idx, idx, facecolor=color_rgba, edgecolor='none')
                    active = False
            if active:
                ax.axvspan(start_idx, len(mask), facecolor=color_rgba, edgecolor='none')

        highlight_regions(only_A, color_from_a)
        highlight_regions(only_B, color_from_b)
        highlight_regions(both, color_avg_ab)
        highlight_regions(no_data_mask, color_from_a)  # Highlight missing data in soft pink

        # Use masked array to connect lines over NaNs
        final_delay_masked = np.ma.masked_invalid(final_delay)

        label_mapping = {
         'original': 'Originales Netz',
         'Low': 'Niedrige Tiefe',
         'Middle': 'Mittlere Tiefe',
         'Full': 'Max. Tiefe'
            }
        label_prefix = label_mapping.get(agg_key, agg_key)
        line_handle, = plt.plot(time_steps_range, final_delay_masked,
                                label=f'{label_prefix}',
                                linestyle=line_styles[i % len(line_styles)],
                                linewidth=1.5)
        line_handles.append(line_handle)

    plt.xlabel("t", fontsize=14)
    plt.ylabel("Gesamte Verweilzeit (min)", fontsize=14)

    x_ticks = list(range(0, len(time_steps_range), 20))
    if x_ticks[-1] != len(time_steps_range) - 1:
        x_ticks.append(len(time_steps_range) - 1)

    x_labels = []
    for i in x_ticks:
        hours = (i * 15) // 60
        minutes = (i * 15) % 60
        x_labels.append(f"{hours:02d}:{minutes:02d}")
    if season == 'winter':
        x_labels[0] = '14.12.22\n00:00'
        x_labels[-1] = '14.12.22\n23:45'
    elif season == 'summer':
        x_labels[0] = '05.08.22\n00:00'
        x_labels[-1] = '05.08.22\n23:45'
    plt.xticks(ticks=x_ticks, labels=x_labels)

    for label in plt.gca().get_xticklabels():
        if '00:00' in label.get_text() or '23:45' in label.get_text():
            label.set_y(label.get_position()[1] - 0.02)

    for label in plt.gca().get_yticklabels():
        if label.get_text() == '0' or label.get_text() == '0.0':
            label.set_visible(False)

    ax.spines['bottom'].set_linewidth(1.2)
    ax.spines['left'].set_linewidth(1.2)
    ax.spines['right'].set_linewidth(1.2)
    ax.spines['top'].set_linewidth(1.2)
    plt.tick_params(axis='both', which='major', length=7, width=1)
    plt.tick_params(axis='both', which='minor', length=3, width=1)
    plt.minorticks_on()
    plt.tick_params(axis='x', which='both', direction='in', top=True, bottom=True, length=5)
    plt.xlim(time_steps_range[0], time_steps_range[-1])

    source_patches = [
        Patch(facecolor=color_from_a_legend, label='Nur von Produktionsstandort A '),
        Patch(facecolor=color_from_b_legend, label='Nur von Produktionsstandort B'),
        Patch(facecolor=color_avg_ab_legend, label='Von beiden Standorten (gemittelt)')
    ]

    plot_filename = os.path.join(plots_directory, f"{base_name}_{season}_highlighted_sources_combined.png")
    for label in ax.get_xticklabels():
        if '00:00' in label.get_text() or '23:45' in label.get_text():
                label.set_y(label.get_position()[1] - 0.03)  
    plt.tick_params(axis='both', labelsize=14) 
    plt.savefig(plot_filename)
    plt.close()
    print(f"Saved combined-highlight plot for {base_name} at {plot_filename}")

    # Save legend separately
    # Combine all legend handles
    all_handles = line_handles + source_patches
    num_items = len(all_handles)

# Calculate number of columns for 2 rows
    ncol = math.ceil(num_items / 2)
    plt.figure(figsize=(14, 2))
    all_handles = line_handles + source_patches
    plt.legend(handles=all_handles,
               fontsize=13,
               loc='center',
               ncol=2,
               frameon=True,
               facecolor='white',
               edgecolor='black',
               columnspacing=1.0,
               handlelength=2.5)
    plt.axis('off')
    for label in ax.get_xticklabels():
        if '00:00' in label.get_text() or '23:45' in label.get_text():
                label.set_y(label.get_position()[1] - 0.03)  

    legend_plot_filename = os.path.join(plots_directory, f"legend_only.png")
    plt.savefig(legend_plot_filename, bbox_inches='tight')
    plt.close()
    print(f"Saved the legend plot at {legend_plot_filename}")
