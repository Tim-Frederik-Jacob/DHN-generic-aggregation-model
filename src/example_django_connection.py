"""
This is a small example file how to connect to django and receive some data from it. 
Also have a look in the src/submodules/wops_django/docs/er-model.drawio file to see the database structure
"""
import os
import sys
import re
import django
from django.db.models import Q
from shapely.geometry import LineString
import plotly.graph_objects as go

#This is necessary to run the django setup process!
current_dir = os.getcwd()
os.chdir("src/submodules/wops_django")
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "core.settings")
sys.path.append("../WOpS_Django")
sys.path.append("../MPC/src")
django.setup()
os.chdir(current_dir) #changing the cwd back to default dir

#Import the database model #! This needs to be imported like this, otherwise django will throw an error
from apps.er_model.metadata_real import models as mr_models
from apps.er_model.metadata_model import models as mm_models

def add_new_consumer_to_network(network_name:str,  name:str, street:str, house_number:str, city:str, plz:str, lat, lon):
    """This function adds a new consumer to the network

    Args:
        network_name (str): _description_
        name (str): _description_
        street (str): _description_
        house_number (str): _description_
        city (str): _description_
        plz (str): _description_
        lat (_type_): _description_
        lon (_type_): _description_
    """
    #änderung
    db_network = mr_models.Network_real.objects.get(name=network_name)
    
    streetname = street
    consumer_name = name
    # if len(split_street) > 1:
    # number = split_street[1].split("-")
    db_consumer = mr_models.Consumer_real.objects.update_or_create(
        name=consumer_name, network=db_network)[0]
    if db_consumer.address.exists() == False:
        try:
            #get or create city and address
            db_city = mr_models.City.objects.get_or_create(name=city, postal_code=plz)[0]
            db_address = mr_models.Address.objects.get_or_create(
                city=db_city, road=streetname, house_number = house_number, lat= lat, lon = lon)[0]
            
            #add adress to consumer
            db_consumer.address.add(db_address)
            db_consumer.save()
        except:
            print("Not able to add address to consumer: "+consumer_name)
  
            # works with :            
            #     nodes = mr_models.Node_real.objects.create(
            #     network=mr_models.Network_real.objects.get(name='test12345'),  # get network
            #     lat=,  
            #     lon=    
            # )  
    db_consumer = mr_models.Consumer_real.objects.create(
            name=consumer_name,
        network=db_network
    )           
            
def example_db_queries(network_name:str):
    """
    This function returns all the nodes of the network
    
    :param str network_name: name of the network
    """ 
    # This is how you can query the database with django
    # Use .objects.filter(), get(), all() to receive the database objects
    # Nodes are linked to the table network, with the "__name" we search for all nodes that are linked tho the network 
    # with the name "network_name"
    nodes = mr_models.Node_real.objects.filter(network__name = network_name)
    
    #get all ids of the nodes
    node_ids = nodes.values_list("id", flat = True)
    print(list(node_ids))
    
    #get the network
    network = mr_models.Network_real.objects.get(name = network_name)
    print(network)
    
    #get all consumer of the network
    consumers = network.consumer_real_set.all()
    print(list(consumers.values_list("id", flat = True)))
    
    #get all nodes that are linked to a consumer
    nodes_consumer = nodes.filter(Q(node_in_consumer__isnull=False) | Q(node_out_consumer__isnull=False))
    print(list(nodes_consumer.values_list("id", flat = True)))
    
def plot_test(network_name:str):
    """
    This function shows a plot of the whole network and shows which components are connected and which are not.
    It is out of the script src/submodules/wops_django/apps/home/background_tasks.py
    
    :param str network_name: name of the network
    """
    # Erstelle den Plotly-Plot
    fig = go.Figure()
    pipes = mr_models.Pipe_real.objects.filter(network__name = network_name)
    nodes = mr_models.Node_real.objects.filter(network__name = network_name)
    consumers = mr_models.Consumer_real.objects.filter(network__name = network_name)
    producers = mr_models.Producer_real.objects.filter(network_real__name=network_name)
    storages = mr_models.Storage_real.objects.filter(network_real__name=network_name)


    for components, color, color2, component_type, size in zip([consumers, producers, storages], ["darkcyan", "darkviolet", "darkgray"], ["cyan", "violet", "lightgray"],
                                                ["consumer", "producer", "storage"], [20, 15, 15]):
        # iterate over all consumers
        lat_component = []
        lon_component = []
        lat_connected_component = []
        lon_connected_component = []
        text_component =[]
        text_connected_component =[]
        for component in components:
            if component_type == "consumer":
                address = component.address.last()
            else: 
                address =component.address
            
            # check if the consumers are connected to the network
            if address == None:
                print( "No address for: "+str(component.id))
            elif address.lat == None and address.lon == None:
                print( "False address for: "+str(component.id))

            if component.node_in != None:
                if component_type != "producer":
                    lat_connected_component.append(address.lat)
                    lon_connected_component.append(address.lon)
                    text_connected_component.append(str(component.id))
                    lon_line = [component.node_in.lon, address.lon, component.node_out.lon]
                    lat_line = [component.node_in.lat, address.lat, component.node_out.lat]
                    fig.add_trace(
                    go.Scattermapbox(
                        mode="lines",
                        line=dict(
                            color=color,
                            width=size/4,
                        ),
                        lon=lon_line,
                        lat=lat_line,
                        name="Connection "+component_type,
                        text = text_component,
                        legendgroup="Connection "+component_type,
                        showlegend=False, 
                    )
                    )
                elif component.lat != None and component.lon != None:
                    lat_connected_component.append(component.lat)
                    lon_connected_component.append(component.lon)
                    text_connected_component.append(str(component.id))
                    lon_line = [component.node_in.lon, component.lon, component.node_out.lon]
                    lat_line = [component.node_in.lat, component.lat, component.node_out.lat]
                    fig.add_trace(
                    go.Scattermapbox(
                        mode="lines",
                        line=dict(
                            color=color,
                            width=size/4,
                        ),
                        lon=lon_line,
                        lat=lat_line,
                        name="Connection "+component_type,
                        text = text_component,
                        legendgroup="Connection "+component_type,
                        showlegend=False, 
                    )
                    )

            elif address != None:
                lat_component.append(address.lat)
                lon_component.append(address.lon)
                text_component.append(str(component.id))
            
        fig.add_trace(
        go.Scattermapbox(
            mode="markers",
            marker=dict(
                color=color,
                size=size,
            ),
            lon=lon_connected_component,
            lat=lat_connected_component,
            name="Connected "+component_type,
            showlegend=True, 
            text= text_component,
            legendgroup="Connected "+component_type, 
        )
        )
        fig.add_trace(
        go.Scattermapbox(
            mode="markers",
            marker=dict(
                color=color2,
                size=size,
            ),
            lon=lon_component,
            lat=lat_component,
            name="Error "+component_type,
            showlegend=True, 
            text= text_component,
            legendgroup="Error "+component_type, 
        )
        )
    #iterate over all nodes
    lat_nodes0 = []
    lon_nodes0 = []
    lat_nodes1 = []
    lon_nodes1 = []
    lat_nodes2 = []
    lon_nodes2 = []
    lat_nodes3 = []
    lon_nodes3 = []
    lat_nodes4 = []
    lon_nodes4= []
    id_nodes0 =[]
    id_nodes1 =[]
    id_nodes2 =[]
    id_nodes3 =[]
    id_nodes4 =[]

    for node in nodes:
        related_edges = len(node.node_in.all()) + len(node.node_out.all())
        if related_edges >= 4:
            lat_nodes4.append(node.lat)
            lon_nodes4.append(node.lon)
            id_nodes4.append("node_id: "+ str(node.id))
        elif related_edges == 3:
            lat_nodes3.append(node.lat)
            lon_nodes3.append(node.lon)
            id_nodes3.append("node_id: "+ str(node.id))
        elif related_edges == 2:
            lat_nodes2.append(node.lat)
            lon_nodes2.append(node.lon)
            id_nodes2.append("node_id: "+ str(node.id))
        elif related_edges == 1:
            lat_nodes1.append(node.lat)
            lon_nodes1.append(node.lon)
            id_nodes1.append("node_id: "+ str(node.id))

        else:
            lat_nodes0.append(node.lat)
            lon_nodes0.append(node.lon)
            id_nodes0.append("node_id: "+ str(node.id))

    for lon, lat, ids, color, legendgroup in zip([lon_nodes4, lon_nodes3, lon_nodes2, lon_nodes1, lon_nodes0],[lat_nodes4, lat_nodes3, lat_nodes2, lat_nodes1, lat_nodes0],
                                        [id_nodes0, id_nodes1, id_nodes2, id_nodes3, id_nodes4],
                                    ["black", "blue", "green", "red", "yellow"],["Node with 4 pipe connections", "Node with 3 pipe connections", "Node with 2 pipe connections", "Node with 1 pipe connection", "Node without pipe connection"]):
        fig.add_trace(
            go.Scattermapbox(
                mode="markers",
                marker=dict(
                    color=color,
                    size=10,
                ),
                lon=lon,
                lat=lat,
                name=legendgroup,
                text = ids,
                showlegend=True, 
                legendgroup= legendgroup
            )
        )

    all_lon = []
    all_lat = []
    # Iteriere über die Linestrings und IDs
    for pipe in pipes:
        linestring = LineString(pipe.geometry["coordinates"])
        line_id = str(pipe.id) + " " + pipe.pipe_type

        if "Vorlauf" in pipe.pipe_type:
            color = "red"
        else:
            color = "blue"
        
        match = re.search(r'\d+', pipe.pipe_label)
        
        thickness = None
        if match:
            thickness = int(match.group())/50
        
        # Füge den Linestring zum Plot hinzu
        fig.add_trace(
            go.Scattermapbox(
                mode="lines",
                line=dict(
                    color=color,
                    width=thickness
                ),
                lon=list(linestring.xy[0]),
                lat=list(linestring.xy[1]),
                name=line_id,
                showlegend=False,
                legendgroup= "pipes"
            )
            )
        # Sammle alle Koordinaten
        all_lon.extend(linestring.xy[0])
        all_lat.extend(linestring.xy[1])



    # Berechne den Mittelpunkt der Koordinaten
    try:
        center_lon = sum(all_lon) / len(all_lon)
        center_lat = sum(all_lat) / len(all_lat)
            # Aktiviere die Mapbox-Karte
        fig.update_layout(
            mapbox_style="open-street-map",
            mapbox_zoom=15,
            mapbox_center={"lat": center_lat, "lon": center_lon},
            legend=dict(
            orientation='h',
            xanchor='center',
            x=0.5,
            y=-0.1  # Adjust legend position
        ) )
    except:
            # Aktiviere die Mapbox-Karte
        fig.update_layout(
            mapbox_style="open-street-map",
            mapbox_zoom=15,

            legend=dict(
            orientation='h',
            xanchor='center',
            x=0.5,
            y=-0.1  # Adjust legend position
        ) 

  
        )
    fig.update_layout(
        height = 1000
    )
    fig.update_geos(fitbounds="locations")
    # Zeige den Plot an
    # plot(fig, filename='plot_'+network_name+'.html')

    config = {
        'toImageButtonOptions': {
        'format': 'svg', # one of png, svg, jpeg, webp
        'filename': 'custom_image',
        }, 
    }
    
    fig.show(config = config)
      
if __name__ == "__main__":

    example_db_queries("WeilamRhein")
    plot_test("WeilamRhein")
    