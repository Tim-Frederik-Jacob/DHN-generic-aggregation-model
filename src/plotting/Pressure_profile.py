# Author: Sadman Noor


import pandas as pd
import geopandas as gpd
import numpy as np
import plotly.graph_objs as go
import plotly.io as pio
from matplotlib.colors import LinearSegmentedColormap
import os
import sys

def plot_pressure_data(base_path):

    '''
    This function plots the temperature profile of the network. Two plots are generated: supply line and return line.
    '''


    # Set Plotly renderer to display plots in the browser
    pio.renderers.default = 'browser'

    # Dictionary to hold file paths and color schemes for supply and return pressure data
    file_paths = {
        'Supply': {
            'path': os.path.join(base_path, r'../../../Results/intermediate/Supply_Pressure.xlsx'),
            'colors': [(0, 'lightgreen'), (0.5, 'orange'), (1, 'red')]  # light green to orange to red
        },
                                 
        'Return': {
            'path': os.path.join(base_path, r'../../../Results/intermediate/Return_Pressure.xlsx'),
            'colors': [(0, 'dodgerblue'), (0.5, 'turquoise'), (1, 'lightgreen')]  # dodger blue to turquoise to light green
        }
    }

    # Process each dataset
    for key, info in file_paths.items():
        # Read pipe information from Excel file
        pipe_data = pd.read_excel(info['path'])

        # Convert geometry column to shapely geometry objects
        pipe_data['geometry'] = gpd.GeoSeries.from_wkt(pipe_data['geometry'])

        # Create a custom colormap for visualizing pressure
        custom_colormap = LinearSegmentedColormap.from_list('custom_colormap', info['colors'])

        # Initialize list to store plot traces
        traces = []

        for i, pipe in pipe_data.iterrows():
            # Extract coordinates from linestring
            coords = pipe['geometry'].coords[:]
            x_vals, y_vals = zip(*coords)
            
            # Define pressures at start and end points
            prsr_start = pipe['prsr_from']
            prsr_end = pipe['prsr_to']

            # Generate pressure gradient along the pipe
            pressures = np.linspace(prsr_start, prsr_end, len(coords))
            
            # Normalize the pressures for color mapping
            normalized_prsrs = (pressures - pipe_data['prsr_from'].min()) / (pipe_data['prsr_to'].max() - pipe_data['prsr_from'].min())
            
            # Create the traces for the segments of the line
            for j in range(len(coords) - 1):
                # Use custom colormap to get an RGB color for the current pressure
                color = custom_colormap(normalized_prsrs[j])
                color_rgb = f'rgb({int(color[0]*255)}, {int(color[1]*255)}, {int(color[2]*255)})'  # Convert to RGB string

                traces.append(go.Scatter(
                    x=[x_vals[j], x_vals[j+1]],
                    y=[y_vals[j], y_vals[j+1]],
                    mode='lines',
                    line=dict(color=color_rgb, width=4.5),
                    hoverinfo='none',
                    showlegend=False
                ))

            # Add nodes for the start and end points of each pipe
            start_color = custom_colormap(normalized_prsrs[0])
            end_color = custom_colormap(normalized_prsrs[-1])
            start_color_rgb = f'rgb({int(start_color[0]*255)}, {int(start_color[1]*255)}, {int(start_color[2]*255)})'
            end_color_rgb = f'rgb({int(end_color[0]*255)}, {int(end_color[1]*255)}, {int(end_color[2]*255)})'

            traces.append(go.Scatter(
                x=[coords[0][0], coords[-1][0]],
                y=[coords[0][1], coords[-1][1]],
                mode='markers',
                marker=dict(
                    size=10,
                    color=[start_color_rgb, end_color_rgb],
                    line=dict(color='black', width=1.5)
                ),
                hoverinfo='none',
                showlegend=False
            ))

        # Simulating a color bar
        colorscale = [[i, f'rgb({int(c[0]*255)}, {int(c[1]*255)}, {int(c[2]*255)})'] for i, c in zip(np.linspace(0, 1, 256), custom_colormap(np.linspace(0, 1, 256)))]
        min_prsr = pipe_data['prsr_from'].min()
        max_prsr = pipe_data['prsr_to'].max()
        tickvals = np.linspace(min_prsr, max_prsr, 4)
        ticktext = [f"{v:.1f}" for v in tickvals]

        traces.append(go.Scatter(
            x=[None],
            y=[None],
            mode='markers',
            marker=dict(
                colorscale=colorscale,
                cmin=min_prsr,
                cmax=max_prsr,
                color=pipe_data['prsr_to'],
                colorbar=dict(
                    title=dict(
                        text='Pressure in bar',
                        side='right'
                    ),
                    tickvals=tickvals,
                    ticktext=ticktext,
                    titlefont=dict(size=45, family='Times New Roman'),
                    tickfont=dict(size=42, family='Times New Roman'),
                    ticksuffix=' bar'
                ),
                size=1
            ),
            hoverinfo='none',
            showlegend=False
        ))

        # Create the figure
        fig = go.Figure(data=traces)

        # Set the layout of the figure
        fig.update_layout(
            title=f'{key} Pressure',
            plot_bgcolor='white',
            paper_bgcolor='white',
            font=dict(
                family='Times New Roman',
                size=30,
                color='black'
            ),
            xaxis=dict(
                showgrid=False, 
                zeroline=False, 
                showticklabels=False,
                showline=True,
                ticks='inside',
                mirror='all',
                linecolor='black',
                linewidth=1
            ),
            yaxis=dict(
                showgrid=False,
                zeroline=False,
                showticklabels=False,
                showline=True,
                ticks='inside',
                mirror='all',
                linecolor='black',
                linewidth=1
            ),
            width=1200,
            height=800,
            margin=dict(l=80, r=0, t=100, b=80)
        )

        # Show the figure
        fig.show()

if __name__ == "__main__":
    if len(sys.argv) != 2:
        print("Usage: python pressure_plot_script.py <base_path>")
        sys.exit(1)
    
    base_path = sys.argv[1]
    plot_pressure_data(base_path)
