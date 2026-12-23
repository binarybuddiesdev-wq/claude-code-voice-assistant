"""What Windows starts when you sign in: the listener, from whatever folder Friday is in."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from friday.listener import main  # noqa: E402

main()
