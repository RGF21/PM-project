"""main.py - finds the SQL functions and starts the website.

Gunicorn runs this file:
    gunicorn main:app

Every SQL function is one small file in website/functions/.
The file name and the function name are the same.
    get_function("add_grade")  ->  website/functions/add_grade.py

The connection helpers (get_connection, run_query, run_one, run_change)
are not loaded here. They live in website/functions/db.py.
"""
import importlib.util
import os
import sys

# Folder that holds one Python file per SQL function.
FUNCTIONS_FOLDER = os.path.join(
    os.path.dirname(os.path.abspath(__file__)), "website", "functions"
)

# Functions already loaded, so the same file is not read twice.
_loaded = {}


# Looks through website/functions/ and returns the function with this name.
def get_function(name):
    if name in _loaded:
        return _loaded[name]

    # Search the folder for a file called <name>.py (skip the helper module).
    path = None
    for file_name in os.listdir(FUNCTIONS_FOLDER):
        if file_name in ("db.py", "__init__.py"):
            continue
        if file_name == name + ".py":
            path = os.path.join(FUNCTIONS_FOLDER, file_name)
            break
    if path is None:
        raise ImportError("No function file website/functions/" + name + ".py")

    module_name = "website.functions." + name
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
