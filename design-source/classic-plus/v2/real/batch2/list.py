# Batch 2: the next 40 US model-generations by vehicles in operation, after batch 1's 60.
# Older generations of batch-1 models still common on the road, plus Kia, VW, Lexus, BMW.
# (id, make, model, first MY, last MY, body, render label: year + trim + generation)
import os, importlib.util as _u
_s = _u.spec_from_file_location('batch1_list', os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'batch1', 'list.py'))
_b1 = _u.module_from_spec(_s); _s.loader.exec_module(_b1)
STYLE, prompt = _b1.STYLE, _b1.prompt  # same style and key paint as batch 1
CARS = [
 # pickups
 ("silverado-g2","Chevrolet","Silverado 1500",2007,2013,"pickup","2011 Chevrolet Silverado 1500 LT Crew Cab, second generation (GMT900)"),
 ("sierra-g3","GMC","Sierra 1500",2014,2018,"pickup","2016 GMC Sierra 1500 SLE Crew Cab, third generation (K2XX)"),
 ("tundra-g2","Toyota","Tundra",2014,2021,"pickup","2018 Toyota Tundra SR5 CrewMax, second generation facelift"),
 ("tundra-g3","Toyota","Tundra",2022,2026,"pickup","2022 Toyota Tundra SR5 CrewMax, third generation"),
 ("tacoma-g2","Toyota","Tacoma",2005,2015,"pickup","2013 Toyota Tacoma Double Cab, second generation facelift"),
 ("colorado-g2","Chevrolet","Colorado",2015,2022,"pickup","2018 Chevrolet Colorado LT Crew Cab, second generation"),
 ("ranger-p703","Ford","Ranger",2019,2023,"pickup","2020 Ford Ranger XLT SuperCrew (2019-2023 US model)"),
 ("frontier-d40","Nissan","Frontier",2005,2021,"pickup","2016 Nissan Frontier SV Crew Cab, second generation (D40)"),
 # SUVs
 ("rav4-xa30","Toyota","RAV4",2006,2012,"suv","2010 Toyota RAV4, third generation (XA30) facelift"),
 ("crv-g3","Honda","CR-V",2007,2011,"suv","2010 Honda CR-V EX, third generation facelift"),
 ("hrv-g1","Honda","HR-V",2016,2022,"suv","2019 Honda HR-V EX (2016-2022 US model)"),
 ("cherokee-kl","Jeep","Cherokee",2014,2018,"suv","2016 Jeep Cherokee Latitude, KL, original front with slim upper running lights and separate lower headlights"),
 ("cherokee-kl2","Jeep","Cherokee",2019,2023,"suv","2019 Jeep Cherokee Latitude, KL facelift with single conventional headlights"),
 ("compass-mp","Jeep","Compass",2017,2026,"suv","2019 Jeep Compass Latitude, second generation (MP)"),
 ("grandcherokee-wl","Jeep","Grand Cherokee",2022,2026,"suv","2022 Jeep Grand Cherokee Laredo, fifth generation (WL), two-row"),
 ("traverse-g2","Chevrolet","Traverse",2018,2023,"suv","2019 Chevrolet Traverse LT, second generation"),
 ("tahoe-g5","Chevrolet","Tahoe",2021,2026,"suv","2021 Chevrolet Tahoe LT, fifth generation"),
 ("expedition-u553","Ford","Expedition",2018,2026,"suv","2019 Ford Expedition XLT, fourth generation"),
 ("durango-wd","Dodge","Durango",2014,2026,"suv","2018 Dodge Durango SXT, third generation (WD) facelift"),
 ("santafe-tm","Hyundai","Santa Fe",2019,2023,"suv","2020 Hyundai Santa Fe SEL, fourth generation (TM)"),
 ("tucson-nx4","Hyundai","Tucson",2022,2026,"suv","2022 Hyundai Tucson SEL, fourth generation (NX4)"),
 ("sorento-um","Kia","Sorento",2016,2020,"suv","2018 Kia Sorento LX, third generation (UM)"),
 ("sportage-ql","Kia","Sportage",2017,2022,"suv","2019 Kia Sportage LX, fourth generation (QL)"),
 ("telluride","Kia","Telluride",2020,2026,"suv","2021 Kia Telluride EX, first generation"),
 ("soul-sk3","Kia","Soul",2020,2026,"hatchback","2021 Kia Soul LX, third generation (SK3)"),
 ("murano-z52","Nissan","Murano",2015,2024,"suv","2017 Nissan Murano SV, third generation (Z52)"),
 ("pathfinder-r52","Nissan","Pathfinder",2013,2020,"suv","2018 Nissan Pathfinder SV, fourth generation (R52) facelift"),
 ("outback-g6","Subaru","Outback",2020,2025,"wagon","2021 Subaru Outback Premium, sixth generation"),
 ("forester-sj","Subaru","Forester",2014,2018,"suv","2016 Subaru Forester 2.5i Premium, fourth generation (SJ)"),
 ("cx5-ke","Mazda","CX-5",2013,2016,"suv","2016 Mazda CX-5 Touring, first generation (KE) facelift"),
 ("rx-al20","Lexus","RX 350",2016,2022,"suv","2018 Lexus RX 350, fourth generation (AL20)"),
 # cars
 ("corolla-e140","Toyota","Corolla",2009,2013,"sedan","2011 Toyota Corolla LE sedan, tenth generation (E140) facelift"),
 ("civic-g8","Honda","Civic",2006,2011,"sedan","2010 Honda Civic LX sedan, eighth generation facelift"),
 ("accord-g8","Honda","Accord",2008,2012,"sedan","2011 Honda Accord EX sedan, eighth generation facelift"),
 ("charger-ld","Dodge","Charger",2015,2023,"sedan","2017 Dodge Charger SXT, seventh generation (LD) facelift"),
 ("mustang-s550","Ford","Mustang",2015,2023,"coupe","2018 Ford Mustang EcoBoost fastback, sixth generation (S550) facelift"),
 ("focus-g3","Ford","Focus",2012,2018,"sedan","2016 Ford Focus SE sedan, third generation facelift"),
 ("jetta-mk7","Volkswagen","Jetta",2019,2026,"sedan","2020 Volkswagen Jetta SE, seventh generation"),
 ("forte-bd","Kia","Forte",2019,2024,"sedan","2020 Kia Forte LXS, third generation (BD)"),
 ("bmw3-f30","BMW","3 Series",2012,2018,"sedan","2016 BMW 328i sedan, sixth generation (F30) facelift"),
]
assert len(CARS) == 40 and len({c[0] for c in CARS}) == 40
