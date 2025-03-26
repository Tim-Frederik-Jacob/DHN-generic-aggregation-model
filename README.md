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
## Code review Christian 26.03.25
1. Fülle am besten das README mit Leben. Hier sollte erklärt sein, wie man sich in deinem Code zurecht findet und wie man ihn laufen lässt.
2. Schmeiße alle Dateien und Ordner die du nicht mehr benutzt raus 
    - pp_war.yaml, directories.json, config.yaml
    - src/unit_testing, src/models, docs, 
3. Habe in der main.py einen Code liegen der alle Teile deiner Masterarbeit durchlaufen lässt
    -run_simulation
    -convert to networkx
    -aggregate model
    -convert to pandapipes
    -simulation
    -validation and plotting
4. Strukturiere deine Skripte und verlinke sie. Vorschlag:
```
    src/
    ├── aggregation/
    │   └── serial_branch_aggregation.py
    │   └── aggregation_functions.py
    ├── utils/
    │   └── pp_to_networkx.py
    │   └── data_preparation.py
    ├── plotting/
    │   └── plot_some_stuff.py
    ├── examples/
    │   └── minimal_examples.py
    │   └── Weil_am_Rhein/
    │        └── case_study.py
    ├── archiv/ (for old stuff if you want to keep them in your repo)
    │
    └── simulation.py
    │   └── def build_simulation
    │   └── def run_simulation
    └── validation.py
    └── main.py
```
5. Pflege alle module in pyproject.toml ein, die du verwendest, sodasss das enviroment leicht erstellt werden kann.
6. Entferne alle nicht benutzten importe aus den skripten
7. Skripte sollten immer eine if __name__ == "__main__" function haben, sodass du sie importieren kannst ohne direkt auszuführen
8. Versuche Funktionen die du mehrmals gleich ausführst als Funktion zu beschreiben (siehe aggregation_functions.py line 306-340)
9. relative Pfade konsistent einführen!
10. Idee (kein muss): Die Ergebnisse nicht immer in CSVs zwischenspeichern, außer es sind wichtige Zwischenergebnisse -> Vor allem bei pandapipes_to_networkx, nimm am besten direkt das pp modell um es einzulesen. Ist auch leichter als es im Code umzusetzen.
11. was ist in dem Ordner example_aggregtion, weil da ist ja Algorithmen drin und keine Beispiele? Oder hast du für jedes Beispiel einen neuen Algorithmus geschrieben
12. Dein Code sieht so aus, als ob da sehr viele Dopplungen in einzelnen files sind -> Vermeide Dopplungen und mach Versioning nicht über v1.py sondern über git
