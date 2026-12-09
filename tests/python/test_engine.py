import json
import subprocess
import sys
from pathlib import Path

engine = Path(__file__).resolve().parents[2] / "python_engine" / "main.py"
result = subprocess.run([sys.executable, str(engine)], input=json.dumps({"action":"health"}), text=True, capture_output=True, check=True)
payload = json.loads(result.stdout)
assert payload["ok"] is True
assert payload["version"] == "0.2.0"
print("PASS: Python engine health test")
