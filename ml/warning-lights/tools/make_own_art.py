"""Generate the own-work symbol SVGs in art/own/ (ISO 2575-style redraws, CC0).

    .venv/bin/python tools/make_own_art.py

Black ink on a transparent 100x100 canvas; white shapes cut holes (the renderer
reads ink as darkness over white). Letters are a small stroke font drawn as paths,
never <text>, so rendering does not depend on installed fonts.
"""

from __future__ import annotations

from pathlib import Path

OUT = Path(__file__).resolve().parents[1] / "art" / "own"

# stroke font on a 10 x 14 cell
FONT = {
    "A": [[(0, 14), (5, 0), (10, 14)], [(2, 8.5), (8, 8.5)]],
    "C": [[(10, 2.5), (7.5, 0), (3, 0), (0, 3), (0, 11), (3, 14), (7.5, 14), (10, 11.5)]],
    "D": [[(0, 0), (0, 14), (5.5, 14), (10, 10), (10, 4), (5.5, 0), (0, 0)]],
    "E": [[(10, 0), (0, 0), (0, 14), (10, 14)], [(0, 7), (7, 7)]],
    "F": [[(10, 0), (0, 0), (0, 14)], [(0, 7), (7, 7)]],
    "I": [[(5, 0), (5, 14)]],
    "M": [[(0, 14), (0, 0), (5, 8), (10, 0), (10, 14)]],
    "N": [[(0, 14), (0, 0), (10, 14), (10, 0)]],
    "P": [[(0, 14), (0, 0), (7, 0), (10, 3), (10, 5), (7, 8), (0, 8)]],
    "S": [[(10, 2), (7.5, 0), (2.5, 0), (0, 2.5), (0, 5), (2.5, 7), (7.5, 7), (10, 9), (10, 11.5), (7.5, 14),
           (2.5, 14), (0, 12)]],
    "O": [[(3, 0), (7, 0), (10, 3), (10, 11), (7, 14), (3, 14), (0, 11), (0, 3), (3, 0)]],
}


def text(s: str, x: float, y: float, h: float, sw: float) -> str:
    k = h / 14.0
    out = []
    for i, ch in enumerate(s):
        ox = x + i * 14 * k
        for line in FONT[ch]:
            d = "M" + " L".join(f"{ox + px * k:.2f} {y + py * k:.2f}" for px, py in line)
            out.append(f'<path d="{d}" fill="none" stroke="#000" stroke-width="{sw}" '
                       f'stroke-linecap="round" stroke-linejoin="round"/>')
    return "".join(out)


def text_width(s: str, h: float) -> float:
    return (len(s) * 14 - 4) * h / 14.0


def svg(body: str) -> str:
    return ('<?xml version="1.0" encoding="UTF-8"?>\n'
            '<svg xmlns="http://www.w3.org/2000/svg" width="100" height="100" viewBox="0 0 100 100">'
            f"{body}</svg>\n")


K = 'fill="#000"'
W = 'fill="#fff"'
S = 'fill="none" stroke="#000" stroke-linecap="round" stroke-linejoin="round"'


def spanner(ring_left: bool) -> str:
    left = (f'<circle cx="20" cy="50" r="15" {K}/><circle cx="20" cy="50" r="7" {W}/>' if ring_left else
            f'<circle cx="20" cy="50" r="15" {K}/><rect x="0" y="44" width="21" height="12" {W}/>')
    right = f'<circle cx="80" cy="50" r="15" {K}/><rect x="79" y="44" width="25" height="12" {W} transform="rotate(15 80 50)"/>'
    return f'<g transform="rotate(-45 50 50)"><rect x="18" y="43" width="64" height="14" rx="3" {K}/>{left}{right}</g>'


def oil_can() -> str:
    return (f'<path d="M30 44 L70 44 L86 32 L90 35 L76 60 L30 60 Z" {K}/>'
            f'<rect x="12" y="44" width="14" height="10" rx="2" {K}/><rect x="18" y="40" width="16" height="6" {K}/>'
            f'<rect x="44" y="36" width="10" height="9" {K}/><rect x="40" y="32" width="18" height="5" rx="2" {K}/>'
            f'<path d="M92 42 Q95 49 92 52 Q89 49 92 42 Z" {K}/>')


def wave(y: float, sw: float = 5) -> str:
    return f'<path d="M12 {y} Q21 {y - 7} 30 {y} T48 {y} T66 {y} T84 {y}" {S} stroke-width="{sw}"/>'


def person_seated(x: float = 0) -> str:
    return (f'<circle cx="{38 + x}" cy="20" r="8" {K}/>'
            f'<path d="M{32 + x} 32 L{44 + x} 32 L{50 + x} 58 L{68 + x} 58 L{70 + x} 82 L{61 + x} 82 L{59 + x} 67 L{40 + x} 67 Z" {K}/>'
            f'<path d="M{24 + x} 30 L{26 + x} 70 L{48 + x} 72" {S} stroke-width="5"/>')


def car_top(doors: str) -> str:
    body = (f'<rect x="33" y="12" width="34" height="76" rx="12" {S} stroke-width="5"/>'
            f'<path d="M38 34 Q50 28 62 34" {S} stroke-width="4"/><path d="M38 70 Q50 75 62 70" {S} stroke-width="4"/>')
    d = ""
    if "L" in doors:
        d += f'<path d="M33 40 L16 54" {S} stroke-width="5"/>'
    if "R" in doors:
        d += f'<path d="M67 40 L84 54" {S} stroke-width="5"/>'
    if "l" in doors:
        d += f'<path d="M33 58 L18 70" {S} stroke-width="5"/>'
    if "r" in doors:
        d += f'<path d="M67 58 L82 70" {S} stroke-width="5"/>'
    return body + d


CAR_SIDE = (f'<path d="M8 66 L8 56 Q10 50 20 49 L32 47 L42 36 Q46 33 52 33 L70 33 Q76 33 80 40 L86 48 Q93 50 93 56 '
            f'L93 66 Z" {K}/><circle cx="25" cy="68" r="9" {K}/><circle cx="76" cy="68" r="9" {K}/>'
            f'<circle cx="25" cy="68" r="4" {W}/><circle cx="76" cy="68" r="4" {W}/>'
            f'<path d="M46 38 L50 37 L56 37 L56 47 L40 47 Z" {W}/><path d="M60 37 L70 37 Q74 37 77 42 L80 47 L60 47 Z" {W}/>')


SKID_CAR = (f'<path d="M30 14 L70 14 L78 33 L85 35 L85 54 L15 54 L15 35 L22 33 Z" {K}/>'
            f'<path d="M33 19 L67 19 L72 31 L28 31 Z" {W}/><rect x="15" y="52" width="13" height="10" rx="2" {K}/>'
            f'<rect x="72" y="52" width="13" height="10" rx="2" {K}/>'
            f'<rect x="20" y="40" width="10" height="5" {W}/><rect x="70" y="40" width="10" height="5" {W}/>'
            f'<path d="M30 66 C18 74, 42 82, 28 94" {S} stroke-width="5"/>'
            f'<path d="M70 66 C58 74, 82 82, 68 94" {S} stroke-width="5"/>')


def steering_wheel(cx: float, cy: float, r: float, sw: float) -> str:
    return (f'<circle cx="{cx}" cy="{cy}" r="{r}" {S} stroke-width="{sw}"/>'
            f'<circle cx="{cx}" cy="{cy}" r="{r * 0.28}" {K}/>'
            f'<path d="M{cx - r} {cy - r * 0.1} L{cx + r} {cy - r * 0.1} M{cx} {cy} L{cx} {cy + r}" {S} stroke-width="{sw}"/>')


def snowflake(sw: float, branch: float, at: float, centre: bool) -> str:
    import math

    parts = []
    for i in range(6):
        a = math.radians(90 + 60 * i)
        ex, ey = 50 + 42 * math.cos(a), 50 - 42 * math.sin(a)
        parts.append(f'<path d="M50 50 L{ex:.1f} {ey:.1f}" {S} stroke-width="{sw}"/>')
        bx, by = 50 + 42 * at * math.cos(a), 50 - 42 * at * math.sin(a)
        for s in (-1, 1):
            b = a + s * math.radians(45)
            parts.append(f'<path d="M{bx:.1f} {by:.1f} L{bx + branch * math.cos(b):.1f} {by - branch * math.sin(b):.1f}" '
                         f'{S} stroke-width="{sw}"/>')
    if centre:
        parts.append(f'<circle cx="50" cy="50" r="8" {K}/>')
    return "".join(parts)


def drop(cx: float, top: float, r: float) -> str:
    return (f'<path d="M{cx} {top} C{cx} {top}, {cx - r} {top + 1.6 * r}, {cx - r} {top + 2.2 * r} '
            f'A{r} {r} 0 0 0 {cx + r} {top + 2.2 * r} C{cx + r} {top + 1.6 * r}, {cx} {top}, {cx} {top} Z" {K}/>')


def centred_text(s: str, y: float, h: float, sw: float) -> str:
    return text(s, 50 - text_width(s, h) / 2, y, h, sw)


ART = {
    "service_wrench_a.svg": spanner(ring_left=False),
    "service_wrench_b.svg": spanner(ring_left=True),
    "adblue_def_a.svg": (drop(50, 6, 16) + f'<path d="M40 44 Q50 38 60 44" fill="none" stroke="#fff" stroke-width="4"/>'
                         f'<path d="M10 74 L78 74 L78 66 L92 66 L92 90 L78 90 L78 84 L10 84 Z" {K}/>'
                         + wave(62, 4)),
    "adblue_def_b.svg": (f'<rect x="8" y="22" width="84" height="56" rx="10" {S} stroke-width="5"/>'
                         + centred_text("DEF", 35, 30, 6)),
    "oil_level_a.svg": oil_can() + wave(76),
    "oil_level_b.svg": oil_can() + wave(72, 4) + centred_text("MIN", 80, 14, 3.5),
    "eco_mode_a.svg": centred_text("ECO", 34, 32, 7),
    "eco_mode_b.svg": (f'<path d="M18 84 Q14 30 84 16 Q88 76 30 80 Z" {K}/>'
                       f'<path d="M24 78 Q44 48 74 26" fill="none" stroke="#fff" stroke-width="5" stroke-linecap="round"/>'
                       f'<path d="M14 92 L30 76" {S} stroke-width="6"/>'),
    "frost_warning_a.svg": snowflake(6, 12, 0.62, False),
    "frost_warning_b.svg": snowflake(4.5, 9, 0.8, True),
    "door_open_a.svg": car_top("LRlr"),
    "door_open_b.svg": car_top("R"),
    "passenger_airbag_off_a.svg": (person_seated(-8) + f'<circle cx="66" cy="26" r="13" {K}/>'
                                   + centred_text("OFF", 84, 14, 4)),
    "passenger_airbag_off_b.svg": (person_seated(-8) + f'<circle cx="66" cy="28" r="13" {K}/>'
                                   f'<circle cx="50" cy="50" r="44" {S} stroke-width="5"/>'
                                   f'<path d="M19 19 L81 81" {S} stroke-width="5"/>'),
    "master_warning_b.svg": (f'<path d="M50 10 L92 86 L8 86 Z" {S} stroke-width="8"/>'
                             f'<path d="M50 34 L50 62" {S} stroke-width="9"/><circle cx="50" cy="74" r="5" {K}/>'),
    "low_fuel_b.svg": (f'<rect x="20" y="16" width="38" height="70" rx="4" {K}/><rect x="14" y="80" width="50" height="8" {K}/>'
                       f'<rect x="27" y="24" width="24" height="16" {W}/>'
                       f'<path d="M58 36 L72 36 L72 70 Q72 78 79 78 Q86 78 86 70 L86 30 L76 18" {S} stroke-width="5"/>'),
    "coolant_temp_b.svg": (f'<rect x="45" y="8" width="10" height="56" rx="5" {K}/><circle cx="50" cy="66" r="10" {K}/>'
                           f'<path d="M56 20 L68 20 M56 32 L68 32 M56 44 L68 44" {S} stroke-width="5"/>'
                           + wave(84, 5)),
    "power_steering_a.svg": (steering_wheel(40, 50, 30, 7) + f'<path d="M86 30 L86 58" {S} stroke-width="8"/>'
                             f'<circle cx="86" cy="70" r="4.5" {K}/>'),
    "power_steering_b.svg": centred_text("EPS", 36, 28, 6),
    "traction_fault_a.svg": SKID_CAR,
    "hood_open_b.svg": CAR_SIDE + f'<path d="M30 46 L8 32" {S} stroke-width="6"/>',
    "trunk_open_b.svg": CAR_SIDE + f'<path d="M82 42 L97 26" {S} stroke-width="6"/>',
}


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    for name, body in ART.items():
        (OUT / name).write_text(svg(body), encoding="utf-8")
    print(f"wrote {len(ART)} SVGs to {OUT}")


if __name__ == "__main__":
    main()
