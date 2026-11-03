# Top 60 US model-generations (MY2010+), weighted toward cars on the road now.
# (id, make, model, first MY, last MY, body, render label: year + trim + generation)
CARS = [
 # pickups
 ("f150-g12","Ford","F-150",2009,2014,"pickup","2012 Ford F-150 XLT SuperCrew, twelfth generation"),
 ("f150-g13","Ford","F-150",2015,2020,"pickup","2018 Ford F-150 XLT SuperCrew, thirteenth generation facelift"),
 ("f150-g14","Ford","F-150",2021,2026,"pickup","2021 Ford F-150 XLT SuperCrew, fourteenth generation"),
 ("silverado-g3","Chevrolet","Silverado 1500",2014,2018,"pickup","2017 Chevrolet Silverado 1500 LT Crew Cab, third generation (K2XX) facelift"),
 ("silverado-g4","Chevrolet","Silverado 1500",2019,2026,"pickup","2020 Chevrolet Silverado 1500 LT Crew Cab, fourth generation (T1XX)"),
 ("ram-g4","Ram","1500",2010,2018,"pickup","2015 Ram 1500 Big Horn Crew Cab, fourth generation (DS)"),
 ("ram-g5","Ram","1500",2019,2026,"pickup","2020 Ram 1500 Big Horn Crew Cab, fifth generation (DT)"),
 ("sierra-g4","GMC","Sierra 1500",2019,2026,"pickup","2020 GMC Sierra 1500 SLE Crew Cab, fourth generation"),
 ("tacoma-g3","Toyota","Tacoma",2016,2023,"pickup","2019 Toyota Tacoma SR5 Double Cab, third generation"),
 # SUVs
 ("rav4-xa40","Toyota","RAV4",2013,2018,"suv","2017 Toyota RAV4 LE, fourth generation (XA40) facelift"),
 ("rav4-xa50","Toyota","RAV4",2019,2025,"suv","2021 Toyota RAV4 XLE, fifth generation (XA50)"),
 ("crv-g4","Honda","CR-V",2012,2016,"suv","2015 Honda CR-V EX, fourth generation facelift"),
 ("crv-g5","Honda","CR-V",2017,2022,"suv","2019 Honda CR-V EX, fifth generation"),
 ("crv-g6","Honda","CR-V",2023,2026,"suv","2023 Honda CR-V EX, sixth generation"),
 ("rogue-t32","Nissan","Rogue",2014,2020,"suv","2018 Nissan Rogue SV, second generation (T32) facelift"),
 ("rogue-t33","Nissan","Rogue",2021,2026,"suv","2022 Nissan Rogue SV, third generation (T33)"),
 ("equinox-g2","Chevrolet","Equinox",2010,2017,"suv","2016 Chevrolet Equinox LT, second generation facelift"),
 ("equinox-g3","Chevrolet","Equinox",2018,2024,"suv","2020 Chevrolet Equinox LT, third generation"),
 ("explorer-g5","Ford","Explorer",2011,2019,"suv","2017 Ford Explorer XLT, fifth generation facelift"),
 ("explorer-g6","Ford","Explorer",2020,2026,"suv","2021 Ford Explorer XLT, sixth generation"),
 ("escape-g3","Ford","Escape",2013,2019,"suv","2017 Ford Escape SE, third generation facelift"),
 ("escape-g4","Ford","Escape",2020,2026,"suv","2021 Ford Escape SE, fourth generation"),
 ("grandcherokee-wk2","Jeep","Grand Cherokee",2011,2021,"suv","2017 Jeep Grand Cherokee Laredo, fourth generation (WK2) facelift"),
 ("wrangler-jk","Jeep","Wrangler",2007,2018,"suv","2015 Jeep Wrangler Unlimited Sport four-door, JK, hard top"),
 ("wrangler-jl","Jeep","Wrangler",2018,2026,"suv","2020 Jeep Wrangler Unlimited Sport four-door, JL, hard top"),
 ("highlander-xu50","Toyota","Highlander",2014,2019,"suv","2017 Toyota Highlander XLE, third generation (XU50) facelift"),
 ("highlander-xu70","Toyota","Highlander",2020,2026,"suv","2021 Toyota Highlander XLE, fourth generation (XU70)"),
 ("cx5-kf","Mazda","CX-5",2017,2025,"suv","2022 Mazda CX-5 Touring, second generation facelift (KF)"),
 ("tucson-tl","Hyundai","Tucson",2016,2021,"suv","2019 Hyundai Tucson SEL, third generation (TL) facelift"),
 ("pilot-g3","Honda","Pilot",2016,2022,"suv","2019 Honda Pilot EX-L, third generation facelift"),
 ("outback-g5","Subaru","Outback",2015,2019,"wagon","2017 Subaru Outback 2.5i Premium, fifth generation"),
 ("forester-sk","Subaru","Forester",2019,2024,"suv","2020 Subaru Forester Premium, fifth generation (SK)"),
 ("crosstrek-g2","Subaru","Crosstrek",2018,2023,"suv","2019 Subaru Crosstrek Premium, second generation"),
 ("tahoe-g4","Chevrolet","Tahoe",2015,2020,"suv","2018 Chevrolet Tahoe LT, fourth generation (GMTK2UC)"),
 ("modely","Tesla","Model Y",2020,2024,"suv","2022 Tesla Model Y Long Range"),
 ("edge-g2","Ford","Edge",2015,2024,"suv","2019 Ford Edge SEL, second generation facelift"),
 ("4runner-n280","Toyota","4Runner",2010,2024,"suv","2018 Toyota 4Runner SR5, fifth generation (N280)"),
 # cars
 ("camry-xv50","Toyota","Camry",2012,2017,"sedan","2015 Toyota Camry LE, seventh generation (XV50) facelift"),
 ("camry-xv70","Toyota","Camry",2018,2024,"sedan","2019 Toyota Camry LE, eighth generation (XV70)"),
 ("civic-g9","Honda","Civic",2012,2015,"sedan","2014 Honda Civic LX sedan, ninth generation facelift"),
 ("civic-g10","Honda","Civic",2016,2021,"sedan","2018 Honda Civic LX sedan, tenth generation"),
 ("civic-g11","Honda","Civic",2022,2026,"sedan","2023 Honda Civic EX sedan, eleventh generation"),
 ("accord-g9","Honda","Accord",2013,2017,"sedan","2016 Honda Accord EX sedan, ninth generation facelift"),
 ("accord-g10","Honda","Accord",2018,2022,"sedan","2019 Honda Accord Sport sedan, tenth generation"),
 ("corolla-e170","Toyota","Corolla",2014,2019,"sedan","2017 Toyota Corolla LE sedan, eleventh generation (E170) facelift"),
 ("corolla-e210","Toyota","Corolla",2020,2026,"sedan","2021 Toyota Corolla LE sedan, twelfth generation (E210)"),
 ("altima-l33","Nissan","Altima",2013,2018,"sedan","2016 Nissan Altima 2.5 SV, fifth generation (L33) facelift"),
 ("altima-l34","Nissan","Altima",2019,2026,"sedan","2020 Nissan Altima 2.5 SV, sixth generation (L34)"),
 ("fusion-g2","Ford","Fusion",2013,2020,"sedan","2017 Ford Fusion SE, second generation facelift"),
 ("malibu-g9","Chevrolet","Malibu",2016,2024,"sedan","2019 Chevrolet Malibu LT, ninth generation facelift"),
 ("sentra-b17","Nissan","Sentra",2013,2019,"sedan","2017 Nissan Sentra SV, seventh generation (B17) facelift"),
 ("elantra-ad","Hyundai","Elantra",2017,2020,"sedan","2018 Hyundai Elantra SEL, sixth generation (AD)"),
 ("elantra-cn7","Hyundai","Elantra",2021,2026,"sedan","2022 Hyundai Elantra SEL, seventh generation (CN7)"),
 ("sonata-lf","Hyundai","Sonata",2015,2019,"sedan","2016 Hyundai Sonata SE, seventh generation (LF)"),
 ("cruze-g2","Chevrolet","Cruze",2016,2019,"sedan","2017 Chevrolet Cruze LT sedan, second generation"),
 ("model3","Tesla","Model 3",2017,2023,"sedan","2021 Tesla Model 3"),
 ("prius-xw50","Toyota","Prius",2016,2022,"hatchback","2019 Toyota Prius, fourth generation (XW50) facelift"),
 # minivans
 ("odyssey-g5","Honda","Odyssey",2018,2026,"minivan","2021 Honda Odyssey EX-L, fifth generation facelift"),
 ("grandcaravan-g5","Dodge","Grand Caravan",2011,2020,"minivan","2016 Dodge Grand Caravan SXT, fifth generation"),
 ("sienna-xl30","Toyota","Sienna",2011,2020,"minivan","2018 Toyota Sienna LE, third generation (XL30) facelift"),
]
assert len(CARS) == 60 and len({c[0] for c in CARS}) == 60
STYLE = ("Photorealistic studio product photograph on a seamless warm off-white paper background (#F3F1EC), soft even studio light from above, "
 "soft contact shadow under the tyres. Front three-quarter view: the front of the vehicle faces toward the lower LEFT of the frame, camera at headlight "
 "height, whole vehicle in frame with margin, vehicle fills about 80% of the width. Paint: glossy medium emerald green solid factory paint (#2F8F5B) "
 "on every body-colour panel including bumper body-colour parts and mirror caps, with natural studio reflections and shading; glass, tyres, wheels, "
 "grille, lights, black plastic cladding and chrome trim keep their real colours. Exact production proportions, grille, headlights, window line, "
 "wheel design and trim of the real model and model year. No brand emblems or logos anywhere: the grille pattern continues where the emblem would be. "
 "No lettering, no licence plates, no text, no people.")
def prompt(c, extra=""): return f"A single {c[6]}. {extra} {STYLE}"
