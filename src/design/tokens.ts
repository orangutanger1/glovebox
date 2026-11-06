import { isRedesign } from "./theme";

/**
 * The flat dark visual system. See
 * docs/superpowers/specs/2026-09-10-glovebox-flat-dark-design.md.
 *
 * This replaces the machined instrument-panel material — brushed-metal
 * faceplates, per-side bevels, hard opaque edge bands under every control.
 * That system was legible but it dated the app: three-dimensional plastic on a
 * phone screen reads as software from a decade ago, and the eye spends its
 * attention on the housing rather than on the one number the screen exists to
 * show.
 *
 * What replaces it is depth by value, not by light. Surfaces sit at four
 * levels of the same near-black neutral, separated by a single hairline; there
 * are no gradients, no textures and no inner shadows. Hierarchy is carried by
 * type and by space. Colour is spent only where it means something: red for
 * overdue and destructive, green for a settled fact, and white for the one
 * primary action on a screen.
 *
 * The key names are unchanged from the panel system so that no screen had to
 * be rewritten to move; the values behind them are new.
 */
/** Arm A's ink: the page's text, and its highest-contrast face. */
const INK = "#16161A";
/** Arm A's shadows are a deep blue-black rather than black, which reads warmer on its off-white page. */
const SHADOW_INK = "#1A1D3A";

const CLASSIC_PALETTE = {
    /** The app background. Not pure black — a flat #000 makes every surface
     *  above it look like a floating rectangle, and OLED smearing on scroll is
     *  worse against it. */
    housing: "#0A0B0D",
    /** A card, a panel, a list container. One step up from the background. */
    surface: "#131518",
    /** A card on a card, and the selected state of a neutral control. */
    surfaceHi: "#1B1E23",
    /** Below the background: input wells, progress tracks, empty sockets. */
    sunken: "#08090B",

    white: "#FFFFFF",
    /** Overdue and destructive, and nothing else. Brighter and less brown than
     *  the old signal red, which went muddy against a flat dark surface. */
    red: "#E5484D",
    /** The confirmed telltale — a system that is on and working. Only ever
     *  marks a good, settled fact. */
    green: "#3DD68C",

    // Text is one neutral at three weights of presence. Never a fourth.
    text: "#EDEEF0",
    textMuted: "rgba(237,238,240,0.62)",
    /** Section legends and chevrons. 0.38 measured about 3.1:1 against the
     *  background, under the 4.5:1 a 13pt label needs; 0.50 clears it and
     *  still sits a visible step below muted. */
    textFaint: "rgba(237,238,240,0.50)",

    /** The only border in the system. One hairline, one value, every surface. */
    hairline: "rgba(255,255,255,0.07)",
    /** The same hairline with the light on it: focus, and a selected edge. */
    hairlineLit: "rgba(255,255,255,0.20)",
    /** The bulb of an unlit lamp. Light enough to read as a bullet against a
     *  panel, dark enough that a lit lamp beside it is unmistakably the one
     *  that is on. */
    unlitBulb: "rgba(255,255,255,0.16)",

    /** A neutral fill for bars, meters and inactive segments. Alpha, so it
     *  sits correctly on whichever surface it lands on. */
    metalHi: "rgba(237,238,240,0.45)",
    metalLo: "rgba(237,238,240,0.10)",

    redGlow: "rgba(229,72,77,0.40)",
    redWash: "rgba(229,72,77,0.12)",
    greenGlow: "rgba(61,214,140,0.40)",
    greenWash: "rgba(61,214,140,0.12)",

    /** The redesign's one accent (arm A of `app_design` only): the mascot's
     *  body colour, spent on the primary action, the active tab and progress.
     *  Classic screens never read these. */
    accent: "#4C7DFF",
    accentWash: "rgba(76,125,255,0.14)",
    accentLine: "rgba(76,125,255,0.35)",
    /** Due soon, in the redesign. Amber would read as a dashboard warning
     *  light next to the blue car; a pale accent says "coming up" instead. */
    accentSoft: "#9DB6FF",
    /** Text and marks on the accent or on red. White in both arms. */
    onAccent: "#FFFFFF",
  };

/**
 * Arm A of `app_design`: Bevel's light canvas on a warm off-white page (v2,
 * folded into arm A on 2026-10-14, DECISIONS `app_design`).
 *
 * The same keys with light values, so every screen — the redesigned ones and
 * the classic ones a user can still reach from them (settings, the log form,
 * costs) — renders on one surface instead of a light home pushing onto a black
 * form. The keys keep their classic meaning, not their literal names: `white`
 * is "the highest-contrast ink", which on a light canvas is near-black, and
 * `housing` is the page. Text sitting on the accent or on red reads
 * `onAccent`, which is white in both arms. Muted text keeps 4.5:1 on the page.
 */
const REDESIGN_PALETTE: typeof CLASSIC_PALETTE = {
  housing: "#F6F3EE",
  surface: "#FFFFFF",
  surfaceHi: "#EFEBE4",
  sunken: "#ECE8E1",
  white: INK,
  red: "#E5484D",
  green: "#12A05C",
  text: INK,
  textMuted: "rgba(22,22,26,0.60)",
  textFaint: "rgba(22,22,26,0.46)",
  hairline: "rgba(0,0,0,0.07)",
  hairlineLit: "rgba(0,0,0,0.22)",
  unlitBulb: "rgba(0,0,0,0.12)",
  metalHi: "rgba(22,22,26,0.40)",
  metalLo: "rgba(22,22,26,0.08)",
  redGlow: "rgba(229,72,77,0.28)",
  redWash: "rgba(229,72,77,0.09)",
  greenGlow: "rgba(18,160,92,0.28)",
  greenWash: "rgba(18,160,92,0.10)",
  accent: "#4C7DFF",
  accentWash: "rgba(76,125,255,0.10)",
  accentLine: "rgba(76,125,255,0.40)",
  accentSoft: "#F0892A",
  onAccent: "#FFFFFF",
};

/**
 * What a control is drawn in, by role. Each role is a palette value per arm:
 * classic selects in white and confirms in green; arm A spends its one accent
 * on both.
 */
function roles(p: typeof CLASSIC_PALETTE, arm: "classic" | "redesign") {
  const a = arm === "redesign";
  return {
    /** A chosen chip, tick or stud; the caret and the keyboard's Done. */
    selected: a ? p.accent : p.white,
    /** Text and marks on `selected`, and on the green claim button. */
    onSelected: a ? p.onAccent : p.housing,
    /** The edge of a focused well or a picked card. */
    selectedEdge: a ? p.accent : p.hairlineLit,
    /** The edge of an idle well, chip or card. Arm A lifts them with a shadow instead. */
    controlEdge: a ? "transparent" : p.hairline,
    /** The face of a live chip or secondary button, and an odometer drum. */
    controlIdle: a ? p.surface : p.surfaceHi,
    /** The face of a control that is not live yet: one step below the live one. */
    controlOff: a ? p.surfaceHi : p.surface,
    /** The filled part of a progress bar and the current onboarding step. */
    progress: a ? p.accent : p.text,
    /** A picked option card's face, and an unpicked one's label. */
    optionPicked: a ? p.surface : p.surfaceHi,
    optionText: a ? p.text : p.textMuted,
    /** A picked plan card, and an unpicked one's edge on the white plan sheet. */
    planPicked: a ? p.accentWash : p.surfaceHi,
    planEdge: a ? p.sunken : p.hairline,
    /** The affirmative tick: its mark, its disc and the disc's ring. */
    confirm: a ? p.accent : p.green,
    confirmWash: a ? p.accentWash : p.greenWash,
    confirmRing: a ? p.accentWash : p.greenGlow,
    /** The plan list's "save" badge: washed green, or arm A's solid accent. */
    saveFill: a ? p.accent : p.greenWash,
    saveRing: a ? p.accent : p.greenGlow,
    saveInk: a ? p.onAccent : p.green,
    /** A pressed list row. */
    rowPressed: a ? p.sunken : "#23272C",
    /** The selected row's band in a wheel. */
    detent: a ? p.surface : "rgba(255,255,255,0.04)",
    /** The shading that curves an odometer drum. */
    drumShade: a ? "rgba(22,22,26,0.14)" : "rgba(0,0,0,0.75)",
    /** The dimmed neighbours in the notification shade, a step off the page. */
    ghostBar: a ? "rgba(0,0,0,0.06)" : "rgba(255,255,255,0.06)",
    ghostLine: a ? "rgba(0,0,0,0.05)" : "rgba(255,255,255,0.05)",
    ghostFill: a ? "rgba(0,0,0,0.02)" : "rgba(255,255,255,0.02)",
  };
}

const CLASSIC_COLOR = { ...CLASSIC_PALETTE, ...roles(CLASSIC_PALETTE, "classic") };
const REDESIGN_COLOR: typeof CLASSIC_COLOR = { ...REDESIGN_PALETTE, ...roles(REDESIGN_PALETTE, "redesign") };

type Shadow = {
  shadowColor: string;
  shadowOpacity: number;
  shadowRadius: number;
  shadowOffset: { width: number; height: number };
};

const CLASSIC_SHADOW: { ambient: Shadow; lift: Partial<Shadow> } = {
    /** Depth is value, not shade. What is left is a wide, almost invisible
     *  ambient that keeps a surface from being a flat sticker at the edges. */
    ambient: {
      shadowColor: "#000",
      shadowOpacity: 0.5,
      shadowRadius: 24,
      shadowOffset: { width: 0, height: 8 },
    },
    /** What lifts a control off the page: nothing on classic, where the
     *  hairline does it. */
    lift: {},
  };

const REDESIGN_AMBIENT: Shadow = {
  shadowColor: SHADOW_INK,
  shadowOpacity: 0.07,
  shadowRadius: 22,
  shadowOffset: { width: 0, height: 8 },
};

const REDESIGN_SHADOW: typeof CLASSIC_SHADOW = {
  ambient: REDESIGN_AMBIENT,
  lift: REDESIGN_AMBIENT,
};

const HERO_TEXT = { fontSize: 32, fontWeight: "700" as const, lineHeight: 38, letterSpacing: -0.6 };

/** Classic: squared buttons, 48pt fields. Arm A: every action a pill, taller
 *  fields in a bigger face, rounder option cards. */
const CLASSIC_SHAPE = {
  buttonRadius: 14,
  buttonPadding: 16,
  /** `null` keeps the radius the caller asked for. */
  wellRadius: null as number | null,
  wellBorder: 1,
  /** A comfortable tap target, and the number that makes a text field and a
   *  numeric one the same size on a screen that shows both. */
  fieldHeight: 48,
  fieldText: {} as { fontSize?: number; fontWeight?: "500" },
  optionRadius: 14,
  optionBorder: 1,
  saveBadgeText: {} as { fontSize?: number; fontWeight?: "700" },
  /** An onboarding screen's title. */
  stepTitle: HERO_TEXT as { fontSize: number; fontWeight: "700"; lineHeight: number; letterSpacing: number },
};

const REDESIGN_SHAPE: typeof CLASSIC_SHAPE = {
  buttonRadius: 999,
  buttonPadding: 18,
  wellRadius: 16,
  wellBorder: 1.5,
  fieldHeight: 56,
  fieldText: { fontSize: 19, fontWeight: "500" },
  optionRadius: 22,
  optionBorder: 2,
  saveBadgeText: { fontSize: 12, fontWeight: "700" },
  stepTitle: { fontSize: 30, fontWeight: "700", lineHeight: 36, letterSpacing: -0.7 },
};

/**
 * One object whose every key is read at access time. Screens read tokens
 * inline in render, so the arm is decided per frame, never frozen at import —
 * the same rule `isRedesign` itself follows.
 */
export function themed<T extends object>(classic: T, redesign: T): T {
  const out = {} as T;
  for (const key of Object.keys(classic) as (keyof T)[]) {
    Object.defineProperty(out, key, {
      enumerable: true,
      get: () => (isRedesign() ? redesign[key] : classic[key]),
    });
  }
  return out;
}

export const tokens = {
  color: themed(CLASSIC_COLOR, REDESIGN_COLOR),

  material: {
    /** What a pressed control scales to. Subtle enough to be felt rather than
     *  watched, which is the entire job of press feedback. */
    pressScale: 0.97,
  },

  /** Under 300ms for anything the user is waiting on. Entering and exiting are
   *  ease-out: the movement has to start immediately, because the first frame
   *  is the one being watched. */
  motion: {
    press: 120,
    fast: 160,
    base: 220,
    /** A strong ease-out. The built-in curves are too weak to read as
     *  intentional at these durations. */
    easeOut: [0.23, 1, 0.32, 1] as const,
  },

  space: { xs: 4, sm: 8, md: 16, lg: 24, xl: 32, xxl: 48 },

  layout: {
    /** The widest a column of content is allowed to grow. Every screen is a
     *  single column of cards and a button, and on an iPad that column
     *  stretched to the full 1024pt of the glass: a card wider than a sentence
     *  is long reads as a banner, and a primary button the width of a desk is
     *  not a control. The cap is wide enough that a phone never meets it and
     *  narrow enough that an iPad renders the same page with margins. */
    maxWidth: 600,
    /** Spread onto a scroll container's content style, or onto any full-width
     *  block that sits outside one (a footer, a banner, a hero). `alignSelf`
     *  centres the column in whatever is left over. */
    column: { width: "100%", maxWidth: 600, alignSelf: "center" } as const,
  },
  /** Classic: rows 10, cards and buttons 14. Redesign: rows 14, cards 24,
   *  every action a pill. */
  radius: { sm: 10, md: 14, lg: 20, xl: 24, pill: 999 },

  text: {
    hero: HERO_TEXT,
    title: { fontSize: 26, fontWeight: "700" as const, lineHeight: 32, letterSpacing: -0.4 },
    heading: { fontSize: 19, fontWeight: "600" as const, lineHeight: 25, letterSpacing: -0.2 },
    body: { fontSize: 16, fontWeight: "400" as const, lineHeight: 23 },
    caption: { fontSize: 13, fontWeight: "400" as const, lineHeight: 19 },
    /** Attribution, and nothing else. Read once, by the one reader who goes
     *  looking, and never competing with the figure it vouches for. */
    footnote: { fontSize: 11, fontWeight: "400" as const, lineHeight: 15 },

    /** The label that names a value. It used to be tracked and uppercased on
     *  every screen, which is a dashboard convention and, applied to thirty
     *  labels at once, the single most dated thing in the app: shouting is not
     *  hierarchy. It is now a small, quiet, sentence-case label that gets out
     *  of the way of the number under it. */
    legend: { fontSize: 13, fontWeight: "500" as const, letterSpacing: 0.1 },
    /** Every number the user reads. Always paired with a legend above it. */
    readout: {
      fontSize: 24,
      fontWeight: "600" as const,
      letterSpacing: -0.4,
      fontVariant: ["tabular-nums"] as ("tabular-nums")[],
    },
    /** Inline numerics inside a sentence. */
    numeric: { fontVariant: ["tabular-nums"] as ("tabular-nums")[] },
  },

  shadow: themed(CLASSIC_SHADOW, REDESIGN_SHADOW),

  shape: themed(CLASSIC_SHAPE, REDESIGN_SHAPE),

  /** Arm A only: values the redesign's screens read whatever the palette. */
  redesign: {
    ink: INK,
    /** Red and amber dark enough for small text on white (≥4.5:1). */
    redText: "#C42B30",
    amberText: "#B65A00",
    /** The accent darkened to 4.5:1 on white (#4C7DFF is 3.7:1), for small
     *  text, and so white text on it reaches ~5:1. */
    accentDeep: "#3A64E0",
    /** A card's face when it is about something good, or something overdue. */
    accentTint: "#EEF3FF",
    alarmTint: "#FFF2F2",
    shadowInk: SHADOW_INK,
    /** A pinned white sheet lifted off the page; the caller sets the offset. */
    sheetShadow: { shadowColor: SHADOW_INK, shadowOpacity: 0.1, shadowRadius: 24 },
  },
};

/** `#RRGGBB` at an alpha, as `rgba(r,g,b,a)`. */
export function withAlpha(hex: string, alpha: number): string {
  const n = parseInt(hex.slice(1, 7), 16);
  return `rgba(${(n >> 16) & 255},${(n >> 8) & 255},${n & 255},${alpha})`;
}

/** A due state's small-text colour on arm A's white cards. */
export function statusInk(status: string | undefined): string {
  if (status === "due") return tokens.redesign.redText;
  if (status === "soon") return tokens.redesign.amberText;
  return tokens.redesign.accentDeep;
}

/** A due state's colour as a ring or a bar. */
export function statusMark(status: string | undefined): string {
  if (status === "due") return tokens.color.red;
  if (status === "soon") return tokens.color.accentSoft;
  return tokens.color.accent;
}
