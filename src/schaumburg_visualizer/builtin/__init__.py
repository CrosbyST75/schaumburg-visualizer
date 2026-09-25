import pkgutil
import importlib

def _discover(package_name : str):
    package = importlib.import_module(package_name)
    for _, module_name, is_pkg in pkgutil.walk_packages(package.__path__, prefix=f"{package_name}."):
        importlib.import_module(module_name)

_discover(__name__)
