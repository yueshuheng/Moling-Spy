import sys
from .app import app

if __name__ == "__main__":
    if len(sys.argv) == 1:
        app(["run"])
    else:
        app()
