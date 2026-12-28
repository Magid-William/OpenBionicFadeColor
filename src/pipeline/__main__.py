"""Allow running as: python -m pipeline build --profile web"""

import sys
from pathlib import Path

# Ensure the pipeline package is importable
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))


def main():
    """Main entry point for python -m pipeline."""
    from .build import main_cli
    main_cli()


if __name__ == "__main__":
    main()