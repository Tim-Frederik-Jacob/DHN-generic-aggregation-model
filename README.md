# ma_jacob_tim
This repo is prepared for your MA. It should help you to get started and provides a small example how to address the database.

## Getting started

To get started first load all submodules with:
```
git submodule update --init --recursive
```
Add the db_connection.env that your supervisor provides you in the folder src/submodules/wops_django

Create a new conda env with:
```
conda create --name myenv python=3.10.13
```
Activate the environment and install the dependencies out of the pyproject.toml file:
```
conda activate myenv
pip install .
```
After that you can run the script with:
```
python src/main.py
```
