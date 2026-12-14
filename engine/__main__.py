import sys

if __name__ == "__main__":
    if "--node" in sys.argv:
        from phbnet.node import main as node_main

        node_main()
    else:
        from .main import run

        run()
