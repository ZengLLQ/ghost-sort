"""Main entry point for running ghostsort directly."""
import sys
from ghostsort.bootstrap import bootstrap_app


def main():
    sys.exit(bootstrap_app())


if __name__ == "__main__":
    main()
