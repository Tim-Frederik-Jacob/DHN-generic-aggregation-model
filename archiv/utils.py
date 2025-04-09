"""
This is a small example file how to connect to django and receive consumer from an address. 
Also have a look in the src/submodules/wops_django/docs/er-model.drawio file to see the database structure
"""
import os
import sys
import re
import django
from datetime import datetime, timedelta
import pytz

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

def get_consumer_from_address(street:str, house_number:str):
    """This function gets one consumer out of the db with an address

    Args:
        street (str): _description_
        house_number (str): _description_
        city (str): _description_
    """
    
    db_city = mr_models.City.objects.get(name ="Weil am Rhein")
    db_address = mr_models.Address.objects.get(road = street, house_number= house_number, city=db_city)
    return db_address.consumer_real_set.last()

def get_timeseries_data_from_consumer(consumer: mr_models.Consumer_real, day: datetime):
    """This function receives data of a timeseries from a consumer."""
    start_date = day
    end_date = day + timedelta(days=1)
    return consumer.measured_q_consumption_set.filter(time__range=(start_date, end_date))
    
def get_consumers_from_address_dict(address_dict: dict):
    """This function gets consumers from a dictionary of addresses and retrieves their time series data.

    Args:
        address_dict (dict): A dictionary where keys are street names and values are tuples of (house_number, day).

    Returns:
        dict: A dictionary with addresses as keys and lists of relevant values as values.
    """
    results = {}
    
    for street, (house_number, day) in address_dict.items():
        try:
            consumer = get_consumer_from_address(street, house_number)
            timeseries = get_timeseries_data_from_consumer(consumer=consumer, day=day)
            
            # Extracting the required values
            temp_supply_values = timeseries.values_list("temp_supply", flat=True)
            temp_return_values = timeseries.values_list("temp_return", flat=True)
            dotQ_values = timeseries.values_list("dotQ", flat=True)
            dotm_values = timeseries.values_list("dotm", flat=True)

            # Storing them in a structured way
            results[f"{street} {house_number}"] = {
                "temp_supply": list(temp_supply_values),
                "temp_return": list(temp_return_values),
                "dotQ": list(dotQ_values),
                "dotm": list(dotm_values),
            }
        except Exception as e:
            print(f"Error retrieving data for {street} {house_number}: {e}")
            results[f"{street} {house_number}"] = None  # or handle it differently

    return results

if __name__ == "__main__":
    timezone = pytz.timezone("UTC")
    
    # Dictionary of addresses to read in with separate dates
    address_dict = {
       # "Breslauer Straße": ("26", timezone.localize(datetime(2022, 12, 1))),
        "Gustave-Fecht-Straße": ("17/1", timezone.localize(datetime(2023, 12, 31))),
        # Fügen Sie hier weitere Adressen und ihre spezifischen Daten hinzu
    }
    
    consumers_data = get_consumers_from_address_dict(address_dict)
    for address, data in consumers_data.items():
        if data:
            print(f"{address}:")
            print(f"  Temp Supply: {data['temp_supply']}")
            print(f"  Temp Return: {data['temp_return']}")
            print(f"  Dot Q: {data['dotQ']}")
            #print(f"  Dot M: {data['dotm']}")
        else:
            print(f"{address}: No data found.")