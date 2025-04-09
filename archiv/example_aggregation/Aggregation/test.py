import geopandas as gpd

# Replace the path with your GeoJSON file path
file_path = r'h:\code\ma_sadman\master_thesis\data\05_model_input\final\subnet_pipes.geojson'

# Load the GeoJSON file
gdf = gpd.read_file(file_path)

# Display the GeoDataFrame
print(gdf)