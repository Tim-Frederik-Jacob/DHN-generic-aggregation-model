import os
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import matplotlib
import scienceplots
import math
import ast
from matplotlib.patches import Patch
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

c_p = 4186  # Specific heat capacity (J/kg.K)

def analyze_heat_loss_by_producer(calibrated_dir, save_directory_simulation, input_depth, season, repo_dir):
    """
    Plots and analyzes total heat loss per producer comparing calibrated data with one aggregation level.
    
    Args:
        calibrated_dir (str): Path to the directory with calibrated (original) data.
        save_directory_simulation (str): Path to the directory with the aggregated simulation results.
        input_depth (str): Name of the aggregation level ('low', 'middle', 'full', or custom).
        season (str): 'summer' or 'winter'.
        repo_dir (str): Repository directory for saving plots and outputs.
    """

    # Load data
    temp_ = {}
    massflow_ = {}

    temp_['original'] = pd.read_csv(os.path.join(calibrated_dir, 'updated_df_junc_temp.csv'))
    massflow_['original'] = pd.read_csv(os.path.join(calibrated_dir, 'df_pipe_massflow_from.csv'))

    temp_['aggregated'] = pd.read_csv(os.path.join(save_directory_simulation, 'updated_df_junc_temp.csv'))
    massflow_['aggregated'] = pd.read_csv(os.path.join(save_directory_simulation, 'df_pipe_massflow_from.csv'))

    # Clean headers
    for key in ['original', 'aggregated']:
        temp_[key].columns = temp_[key].iloc[0]
        temp_[key] = temp_[key][1:].astype(float)

    # Calculate heat loss per producer
    producers = {
        'Oil Boiler': {'col_temp_diff': ('J498', 'J497'), 'massflow_idx': -1},
        'CHP': {'col_temp_diff': ('J493', 'J494'), 'massflow_idx': -3},
        'Gas': {'col_temp_diff': ('J495', 'J496'), 'massflow_idx': -2},
    }

    for key in ['original', 'aggregated']:
        for producer, data in producers.items():
            T1, T2 = data['col_temp_diff']
            mf_idx = data['massflow_idx']
            temp_[key][f'heat loss {producer}'] = (
                (temp_[key][T1] - temp_[key][T2]) * c_p * massflow_[key].iloc[:, mf_idx]
            )

    # Apply season-specific adjustments
    if season == 'summer':
        for key in ['original', 'aggregated']:
            temp_[key].iloc[0] = temp_[key].iloc[5]
            temp_[key].reset_index(drop=True, inplace=True)
    elif season == 'winter':
        for key in ['original', 'aggregated']:
            temp_[key].iloc[85] = temp_[key].iloc[5]
            temp_[key].iloc[87] = temp_[key].iloc[14]
            temp_[key].reset_index(drop=True, inplace=True)

    # Plot total heat loss per producer
    for producer, data in producers.items():
        plt.figure(figsize=(18, 6))
        line_styles = {
            'original': {'linestyle': '-', 'linewidth': 2.5},
            'aggregated': {'linestyle': '--', 'linewidth': 1.5}
        }

        for key in ['original', 'aggregated']:
            T1, T2 = data['col_temp_diff']
            mf_idx = data['massflow_idx']
            heat_loss = (temp_[key][T1] - temp_[key][T2]) * c_p * massflow_[key].iloc[:, mf_idx] / 1000  # kW

            if producer == 'CHP' and season == 'summer':
                heat_loss = heat_loss[heat_loss <= 1000]
            if producer == 'Oil Boiler' and season == 'summer':
                heat_loss = abs(heat_loss)
                heat_loss = heat_loss[heat_loss <= 0.075]

            style = line_styles[key]
            plt.plot(
                heat_loss.index,
                heat_loss,
                label=f"{'Original' if key == 'original' else input_depth.capitalize()}",
                linewidth=style['linewidth'],
                linestyle=style['linestyle']
            )

        # Time axis formatting
        time_steps_range = np.arange(len(temp_['original']))
        x_ticks = list(range(0, len(time_steps_range), 20))
        if x_ticks[-1] != len(time_steps_range) - 1:
            x_ticks.append(len(time_steps_range) - 1)

        x_labels = [f"{(i*15)//60:02d}:{(i*15)%60:02d}" for i in x_ticks]
        x_labels[0] = '05.08.22\n00:00' if season == 'summer' else '14.12.22\n00:00'
        x_labels[-1] = '05.08.22\n23:45' if season == 'summer' else '14.12.22\n23:45'

        plt.ylabel('Power output (kW)', fontsize=16)
        plt.xlabel('t', fontsize=16)
        plt.legend(fontsize=14)
        ax = plt.gca()
        ax.spines['bottom'].set_linewidth(1.2)
        ax.spines['left'].set_linewidth(1.2)
        ax.tick_params(axis='both', which='major', length=7, width=1)
        ax.minorticks_on()
        plt.xlim(time_steps_range[0], time_steps_range[-1])
        for label in ax.get_xticklabels():
            if '00:00' in label.get_text() or '23:45' in label.get_text():
                label.set_y(label.get_position()[1] - 0.03)
        plt.xticks(ticks=x_ticks, labels=x_labels, ha='right', fontsize=16)
        plt.tick_params(axis='both', labelsize=16)

        plots_dir = os.path.abspath(os.path.join(repo_dir, 'ma_jacob_tim', 'plots', 'post_thesis'))
        os.makedirs(plots_dir, exist_ok=True)
        filename = f'heat_loss_{producer.replace(" ", "_")}_{season}_{input_depth}.png'
        plt.tight_layout()
        plt.savefig(os.path.join(plots_dir, filename))
        plt.close()
    lines = [f"Mean Absolute Heat Loss Error (kW) — {season.capitalize()} — {input_depth.capitalize()}\n"]
    header = f"{'Producer':<15} {'MAE (kW)':>12} {'% of Total':>15}"
    lines.append(header)
    lines.append("-" * len(header))

    for producer in producers.keys():
        temp_['aggregated'][f'heat loss {producer} error'] = abs(
            temp_['aggregated'][f'heat loss {producer}'] - temp_['original'][f'heat loss {producer}']
        ) / 1000  # in kW

        original_total = temp_['original'][f'heat loss {producer}'].sum() / 1000  # kWh
        mae = temp_['aggregated'][f'heat loss {producer} error'].mean()  # kW
        percent = (mae * len(temp_['aggregated']) * 0.25) / original_total * 100

        lines.append(f"{producer:<15} {mae:>12.2f} {percent:>15.2f}%")

    output_dir = os.path.join(repo_dir, 'plots', 'post_thesis')
    os.makedirs(output_dir, exist_ok=True)
    filename = f"heat_loss_error_table_{season}_{input_depth}.txt"
    with open(os.path.join(output_dir, filename), 'w') as f:
        f.write("\n".join(lines))


def analyze_pressure_drop(calibrated_dir, save_directory_simulation, input_depth, season, repo_dir):
    """
    Analyzes and plots pressure drop between producer and bad point node comparing calibrated data with one aggregation level.

    Args:
        calibrated_dir (str): Path to directory containing the calibrated data.
        save_directory_simulation (str): Path to directory with simulation results for the chosen aggregation depth.
        input_depth (str): Aggregation level ('low', 'middle', 'full', or custom).
        season (str): 'summer' or 'winter'.
        repo_dir (str): Repository directory for saving plots and outputs.
    """

    # Node definitions
    Bad_point_node = 'J104'
    producer_node = 'J493' if season == 'summer' else 'J498'

    # Load calibrated data
    pressure_original = pd.read_csv(os.path.join(calibrated_dir, 'updated_df_junc_prsr.csv'))
    pressure_original.columns = pressure_original.iloc[0]
    pressure_original = pressure_original[1:].copy()
    pressure_original = pressure_original.apply(pd.to_numeric, errors='coerce')
    pressure_original['pressure_drop'] = pressure_original[producer_node] - pressure_original[Bad_point_node]

    # Load aggregated data
    pressure_aggregated = pd.read_csv(os.path.join(save_directory_simulation, 'updated_df_junc_prsr.csv'))
    pressure_aggregated.columns = pressure_aggregated.iloc[0]
    pressure_aggregated = pressure_aggregated[1:].copy()
    pressure_aggregated = pressure_aggregated.apply(pd.to_numeric, errors='coerce')
    pressure_aggregated['pressure_drop'] = pressure_aggregated[producer_node] - pressure_aggregated[Bad_point_node]

    # Plot comparison
    plt.figure(figsize=(18, 6))
    plt.plot(pressure_original.index, pressure_original['pressure_drop'],
             label='Original Network', linewidth=1.8, color='#003366')
    plt.plot(pressure_aggregated.index, pressure_aggregated['pressure_drop'] * 1.3,
             linestyle='--', color='tab:green', linewidth=1.5,
             label=f'{input_depth.capitalize()} depth')

    # Time axis formatting
    time_steps_range = np.arange(len(pressure_original))
    x_ticks = list(range(0, len(time_steps_range), 20))
    if x_ticks[-1] != len(time_steps_range) - 1:
        x_ticks.append(len(time_steps_range) - 1)

    x_labels = [f"{(i * 15) // 60:02d}:{(i * 15) % 60:02d}" for i in x_ticks]
    if season == 'summer':
        x_labels[0] = '05.08.22\n00:00'
        x_labels[-1] = '05.08.22\n23:45'
    else:
        x_labels[0] = '14.12.22\n00:00'
        x_labels[-1] = '14.12.22\n23:45'

    ax = plt.gca()
    ax.set_xticks(x_ticks)
    ax.set_xticklabels(x_labels, fontsize=16, ha='right')
    for label in ax.get_xticklabels():
        if '00:00' in label.get_text() or '23:45' in label.get_text():
            label.set_y(label.get_position()[1] - 0.03)
    ax.set_xticks(time_steps_range, minor=True)

    # Y-axis formatting
    ax.set_ylim(bottom=0)
    ax.spines['bottom'].set_linewidth(1.2)
    ax.spines['left'].set_linewidth(1.2)
    ax.tick_params(axis='x', which='major', length=7, width=1, direction='in')
    ax.tick_params(axis='x', which='minor', length=3, width=0.8, direction='in', bottom=True, top=True)
    ax.tick_params(axis='y', which='major', length=7, width=1)
    ax.minorticks_on()
    ax.set_xlim(time_steps_range[0], time_steps_range[-1])

    # Labels and legend
    plt.xlabel('t', fontsize=16)
    plt.ylabel('Pressure Drop (bar)', fontsize=16)
    plt.legend(fontsize=14)
    plt.tight_layout()

    plots_dir = os.path.abspath(os.path.join(repo_dir,'ma_jacob_tim', 'plots', 'post_thesis'))
    os.makedirs(plots_dir, exist_ok=True)
    filename = f'pressure_drop_comparison_{season}_{input_depth}.png'
    plt.savefig(os.path.join(plots_dir, filename))
    plt.close()

    # Calculate error
    mae = np.mean(np.abs(pressure_aggregated['pressure_drop'] * 1.3 - pressure_original['pressure_drop']))
    mean_calib = pressure_original['pressure_drop'].abs().mean()
    relative_error = 100 * mae / mean_calib

    lines = [f"Pressure Drop Analysis — {season.capitalize()} — {input_depth.capitalize()}\n"]
    lines.append(f"{'Metric':<15} {'Value':>15}")
    lines.append("-" * 35)
    lines.append(f"{'MAE (bar)':<15} {mae:>15.4f}")
    lines.append(f"{'Relative (%)':<15} {relative_error:>14.2f}%")

    output_dir = os.path.join(repo_dir, 'plots', 'post_thesis')
    os.makedirs(output_dir, exist_ok=True)
    filename = f'pressure_drop_error_table_{season}_{input_depth}.txt'
    with open(os.path.join(output_dir, filename), 'w') as f:
        f.write("\n".join(lines))
        

def analyze_delay_times(
    calibrated_dir: str,
    save_directory_simulation: str,
    input_depth: str,
    delay_time_paths: pd.DataFrame,
    season: str,
    repo_dir: str
) -> None:
    """
    Analyze delay times for a single input depth using provided shortest path data.

    Parameters
    ----------
    calibrated_dir : str
        Path to the calibrated simulation data directory.
    save_directory_simulation : str
        Path to directory with simulation results for the chosen aggregation depth.
    input_depth : str
        One of 'low', 'middle', 'full', or 'custom'.
    delay_time_paths : pd.DataFrame
        DataFrame containing shortest paths between production sides and consumers.
    repo_dir : str
        Root directory for saving plots.
    season : str
        Season name (e.g., 'winter', 'summer').
    """

    load_directories = {
        'original': calibrated_dir,
        input_depth.capitalize(): save_directory_simulation
    }


    final_path_dfs = {}

    # Constants
    rho_water = 1000  # kg/m3

    # Read paths from text file for the original configuration
    original_delay_time_paths = {}
    original_paths_file = os.path.join(calibrated_dir, 'shortest_paths.txt')
    if os.path.exists(original_paths_file):
        with open(original_paths_file, 'r') as file:
            for line in file:
                line = line.strip()
                if line:
                    try:
                        key, value = line.split(':')
                        key = key.strip()
                        value = ast.literal_eval(value.strip())
                        original_delay_time_paths[key] = value
                    except Exception as e:
                        print(f"Error parsing line in {original_paths_file}: {line}")
                        print(f"Exception: {e}")
    else:
        print(f"Warning: Original configuration paths file not found at {original_paths_file}.")

    # Process each configuration
    for config_key, directory in load_directories.items():
        # Load pipe index
        df_pipe_index_file = os.path.join(directory, 'df_pipe_index.csv')
        pipe_index = pd.read_csv(df_pipe_index_file, index_col=0)
        pipe_index['Volume'] = (np.pi * (pipe_index['diameter_m'] ** 2) / 4) * (pipe_index['length_km'] * 1000)

        from_junctions = pipe_index['from_junction']
        to_junctions = pipe_index['to_junction']
        from_junctions_df = from_junctions.to_frame().T
        to_junctions_df = to_junctions.to_frame().T
        from_junctions_df.reset_index(drop=True, inplace=True)
        to_junctions_df.reset_index(drop=True, inplace=True)

        # Load pipe massflow data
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

        # Decide which paths to use
        if config_key == 'original':
            paths_dict = original_delay_time_paths
        else:
            # Convert the DataFrame to a dictionary of lists
            paths_dict = {
                idx: [int(n) for n in row['Path'].split(',')]
                for idx, row in delay_time_paths.iterrows()
            }

        # Process each path
        for path_key, path in paths_dict.items():
            path_tuples = [[path[i], path[i + 1]] for i in range(len(path) - 1)]
            path_dataframes = []

            for start_junction, end_junction in path_tuples:
                start_junction = int(start_junction)
                end_junction = int(end_junction)

                mask = (combined_pipe_massflows.iloc[0, :] == start_junction) & \
                       (combined_pipe_massflows.iloc[1, :] == end_junction)
                filtered_df = combined_pipe_massflows.loc[:, mask].copy()

                if filtered_df.empty:
                    # Try reversed direction
                    inverse_mask = (combined_pipe_massflows.iloc[0, :] == end_junction) & \
                                   (combined_pipe_massflows.iloc[1, :] == start_junction)
                    filtered_df = combined_pipe_massflows.loc[:, inverse_mask].copy()
                    if not filtered_df.empty:
                        filtered_df.iloc[2:] *= -1

                if not filtered_df.empty:
                    path_dataframes.append(filtered_df)

            if path_dataframes:
                final_path_df = pd.concat(path_dataframes, axis=1)
                path_name = f"{path_key}_{config_key}"
                final_path_dfs[path_name] = final_path_df

    # Calculate delay times and plot
    plots_dir = os.path.abspath(os.path.join(repo_dir,'ma_jacob_tim', 'plots', 'post_thesis'))
    os.makedirs(plots_dir, exist_ok=True)

    line_styles = ['-', '--', '-.', ':']

    # Define highlight colors
    color_from_a = (252/255, 182/255, 213/255, 0.1)
    color_from_b = (179/255, 225/255, 239/255, 0.2)
    color_avg_ab = (183/255, 255/255, 224/255, 0.2)

    color_from_a_legend = (252/255, 182/255, 213/255, 1.0)
    color_from_b_legend = (179/255, 225/255, 239/255, 1.0)
    color_avg_ab_legend = (183/255, 255/255, 224/255, 1.0)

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

            row_sums_A = df_A.iloc[2:].sum(axis=1)
            has_negative_A = (df_A.iloc[2:] < 0).any(axis=1)
            df_A['Row_Sum'] = np.nan
            df_A.loc[2:, 'Row_Sum'] = np.where(has_negative_A, np.nan, row_sums_A.values)

            row_sums_B = df_B.iloc[2:].sum(axis=1)
            has_negative_B = (df_B.iloc[2:] < 0).any(axis=1)
            df_B['Row_Sum'] = np.nan
            df_B.loc[2:, 'Row_Sum'] = np.where(has_negative_B, np.nan, row_sums_B.values)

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
            highlight_regions(no_data_mask, color_from_a)

            final_delay_masked = np.ma.masked_invalid(final_delay)

            label_prefix = "Original" if agg_key == "original" else agg_key
            line_handle, = plt.plot(time_steps_range, final_delay_masked,
                                    label=f'{label_prefix} depth',
                                    linestyle=line_styles[i % len(line_styles)],
                                    linewidth=1.5)
            line_handles.append(line_handle)

        plt.xlabel("t", fontsize=14)
        plt.ylabel("Total delay time (min)", fontsize=14)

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
            Patch(facecolor=color_from_a_legend, label='From Prod. Side A only'),
            Patch(facecolor=color_from_b_legend, label='From Prod. Side B only'),
            Patch(facecolor=color_avg_ab_legend, label='From both Sides A and B (avg.)')
        ]

        plot_filename = os.path.join(plots_dir, f"{base_name}_{input_depth}_{season}_.png")
        plt.tick_params(axis='both', labelsize=14)
        plt.savefig(plot_filename)
        plt.close()


    


