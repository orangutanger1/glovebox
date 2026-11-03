"""Body-type fallback pictures for cars outside the 100: one generic, unbranded vehicle per app BodyStyle,
same green key, light and angle as the real cars. usage: run.py [style ...]"""
import sys, os, subprocess, importlib.util as u
from concurrent.futures import ThreadPoolExecutor
s = u.spec_from_file_location('b1', os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'batch1', 'list.py'))
b1 = u.module_from_spec(s); s.loader.exec_module(b1)
STYLE = b1.STYLE.replace("Exact production proportions, grille, headlights, window line, wheel design and trim of the real model and model year.",
    "A believable, ordinary production-style vehicle with typical proportions for its class, but NOT any specific real make or model: a neutral, generic design with no signature brand grille shape, simple modern headlights and plain multi-spoke alloy wheels.")
BODIES = {
 'sedan': 'mid-size four-door sedan, about 2018-2022 in style',
 'hatchback': 'compact five-door hatchback, about 2018-2022 in style, whole car well inside the frame with paper margin on every side, filling about 72% of the width',
 'coupe': 'TWO-door sports coupe (not a sedan): one long door per side, no rear door, long hood, short rear deck, low sloping fastback roofline, small rear side window; about 2018-2022 in style',
 'wagon': 'mid-size five-door estate wagon with roof rails, about 2018-2022 in style',
 'suv': 'compact five-seat crossover SUV, about 2018-2022 in style',
 'pickup': 'full-size crew-cab pickup truck with a short bed, about 2018-2022 in style',
 'van': 'family minivan with a sliding side door, about 2018-2022 in style',
}
ids = sys.argv[1:] or [b for b in BODIES if not os.path.exists(f'renders/{b}.png')]
def go(b):
    p = f"A single generic {BODIES[b]}. {STYLE}"
    r = subprocess.run(['python3', '../kgen.py', 'gpt', f'renders/{b}.png', '3:2', '1K', p], capture_output=True, text=True)
    return b, (r.stdout + r.stderr).strip()[-100:]
with ThreadPoolExecutor(7) as ex:
    for b, o in ex.map(go, ids): print(b, '|', o, flush=True)
