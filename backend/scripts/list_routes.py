# D:\16102026\SmartAlgo\backend\scripts\list_routes.py list_routes.py

import sys
import os

# Adds the project root (one level up from 'scripts') to the path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


from app.main import app
from starlette.routing import Route

def list_routes():
    print(f"{'METHODS':<25} {'PATH':<30} {'NAME'}")
    print("-" * 70)
    
    for route in app.routes:
        if isinstance(route, Route):
            # Use an empty set if route.methods is None to avoid the 'sorted' error
            methods_set = route.methods or set() 
            methods = ", ".join(sorted(methods_set))
            
            print(f"{methods:<25} {route.path:<30} {route.name}")

if __name__ == "__main__":
    list_routes()


# bash
# python list_routes.py