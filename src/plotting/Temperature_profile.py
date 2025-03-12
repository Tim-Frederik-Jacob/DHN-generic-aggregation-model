# Author: Tim Jacob

import pandas as pd
import geopandas as gpd
import numpy as np
import plotly.graph_objs as go
import plotly.io as pio
import matplotlib.colors as mcolors
from matplotlib.colors import LinearSegmentedColormap
import os
import sys


def plot_temperature_data(base_path):

    '''
    This function plots the temperature profile of the network. Two plots are generated: supply line and return line.
    'args
    :base_path: ??
    

    '''
    
    # Set the default renderer for Plotly to display plots in the browser
    pio.renderers.default = 'browser'
    
    # Dictionary to hold file paths for supply and return temperature data
    file_paths = {
        'Supply': os.path.join(base_path, r'../../../Results/intermediate/Supply_Temperature.xlsx'),
        'Return': os.path.join(base_path, r'../../../Results/intermediate/Return_Temperature.xlsx')
    }
    
    # Loop through each file path to process both supply and return data
    for key, file_path in file_paths.items():
        # Read data from Excel file
        pipe_data = pd.read_excel(file_path)
        # Convert WKT format to GeoSeries objects
        pipe_data['geometry'] = gpd.GeoSeries.from_wkt(pipe_data['geometry'])
        # Convert temperatures from Kelvin to Celsius
        pipe_data['temp_from'] = pipe_data['temp_from'] - 273.15
        pipe_data['temp_to'] = pipe_data['temp_to'] - 273.15

        # Determine the minimum and maximum temperatures for normalization
        min_temp = pipe_data['temp_from'].min()
        max_temp = pipe_data['temp_to'].max()

        # Define color stops for a custom colormap
        colors = [
            (0.0, "royalblue"), (0.2, "cyan"), (0.4, "lightgreen"),
            (0.6, "gold"), (0.8, "orange"), (1.0, "red")
        ]
        # Create a custom colormap
        custom_cmap = LinearSegmentedColormap.from_list("custom_rainbow", colors)
        # Normalize temperatures for colormap
        norm = mcolors.Normalize(vmin=min_temp, vmax=max_temp)

        # Function to convert temperature to color
        def get_custom_color_from_temp(temp):
            rgba_color = custom_cmap(norm(temp))
            return mcolors.to_hex(rgba_color)

        # List to hold all plot traces
        traces = []
        for i, pipe in pipe_data.iterrows():
            # Extract coordinates from geometry
            coords = pipe['geometry'].coords[:]
            x_vals, y_vals = zip(*coords)
            temp_start = pipe['temp_from']
            temp_end = pipe['temp_to']
            # Generate temperatures linearly between start and end points
            temperatures = np.linspace(temp_start, temp_end, len(coords))

            # Create line segments for each part of the pipe
            for j in range(len(coords) - 1):
                color_rgb = get_custom_color_from_temp(temperatures[j])
                traces.append(go.Scatter(
                    x=[x_vals[j], x_vals[j+1]],
                    y=[y_vals[j], y_vals[j+1]],
                    mode='lines',
                    line=dict(color=color_rgb, width=4.5),
                    hoverinfo='none',
                    showlegend=False
                ))

            # Add markers for start and end points
            start_color = get_custom_color_from_temp(temp_start)
            end_color = get_custom_color_from_temp(temp_end)
            traces.append(go.Scatter(
                x=[coords[0][0]],
                y=[coords[0][1]],
                mode='markers',
                marker=dict(size=10, color=start_color, line=dict(color='black', width=1.5)),
                hoverinfo='none',
                showlegend=False
            ))
            traces.append(go.Scatter(
                x=[coords[-1][0]],
                y=[coords[-1][1]],
                mode='markers',
                marker=dict(size=10, color=end_color, line=dict(color='black', width=1.5)),
                hoverinfo='none',
                showlegend=False
            ))

        # Create a color bar for the temperature scale
        colorscale = [[i, get_custom_color_from_temp(v)] for i, v in zip(np.linspace(0, 1, 256), np.linspace(min_temp, max_temp, 256))]
        tickvals = np.linspace(min_temp, max_temp, 7)
        ticktext = [f"{v:.1f}°C" for v in tickvals]

        traces.append(go.Scatter(
            x=[None],
            y=[None],
            mode='markers',
            marker=dict(
                colorscale=colorscale,
                cmin=min_temp,
                cmax=max_temp,
                color=pipe_data['temp_to'],
                colorbar=dict(
                    title='Temperature in °C',
                    titleside='right',
                    tickvals=tickvals,
                    ticktext=ticktext,
                    titlefont=dict(size=45),
                    tickfont=dict(size=45)
                ),
                size=1
            ),
            hoverinfo='none',
            showlegend=False
        ))

        # Create and display the figure
        fig = go.Figure(data=traces)
        fig.update_layout(
            title=f'{key} Temperature',
            plot_bgcolor='white',
            paper_bgcolor='white',
            font=dict(family='Times New Roman', size=16, color='black'),
            xaxis=dict(showgrid=False, zeroline=False, showticklabels=False, showline=True, ticks='inside', mirror='all', linecolor='black', linewidth=1),
            yaxis=dict(showgrid=False, zeroline=False, showticklabels=False, showline=True, ticks='inside', mirror='all', linecolor='black', linewidth=1),
            width=1200,
            height=800,
            legend=dict(
                font=dict(
                    size=45,  # Adjust the size as needed
                    family='Times New Roman'
                )
            )
        )
        fig.show()

if __name__ == "__main__":
    if len(sys.argv) != 2:
        print("Usage: python temperature_plot_script.py <base_path>")
        sys.exit(1)
    
    base_path = sys.argv[1]
    plot_temperature_data(base_path)