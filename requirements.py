import os
import re
import subprocess

# Paths
SRC_DIR = os.path.join('.', 'src')
SUBMODULES_DIR = os.path.join(SRC_DIR, 'submodules')

# Regex to match import lines
import_pattern = re.compile(r'^\s*(import\s+\S+|from\s+\S+\s+import\s+\S+)')

# Collect all imports
all_imports = set()

def scan_file(file_path):
    with open(file_path, 'r', encoding='utf-8') as f:
        for line in f:
            match = import_pattern.match(line)
            if match:
                line = match.group(0).strip()
                if line.startswith('import'):
                    modules = line.replace('import', '').split(',')
                    for mod in modules:
                        all_imports.add(mod.strip().split('.')[0])
                elif line.startswith('from'):
                    mod = line.split()[1].split('.')[0]
                    all_imports.add(mod)

# Scan src/main.py
main_file = os.path.join(SRC_DIR, 'main.py')
if os.path.isfile(main_file):
    scan_file(main_file)

# Scan src/submodules/
for root, _, files in os.walk(SUBMODULES_DIR):
    for file in files:
        if file.endswith('.py'):
            file_path = os.path.join(root, file)
            scan_file(file_path)

print("🕵️ Found imported modules:")
for imp in sorted(all_imports):
    print(f"  {imp}")

# Use pip freeze to get installed packages and versions
result = subprocess.run(['pip', 'freeze'], capture_output=True, text=True)
installed_packages = {}
for line in result.stdout.strip().split('\n'):
    if '==' in line:
        pkg, ver = line.strip().split('==')
        installed_packages[pkg.lower()] = line.strip()

# Attempt to match imports to installed packages
final_reqs = set()
for imp in all_imports:
    # Handle common name mismatches between import and PyPI package names
    mapping_overrides = {
        'cv2': 'opencv-python',
        'PIL': 'pillow',
        'bs4': 'beautifulsoup4',
        'yaml': 'pyyaml',
        'sklearn': 'scikit-learn',
    }
    package_name = mapping_overrides.get(imp, imp)
    if package_name.lower() in installed_packages:
        final_reqs.add(installed_packages[package_name.lower()])

# Sort and write requirements.txt
with open('requirements.txt', 'w') as f:
    for req in sorted(final_reqs, key=lambda x: x.lower()):
        f.write(f"{req}\n")

print("\n✅ requirements.txt has been generated successfully!")
