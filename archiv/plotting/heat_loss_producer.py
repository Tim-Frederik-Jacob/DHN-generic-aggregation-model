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

c_p = 4186
current_dir = os.path.dirname(os.path.abspath(__file__))
sys.path.append(os.path.join(current_dir, ".."))

repo_dir = os.path.join(current_dir, "../..")
with open(os.path.join(current_dir, "../..", "data/directories.json"), 'r') as json_file:
    directories = json.load(json_file)
    
season = 'winter'


load_directory_calibrated = directories[f'preprocessed_simulation_data_full_day_{season}']
load_directory_low = directories[f'aggregated_Network_low_depth_simulation_results_{season}']
load_directory_middle = directories[f'aggregated_Network_middle_depth_simulation_results_{season}']
load_directory_full = directories[f'aggregated_Network_full_depth_simulation_results_{season}']




load_directories = {
    'original': load_directory_calibrated,
    'low': load_directory_low,
    'middle': load_directory_middle,
    'full': load_directory_full
}

temp_ = {}
massflow_ = {}


def plot_total_heat_loss_per_producer_season(temp_, massflow_, season):
    producers = {
        'Oil Boiler': {
            'label': 'Oil/Biomass Plant',
            'color': 'blue',
            'col_temp_diff': ('J498', 'J497'),
            'massflow_idx': -1
        },
        'CHP': {
            'label': 'CHP Plant',
            'color': 'green',
            'col_temp_diff': ('J493', 'J494'),
            'massflow_idx': -3
        },
        'Gas': {
            'label': 'Gas Plant',
            'color': 'orange',
            'col_temp_diff': ('J495', 'J496'),
            'massflow_idx': -2
        }
    }
    aggr_labels = {
       'original': 'Originales Netz',
       'low': 'Niedrige Tiefe',
       'middle': 'Mittlere Tiefe',
       'full': 'Maximale Tiefe'
                }
    for producer_key, producer_data in producers.items():
        plt.figure(figsize=(18, 6))

        line_styles = {
            'original': {'linestyle': '-', 'linewidth': 2.5},
            'low': {'linestyle': '--', 'linewidth': 1.5},
            'middle': {'linestyle': ':', 'linewidth': 1.5},
            'full': {'linestyle': '-.', 'linewidth': 1.5}
        }

        for aggr_level in ['original', 'low', 'middle', 'full']:
            df_temp = temp_[aggr_level]
            df_mass = massflow_[aggr_level]
            T1, T2 = producer_data['col_temp_diff']
            mf_idx = producer_data['massflow_idx']
            heat_loss = (df_temp[T1] - df_temp[T2]) * c_p * df_mass.iloc[:, mf_idx] / 1000  # kW

            # Exclude values greater than 1000 for CHP in summer
            if producer_key == 'CHP' and season == 'summer':
                heat_loss = heat_loss[heat_loss <= 1000]
            if producer_key == 'Oil Boiler' and season == 'summer':
                heat_loss = abs(heat_loss)
                heat_loss = heat_loss[heat_loss <= 0.075]
            style = line_styles[aggr_level]
            plt.plot(
                heat_loss.index,
                heat_loss,

                label=aggr_labels[aggr_level],
                linewidth=style['linewidth'],
                linestyle=style['linestyle']
            )


        # Time axis formatting
        time_steps_range = np.arange(len(df_temp))
        x_ticks = list(range(0, len(time_steps_range), 20))
        if x_ticks[-1] != len(time_steps_range) - 1:
            x_ticks.append(len(time_steps_range) - 1)

        # Generate time labels
        x_labels = [f"{(i*15)//60:02d}:{(i*15)%60:02d}" for i in x_ticks]
        x_labels[0] = '05.08.22\n00:00' if season == 'summer' else '14.12.22\n00:00'
        x_labels[-1] = '05.08.22\n23:45' if season == 'summer' else '14.12.22\n23:45'


        plt.ylabel('Leistung (kW)', fontsize=16)
        plt.xlabel('t', fontsize=16)
        plt.legend(fontsize=20)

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
        plots_dir = os.path.join(repo_dir, 'plots', 'heat_loss_by_producer')
        os.makedirs(plots_dir, exist_ok=True)
        filename = f'heat_loss_{producer_key.replace(" ", "_")}_{season}.png'
        plt.tight_layout()
        plt.savefig(os.path.join(plots_dir, filename))
        plt.close()
        
        
for season in ['summer', 'winter']:
    load_directories = {
        'original': directories[f'preprocessed_simulation_data_full_day_{season}'],
        'low': directories[f'aggregated_Network_low_depth_simulation_results_{season}'],
        'middle': directories[f'aggregated_Network_middle_depth_simulation_results_{season}'],
        'full': directories[f'aggregated_Network_full_depth_simulation_results_{season}'],
    }

    temp_ = {}
    massflow_ = {}

    for key, directory in load_directories.items():
        temp_[key] = pd.read_csv(os.path.join(directory, 'updated_df_junc_temp.csv'))
        massflow_[key] = pd.read_csv(os.path.join(directory, 'df_pipe_massflow_from.csv'))

    for key in load_directories:
        temp_[key].columns = temp_[key].iloc[0]
        temp_[key] = temp_[key][1:].astype(float)

        temp_[key]['heat loss Oil Boiler'] = (temp_[key]['J498'] - temp_[key]['J497']) * c_p * massflow_[key].iloc[:, -1]
        temp_[key]['heat loss CHP'] = (temp_[key]['J493'] - temp_[key]['J494']) * c_p * massflow_[key].iloc[:, -3]
        temp_[key]['heat loss Gas'] = (temp_[key]['J495'] - temp_[key]['J496']) * c_p * massflow_[key].iloc[:, -2]

        temp_[key]['heat loss Oil Boiler error'] = abs(temp_[key]['heat loss Oil Boiler'] - temp_['original']['heat loss Oil Boiler']) / 1000
        temp_[key]['heat loss CHP error'] = abs(temp_[key]['heat loss CHP'] - temp_['original']['heat loss CHP']) / 1000
        temp_[key]['heat loss Gas error'] = abs(temp_[key]['heat loss Gas'] - temp_['original']['heat loss Gas']) / 1000

    # Apply season-specific adjustments
    if season == 'summer':
        for key in temp_:
            temp_[key].iloc[0] = temp_[key].iloc[5]
            temp_[key].reset_index(drop=True, inplace=True)

    if season == 'winter':
        for key in temp_:
            temp_[key].iloc[85] = temp_[key].iloc[5]
            temp_[key].iloc[87] = temp_[key].iloc[14]
            temp_[key].reset_index(drop=True, inplace=True)

    # Plot + error saving
    plot_total_heat_loss_per_producer_season(temp_, massflow_, season)

    
    
    
def save_heat_loss_error_table(temp_, season):
    producers = ['Oil Boiler', 'CHP', 'Gas']
    aggregation_levels = ['low', 'middle', 'full']

    mae_table = {producer: {} for producer in producers}

    for producer in producers:
        original_total = temp_['original'][f'heat loss {producer}'].sum() / 1000  # in kWh
        for level in aggregation_levels:
            mae = temp_[level][f'heat loss {producer} error'].mean()  # in kW
            percent = (mae * len(temp_[level]) * 0.25) / original_total * 100  # 15-min resolution → 0.25h
            mae_table[producer][level] = (mae, percent)

    # Create table text
    lines = [f"Mean Absolute Heat Loss Error (kW) — {season.capitalize()}\n"]
    header = f"{'Producer':<15} {'Low':>20} {'Middle':>20} {'Full':>20}"
    lines.append(header)
    lines.append("-" * len(header))
    for producer in producers:
        row = f"{producer:<15} " + " ".join(
            f"{mae_table[producer][lvl][0]:>7.2f} ({mae_table[producer][lvl][1]:>5.2f}%)"
            for lvl in aggregation_levels
        )
        lines.append(row)

    # Save to file
    print(repo_dir)
    output_dir = os.path.join(repo_dir)
    os.makedirs(output_dir, exist_ok=True)
    filename = f"heat_loss_error_table_{season}.txt"
    with open(os.path.join(output_dir, filename), 'w') as f:
        f.write("\n".join(lines))

    print(f"Saved detailed error table for {season} to '{os.path.join(output_dir, filename)}'")

    

save_heat_loss_error_table(temp_, season)

