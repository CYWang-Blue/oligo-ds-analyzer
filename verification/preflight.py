import ast
from importlib.metadata import version
from pathlib import Path
import sys

assert sys.flags.optimize == 0, "Assertions must be enabled"
pins = Path("standalone/requirements.txt").read_bytes()
assert pins == Path("requirements-simulator.txt").read_bytes()
for line in pins.decode().splitlines():
    package, pin = line.split("==")
    assert version(package) == pin
    print(package, pin)
for p in map(
    Path, ["standalone/v1_1.py", "standalone/simulator.py", "simulator.py", "profile_ui.py", "export_notes.py", "ds_core.py"]
):
    tree = ast.parse(p.read_text())
    calls = [ast.unparse(n.func) for n in ast.walk(tree) if isinstance(n, ast.Call)]
    assert not set(calls).intersection(
        {
            "open",
            "print",
            "logging.info",
            "requests.post",
            "subprocess.run",
            "os.system",
        }
    )
    assert not any(
        isinstance(n, ast.Attribute)
        and n.attr in ("cache_resource", "cache_data", "secrets")
        for n in ast.walk(tree)
    )
    if p.parent.name == "standalone":
        target = 'root / "prototype" / "app.py"' if p.name == "simulator.py" else 'root / "simulator.py"'
        assert "entry = " + target in p.read_text()
        assert calls.count("exec") == 1
    else:
        assert "exec" not in calls
    print(p, "limited static check OK")
