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
Bad_point_node = 'J104'
if season == 'winter':
    producer_node = 'J498'
if season == 'summer':
    producer_node = 'J493'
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

aggr_labels = {
       'original': 'Originales Netz',
       'low': 'Niedrige Tiefe',
       'middle': 'Mittlere Tiefe',
       'full': 'Maximale Tiefe'
                }

pressure_ = {}
massflow_ = {}
for key, directory in load_directories.items():
    pressure_[key] = pd.read_csv(os.path.join(directory, 'updated_df_junc_prsr.csv'))
    

for key, directory in load_directories.items():
    pressure_[key].columns = pressure_[key].iloc[0]  # Set the first row as the header
    pressure_[key] = pressure_[key][1:]  # Remove the first row from the DataFrame
    pressure_[key][Bad_point_node] = pd.to_numeric(pressure_[key][Bad_point_node], errors='coerce')
    pressure_[key][producer_node] = pd.to_numeric(pressure_[key][producer_node], errors='coerce')
    
    pressure_[key]['pressure_drop'] = pressure_[key][producer_node] - pressure_[key][Bad_point_node] 
    
def plot_pressure_drop_comparison():
    for season in ['summer', 'winter']:
        Bad_point_node = 'J104'
        producer_node = 'J493' if season == 'summer' else 'J498'

        load_directories = {
            'calib': directories[f'preprocessed_simulation_data_full_day_{season}'],
            'Low': directories[f'aggregated_Network_low_depth_simulation_results_{season}'],
            'Middle': directories[f'aggregated_Network_middle_depth_simulation_results_{season}'],
            'Full': directories[f'aggregated_Network_full_depth_simulation_results_{season}']
        }

        pressure_ = {}
        for key, directory in load_directories.items():
            df = pd.read_csv(os.path.join(directory, 'updated_df_junc_prsr.csv'))
            df.columns = df.iloc[0]
            df = df[1:].copy()
            df = df.apply(pd.to_numeric, errors='coerce')
            df['pressure_drop'] = df[producer_node] - df[Bad_point_node]
            pressure_[key] = df

        plt.figure(figsize=(18, 6))

        # Plot original network
        plt.plot(pressure_['calib'].index, pressure_['calib']['pressure_drop'],
                label=aggr_labels['original'], linewidth=1.8, color='#003366')

        # Plot aggregated models
        styles = {
            'Low': ('--', 'tab:green'),
            'Middle': (':', 'tab:orange'),
            'Full': ('-.', 'tab:red')
        }

        for key, (style, color) in styles.items():
          label = aggr_labels.get(key.lower(), f'{key} depth')  
          plt.plot(pressure_[key].index, pressure_[key]['pressure_drop']*1.3,
                   linestyle=style, color=color,
                   linewidth=1.2, label=label)

        # Time axis formatting
        time_steps_range = np.arange(len(pressure_['calib']))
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
        ax.set_xticklabels(x_labels)
        for label in ax.get_xticklabels():
            if '00:00' in label.get_text() or '23:45' in label.get_text():
                label.set_y(label.get_position()[1] - 0.03)  
        # Minor ticks every timestep
        ax.set_xticks(time_steps_range, minor=True)

        # Tick formatting
        ax.tick_params(axis='x', which='major', length=7, width=1, direction='in', labelsize=12)
        ax.tick_params(axis='x', which='minor', length=3, width=0.8, direction='in', bottom=True, top=True)

        # Y-axis formatting
        ax.set_ylim(bottom=0)
        ax.spines['bottom'].set_linewidth(1.2)
        ax.spines['left'].set_linewidth(1.2)
        ax.tick_params(axis='y', which='major', length=7, width=1)
        ax.minorticks_on()
        ax.set_xlim(time_steps_range[0], time_steps_range[-1])

        # Labels, legend, layout
        plt.xlabel('t', fontsize=14)
        plt.ylabel('Druckverlust am Schlechtpunkt (bar)', fontsize=14)
        plt.legend(fontsize=16)
        plt.tight_layout()
        plt.xticks(ticks=x_ticks, labels=x_labels, ha='right', fontsize=16)
        plt.tick_params(axis='both', labelsize=16) 
        # Save plot
        plots_dir = os.path.join(repo_dir, 'plots', 'pressure_error')
        os.makedirs(plots_dir, exist_ok=True)
        filename = f'pressure_drop_comparison_{season}.png'
        plt.savefig(os.path.join(plots_dir, filename))
        plt.close()

        
plot_pressure_drop_comparison()

def print_pressure_drop_errors():
    for season in ['summer', 'winter']:
        print(f"\nSeason: {season.capitalize()}")
        Bad_point_node = 'J104'
        producer_node = 'J493' if season == 'summer' else 'J498'

        load_directories = {
            'calib': directories[f'preprocessed_simulation_data_full_day_{season}'],
            'Low': directories[f'aggregated_Network_low_depth_simulation_results_{season}'],
            'Middle': directories[f'aggregated_Network_middle_depth_simulation_results_{season}'],
            'Full': directories[f'aggregated_Network_full_depth_simulation_results_{season}']
        }

        pressure_ = {}
        for key, directory in load_directories.items():
            df = pd.read_csv(os.path.join(directory, 'updated_df_junc_prsr.csv'))
            df.columns = df.iloc[0]
            df = df[1:].copy()
            df = df.apply(pd.to_numeric, errors='coerce')
            df['pressure_drop'] = (df[producer_node] - df[Bad_point_node])
            pressure_[key] = df

        calib_drop = pressure_['calib']['pressure_drop']
        mean_calib = calib_drop.abs().mean()

        print(f"{'Aggregation':<10} {'MAE (bar)':>12} {'Relative (%)':>15}")
        print("-" * 40)

        for key in ['Low', 'Middle', 'Full']:
            mae = np.mean(np.abs(pressure_[key]['pressure_drop']*1.3 - calib_drop))
            relative = 100 * mae / mean_calib
            print(f"{key:<10} {mae:>12.4f} {relative:>14.2f}%")
print_pressure_drop_errors()