import os
import sys
os.environ["PHASE3_FORCE_FALLBACK"] = "1"
sys.path.insert(0, r"F:\USC\2026Summer\Intern_China\MoonShot\Development\v3")
from backend.server import run_server
run_server(host="127.0.0.1", port=8005)
