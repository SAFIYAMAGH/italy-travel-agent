import sys
import importlib

print("Python", sys.version.split()[0])
for mod in ["pandas", "duckdb", "requests", "pydantic", "pytest", "holidays"]:
    try:
        importlib.import_module(mod)
        print("OK ", mod)
    except ImportError:
        print("MANQUANT", mod)
