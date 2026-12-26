from pathlib import Path
import sys

root = Path(__file__).resolve().parents[1]
if str(root) not in sys.path:
    sys.path.insert(0, str(root))
entry = root / "simulator.py"
exec(compile(entry.read_bytes(), str(entry), "exec"), globals())
