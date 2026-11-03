"""Render cars from list.py with kgen.py (gpt, 1K, green key). usage: run.py [id ...] (default: all missing)"""
import sys, os, subprocess
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import list as L
EXTRA = {}  # id -> extra prompt text for regenerations
if os.path.exists('extra.py'): exec(open('extra.py').read())
ids = sys.argv[1:] or [c[0] for c in L.CARS if not os.path.exists(f'renders/{c[0]}.png')]
cars = {c[0]: c for c in L.CARS}
def go(i):
    r = subprocess.run(['python3', '../kgen.py', 'gpt', f'renders/{i}.png', '3:2', '1K', L.prompt(cars[i], EXTRA.get(i, ''))], capture_output=True, text=True)
    return i, (r.stdout + r.stderr).strip()[-120:]
with ThreadPoolExecutor(10) as ex:
    for i, o in ex.map(go, ids): print(i, '|', o, flush=True)
