"""Reference matcher for lookup.json (the app ports this to TypeScript; keep the two in step).
pick(make, model, year, name='') -> (carId or None, reason). None means: use the body-type picture."""
import json, os, re, unicodedata
def fold(s):
    s = unicodedata.normalize('NFD', s or '').encode('ascii', 'ignore').decode().lower()
    s = re.sub(r'(?<=[a-z])(?=[0-9])|(?<=[0-9])(?=[a-z])', ' ', s)   # "cx5" -> "cx 5", "2500hd" -> "2500 hd"
    return ' '.join(re.findall(r'[a-z0-9]+', s))
def compact(s): return s.replace(' ', '')
L = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'lookup.json'))) if os.path.exists(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'lookup.json')) else None

def find_make(text):
    """Longest make spelling at the start of text -> (Make, rest)."""
    t = fold(text)
    for a in sorted(L['makes'], key=len, reverse=True):
        if t == a or t.startswith(a + ' '): return L['makes'][a], t[len(a):].strip()
        if compact(t).startswith(compact(a)) and len(compact(a)) >= 3 and compact(t) == compact(a): return L['makes'][a], ''
    return None, t

def pick(make, model, year=None, name=''):
    mk, rest = find_make(make) if make else (None, '')
    if make and not mk: return None, 'make not covered'
    m = fold(model)
    if mk and rest: m = (rest + ' ' + m).strip()            # "Toyota Camry" typed into the make field
    if not mk:                                               # no make: try the vehicle's name ("2017 Honda Civic")
        nm = re.sub(r'^(19|20)\d\d\s+', '', fold(name))
        mk, rest = find_make(nm)
        if not mk: return None, 'no make'
        m = m or rest
        if year is None:
            y = re.match(r'^((19|20)\d\d)\s', fold(name)); year = int(y.group(1)) if y else None
    if mk == 'Dodge' and m.split()[:1] == ['ram']: mk, m = 'Ram', m[3:].strip() or '1500'  # Dodge Ram 1500
    words = m.split()
    hits = []
    for c in L['models']:
        if c['make'] != mk: continue
        # the model must start with one of the names, word for word ("cx 5" matches "cx 5 touring", not "cx 50")
        name_hit = next((n for n in c['names'] if words[:len(n.split())] == n.split()), None)
        if not name_hit: continue
        tail = words[len(name_hit.split()):]; tail_s = ' '.join(tail)
        if any((' ' in n and (' ' + n + ' ') in (' ' + tail_s + ' ')) or n in tail for n in c['not']): continue
        hits.append((c, name_hit))
    if not hits: return None, 'model not covered'
    best = max(len(h[1].split()) for h in hits)                # "grand cherokee" beats "cherokee"
    hits = [h for h in hits if len(h[1].split()) == best]
    for c, _ in hits:                                        # a word that names one generation, in the years it was sold beside the next
        g = c.get('genWords')
        if g and any(w in words for w in g['words']) and year in g['years']: return c['id'], 'generation word'
    if year is None:
        return (hits[0][0]['id'], 'only one generation') if len(hits) == 1 else (None, 'needs year')
    for c, _ in hits:
        if c['y0'] <= year <= c['y1']: return c['id'], 'match'
    return None, 'year not covered'
