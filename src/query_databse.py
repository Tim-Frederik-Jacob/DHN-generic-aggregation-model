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
import json
import pandas as pd

#This is necessary to run the django setup process!
current_dir = os.getcwd()
os.chdir("src/submodules/wops_django")
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "core.settings")
sys.path.append("../WOpS_Django")
sys.path.append("../MPC/src")
django.setup()
os.chdir(current_dir) #changing the cwd back to default dir

current_directory = os.path.dirname(os.path.abspath(__file__))
sys.path.append(os.path.join(current_directory, ".."))

repo_dir = os.path.join(current_directory, "..")
with open(os.path.join(current_directory, "..", "data/directories.json"), 'r') as json_file:
    directories = json.load(json_file)
    
save_directory = directories['measurement_data']

#Import the database model #! This needs to be imported like this, otherwise django will throw an error
from apps.er_model.metadata_real import models as mr_models
from apps.er_model.metadata_model import models as mm_models

def get_consumer_from_address(street: str, house_number: str):
    """This function gets one consumer out of the db with an address."""
    db_city = mr_models.City.objects.get(name="Weil am Rhein")
    db_address = mr_models.Address.objects.get(road=street, house_number=house_number, city=db_city)
    return db_address.consumer_real_set.last()

def get_timeseries_data_from_consumer(consumer: mr_models.Consumer_real, day: datetime):
    """This function receives data of a timeseries from a consumer."""
    start_date = day
    end_date = day + timedelta(days=1)
    return consumer.measured_q_consumption_set.filter(time__range=(start_date, end_date))

def get_consumers_from_address_dict(address_dict: dict):
    """This function gets consumers from a dictionary of addresses and retrieves their time series data."""
    results = {}
    
    for combined_address, day in address_dict.items():
        street, house_number = combined_address.rsplit(" ", 1)
        try:
            consumer = get_consumer_from_address(street, house_number)
            timeseries = get_timeseries_data_from_consumer(consumer=consumer, day=day)
            
            # Extracting the required values
            temp_supply_values = timeseries.values_list("temp_supply", flat=True)
            temp_return_values = timeseries.values_list("temp_return", flat=True)
            dotQ_values = timeseries.values_list("dotQ", flat=True)


            # Storing them in a structured way
            results[combined_address] = {
                "temp_supply": list(temp_supply_values),
                "temp_return": list(temp_return_values),
                "dotQ": list(dotQ_values),
            }
        except Exception as e:
            print(f"Error retrieving data for {combined_address}: {e}")
            results[combined_address] = None  # or handle it differently

    return results

def save_results_to_csv(consumers_data):
    """Saves the consumer data to CSV files in the save directory."""
    temp_supply_df = pd.DataFrame()
    temp_return_df = pd.DataFrame()
    dotQ_df = pd.DataFrame()


    for address, data in consumers_data.items():
        if data:
            temp_supply_df[address] = data['temp_supply']
            temp_return_df[address] = data['temp_return']
            dotQ_df[address] = data['dotQ']


    # Save to CSV files in the specified save directory
    temp_supply_df.to_csv(os.path.join(save_directory, "supply_temp.csv"), index=False)
    temp_return_df.to_csv(os.path.join(save_directory, "return_temp.csv"), index=False)
    dotQ_df.to_csv(os.path.join(save_directory, "dotQ.csv"), index=False)

if __name__ == "__main__":
    timezone = pytz.timezone("UTC")
    

    address_dict = {
        "Gustave-Fecht-Straße 17/1": timezone.localize(datetime(2023, 12, 31)),
        "Gustave-Fecht-Straße 8/3": timezone.localize(datetime(2023, 12, 31)),
        "Otto-Boll-Straße 17/3": timezone.localize(datetime(2024, 12, 15)),
        "Otto-Boll-Straße 2": timezone.localize(datetime(2024, 12, 8)),
        "Otto-Boll-Straße 4": timezone.localize(datetime(2023, 12, 31)),
        "Danziger Straße 17": timezone.localize(datetime(2023, 12, 31)),
        "Liegnitzer Weg 8": timezone.localize(datetime(2023, 12, 31)),
        "Breslauer Straße 26": timezone.localize(datetime(2023, 12, 31)),
        "Breslauer Straße 25": timezone.localize(datetime(2023, 12, 31)),

    }
    
    consumers_data = get_consumers_from_address_dict(address_dict)
              
    save_results_to_csv(consumers_data)