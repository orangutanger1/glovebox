"""Builds lookup.json: how to find a car's picture from the free text the user typed (make, model, year).

lookup.json = {
  makes:  {alias: Make}                         # folded alias -> canonical make, e.g. "chevy" -> "Chevrolet"
  models: [{id, make, names, not, y0, y1, body}] # names/not are folded model prefixes (see match.py)
}
A car matches when the make matches, the folded model starts with one of `names`, no word in `not`
appears, and the year is in [y0, y1]. Anything else gets the body-type picture (body/ renders).
"""
import json, os, importlib.util as u
HERE = os.path.dirname(os.path.abspath(__file__))
def load(n, p):
    s = u.spec_from_file_location(n, p); m = u.module_from_spec(s); s.loader.exec_module(m); return m
CARS = load('l1', f'{HERE}/../batch1/list.py').CARS + load('l2', f'{HERE}/../batch2/list.py').CARS

MAKES = {  # extra spellings people type; canonical names are added automatically
    'Chevrolet': ['chevy', 'chev'], 'Volkswagen': ['vw', 'volks wagen'], 'Mercedes-Benz': ['mercedes', 'merc', 'benz'],
    'Ram': ['dodge ram'], 'Toyota': ['toyta'], 'Hyundai': ['hundai', 'hyundia'], 'Nissan': [], 'Ford': [],
}
# per model (by name in list.py): names = what people type for it; not = words that mean a different body or car
MODELS = {
    ('Ford', 'F-150'): (['f150', 'f 150'], ['lightning', 'raptor']),
    ('Chevrolet', 'Silverado 1500'): (['silverado'], ['2500', '3500', 'hd', 'classic', 'ev']),
    ('Ram', '1500'): (['1500', 'ram 1500', 'ram'], ['2500', '3500', 'trx', 'classic']),
    ('GMC', 'Sierra 1500'): (['sierra'], ['2500', '3500', 'hd', 'classic', 'ev']),
    ('Toyota', 'Tacoma'): (['tacoma'], []),
    ('Toyota', 'Tundra'): (['tundra'], []),
    ('Chevrolet', 'Colorado'): (['colorado'], []),
    ('Ford', 'Ranger'): (['ranger'], []),
    ('Nissan', 'Frontier'): (['frontier'], []),
    ('Toyota', 'RAV4'): (['rav4', 'rav 4'], []),
    ('Honda', 'CR-V'): (['crv', 'cr v'], []),
    ('Honda', 'HR-V'): (['hrv', 'hr v'], []),
    ('Nissan', 'Rogue'): (['rogue'], ['sport', 'select']),
    ('Chevrolet', 'Equinox'): (['equinox'], ['ev']),
    ('Ford', 'Explorer'): (['explorer'], ['sport trac']),
    ('Ford', 'Escape'): (['escape'], []),
    ('Ford', 'Expedition'): (['expedition'], []),
    ('Ford', 'Edge'): (['edge'], []),
    ('Jeep', 'Grand Cherokee'): (['grand cherokee', 'grandcherokee'], ['srt', 'trackhawk']),
    ('Jeep', 'Cherokee'): (['cherokee'], []),
    ('Jeep', 'Compass'): (['compass'], []),
    ('Jeep', 'Wrangler'): (['wrangler'], []),
    ('Toyota', 'Highlander'): (['highlander'], ['grand']),
    ('Toyota', '4Runner'): (['4runner', '4 runner', 'forerunner', 'four runner'], []),
    ('Mazda', 'CX-5'): (['cx5', 'cx 5'], []),
    ('Hyundai', 'Tucson'): (['tucson'], []),
    ('Hyundai', 'Santa Fe'): (['santa fe', 'santafe'], ['xl', 'sport']),
    ('Honda', 'Pilot'): (['pilot'], []),
    ('Subaru', 'Outback'): (['outback'], []),
    ('Subaru', 'Forester'): (['forester'], []),
    ('Subaru', 'Crosstrek'): (['crosstrek', 'xv crosstrek'], []),
    ('Chevrolet', 'Tahoe'): (['tahoe'], []),
    ('Chevrolet', 'Traverse'): (['traverse'], []),
    ('Tesla', 'Model Y'): (['model y', 'modely', 'y'], []),
    ('Tesla', 'Model 3'): (['model 3', 'model3', '3'], []),
    ('Dodge', 'Durango'): (['durango'], ['srt']),
    ('Kia', 'Sorento'): (['sorento'], []),
    ('Kia', 'Sportage'): (['sportage'], []),
    ('Kia', 'Telluride'): (['telluride'], []),
    ('Kia', 'Soul'): (['soul'], []),
    ('Kia', 'Forte'): (['forte'], ['5', 'koup', 'hatch', 'hatchback']),
    ('Nissan', 'Murano'): (['murano'], ['crosscabriolet']),
    ('Nissan', 'Pathfinder'): (['pathfinder'], []),
    ('Lexus', 'RX 350'): (['rx'], []),
    ('Toyota', 'Camry'): (['camry'], []),
    ('Honda', 'Civic'): (['civic'], ['hatch', 'hatchback', 'coupe', 'type r', 'si coupe']),
    ('Honda', 'Accord'): (['accord'], ['coupe', 'crosstour']),
    ('Toyota', 'Corolla'): (['corolla'], ['cross', 'hatch', 'hatchback', 'im']),
    ('Nissan', 'Altima'): (['altima'], ['coupe']),
    ('Ford', 'Fusion'): (['fusion'], []),
    ('Chevrolet', 'Malibu'): (['malibu'], []),
    ('Nissan', 'Sentra'): (['sentra'], []),
    ('Hyundai', 'Elantra'): (['elantra'], ['gt', 'coupe', 'touring']),
    ('Hyundai', 'Sonata'): (['sonata'], []),
    ('Chevrolet', 'Cruze'): (['cruze'], ['hatch', 'hatchback']),
    ('Toyota', 'Prius'): (['prius'], ['c', 'v', 'prime']),
    ('Honda', 'Odyssey'): (['odyssey'], []),
    ('Dodge', 'Grand Caravan'): (['grand caravan', 'grandcaravan', 'caravan'], []),
    ('Toyota', 'Sienna'): (['sienna'], []),
    ('Dodge', 'Charger'): (['charger'], []),
    ('Ford', 'Mustang'): (['mustang'], ['mach', 'mache', 'convertible']),
    ('Ford', 'Focus'): (['focus'], ['hatch', 'hatchback', 'st', 'rs', 'electric', 'wagon']),
    ('Volkswagen', 'Jetta'): (['jetta'], ['wagon', 'sportwagen']),
    ('BMW', '3 Series'): (['3 series', '3series', '3er', '320', '328', '330', '335', '340'], ['gt', 'gran turismo', 'wagon', 'touring', 'sports wagon', 'm3']),
}
# generation-specific words that override the year (the 2019 "Silverado 1500 LD" is the old truck)
# (the 2019 "Silverado 1500 LD" and the 2022 "Silverado/Sierra Limited" are the outgoing K2XX truck)
OVERRIDE = {'silverado-g3': {'words': ['ld', 'limited'], 'years': [2019, 2022]}, 'sierra-g3': {'words': ['limited'], 'years': [2019, 2022]}}

if __name__ == '__main__':
    import match as Mx
    makes = {}
    for c in CARS: makes[Mx.fold(c[1])] = c[1]
    for mk, al in MAKES.items():
        for a in al: makes[Mx.fold(a)] = mk
    models = []
    for cid, mk, model, y0, y1, body, _ in CARS:
        names, nots = MODELS[(mk, model)]
        models.append({'id': cid, 'make': mk, 'names': sorted({Mx.fold(n) for n in names}, key=lambda n: len(n.split()), reverse=True),
                       'not': [Mx.fold(n) for n in nots], 'y0': y0, 'y1': y1, 'body': body,
                       **({'genWords': OVERRIDE[cid]} if cid in OVERRIDE else {})})
    assert len(models) == 100 and len(MODELS) == len({(c[1], c[2]) for c in CARS})
    json.dump({'makes': makes, 'models': models}, open(f'{HERE}/lookup.json', 'w'), indent=1)
    print(len(makes), 'make spellings,', len(models), 'model-generations')
