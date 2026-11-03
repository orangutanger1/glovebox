// Wrenchy App Store v4 builder. Loaded into the Figma plugin with fetch + eval.
// V4.prepare(loc) preloads images/fonts (async); V4.build(...) is synchronous.
globalThis.V4 = (() => {
  const BASE = "http://localhost:9232/f/";
  const W = 1284, H = 2778;
  const SRC_DEVICE = "7854:5047"; // v3 F2 device (read only: cloned, never edited)
  const SKIN = {
    dark: { arm: "b", text: hex("#FFFFFF"), accent: hex("#F0402F"), app: hex("#0A0B0D") },
    light: { arm: "a", text: hex("#16161A"), accent: hex("#4C7DFF"), app: hex("#F6F3EE") },
  };
  function hex(h) { const n = parseInt(h.slice(1), 16); return { r: (n >> 16 & 255) / 255, g: (n >> 8 & 255) / 255, b: (n & 255) / 255 }; }
  const solid = (c, o = 1) => ({ type: "SOLID", color: c, opacity: o });
  const shadow = (y, b, a, c = { r: 0, g: 0, b: 0 }, x = 0) => ({ type: "DROP_SHADOW", color: { ...c, a }, offset: { x, y }, radius: b, spread: 0, visible: true, blendMode: "NORMAL" });

  let IM = {}, META = {}, SRC = null, FONTS = {}, DIMS = [];

  async function img(path) {
    if (IM[path]) return IM[path];
    const r = await fetch(BASE + path);
    if (!r.ok) return null;
    const im = figma.createImage(new Uint8Array(await r.arrayBuffer()));
    const s = await im.getSizeAsync();
    return (IM[path] = { hash: im.hash, w: s.width, h: s.height });
  }

  async function prepare(loc, device = "phone") {
    const fams = [["SF Pro", "Bold"], ["SF Pro", "Semibold"], ["SF Pro", "Regular"], ["Bricolage Grotesque", "ExtraBold"], ["Noto Sans JP", "Bold"], ["Noto Sans KR", "Bold"]];
    await Promise.all(fams.map(([family, style]) => figma.loadFontAsync({ family, style })));
    SRC = await figma.getNodeByIdAsync(SRC_DEVICE);
    const jobs = [];
    for (const arm of ["a", "b"]) {
      const dir = `v4caps/${loc}/${arm}/`;
      const r = await fetch(BASE + dir + "crops.json");
      META[loc + arm] = r.ok ? await r.json() : {};
      for (const k of Object.keys(META[loc + arm])) jobs.push(img(dir + "crop-" + k + ".png"));
      for (const s of ["vehicle", "settings", "costs", "home"]) jobs.push(img(dir + device + "-" + s + ".png"));
    }
    jobs.push(img("fig/car-worried-2k.png"), img("fig/car-happy-2k.png"));
    await Promise.all(jobs);
    return Object.keys(IM).length;
  }

  // ---------- primitives ----------
  function frame(parent, name, x, y, skin, w = W, h = H) {
    const f = figma.createFrame();
    parent.appendChild(f);
    f.name = name; f.resize(w, h); f.x = x; f.y = y; f.clipsContent = true;
    if (skin === "dark") {
      f.fills = [{ type: "GRADIENT_LINEAR", gradientTransform: [[0, 1, 0], [-1, 0, 1]], gradientStops: [
        { position: 0, color: { r: 0.090, g: 0.094, b: 0.114, a: 1 } },
        { position: 0.55, color: { r: 0.059, g: 0.063, b: 0.075, a: 1 } },
        { position: 1, color: { r: 0.039, g: 0.043, b: 0.051, a: 1 } }] }];
      glow(f, -300 * w / W, -200, 900 * w / W, 600, hex("#6B7280"), 0.10, 320);
      glow(f, -258 * w / W, 900, 1800 * w / W, 1200, hex("#B4241A"), 0.26, 380);
    } else {
      f.fills = [solid(SKIN.light.app)];
      glow(f, 500 * w / W, -300, 1100 * w / W, 900, hex("#FFFFFF"), 0.85, 300);
      glow(f, -200 * w / W, 1300, 1700 * w / W, 1200, hex("#4C7DFF"), 0.07, 380);
    }
    return f;
  }
  function glow(f, x, y, w, h, c, o, blur) {
    const e = figma.createEllipse(); f.appendChild(e);
    e.name = "glow"; e.resize(w, h); e.x = x; e.y = y; e.fills = [solid(c, o)];
    e.effects = [{ type: "LAYER_BLUR", radius: blur, visible: true }];
    return e;
  }
  function font(loc, skin) {
    if (loc === "ja") return { family: "Noto Sans JP", style: "Bold" };
    if (loc === "ko") return { family: "Noto Sans KR", style: "Bold" };
    return skin === "dark" ? { family: "SF Pro", style: "Bold" } : { family: "Bricolage Grotesque", style: "ExtraBold" };
  }
  function headline(f, parts, loc, skin, o = {}) {
    const x = o.x ?? 84, y = o.y ?? 150, w = o.w ?? (f.width - 2 * x), maxH = o.maxH ?? 560;
    let size = o.size ?? 132;
    const t = figma.createText(); f.appendChild(t);
    t.name = "headline";
    t.fontName = font(loc, skin);
    const cjk0 = loc === "ja" || loc === "ko";
    t.characters = parts[0] + "\n" + parts[1];
    t.resize(w, 100); t.textAutoResize = "HEIGHT"; t.x = x; t.y = y;
    t.textAlignHorizontal = o.align ?? "LEFT";
    t.letterSpacing = { unit: "PERCENT", value: skin === "dark" ? -1.5 : -2.5 };
    t.fills = [solid(SKIN[skin].text)];
    t.setRangeFills(parts[0].length + 1, t.characters.length, [solid(SKIN[skin].accent)]);
    const cjk = loc === "ja" || loc === "ko";
    const lh = cjk ? 1.18 : (skin === "dark" ? 1.04 : 1.0);
    const fit = () => { t.fontSize = size; t.lineHeight = { unit: "PIXELS", value: Math.round(size * lh) }; };
    const setText = () => {
      const bp = cjk0 ? parts : parts.map(p => balance(p, t.fontName, size, w, t.letterSpacing));
      t.characters = bp[0] + "\n" + bp[1];
      t.fills = [solid(SKIN[skin].text)];
      t.setRangeFills(bp[0].length + 1, t.characters.length, [solid(SKIN[skin].accent)]);
    };
    // ja/ko: each part on one line (CJK wraps anywhere, which strands single characters)
    if (cjk0) { const mw = Math.max(...parts.map(p => measure(p, t.fontName, size, t.letterSpacing))); if (mw > w) size = Math.floor(size * w / mw / 2) * 2; }
    fit(); setText();
    while (t.height > maxH && size > 72) { size -= 4; fit(); setText(); }
    // never break a single word over lines: shrink until no line is wider than the box
    return t;
  }
  // Split a part that wraps into lines of even width, so no line ends on one short word.
  function measure(str, fn, size, ls) {
    const m = figma.createText(); m.fontName = fn; m.fontSize = size; m.letterSpacing = ls;
    m.textAutoResize = "WIDTH_AND_HEIGHT"; m.characters = str; const w = m.width; m.remove(); return w;
  }
  function balance(part, fn, size, boxW, ls) {
    const full = measure(part, fn, size, ls);
    if (full <= boxW) return part;
    const words = part.split(" ");
    if (words.length < 2) return part;
    const lines = Math.ceil(full / boxW);
    if (lines > 3) return part;
    let best = null;
    if (lines === 2 || words.length < 3) {
      for (let i = 1; i < words.length; i++) {
        const a = measure(words.slice(0, i).join(" "), fn, size, ls), b = measure(words.slice(i).join(" "), fn, size, ls);
        if (a > boxW || b > boxW) continue;
        const sc = Math.max(a, b);
        if (!best || sc < best.sc) best = { sc, t: words.slice(0, i).join(" ") + "\n" + words.slice(i).join(" ") };
      }
    } else {
      for (let i = 1; i < words.length - 1; i++) for (let j = i + 1; j < words.length; j++) {
        const ws = [words.slice(0, i), words.slice(i, j), words.slice(j)].map(x => measure(x.join(" "), fn, size, ls));
        if (ws.some(v => v > boxW)) continue;
        const sc = Math.max(...ws) - Math.min(...ws) * 0.3;
        if (!best || sc < best.sc) best = { sc, t: [words.slice(0, i), words.slice(i, j), words.slice(j)].map(x => x.join(" ")).join("\n") };
      }
    }
    return best ? best.t : part;
  }
  function card(f, key, x, y, w, skin, o = {}) {
    const m = META[o.loc + SKIN[skin].arm][key];
    const im = IM[`v4caps/${o.loc}/${SKIN[skin].arm}/crop-${key}.png`];
    if (!m || !im) return null;
    const s = w / im.w;
    const r = figma.createRectangle(); f.appendChild(r);
    r.name = "card-" + key; r.resize(w, Math.round(im.h * s)); r.x = x; r.y = y;
    r.cornerRadius = m.r * s;
    r.fills = [{ type: "IMAGE", imageHash: im.hash, scaleMode: "FILL" }];
    if (skin === "dark") {
      r.strokes = [solid(hex("#FFFFFF"), 0.10)]; r.strokeWeight = 1.5; r.strokeAlign = "INSIDE";
      r.effects = [shadow(48, 96, 0.55), shadow(8, 20, 0.35)];
    } else {
      r.effects = [shadow(36, 90, 0.13, hex("#1A1D3A")), shadow(6, 16, 0.06, hex("#1A1D3A"))];
    }
    if (o.dim) {
      const d = figma.createRectangle(); f.appendChild(d);
      d.name = "dim-" + key; d.resize(r.width, r.height); d.x = x; d.y = y; d.cornerRadius = r.cornerRadius;
      d.fills = [solid(hex("#0A0B0D"), o.dim)];
      DIMS.push([r, d]);
    }
    return r;
  }
  function mascot(f, mood, x, y, size) {
    const im = IM[`fig/car-${mood}-2k.png`];
    const r = figma.createRectangle(); f.appendChild(r);
    r.name = "mascot-" + mood; r.resize(size, size); r.x = x; r.y = y;
    r.fills = [{ type: "IMAGE", imageHash: im.hash, scaleMode: "FIT" }];
    // contact shadow, as the app draws under the car
    const e = figma.createEllipse(); f.insertChild(f.children.indexOf(r), e);
    e.name = "mascot-shadow"; e.resize(size * 0.7, size * 0.09); e.x = x + size * 0.15; e.y = y + size * 0.93;
    e.fills = [solid(hex("#1A1D3A"), 0.16)]; e.effects = [{ type: "LAYER_BLUR", radius: 18, visible: true }];
    return r;
  }
  // Phone: v3 device bezel cloned, screen replaced with a real web render of the app.
  function phone(f, x, y, skin, loc, screen) {
    const d = SRC.clone(); f.appendChild(d);
    d.name = "device"; d.x = x; d.y = y;
    const scr = d.findOne(n => n.name === "screen");
    const sb = scr.findOne(n => n.name === "statusbar").clone();
    for (const c of [...scr.children]) c.remove();
    scr.fills = [solid(SKIN[skin].app)];
    const im = IM[`v4caps/${loc}/${SKIN[skin].arm}/phone-${screen}.png`];
    const h = scr.height, w = im.w * h / im.h;
    const r = figma.createRectangle(); scr.appendChild(r);
    r.name = "ui"; r.resize(w, h); r.x = (scr.width - w) / 2; r.y = 0;
    r.fills = [{ type: "IMAGE", imageHash: im.hash, scaleMode: "FILL" }];
    scr.appendChild(sb); sb.x = 0; sb.y = 0;
    if (skin === "light") {
      sb.fills = [];
      for (const n of sb.findAll(() => true)) {
        if (n.name === "battery") { n.fills = [solid(SKIN.light.text)]; continue; }
        if ("fills" in n && n.fills.length && n.fills[0].type === "SOLID") n.fills = [solid(SKIN.light.text, n.fills[0].opacity)];
      }
      const sh = d.findOne(n => n.name === "shadow");
      sh.effects = [shadow(30, 80, 0.18, hex("#1A1D3A")), shadow(6, 18, 0.12, hex("#1A1D3A"))];
    } else sb.fills = [];
    const hi = figma.createRectangle(); scr.appendChild(hi);
    hi.name = "home-indicator"; hi.resize(322, 12); hi.cornerRadius = 6;
    hi.x = (scr.width - 322) / 2; hi.y = scr.height - 31;
    hi.fills = [solid(skin === "dark" ? hex("#FFFFFF") : hex("#16161A"), 0.9)];
    return d;
  }
  // screen-px of a point in the phone capture (402pt wide render)
  function onScreen(d, yPt) { const scr = d.children.find(n => n.name === "screen"); return d.y + scr.y + yPt * scr.height / 874; }

  // ---------- frames ----------
  function f1(f, s, loc, skin) {
    const hd = headline(f, s.f1, loc, skin, { maxH: 600 });
    const top = hd.y + hd.height + 90, bottom = H - 120;
    if (skin === "dark") {
      const peek = 170, items = [];
      const mz = card(f, "car2", 0, 0, 1080, skin, { loc, dim: 0.55 }); items.push(mz);
      const fd = card(f, "car1", 0, 0, 1160, skin, { loc, dim: 0.3 }); items.push(fd);
      const c0 = card(f, "car0", 0, 0, 1240, skin, { loc });
      const d0 = card(f, "due0", 0, 0, 1240, skin, { loc });
      const d1 = card(f, "due1", 0, 0, 1240, skin, { loc });
      const total = 2 * peek + c0.height + 90 + d0.height + 32 + d1.height;
      let y = top + Math.max(0, (bottom - top - total) / 2);
      mz.y = y; fd.y = y + peek; c0.y = y + 2 * peek;
      d0.y = c0.y + c0.height + 90; d1.y = d0.y + d0.height + 32;
      for (const n of [mz, fd, c0, d0, d1]) n.x = (W - n.width) / 2;
      for (const [r, d] of DIMS) { d.x = r.x; d.y = r.y; }
      DIMS.length = 0;
    } else {
      const mw = 440;
      const hero = card(f, "hero", 0, 0, 1220, skin, { loc });
      // The To-do card breaks long service names mid-word in fr, es, nl, pl, sv (app layout, seen in the
      // web render); those locales show the Next up card instead.
      const TODO_OK = ["en-US", "en-GB", "en-AU", "en-CA", "de-DE", "it", "pt-BR", "ja", "ko"];
      const todo = (TODO_OK.includes(loc) && card(f, "todo", 0, 0, 1220, skin, { loc })) || card(f, "nextup", 0, 0, 1220, skin, { loc });
      const total = mw - 40 + hero.height + 40 + todo.height;
      let y = top + Math.max(0, (bottom - top - total) / 2);
      const m = mascot(f, "worried", 70, y, mw);
      const bb = card(f, "bubble", 0, 0, 640, skin, { loc });
      if (bb) { bb.effects = [shadow(18, 40, 0.10, hex("#1A1D3A"))]; bb.x = 70 + mw - 10; bb.y = y + mw * 0.42 - bb.height / 2; }
      hero.x = (W - hero.width) / 2; hero.y = y + mw - 40;
      todo.x = (W - todo.width) / 2; todo.y = hero.y + hero.height + 40;
      if (bb) f.appendChild(bb);
      f.appendChild(m);
    }
  }
  const PHONE_Y = 820;
  function f2(f, s, loc, skin) {
    headline(f, s.f2, loc, skin, { maxH: PHONE_Y - 150 - 70 });
    const d = phone(f, 560, PHONE_Y, skin, loc, "vehicle");
    const rc = card(f, "record", 28, PHONE_Y + 1120, 1040, skin, { loc });
    if (rc && skin === "dark") { rc.strokes = [solid(hex("#FFFFFF"), 0.16)]; rc.effects = [shadow(60, 120, 0.7), shadow(10, 24, 0.45)]; }
    return d;
  }
  function f3(f, s, loc, skin) {
    headline(f, s.f3, loc, skin, { maxH: PHONE_Y - 150 - 70 });
    phone(f, 560 - W, PHONE_Y, skin, loc, "vehicle");
    const t = card(f, "total", 196, PHONE_Y + 110, 1040, skin, { loc });
    card(f, "byvehicle", 196, t.y + t.height + 44, 1040, skin, { loc });
  }
  function f4(f, s, loc, skin) {
    const us = !!META[loc + SKIN[skin].arm].recalls;
    const hd = headline(f, us ? s.f4us : s.f4, loc, skin, { maxH: 560 });
    const top = hd.y + hd.height + 100, bottom = H - 120;
    if (us) {
      const c0 = card(f, "car0", 0, 0, 1100, skin, { loc });
      const rc = card(f, "recalls", 0, 0, 1180, skin, { loc });
      const total = c0.height - 40 + rc.height;
      const y = top + Math.max(0, (bottom - top - total) / 2);
      c0.x = (W - c0.width) / 2; c0.y = y; rc.x = (W - rc.width) / 2; rc.y = y + c0.height - 40;
    } else {
      const cs = ["car0", "car1", "car2"].map(k => card(f, k, 0, 0, 1180, skin, { loc }));
      const total = cs.reduce((a, c) => a + c.height, 0) + 2 * 48;
      let y = top + Math.max(0, (bottom - top - total) / 2);
      for (const c of cs) { c.x = (W - c.width) / 2; c.y = y; y += c.height + 48; }
    }
  }
  function f5(f, s, loc, skin) {
    const hd = headline(f, s.f5, loc, skin, { maxH: 560 });
    const py = Math.max(hd.y + hd.height + 120, 760);
    const d = phone(f, 138, py, skin, loc, "settings");
    const pm = META[loc + SKIN[skin].arm];
    // pop the privacy card out over its own place on the screen
    const pv = card(f, "privacy", 42, 0, 1200, skin, { loc });
    const pTop = onScreen(d, 194), pH = 103 * 2113.2 / 874;
    pv.y = pTop + pH / 2 - pv.height / 2;
    const rc = card(f, "records", 0, 0, 1000, skin, { loc });
    const rTop = onScreen(d, 334), rH = 130 * 2113.2 / 874;
    rc.x = W - 1000 - 40; rc.y = rTop + rH / 2 - rc.height / 2 + 40;
    if (skin === "light") mascot(f, "happy", 880, pv.y - 300, 330);
  }

  function build(parent, loc, s, skin, x0, y0) {
    const out = [];
    const fns = [f1, f2, f3, f4, f5];
    for (let i = 0; i < 5; i++) {
      const f = frame(parent, `${skin === "dark" ? "Dark" : "Light"} 0${i + 1}`, x0 + i * W, y0, skin);
      fns[i](f, s, loc, skin);
      out.push(f.id);
    }
    return out;
  }
  // ---------- iPad 13" (2064x2752): real iPad-width renders inside the v3 iPad Pro 11 mock ----------
  const IW = 2064, IH = 2752, IPAD_C = "7878:4485", ISC = 0.7544;
  let IPADC = null;
  function ipad(f, x, y, skin, loc, screen) {
    const g = figma.createFrame(); f.appendChild(g);
    g.name = "ipad"; g.fills = []; g.clipsContent = false; g.resize(2068 * ISC, 2788 * ISC); g.x = x; g.y = y;
    const sx = 200 * ISC, sw = 1668 * ISC, sh = 2388 * ISC;
    const sh0 = figma.createRectangle(); g.appendChild(sh0);
    sh0.name = "shadow"; sh0.resize(g.width - 8, g.height - 8); sh0.x = 4; sh0.y = 4; sh0.cornerRadius = 120 * ISC;
    sh0.fills = [solid(hex("#0A0B0D"))];
    sh0.effects = skin === "dark" ? [shadow(10, 20, 0.6), shadow(60, 160, 0.55)] : [shadow(30, 80, 0.18, hex("#1A1D3A")), shadow(6, 18, 0.12, hex("#1A1D3A"))];
    const scr = figma.createFrame(); g.appendChild(scr);
    scr.name = "screen"; scr.resize(sw, sh); scr.x = sx; scr.y = sx; scr.cornerRadius = 50 * ISC; scr.clipsContent = true;
    scr.fills = [solid(SKIN[skin].app)];
    const im = IM[`v4caps/${loc}/${SKIN[skin].arm}/ipad-${screen}.png`];
    const r = figma.createRectangle(); scr.appendChild(r);
    r.name = "ui"; r.resize(sw, sw * im.h / im.w); r.fills = [{ type: "IMAGE", imageHash: im.hash, scaleMode: "FILL" }];
    // status bar: v3 phone pieces, time left, icons right
    const sb = SRC.findOne(n => n.name === "statusbar").clone(); scr.appendChild(sb);
    sb.fills = []; sb.rescale(0.8); sb.x = 0; sb.y = -6;
    const extra = sw - sb.width;
    sb.resizeWithoutConstraints(sw, sb.height);
    for (const c of sb.children) if (c.name !== "9:41") c.x += extra - 20; else c.x -= 16;
    if (skin === "light") for (const n of sb.findAll(() => true)) {
      if (n.name === "battery") { n.fills = [solid(SKIN.light.text)]; continue; }
      if ("fills" in n && n.fills.length && n.fills[0].type === "SOLID") n.fills = [solid(SKIN.light.text, n.fills[0].opacity)];
    }
    const hi = figma.createRectangle(); scr.appendChild(hi);
    hi.name = "home-indicator"; hi.resize(320 * ISC * 1.1, 10); hi.cornerRadius = 5;
    hi.x = (sw - hi.width) / 2; hi.y = sh - 22;
    hi.fills = [solid(skin === "dark" ? hex("#FFFFFF") : hex("#16161A"), 0.9)];
    const body = IPADC.createInstance(); g.appendChild(body);
    body.rescale(ISC); body.x = 0; body.y = 0;
    return { g, top: y + sx, left: x + sx, w: sw, h: sh };
  }
  const IPAD_Y = 760;
  function ihead(f, parts, loc, skin) {
    return headline(f, parts, loc, skin, { x: 140, w: IW - 280, size: 168, maxH: IPAD_Y - 150 - 60 });
  }
  function centerX(n) { n.x = (IW - n.width) / 2; return n; }
  function iframes(f, i, s, loc, skin) {
    const us = !!META[loc + SKIN[skin].arm].recalls;
    const parts = [s.f1, s.f2, s.f3, us ? s.f4us : s.f4, s.f5][i];
    ihead(f, parts, loc, skin);
    const screen = ["home", "vehicle", "costs", us ? "vehicle" : "home", "settings"][i];
    const d = ipad(f, 252, IPAD_Y, skin, loc, screen);
    const T = d.top;
    if (i === 0) {
      if (skin === "dark") {
        const a = centerX(card(f, "car0", 0, T + 820, 1480, skin, { loc }));
        centerX(card(f, "due1", 0, a.y + a.height + 40, 1480, skin, { loc }));
      } else {
        const h = centerX(card(f, "hero", 0, T + 900, 1400, skin, { loc }));
        mascot(f, "worried", 150, h.y - 330, 380);
      }
    } else if (i === 1) {
      const rc = centerX(card(f, "record", 0, T + 1250, 1480, skin, { loc }));
      if (skin === "dark") { rc.strokes = [solid(hex("#FFFFFF"), 0.16)]; rc.effects = [shadow(60, 120, 0.7), shadow(10, 24, 0.45)]; }
    } else if (i === 2) {
      centerX(card(f, "total", 0, T + 900, 1480, skin, { loc }));
    } else if (i === 3) {
      if (us) centerX(card(f, "recalls", 0, T + 380, 1260, skin, { loc }));
      else {
        const cs = ["car0", "car1", "car2"].map(k => card(f, k, 0, 0, 1400, skin, { loc }));
        const room = IH - 120 - (T + 300), need = cs.reduce((a, c) => a + c.height, 0) + 80;
        const k = Math.min(1, room / need);
        let y = T + 300 + (room - need * k) / 2;
        for (const c of cs) { c.resize(c.width * k, c.height * k); c.cornerRadius *= k; centerX(c); c.y = y; y += c.height + 40 * k; }
      }
    } else {
      const pv = centerX(card(f, "privacy", 0, T + 380, 1480, skin, { loc }));
      centerX(card(f, "records", 0, pv.y + pv.height + 60, 1300, skin, { loc }));
      if (skin === "light") mascot(f, "happy", IW - 560, pv.y - 360, 400);
    }
  }
  function buildIpad(parent, loc, s, skin, x0, y0) {
    const out = [];
    for (let i = 0; i < 5; i++) {
      const f = frame(parent, `${skin === "dark" ? "Dark" : "Light"} 0${i + 1}`, x0 + i * IW, y0, skin, IW, IH);
      iframes(f, i, s, loc, skin);
      out.push(f.id);
    }
    return out;
  }

  // Build one locale (both skins) in a section; export each frame; optionally remove it.
  async function run(loc, S, o = {}) {
    await figma.loadAllPagesAsync();
    const pg = figma.root.children.find(p => p.name === "App Store Screenshots v4");
    await figma.setCurrentPageAsync(pg);
    const dev = o.device ?? "phone";
    await prepare(loc, dev);
    if (dev === "ipad") IPADC = await figma.getNodeByIdAsync(IPAD_C);
    const name = (o.section ?? (dev === "ipad" ? "v4 iPad " : "v4 iPhone ")) + loc;
    const old = pg.children.find(n => n.name === name); if (old) old.remove();
    const sec = figma.createSection(); pg.appendChild(sec); sec.name = name;
    sec.x = o.x ?? 0; sec.y = o.y ?? 0;
    const B = dev === "ipad" ? buildIpad : build, FW = dev === "ipad" ? IW : W, FH = dev === "ipad" ? IH : H;
    const ids = [...B(sec, loc, S[loc], "dark", 100, 100), ...B(sec, loc, S[loc], "light", 100, FH + 300)];
    sec.resizeWithoutConstraints(100 + 5 * FW + 100, FH + 300 + FH + 100);
    const out = [];
    if (o.export) for (const id of ids) { // warm-up: first export can run before image fills decode
      const f = await figma.getNodeByIdAsync(id); await f.exportAsync({ format: "PNG", constraint: { type: "SCALE", value: 0.05 } });
    }
    if (o.export) for (const id of ids) {
      const f = await figma.getNodeByIdAsync(id);
      const b = await f.exportAsync({ format: "PNG", constraint: { type: "SCALE", value: o.scale ?? 1 } });
      const skin = f.name.startsWith("Dark") ? "dark" : "light";
      await fetch(`http://localhost:9232/${o.export}/${dev}/${loc}/${skin}/${f.name.slice(-2)}.png`, { method: "PUT", body: b });
      out.push(f.name);
    }
    if (o.remove) sec.remove();
    IM = {}; // image hashes stay valid in the file; keep memory small across locales
    return { ids, out };
  }
  return { prepare, build, run, IM, META };
})();
