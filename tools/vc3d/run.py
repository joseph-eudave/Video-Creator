"""Entry point: python -I run.py <command> ... (see vc3d/cli.py)."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from vc3d.cli import main  # noqa: E402

sys.exit(main())
