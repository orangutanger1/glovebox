"""Messy real-world inputs -> expected picture. Run: python3 test_match.py"""
from match import pick
CASES = [
 # (make, model, year, name, expected id or None)
 ('Ford', 'F-150', 2018, '', 'f150-g13'), ('ford', 'f150 xlt', 2012, '', 'f150-g12'), ('FORD', 'F 150 Lariat SuperCrew', 2022, '', 'f150-g14'),
 ('Ford', 'F-250', 2018, '', None), ('Ford', 'F-150 Lightning', 2023, '', None), ('Ford', 'F150', 2008, '', None),
 ('Chevy', 'Silverado', 2016, '', 'silverado-g3'), ('Chevrolet', 'Silverado 1500 LT Z71', 2021, '', 'silverado-g4'),
 ('Chevrolet', 'Silverado 1500 LD', 2019, '', 'silverado-g3'), ('Chevrolet', 'Silverado 1500 Limited', 2022, '', 'silverado-g3'),
 ('Chevrolet', 'Silverado 2500HD', 2020, '', None), ('chevy', 'silverado', 2010, '', 'silverado-g2'),
 ('Dodge', 'Ram 1500', 2014, '', 'ram-g4'), ('RAM', '1500 Big Horn', 2021, '', 'ram-g5'), ('Ram', '2500', 2021, '', None), ('Ram', 'Ram 1500 Classic', 2020, '', None),
 ('GMC', 'Sierra 1500', 2016, '', 'sierra-g3'), ('GMC', 'Sierra', 2020, '', 'sierra-g4'), ('GMC', 'Sierra 2500 HD', 2020, '', None),
 ('Toyota', 'Tacoma', 2014, '', 'tacoma-g2'), ('Toyota', 'Tacoma TRD Off-Road', 2019, '', 'tacoma-g3'), ('Toyota', 'Tundra', 2023, '', 'tundra-g3'),
 ('Toyota', 'RAV4', 2019, '', 'rav4-xa50'), ('toyota', 'rav 4 hybrid xle', 2017, '', 'rav4-xa40'), ('Toyota', 'Rav4', 2009, '', 'rav4-xa30'),
 ('Honda', 'CR-V', 2018, '', 'crv-g5'), ('honda', 'crv ex-l', 2015, '', 'crv-g4'), ('Honda', 'CRV', 2024, '', 'crv-g6'), ('Honda', 'HR-V', 2018, '', 'hrv-g1'),
 ('Nissan', 'Rogue', 2017, '', 'rogue-t32'), ('Nissan', 'Rogue Sport', 2019, '', None), ('Nissan', 'Rogue SV', 2023, '', 'rogue-t33'),
 ('Jeep', 'Grand Cherokee', 2016, '', 'grandcherokee-wk2'), ('Jeep', 'Grand Cherokee L', 2022, '', 'grandcherokee-wl'),
 ('Jeep', 'Cherokee', 2016, '', 'cherokee-kl'), ('Jeep', 'Cherokee Latitude', 2020, '', 'cherokee-kl2'), ('Jeep', 'Wrangler Unlimited', 2016, '', 'wrangler-jk'),
 ('Jeep', 'Wrangler', 2019, '', 'wrangler-jl'), ('Jeep', 'Compass', 2018, '', 'compass-mp'),
 ('Toyota', '4Runner', 2015, '', '4runner-n280'), ('Toyota', '4 Runner SR5', 2021, '', '4runner-n280'),
 ('Mazda', 'CX-5', 2015, '', 'cx5-ke'), ('Mazda', 'cx5', 2020, '', 'cx5-kf'), ('Mazda', 'CX-50', 2023, '', None), ('Mazda', 'CX-9', 2018, '', None),
 ('Hyundai', 'Santa Fe', 2020, '', 'santafe-tm'), ('Hyundai', 'Santa Fe XL', 2019, '', None), ('Hyundai', 'Elantra GT', 2019, '', None), ('Hyundai', 'Elantra', 2019, '', 'elantra-ad'),
 ('Subaru', 'Outback', 2017, '', 'outback-g5'), ('Subaru', 'Outback', 2022, '', 'outback-g6'), ('Subaru', 'Crosstrek', 2019, '', 'crosstrek-g2'), ('Subaru', 'XV Crosstrek', 2014, '', None),
 ('Tesla', 'Model 3', 2020, '', 'model3'), ('Tesla', 'Y', 2022, '', 'modely'), ('Tesla', 'Model S', 2020, '', None),
 ('Toyota', 'Camry', 2015, '', 'camry-xv50'), ('Toyota', 'Camry SE', 2020, '', 'camry-xv70'), ('Toyota', 'Camry', 2008, '', None),
 ('Honda', 'Civic', 2017, '', 'civic-g10'), ('Honda', 'Civic Hatchback', 2017, '', None), ('Honda', 'Civic Si', 2018, '', 'civic-g10'), ('Honda', 'Civic Type R', 2018, '', None),
 ('Honda', 'Civic', 2009, '', 'civic-g8'), ('Honda', 'Accord', 2010, '', 'accord-g8'), ('Honda', 'Accord Crosstour', 2011, '', None), ('Honda', 'Accord Sport 2.0T', 2020, '', 'accord-g10'),
 ('Toyota', 'Corolla', 2011, '', 'corolla-e140'), ('Toyota', 'Corolla Cross', 2023, '', None), ('Toyota', 'Corolla Hatchback', 2020, '', None), ('Toyota', 'Corolla LE', 2022, '', 'corolla-e210'),
 ('Toyota', 'Prius', 2018, '', 'prius-xw50'), ('Toyota', 'Prius c', 2018, '', None), ('Toyota', 'Prius Prime', 2018, '', None),
 ('Dodge', 'Grand Caravan', 2015, '', 'grandcaravan-g5'), ('Dodge', 'Caravan', 2015, '', 'grandcaravan-g5'), ('Dodge', 'Charger', 2019, '', 'charger-ld'),
 ('Ford', 'Mustang', 2019, '', 'mustang-s550'), ('Ford', 'Mustang Mach-E', 2022, '', None), ('Ford', 'Mustang GT Convertible', 2019, '', None),
 ('Ford', 'Focus', 2015, '', 'focus-g3'), ('Ford', 'Focus ST', 2015, '', None), ('Ford', 'Focus SE Hatchback', 2016, '', None),
 ('VW', 'Jetta', 2020, '', 'jetta-mk7'), ('Volkswagen', 'Jetta GLI', 2021, '', 'jetta-mk7'), ('Volkswagen', 'Jetta', 2015, '', None),
 ('BMW', '328i', 2014, '', 'bmw3-f30'), ('BMW', '3 Series', 2017, '', 'bmw3-f30'), ('BMW', '330i', 2020, '', None), ('BMW', '328i GT', 2015, '', None), ('BMW', 'M3', 2016, '', None),
 ('Lexus', 'RX 350', 2018, '', 'rx-al20'), ('Lexus', 'RX350L', 2020, '', 'rx-al20'), ('Lexus', 'ES 350', 2018, '', None),
 ('Kia', 'Soul', 2021, '', 'soul-sk3'), ('Kia', 'Forte', 2020, '', 'forte-bd'), ('Kia', 'Forte5', 2020, '', None), ('Kia', 'Optima', 2018, '', None),
 # make typed with the model, missing make, name only, missing year, uncovered makes
 ('Toyota Camry', '', 2019, '', 'camry-xv70'), ('', '', None, '2017 Honda Civic', 'civic-g10'), ('', 'Civic', 2017, 'My Honda Civic', None),
 ('Honda', 'Odyssey', None, '', 'odyssey-g5'), ('Honda', 'Civic', None, '', None), ('Tesla', 'Model Y', None, '', 'modely'),
 ('Chevrolet Silverado', '1500 LT', 2017, '', 'silverado-g3'), ('Toyota Camry', 'SE', 2016, '', 'camry-xv50'), ('Mercedes-Benz', 'C300', 2018, '', None),
 ('Chevy', 'Tahoe Z71', 2019, '', 'tahoe-g4'), ('Ford', 'Explorer XLT', 2012, '', 'explorer-g5'), ('Jeep', 'Grand Cherokee SRT', 2018, '', None), (' honda ', ' accord  ', 2014, '', 'accord-g9'),
 ('Subaru', 'Impreza', 2019, '', None), ('Volvo', 'XC90', 2019, '', None), ('Škoda', 'Octavia', 2019, '', None), ('', '', None, 'Blue Beast', None),
]
bad = 0
for mk, md, y, nm, want in CASES:
    got, why = pick(mk, md, y, nm)
    if got != want: bad += 1; print(f'FAIL {mk!r} {md!r} {y} {nm!r}: got {got} ({why}), want {want}')
print(f'{len(CASES) - bad}/{len(CASES)} pass')
