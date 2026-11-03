"""Factory paints for batch 2, merged with batch 1's palettes. Same rules as batch1/paints.py
(US names, daylight swatch hex for tinting, finish; common colours per generation; "Another colour"
always closes the picker). Writes ../paints.json covering every model in batch 1 and batch 2."""
import json, os, importlib.util as u
HERE = os.path.dirname(os.path.abspath(__file__))
def load(name, path):
    s = u.spec_from_file_location(name, path); m = u.module_from_spec(s); s.loader.exec_module(m); return m
P1 = load('b1paints', os.path.join(HERE, '..', 'batch1', 'paints.py'))
M = P1.M
def add(make, rows):
    M.setdefault(make, {})
    for pid, n, h, f in rows:
        assert pid not in M[make] or M[make][pid]['name'] == n, (make, pid)
        M[make][pid] = {'name': n, 'hex': h, 'finish': f}

add('Toyota', [
    ('silver-streak', 'Silver Streak Mica', '#A9ACAE', 'pearl'),
    ('pyrite', 'Pyrite Mica', '#9C8E6E', 'pearl'),
    ('speedway-blue', 'Speedway Blue', '#2A55A0', 'metallic'),
    ('spruce', 'Spruce Mica', '#3A4A3C', 'pearl'),
    ('pacific-blue', 'Pacific Blue Metallic', '#2E4A6E', 'metallic'),
    ('sandy-beach', 'Sandy Beach Metallic', '#A89C82', 'metallic'),
    ('everglade', 'Everglade Metallic', '#3F5446', 'metallic'),
    ('solar-octane', 'Solar Octane', '#E06A1C', 'solid'),
])
add('Lexus', [
    ('eminent-white', 'Eminent White Pearl', '#EFEEE9', 'tricoat'),
    ('silver-lining', 'Silver Lining Metallic', '#B4B7B9', 'metallic'),
    ('atomic-silver', 'Atomic Silver', '#9FA2A4', 'metallic'),
    ('nebula-gray', 'Nebula Gray Pearl', '#6A6D70', 'pearl'),
    ('obsidian', 'Obsidian', '#0F1011', 'solid'),
    ('caviar', 'Caviar', '#17181A', 'pearl'),
    ('matador-red', 'Matador Red Mica', '#7E141C', 'pearl'),
    ('nightfall', 'Nightfall Mica', '#1E2638', 'pearl'),
    ('autumn-shimmer', 'Autumn Shimmer', '#6A4E3C', 'metallic'),
    ('satin-cashmere', 'Satin Cashmere Metallic', '#C2B8A4', 'metallic'),
])
add('Honda', [
    ('glacier-blue', 'Glacier Blue Metallic', '#6F8BA6', 'metallic'),
    ('royal-blue', 'Royal Blue Pearl', '#202D4E', 'pearl'),
    ('tango-red', 'Tango Red Pearl', '#7C1820', 'pearl'),
    ('opal-sage', 'Opal Sage Metallic', '#8C927F', 'metallic'),
    ('milano-red', 'Milano Red', '#B5141E', 'solid'),
    ('misty-green', 'Misty Green Pearl', '#7F9286', 'pearl'),
    ('orangeburst', 'Orangeburst Metallic', '#C1561E', 'metallic'),
    ('atomic-blue', 'Atomic Blue Metallic', '#2E4D8A', 'metallic'),
    ('bold-beige', 'Bold Beige Metallic', '#A8997F', 'metallic'),
    ('celestial-blue', 'Celestial Blue Metallic', '#3F5672', 'metallic'),
])
add('Nissan', [
    ('lava-red', 'Lava Red', '#A8161E', 'solid'),
    ('forged-copper', 'Forged Copper Metallic', '#7A4A30', 'metallic'),
    ('arctic-blue', 'Arctic Blue Metallic', '#3A5E86', 'metallic'),
    ('pacific-sunset', 'Pacific Sunset Metallic', '#9A4E2E', 'metallic'),
    ('java', 'Java Metallic', '#3D3029', 'metallic'),
])
add('Ford', [
    ('hot-pepper-red', 'Hot Pepper Red Metallic Tinted Clearcoat', '#8E1C1E', 'tricoat'),
    ('saber', 'Saber', '#E0B020', 'solid'),
    ('cactus-gray', 'Cactus Gray', '#8A8E86', 'solid'),
    ('kona-blue', 'Kona Blue Metallic', '#1F3A78', 'metallic'),
    ('orange-fury', 'Orange Fury Metallic Tri-Coat', '#D2561C', 'tricoat'),
    ('triple-yellow', 'Triple Yellow Tri-Coat', '#F0C21E', 'tricoat'),
    ('grabber-blue', 'Grabber Blue', '#2E6EC0', 'solid'),
    ('grabber-lime', 'Grabber Lime', '#A8C83A', 'solid'),
    ('twister-orange', 'Twister Orange Metallic Tri-Coat', '#D8641E', 'tricoat'),
    ('blue-candy', 'Blue Candy Metallic Tinted Clearcoat', '#1F3E84', 'tricoat'),
    ('tectonic', 'Tectonic Metallic', '#55575A', 'metallic'),
    ('tiger-eye', 'Tiger Eye Metallic', '#8C5A2E', 'metallic'),
])
add('Chevrolet', [
    ('sheer-silver', 'Sheer Silver Metallic', '#B2B5B7', 'metallic'),
    ('blue-granite', 'Blue Granite Metallic', '#4C5868', 'metallic'),
    ('victory-red', 'Victory Red', '#B8191E', 'solid'),
    ('deep-ruby', 'Deep Ruby Metallic', '#5E1A22', 'metallic'),
    ('imperial-blue', 'Imperial Blue Metallic', '#24345A', 'metallic'),
    ('mocha-steel', 'Mocha Steel Metallic', '#6A5C50', 'metallic'),
    ('taupe-gray', 'Taupe Gray Metallic', '#7E776C', 'metallic'),
    ('empire-beige', 'Empire Beige Metallic', '#A8997E', 'metallic'),
    ('midnight-blue', 'Midnight Blue Metallic', '#1F2638', 'metallic'),
])
add('GMC', [
    ('iridium', 'Iridium Metallic', '#5E6165', 'metallic'),
    ('dark-slate', 'Dark Slate Metallic', '#4A5056', 'metallic'),
    ('fire-red', 'Fire Red', '#B5181E', 'solid'),
    ('crimson-red', 'Crimson Red Tintcoat', '#6E1520', 'tricoat'),
    ('stone-blue', 'Stone Blue Metallic', '#3E4C5E', 'metallic'),
    ('bronze-alloy', 'Bronze Alloy Metallic', '#7A6650', 'metallic'),
])
add('Dodge', [
    ('vice-white', 'Vice White', '#EFEFEC', 'solid'),
    ('destroyer-gray', 'Destroyer Gray', '#6E7276', 'solid'),
    ('triple-nickel', 'Triple Nickel', '#9DA0A2', 'metallic'),
    ('db-black', 'DB Black', '#101112', 'solid'),
    ('torred', 'TorRed', '#C81E1E', 'solid'),
    ('reactor-blue', 'Reactor Blue', '#2E5E9E', 'pearl'),
    ('indigo-blue', 'IndiGo Blue', '#2C52A6', 'solid'),
    ('b5-blue', 'B5 Blue', '#2E78C0', 'pearl'),
    ('go-mango', 'Go Mango', '#E0601E', 'solid'),
    ('plum-crazy', 'Plum Crazy', '#4E2A6E', 'pearl'),
    ('sublime', 'Sublime', '#9CC43A', 'solid'),
    ('frostbite', 'Frostbite', '#2E5AA8', 'solid'),
])
add('Jeep', [
    ('olive-green', 'Olive Green Pearl', '#4E5440', 'pearl'),
    ('light-brownstone', 'Light Brownstone Pearl', '#8C7A64', 'pearl'),
    ('spitfire-orange', 'Spitfire Orange', '#D2581C', 'solid'),
    ('slate-blue', 'Slate Blue Pearl', '#3E4E66', 'pearl'),
    ('redline', 'Redline Pearl', '#A0141E', 'tricoat'),
    ('jazz-blue', 'Jazz Blue Pearl', '#2A3E70', 'pearl'),
    ('laser-blue', 'Laser Blue Pearl', '#2E5AA0', 'pearl'),
    ('silver-zynith', 'Silver Zynith', '#B0B3B6', 'metallic'),
    ('baltic-gray', 'Baltic Gray Metallic', '#6E7478', 'metallic'),
    ('rocky-mountain', 'Rocky Mountain Pearl', '#2C3E5A', 'pearl'),
])
add('Hyundai', [
    ('twilight-black', 'Twilight Black', '#121315', 'pearl'),
    ('rainforest', 'Rainforest', '#3E4A3A', 'metallic'),
    ('lava-orange', 'Lava Orange', '#C2561E', 'metallic'),
    ('stormy-sea', 'Stormy Sea', '#3C4E66', 'metallic'),
    ('earthy-bronze', 'Earthy Bronze', '#6E5A44', 'metallic'),
    ('serenity-white', 'Serenity White Pearl', '#EEEDE7', 'pearl'),
    ('amazon-gray', 'Amazon Gray', '#5E6662', 'metallic'),
])
add('Subaru', [
    ('brilliant-bronze', 'Brilliant Bronze Metallic', '#7A6048', 'metallic'),
    ('cinnamon-brown', 'Cinnamon Brown Pearl', '#5E3E2E', 'pearl'),
    ('northern-blue', 'Northern Blue Pearl', '#2E4A6E', 'pearl'),
    ('dark-gray', 'Dark Gray Metallic', '#55585C', 'metallic'),
    ('quartz-blue', 'Quartz Blue Pearl', '#3A5584', 'pearl'),
    ('jasmine-green', 'Jasmine Green Metallic', '#3E4E3E', 'metallic'),
    ('burnished-bronze', 'Burnished Bronze Metallic', '#6E5644', 'metallic'),
])
add('Mazda', [
    ('crystal-white-pearl', 'Crystal White Pearl Mica', '#EEEDE7', 'pearl'),
    ('liquid-silver', 'Liquid Silver Metallic', '#B0B3B5', 'metallic'),
    ('meteor-gray', 'Meteor Gray Mica', '#5E6164', 'pearl'),
    ('soul-red', 'Soul Red Metallic', '#8A1218', 'tricoat'),
    ('blue-reflex', 'Blue Reflex Mica', '#2A4E8E', 'pearl'),
])
add('Kia', [
    ('clear-white', 'Clear White', '#F0F0EE', 'solid'),
    ('snow-white-pearl', 'Snow White Pearl', '#EEEDE7', 'pearl'),
    ('glacial-white', 'Glacial White Pearl', '#EDEDE8', 'pearl'),
    ('sparkling-silver', 'Sparkling Silver', '#B2B5B7', 'metallic'),
    ('silky-silver', 'Silky Silver', '#B1B4B6', 'metallic'),
    ('everlasting-silver', 'Everlasting Silver', '#ABAEB0', 'metallic'),
    ('titanium-silver', 'Titanium Silver', '#8C8F91', 'metallic'),
    ('platinum-graphite', 'Platinum Graphite', '#5E6063', 'metallic'),
    ('steel-gray', 'Steel Gray', '#5A5D60', 'metallic'),
    ('gravity-gray', 'Gravity Gray', '#5A5E62', 'metallic'),
    ('platinum-gray', 'Platinum Gray', '#7E8184', 'metallic'),
    ('ebony-black', 'Ebony Black', '#0F1011', 'solid'),
    ('aurora-black', 'Aurora Black Pearl', '#121315', 'pearl'),
    ('cherry-black', 'Cherry Black', '#1A1214', 'pearl'),
    ('black-cherry', 'Black Cherry', '#3A1A20', 'metallic'),
    ('remington-red', 'Remington Red', '#8A1820', 'metallic'),
    ('hyper-red', 'Hyper Red', '#9E1A20', 'metallic'),
    ('inferno-red', 'Inferno Red', '#A3151E', 'solid'),
    ('currant-red', 'Currant Red', '#7A1A22', 'metallic'),
    ('sangria', 'Sangria', '#5A1A26', 'metallic'),
    ('pacific-blue', 'Pacific Blue', '#2A4A78', 'metallic'),
    ('gravity-blue', 'Gravity Blue', '#2A3550', 'metallic'),
    ('neptune-blue', 'Neptune Blue', '#2E5EA0', 'solid'),
    ('deep-sea-blue', 'Deep Sea Blue', '#24324E', 'metallic'),
    ('undersea', 'Undersea', '#3A5E66', 'solid'),
    ('dark-moss', 'Dark Moss', '#4A4E40', 'metallic'),
    ('mojave-sand', 'Mojave Sand', '#A8987C', 'solid'),
    ('burnished-copper', 'Burnished Copper', '#7A4E36', 'metallic'),
])
add('Volkswagen', [
    ('pure-white', 'Pure White', '#F0F0EE', 'solid'),
    ('pyrite-silver', 'Pyrite Silver Metallic', '#B3B3AE', 'metallic'),
    ('platinum-gray', 'Platinum Gray Metallic', '#6A6D70', 'metallic'),
    ('black', 'Black', '#0E0E0F', 'solid'),
    ('deep-black-pearl', 'Deep Black Pearl', '#141518', 'pearl'),
    ('tornado-red', 'Tornado Red', '#B5161E', 'solid'),
    ('kings-red', 'Kings Red Metallic', '#7E1520', 'metallic'),
    ('silk-blue', 'Silk Blue Metallic', '#2E4E7E', 'metallic'),
    ('habanero-orange', 'Habanero Orange Metallic', '#C2581E', 'metallic'),
])
add('BMW', [
    ('alpine-white', 'Alpine White', '#F0F0EE', 'solid'),
    ('mineral-white', 'Mineral White Metallic', '#E9E8E2', 'metallic'),
    ('glacier-silver', 'Glacier Silver Metallic', '#B6B9BB', 'metallic'),
    ('platinum-silver', 'Platinum Silver Metallic', '#A6A8A8', 'metallic'),
    ('mineral-grey', 'Mineral Grey Metallic', '#55595D', 'metallic'),
    ('black-sapphire', 'Black Sapphire Metallic', '#121316', 'metallic'),
    ('jet-black', 'Jet Black', '#0D0D0E', 'solid'),
    ('melbourne-red', 'Melbourne Red Metallic', '#6E1520', 'metallic'),
    ('estoril-blue', 'Estoril Blue Metallic', '#24427E', 'metallic'),
    ('mediterranean-blue', 'Mediterranean Blue Metallic', '#2E4A6A', 'metallic'),
    ('imperial-blue', 'Imperial Blue Brilliant Effect', '#1E2A4E', 'metallic'),
    ('sparkling-brown', 'Sparkling Brown Metallic', '#4A3A30', 'metallic'),
])

C = {
    # --- pickups
    'silverado-g2': 'summit-white white-diamond sheer-silver graphite blue-granite taupe-gray black victory-red deep-ruby imperial-blue mocha-steel',
    'sierra-g3': 'summit-white white-frost quicksilver iridium dark-slate onyx-black fire-red crimson-red stone-blue bronze-alloy',
    'tundra-g2': 'super-white blizzard-pearl silver-sky magnetic-gray midnight-black barcelona-red cement quicksand inferno voodoo-blue army-green',
    'tundra-g3': 'wind-chill-pearl ice-cap celestial-silver magnetic-gray midnight-black supersonic-red blueprint lunar-rock army-green solar-octane',
    'tacoma-g2': 'super-white silver-streak magnetic-gray black-sand barcelona-red pyrite speedway-blue nautical-blue spruce quicksand',
    'colorado-g2': 'summit-white silver-ice satin-steel shadow-gray graphite black red-hot cajun-red kinetic-blue pacific-blue deepwood-green',
    'ranger-p703': 'oxford-white iconic-silver carbonized-gray shadow-black race-red hot-pepper-red lightning-blue velocity-blue saber cactus-gray',
    'frontier-d40': 'glacier-white brilliant-silver gun-metallic magnetic-black super-black lava-red cayenne-red forged-copper arctic-blue',
    # --- SUVs
    'rav4-xa30': 'super-white blizzard-pearl classic-silver magnetic-gray black barcelona-red pacific-blue sandy-beach everglade',
    'crv-g3': 'taffeta-white white-diamond alabaster-silver polished-metal urban-titanium crystal-black tango-red royal-blue glacier-blue opal-sage',
    'hrv-g1': 'white-orchid platinum-white lunar-silver modern-steel crystal-black milano-red aegean-blue misty-green orangeburst',
    'cherokee-kl': 'bright-white billet-silver granite-crystal diamond-black firecracker-red velvet-red true-blue olive-green light-brownstone mango-tango',
    'cherokee-kl2': 'bright-white billet-silver sting-gray granite-crystal diamond-black firecracker-red velvet-red hydro-blue olive-green spitfire-orange slate-blue',
    'compass-mp': 'bright-white billet-silver sting-gray granite-crystal diamond-black redline velvet-red jazz-blue laser-blue olive-green spitfire-orange',
    'grandcherokee-wl': 'bright-white silver-zynith baltic-gray granite-crystal diamond-black velvet-red rocky-mountain hydro-blue',
    'traverse-g2': 'summit-white iridescent-pearl silver-ice satin-steel nightfall-gray mosaic-black black cajun-red pacific-blue blue-velvet midnight-blue oakwood',
    'tahoe-g5': 'summit-white iridescent-pearl silver-ice satin-steel shadow-gray black cherry-red empire-beige midnight-blue',
    'expedition-u553': 'oxford-white white-platinum star-white ingot-silver iconic-silver stone-gray magnetic agate-black shadow-black ruby-red rapid-red burgundy-velvet blue-jeans',
    'durango-wd': 'white-knuckle vice-white billet-silver destroyer-gray granite-crystal db-black octane-red redline-red reactor-blue contusion-blue',
    'santafe-tm': 'quartz-white symphony-silver machine-gray twilight-black rainforest lava-orange calypso-red stormy-sea earthy-bronze',
    'tucson-nx4': 'serenity-white shimmering-silver amazon-gray portofino-gray phantom-black calypso-red intense-blue',
    'sorento-um': 'snow-white-pearl sparkling-silver titanium-silver platinum-graphite ebony-black remington-red pacific-blue',
    'sportage-ql': 'clear-white snow-white-pearl sparkling-silver steel-gray ebony-black black-cherry hyper-red pacific-blue burnished-copper',
    'telluride': 'snow-white-pearl glacial-white everlasting-silver gravity-gray ebony-black dark-moss gravity-blue sangria',
    'soul-sk3': 'clear-white snow-white-pearl platinum-gray gravity-gray cherry-black aurora-black inferno-red neptune-blue undersea mojave-sand',
    'murano-z52': 'pearl-white brilliant-silver gun-metallic magnetic-black cayenne-red pacific-sunset java deep-blue',
    'pathfinder-r52': 'glacier-white pearl-white brilliant-silver gun-metallic magnetic-black cayenne-red caspian-blue sandstone java',
    'outback-g6': 'crystal-white ice-silver magnetite-gray crystal-black crimson-red abyss-blue autumn-green brilliant-bronze cinnamon-brown northern-blue',
    'forester-sj': 'crystal-white ice-silver dark-gray crystal-black venetian-red quartz-blue jasmine-green burnished-bronze',
    'cx5-ke': 'crystal-white-pearl snowflake-white liquid-silver sonic-silver meteor-gray titanium-flash jet-black soul-red soul-red-crystal deep-crystal-blue blue-reflex',
    'rx-al20': 'eminent-white silver-lining atomic-silver nebula-gray obsidian caviar matador-red nightfall autumn-shimmer satin-cashmere',
    # --- cars
    'corolla-e140': 'super-white classic-silver magnetic-gray black-sand barcelona-red nautical-blue sandy-beach',
    'civic-g8': 'taffeta-white alabaster-silver polished-metal urban-titanium crystal-black rallye-red tango-red atomic-blue royal-blue',
    'accord-g8': 'taffeta-white white-diamond alabaster-silver polished-metal crystal-black basque-red royal-blue celestial-blue bold-beige',
    'charger-ld': 'white-knuckle triple-nickel destroyer-gray granite-crystal pitch-black torred octane-red go-mango indigo-blue frostbite b5-blue plum-crazy sublime contusion-blue',
    'mustang-s550': 'oxford-white ingot-silver iconic-silver magnetic carbonized-gray shadow-black race-red rapid-red ruby-red velocity-blue kona-blue grabber-blue orange-fury twister-orange triple-yellow grabber-lime',
    'focus-g3': 'oxford-white white-platinum ingot-silver magnetic tectonic shadow-black race-red ruby-red hot-pepper-red blue-candy lightning-blue kona-blue tiger-eye',
    'jetta-mk7': 'pure-white pyrite-silver platinum-gray black deep-black-pearl tornado-red kings-red silk-blue habanero-orange',
    'forte-bd': 'clear-white snow-white-pearl silky-silver gravity-gray aurora-black currant-red deep-sea-blue',
    'bmw3-f30': 'alpine-white mineral-white glacier-silver platinum-silver mineral-grey black-sapphire jet-black melbourne-red estoril-blue mediterranean-blue imperial-blue sparkling-brown',
}

if __name__ == '__main__':
    L1 = load('b1list', os.path.join(HERE, '..', 'batch1', 'list.py')); L2 = load('b2list', os.path.join(HERE, 'list.py'))
    cars = {c[0]: c for c in L1.CARS + L2.CARS}
    allc = {**P1.C, **C}
    assert set(cars) == set(allc), set(cars) ^ set(allc)
    models = {}
    for cid, s in allc.items():
        mk = cars[cid][1]; ids = s.split()
        bad = [p for p in ids if p not in M[mk]]; assert not bad, (cid, bad)
        assert len(ids) == len(set(ids)), cid
        models[cid] = ids
    used = {(cars[c][1], p) for c, ps in models.items() for p in ps}
    unused = [(mk, p) for mk, ps in M.items() for p in ps if (mk, p) not in used]
    json.dump({'makes': M, 'models': models}, open(os.path.join(HERE, '..', 'paints.json'), 'w'), indent=1)
    n = sum(len(v) for v in models.values())
    print(f'{len(M)} makes, {sum(len(v) for v in M.values())} paints, {len(models)} models, {n} model-paints, avg {n/len(models):.1f}; unused {unused}')
