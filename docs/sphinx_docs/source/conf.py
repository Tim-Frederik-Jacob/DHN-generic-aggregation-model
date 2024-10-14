# Configuration file for the Sphinx documentation builder.
import os
import sys
sys.path.insert(0, os.path.abspath('..\\..\\..'))
sys.path.insert(0, os.path.abspath('..\\..\\..\\src'))
sys.path.insert(0, os.path.abspath('..\\..\\..\\src\\models'))
#
# For the full list of built-in configuration values, see the documentation:
# https://www.sphinx-doc.org/en/master/usage/configuration.html

# -- Project information -----------------------------------------------------
# https://www.sphinx-doc.org/en/master/usage/configuration.html#project-information

project = 'Template for new projects'
copyright = '2024, Christian Wolff'
author = 'Christian Wolff'
release = '1.0.1'

# -- General configuration ---------------------------------------------------
# https://www.sphinx-doc.org/en/master/usage/configuration.html#general-configuration

extensions = [
       'sphinx.ext.autodoc',
       'sphinx.ext.autosummary',
       'sphinx.ext.coverage',
        'sphinx.ext.napoleon',
        'm2r2',
       # other extensions...
   ]

templates_path = ['_templates']
exclude_patterns = []



# -- Options for HTML output -------------------------------------------------
# https://www.sphinx-doc.org/en/master/usage/configuration.html#options-for-html-output

html_theme = "sphinx_rtd_theme"
html_static_path = ['_static']
