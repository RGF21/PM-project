"""main.py - finds the SQL functions and starts the website.

Gunicorn runs this file:
    gunicorn main:app

Every SQL function is one small file under website/functions/.
Files are grouped by what they do:
    add/    create a record
    edit/   change a record
    remove/ delete or clear a record
    get/    read, find, or check a record
    setup/  start-up helpers (wait for the database)
The file name and the function name are the same.
    get_function("add_grade")  ->  website/functions/add/add_grade.py

The connection helpers (get_connection, run_query, run_one, run_change)
are not loaded here. They live in website/functions/db.py.
"""
import importlib.util
import os
import sys

# Folder that holds the action folders (add, edit, remove, get, setup).
FUNCTIONS_FOLDER = os.path.join(
    os.path.dirname(os.path.abspath(__file__)), "website", "functions"
)

# Functions already loaded, so the same file is not read twice.
_loaded = {}

# These files are helpers, not functions you can ask for by name.
_SKIP_FILES = {"db.py", "__init__.py"}


# Looks through every folder under website/functions/ and returns the function.
def get_function(name):
    if name in _loaded:
        return _loaded[name]

    wanted = name + ".py"
    found = []
    # Walk the root and each subfolder (add, edit, remove, get, setup, ...).
    for current, dir_names, file_names in os.walk(FUNCTIONS_FOLDER):
        dir_names[:] = [folder for folder in dir_names if folder != "__pycache__"]
        if wanted in file_names and wanted not in _SKIP_FILES:
            found.append(os.path.join(current, wanted))

    if len(found) == 0:
        raise ImportError("No function file named " + wanted + " under website/functions/")
    if len(found) > 1:
        raise ImportError("More than one file named " + wanted + " under website/functions/")

    path = found[0]
    # Module name follows the folder, for example website.functions.add.add_grade.
    relative = os.path.relpath(path, os.path.dirname(FUNCTIONS_FOLDER))
    module_name = "website." + relative[:-3].replace(os.sep, ".")
    spec = importlib.util.spec_from_file_location(module_name, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[module_name] = module
    spec.loader.exec_module(module)

    if not hasattr(module, name):
        raise ImportError(name + ".py has no function named " + name)
    function = getattr(module, name)
    _loaded[name] = function
    return function


# Loaded last on purpose: website/app.py calls get_function(), defined above.
# Gunicorn looks for the name "app" in this file.
from website.app import app
