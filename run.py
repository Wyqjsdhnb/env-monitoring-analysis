"""项目入口：python run.py [--regenerate] [--skip-plot]"""

from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent / "src"))

from envmonitor.pipeline import main  # noqa: E402

if __name__ == "__main__":
    main()
