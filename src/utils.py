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

def get_consumer_form_address(street:str, house_number:str, city:str):
    """This function gets one consumer out of the db with an address

    Args:
        street (str): _description_
        house_number (str): _description_
        city (str): _description_
    """
    
    db_city = mr_models.City.objects.get(name = city)
    db_address = mr_models.Address.objects.get(road = street, house_number= house_number, city=db_city)
    return db_address.consumer_real_set.last()
    
def get_timeseries_data_from_consumer(consumer: mr_models.Consumer_real, day:datetime):
    """This function receives data of a timeseries from a consumer
    Args:
        consumer (mr_models.Consumer_real): _description_
        day (datetime): day to get the timeseries
    Returns:
        _type_: _description_
    """
    # Assuming 'day' is a datetime.date or datetime.datetime object
    start_date = day
    end_date = day + timedelta(days=1)
    return consumer.measured_q_consumption_set.filter(time__range=(start_date, end_date))
    
 
if __name__ == "__main__":
    timezone = pytz.timezone("UTC")
    consumer = get_consumer_form_address("Breslauer Straße", "26", "Weil am Rhein")
    timeseries = get_timeseries_data_from_consumer(consumer = consumer, day=timezone.localize(datetime(2022, 12, 1)))
    
    print(list(timeseries.values_list("dotQ" , flat= True)))
    print(list(timeseries.values_list("dotm" , flat= True)))
    print(timeseries.values_list("temp_supply" , flat= True))