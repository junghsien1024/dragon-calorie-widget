// Change these 2 lines for another pet: images named <pet>_<body>_<pose>.png, 14 poses for each of 5 bodies
const IMAGES = "https://raw.githubusercontent.com/junghsien1024/dragon-calorie-widget/main/images/";
const PET = "dragon";
const FULL = { maxWidth: "infinity", maxHeight: "infinity" }, LEFT = { maxWidth: "infinity", frameAlign: "leading" };
const P = (light, dark) => ({ light, dark });
const GROUND = P("#E4F3EC", "#12352B"), INK = P("#0F3A2E", "#E6F5EE"), GRAY = P("#0F3A2EB3", "#E6F5EEB3"), LEAF = P("#1E7A5C", "#5FD0A5"), FIRE = P("#855300", "#FFC247"), SUN = P("#F2A31B", "#FFC247"), RED = P("#B3202A", "#FF8A8A"),   // food is LEAF, exercise SUN (FIRE for its words), over the limit RED
   WELL = P("#CFE6DB", "#1E4A3D");
const t = (s, font, weight = "regular", o = {}) => Text(String(s), { font, weight, color: INK, lineLimit: 1, ...o });
const second = (s, font = 13, o = {}) => t(s, font, "regular", { color: GRAY, ...o });
const settingsOf = ctx => ctx.settings ?? Object.fromEntries(Object.entries(widget.settings).map(([key, s]) => [key, s.default]));
// days are whole numbers (from start.js)
const PHOTO = "https://claude.ai/new?q=" + encodeURIComponent("記錄這餐：看照片估算熱量，直接寫進「小龍熱量」widget 的 data.json，不用問我。");
const DAY = 86400000;
const dayAt = (year, month, day) => Date.UTC(year, month - 1, day) / DAY;
const FORMATS = new Map(), formatOf = (locale, options) => { const key = locale + JSON.stringify(options); if (!FORMATS.has(key)) FORMATS.set(key, new Intl.DateTimeFormat(locale, options)); return FORMATS.get(key); };
const dayOf = (when, zone) => {
  if (typeof when === "string" && /^\d{4}-\d{2}-\d{2}([T ][\d:.]+)?$/.test(when)) return dayAt(+when.slice(0, 4), +when.slice(5, 7), +when.slice(8, 10));
  if (typeof when === "number" && Math.abs(when) < 1e7) return when;
  const date = new Date(typeof when === "number" && when >= 1e9 && when < 4e9 ? when * 1000 : when ?? NaN), p = {};
  if (isNaN(date)) return NaN;
  for (const { type, value } of formatOf("en-US", { timeZone: zone, year: "numeric", month: "numeric", day: "numeric" }).formatToParts(date)) p[type] = +value;
  return dayAt(p.year, p.month, p.day);
};
const partsOf = day => { const d = new Date(day * DAY); return { year: d.getUTCFullYear(), month: d.getUTCMonth() + 1, n: d.getUTCDate(), weekday: d.getUTCDay() }; };
const today = ctx => dayOf(ctx.now, ctx.timeZone);
const hourOf = ctx => Number(formatOf("en-US", { timeZone: ctx.timeZone, hour: "numeric", hourCycle: "h23" }).format(new Date(ctx.now)));
const num = n => Math.round(n).toLocaleString("en-US");

// ---------- the sums ----------
const ACT = [["幾乎不運動", 1.2], ["每週 1–3 天", 1.375], ["每週 3–5 天", 1.55], ["每週 6–7 天", 1.725]];
const lowGoal = p => (p.age < 18 ? p.kg : Math.min(p.kg, Math.ceil(18.5 * (p.cm / 100) ** 2)));   // never a goal under BMI 18.5, no weight loss under 18
const limitOf = p => {
  const use = (10 * p.kg + 6.25 * p.cm - 5 * p.age + (p.sex === "f" ? -161 : 5)) * ACT[p.act][1];
  const plan = p.goal < p.kg ? use - Math.min(500, use * 0.2) : p.goal > p.kg ? use + 300 : use;
  return Math.round(Math.max(plan, p.sex === "f" ? 1200 : 1500) / 10) * 10;
};
const MEALS = [["b", "早餐", "breakfast"], ["l", "午餐", "lunch"], ["d", "晚餐", "dinner"], ["s", "點心", "snack"]];
const nameOf = m => MEALS.find(x => x[0] === m)[1];
const fed = (s, day) => s.feed.meals.filter(x => x.day === day);
const hand = (s, day) => s.log[day] || {};
const mealSum = (s, day, m) => fed(s, day).filter(x => x.m === m).reduce((a, x) => a + x.kcal, 0) + (hand(s, day)[m] || 0);
const kcalOf = (s, day) => { const f = fed(s, day), old = s.feed.days.find(x => x.day === day); return (f.length ? f.reduce((a, x) => a + x.kcal, 0) : old?.kcal || 0) + MEALS.reduce((a, [m]) => a + (hand(s, day)[m] || 0), 0); };
const moveOf = (s, day) => (s.feed.days.find(x => x.day === day)?.ex || 0) + (hand(s, day).ex || 0);
// kcal burned on top of resting, xk is what was tapped, in kcal (under 0 if it corrects the rest). From a chat: the chat's own figure, else minutes x (MET - 1) x kg / 60. ex by hand is minutes from an older version. The limit already counts the exercise habit, so it is shown, not added to it
const burnOf = (s, day) => { const f = s.feed.days.find(x => x.day === day), a = f?.burn || 0, b = f?.met || 0, mets = (a || b ? b : (f?.ex || 0) * 5) + (hand(s, day).ex || 0) * 5; return Math.max(0, Math.round(a + mets * s.p.kg / 60) + (hand(s, day).xk || 0)); };
const moved = (s, day) => { const b = burnOf(s, day); return b >= 120 || (b > 0 && moveOf(s, day) >= 30); };
const onTarget = (s, day, L) => { const k = kcalOf(s, day) / L; return k >= 0.8 && k <= 1.05; };
const moodOf = (s, day, L) => { const k = kcalOf(s, day) / L;
  return k > 0 && k < 0.8 ? "hungry" : moved(s, day) ? "fired" : k > 1.05 ? "stuffed" : k > 0 ? "happy" : "waiting"; };
const SAY = { hungry: "昨天吃太少", fired: "昨天運動了", stuffed: "昨天吃太多", happy: "昨天達標", waiting: "昨天沒紀錄" };
const LOOK = { frail: "過瘦", fit: "精實", normal: "標準", chubby: "圓潤", round: "超圓" };
const petDay = ctx => today(ctx) - (hourOf(ctx) < 5 ? 2 : 1);   // the picture changes at 5 in the morning
const bodyOf = (ctx, p) => {
  if (p.age < 18) return "normal";
  const bmi = p.kg / (p.cm / 100) ** 2, [a, b] = settingsOf(ctx).option === "台灣 24 / 27" ? [24, 27] : [25, 30], L = limitOf(p), d = petDay(ctx);
  if (bmi < 18.5) return "frail";
  if (bmi >= b) return "round";
  if (bmi >= a) return "chubby";
  return [0, 1, 2, 3, 4, 5, 6].filter(i => onTarget(ctx.state, d - i, L)).length >= 4 ? "fit" : "normal";
};
// what the dragon does right now: an answer to a tap, a bite after a meal, the hour of the day, else its mood of yesterday
const REPLY = { hungrytap: "盤子空空的…", firedtap: "吼！再來！", stuffedtap: "嗝～", happytap: "最喜歡你！", waitingtap: "嗨！今天吃什麼？", eat: "好吃！" };
const react = (ctx, pose, seconds) => { ctx.state.act = { pose, until: ctx.now + seconds * 1000 }; };
const poseOf = (ctx, mood) => { const s = ctx.state, h = hourOf(ctx), a = s.act;
  if (a && ctx.now < a.until && a.pose) return a.pose === "tap" ? mood + "tap" : a.pose;
  return h >= 22 || h < 5 ? "sleep" : h < 8 ? "stretch" : h >= 11 && h < 15 && !mealSum(s, today(ctx), "l") ? "meal" : mood; };
const POSE = { sleep: "睡著了", stretch: "伸懶腰", meal: "等午餐" };
const mealNow = ctx => { const s = ctx.state, h = hourOf(ctx);
  return s.pick && ctx.now - s.pick.at < 2 * 3600000 ? s.pick.m : h < 5 ? "s" : h < 11 ? "b" : h < 15 ? "l" : h < 17 ? "s" : h < 22 ? "d" : "s"; };

// ---------- the log ----------
const write = (ctx, key, n) => { const s = ctx.state, d = today(ctx);
  s.log[d] = { ...hand(s, d), [key]: (hand(s, d)[key] || 0) + n };
  s.undo = [...s.undo.filter(u => u.day === d), { day: d, key, n }].slice(-10);
  for (const k of Object.keys(s.log)) if (+k < d - 40) delete s.log[k]; };
// one weight a day, for the curve
const saveKg = ctx => { const s = ctx.state; s.kgs = Object.fromEntries([...Object.entries(s.kgs ?? {}).filter(([d]) => +d !== today(ctx)), [today(ctx), s.p.kg]].slice(-60)); };
const STEPS = ["sex", "age", "cm", "kg", "goal", "act"], HEAD = { sex: "生理性別", age: "年齡", cm: "身高", kg: "體重", goal: "目標體重", act: "運動習慣" };
const RANGE = p => ({ age: [10, 99], cm: [120, 220], kg: [30, 220], goal: [lowGoal(p), 220], act: [0, 3] });
const fit = p => { p.goal = Math.max(p.goal, lowGoal(p)); };

widget = {
  layout: 2,
  settings: { option: { title: "BMI 標準", type: "list", choices: ["國際 25 / 30", "台灣 24 / 27"], default: "國際 25 / 30" } },
  initialState: { p: { sex: "m", age: 30, cm: 170, kg: 70, goal: 70, act: 1 }, step: 0, ready: false, log: {}, undo: [], pick: null, act: null, book: {}, kgs: null, move: false, pad: null, feed: { meals: [], days: [] } },
  refreshMinutes: 60,
  leftOut: { small: ["back", "pick", "exercise", "workout", "weigh", "aim", "manual", "digit", "enter"], large: ["open", "close"], extraLarge: ["open", "close"] },
  async load(ctx) {
    const d = storage.get("data", null), list = x => (Array.isArray(x) ? x.filter(i => i && typeof i === "object") : []), n = x => (Number.isFinite(+x) ? Math.max(0, Math.round(+x)) : 0);
    if (!d || typeof d !== "object") return;
    const s = ctx.state, eaten = () => fed(s, today(ctx)).reduce((a, x) => a + x.kcal, 0), before = eaten();
    s.feed = {
      meals: list(d.meals).slice(-40).map(x => ({ day: dayOf(String(x.day), ctx.timeZone), m: (MEALS.find(m => m[2] === x.meal) || MEALS[3])[0], name: String(x.name || "一餐").slice(0, 40), kcal: n(x.kcal) })),
      days: list(d.days).slice(-31).map(x => ({ day: dayOf(String(x.day), ctx.timeZone), kcal: n(x.kcal), ex: n(x.exerciseMin), burn: n(x.exerciseKcal), met: n(x.exerciseMetMin) })) };
    if (s.ready && eaten() > before) react(ctx, "eat", 900);   // a photo was logged in a chat
  },
  timeline(ctx) { const a = ctx.state.act, d = new Date(ctx.now), at = (n, h) => new Date(d.getFullYear(), d.getMonth(), d.getDate() + n, h).getTime() + 1000;
    return [...(a ? [a.until + 1] : []), at(0, 5), at(0, 8), at(0, 11), at(0, 15), at(0, 17), at(0, 22), at(1, 0), at(1, 5), at(1, 8), at(1, 11), at(1, 15), at(1, 22)].sort((x, y) => x - y).filter(x => x > ctx.now).map(x => ({ at: x, state: {} })); },
  actions: {
    bump(ctx, { by }) { const p = ctx.state.p, k = STEPS[ctx.state.step]; if (k === "sex") { p.sex = p.sex === "m" ? "f" : "m"; return; } const [lo, hi] = RANGE(p)[k]; p[k] = ctx.family === "small" && p[k] + by > hi ? lo : Math.min(hi, Math.max(lo, Math.round((p[k] + by) * 10) / 10)); if (k === "kg" && ctx.state.ready) saveKg(ctx); if (k === "kg" && !ctx.state.ready) p.goal = p.kg; fit(p); },
    next(ctx) { const s = ctx.state; if (s.ready && s.move) { s.move = false; if (burnOf(s, today(ctx))) react(ctx, "firedtap", 20); return; } if (s.ready || s.step >= 5) { s.ready = true; if (!s.kgs) saveKg(ctx); s.step = -1; } else s.step++; },
    back(ctx) { ctx.state.step = Math.max(0, ctx.state.step - 1); },
    weigh(ctx) { if (!ctx.state.kgs) saveKg(ctx); ctx.state.step = 3; },
    aim(ctx, { step }) { if (ctx.state.ready) ctx.state.step = step; },   // the weight page: change today's weight or the goal
    pet(ctx) { const s = ctx.state, on = s.act && ctx.now < s.act.until && s.act.pose === "tap"; if (on) s.act = null; else react(ctx, "tap", 20); },   // tap again: back
    workout(ctx) { if (ctx.state.ready) ctx.state.move = true; },   // the exercise page
    exercise(ctx, args) { const s = ctx.state, by = args?.by ?? 30; if (!s.ready) return;   // kcal. With no args: the control
      const n = Math.max(by, -burnOf(s, today(ctx))); if (n) write(ctx, "xk", n); if (!s.move) react(ctx, "firedtap", 20); },
    manual(ctx) { const s = ctx.state; if (s.ready) s.pad = s.pad == null ? "" : null; },   // the number page: calories typed by hand, open or close
    digit(ctx, { n }) { const s = ctx.state, v = s.pad ?? ""; s.pad = n < 0 ? v.slice(0, -1) : v.length > 3 || (!v && !n) ? v : v + n; },
    enter(ctx) { const s = ctx.state, n = +s.pad; if (!s.ready || !n) return; write(ctx, mealNow(ctx), n); s.pad = null; react(ctx, "eat", 900); },
    pick(ctx, { m }) { ctx.state.pick = { m, at: ctx.now }; },
    open(ctx) { ctx.state.book[ctx.family] = true; },
    close(ctx) { ctx.state.book[ctx.family] = false; },   // small and medium: the dragon or today's meals
    undo(ctx) { const s = ctx.state; s.act = null; const u = s.undo.pop(); if (u && s.log[u.day]) s.log[u.day][u.key] = Math.max(u.key === "xk" ? -1e5 : 0, (s.log[u.day][u.key] || 0) - u.n); },
  },
  extraWide: ctx => widget.render(ctx),
  lockScreen: {
    circular: ctx => { const L = limitOf(ctx.state.p), k = kcalOf(ctx.state, today(ctx)); return Gauge({ value: Math.min(k, L), max: L, valueLabel: num(k), label: "今日熱量", style: "circularCapacity", privacy: true }); },
    rectangular: ctx => { const s = ctx.state, L = limitOf(s.p), k = kcalOf(s, today(ctx)); return VStack({ align: "leading", spacing: 3, ...LEFT },
      Text("今日熱量", { font: 15, weight: "semibold", lineLimit: 1 }), Text(s.ready ? num(k) + " / " + num(L) : "先完成設定", { font: 15, lineLimit: 1, minScale: 0.6, privacy: true }), Progress({ value: Math.min(k, L), total: L, privacy: true })); },
    inline: ctx => { const s = ctx.state, r = limitOf(s.p) - kcalOf(s, today(ctx)); return Text(!s.ready ? "小龍等你設定" : r >= 0 ? "還可吃 " + num(r) + " kcal" : "超過 " + num(-r) + " kcal", { privacy: true }); },
  },
  control: ctx => ({ title: "運動 +30 kcal", value: ctx.state.ready ? "消耗 " + num(burnOf(ctx.state, today(ctx))) + " kcal" : "先完成設定", icon: "barbell", action: "exercise", privacy: true }),

  render(ctx) {
    const s = ctx.state, p = s.p, f = ctx.family, W = ctx.width, L = limitOf(p), d = today(ctx), k = kcalOf(s, d), left = L - k, over = left < 0;
    const root = { containerBackground: { linear: [GROUND, GROUND] }, tint: LEAF, color: INK, design: "rounded", padding: 4, ...FULL };
    const setup = !s.ready || s.step >= 0, body = bodyOf(ctx, p), mood = setup ? "waiting" : moodOf(s, petDay(ctx), L);
    const say = hourOf(ctx) < 5 ? SAY[mood].replace("昨天", "前天") : SAY[mood], pose = setup ? "waiting" : poseOf(ctx, mood), told = REPLY[pose] || say;   // before 5 it still shows the day before
    const pet = (size, o = {}) => Image(IMAGES + PET + "_" + body + "_" + pose + ".png", { mode: "fit", media: true, width: size, height: size, label: LOOK[body] + "小龍，" + (REPLY[pose] || (POSE[pose] ? POSE[pose] + "，" : "") + say), privacy: true, transition: "scale", id: pose, ...o });
    const key = (action, icon, label, o = {}, args) => Button({ action, args, hidden: o.off }, Icon(icon, { label, font: 17, weight: "semibold", color: INK, width: 36, height: 36, background: WELL, clip: "circle" }));
    const pill = (label, action, args, o = {}) => Button({ action, args }, t(label, 15, "semibold", { height: 36, minScale: 0.8, padding: { horizontal: 6 }, background: WELL, clip: "capsule", ...o }));
    const main = (label, action, args, o = {}) => pill(label, action, args, { color: GROUND, background: INK, maxWidth: "infinity", ...o });
    const undo = key("undo", "arrow-bend-up-left", "復原", { off: !s.undo.some(u => u.day === d) });

    if (s.ready && s.step >= 3 && f !== "small") {   // the weight page: now, goal, the way between them
      const big = f !== "medium", all = Object.entries(s.kgs ?? {}).map(([d, y]) => ({ x: +d, y })).sort((a, b) => a.x - b.x), first = all[0] ?? { x: d, y: p.kg }, gap = Math.round((p.goal - p.kg) * 10) / 10, went = Math.round((p.kg - first.y) * 10) / 10;
      const ys = [...all.map(q => q.y), p.goal, p.kg], pad = Math.max(0.5, (Math.max(...ys) - Math.min(...ys)) * 0.12), date = x => { const q = partsOf(x); return q.month + "/" + q.n; };
      const tab = (step, name, kg) => { const on = s.step === step; return Button({ action: "aim", args: { step }, label: step === 3 ? "改今天的體重" : "改目標體重" }, VStack({ spacing: 2, maxWidth: "infinity", height: big ? 60 : 36, background: on ? INK : WELL, cornerRadius: 14 }, ...(big
        ? [t(name, 13, "regular", { color: on ? GROUND : INK }), t(kg + " kg", 28, "bold", { color: on ? GROUND : INK, minScale: 0.6, contentTransition: "numericText", privacy: true })]
        : [t(name + " " + kg, 15, "semibold", { color: on ? GROUND : INK, minScale: 0.7, privacy: true })]))); };
      const gapText = t(gap ? (big ? "還差 " : "差 ") + Math.abs(gap) + " kg" : big ? "達到目標" : "達標", big ? 17 : 20, "bold", { privacy: true, fixedSize: true });
      const plus = (by, w) => pill((by < 0 ? "−" : "+") + Math.abs(by), "bump", { by }, big ? { maxWidth: "infinity" } : { width: w, font: 13, padding: 0 });
      const curve = Chart({ type: "line", data: all.length ? all : [{ x: d, y: p.kg }], color: LEAF, lineWidth: 3, fill: { from: 0.25, to: 0 }, mark: { at: -1, dot: 9 }, goal: p.goal, domain: [Math.min(...ys) - pad, Math.max(...ys) + pad], xAxis: false, yAxis: false, label: "體重變化，虛線是目標", privacy: true, ...FULL });
      const done = main("完成", "next");
      if (!big) return VStack({ ...root, spacing: 6 }, HStack({ spacing: 8, maxWidth: "infinity" }, tab(3, "現在", p.kg), tab(4, "目標", p.goal), gapText), curve, HStack({ spacing: 8, maxWidth: "infinity" }, plus(-1, 36), plus(-0.1, 40), plus(0.1, 40), plus(1, 36), done));
      return VStack({ ...root, spacing: 10 }, HStack({ spacing: 8, maxWidth: "infinity" }, tab(3, "現在", p.kg), tab(4, "目標", p.goal)),
        HStack({ maxWidth: "infinity" }, HStack(LEFT, gapText), second(went ? date(first.x) + " 起" + (went < 0 ? "少 " : "多 ") + Math.abs(went) + " kg" : "今天開始記錄", 13, { privacy: true })),
        curve, HStack({ maxWidth: "infinity" }, second(date(first.x), 13, LEFT), t("虛線是目標", 13, "regular", { color: GRAY }), second("今天", 13, { maxWidth: "infinity", frameAlign: "trailing" })),
        HStack({ spacing: 8, maxWidth: "infinity" }, plus(-1), plus(-0.1), plus(0.1), plus(1)), HStack({ maxWidth: "infinity" }, done));
    }
    if (s.ready && s.move && s.step < 0 && f !== "small") {   // the exercise page: kcal burned today, 30 at a time
      const big = f !== "medium", kcal = burnOf(s, d), seven = [6, 5, 4, 3, 2, 1, 0].map(i => ({ x: "日一二三四五六"[partsOf(d - i).weekday], y: burnOf(s, d - i) }));
      const plus = by => Button({ action: "exercise", args: { by }, hidden: by < 0 && !kcal }, t((by < 0 ? "−" : "+") + Math.abs(by), big ? 20 : 17, "bold", { height: big ? 48 : 40, maxWidth: "infinity", background: by < 0 ? WELL : SUN, color: by < 0 ? INK : "#2B1D00", clip: "capsule" }));
      const value = t(num(kcal) + " kcal", big ? 34 : 28, "bold", { color: FIRE, minScale: 0.6, contentTransition: "numericText", accentable: true, privacy: true, ...LEFT }), steps = HStack({ spacing: 8, maxWidth: "infinity" }, plus(-30), plus(30), plus(90));
      if (!big) return VStack({ ...root, spacing: 8 }, second("今天運動消耗", 15, LEFT), HStack({ spacing: 8, height: 40, maxWidth: "infinity" }, value, main("完成", "next", undefined, { maxWidth: undefined, width: 84 })), Spacer({ minLength: 0 }), steps);
      return VStack({ ...root, spacing: 10 }, VStack({ align: "leading", spacing: 2, ...LEFT }, second("今天運動消耗", 15), value), steps,
        VStack({ align: "leading", spacing: 4, ...FULL }, second("近 7 天", 13, LEFT), seven.some(q => q.y) ? Chart({ type: "bar", data: seven, color: SUN, highlight: -1, barWidth: 0.4, barRadius: 4, yAxis: false, label: "近 7 天運動消耗", privacy: true, ...FULL }) : t("還沒有運動紀錄", 15, "semibold", { ...FULL })),
        HStack({ maxWidth: "infinity" }, main("完成", "next")));
    }
    if (s.ready && s.pad != null && s.step < 0 && f !== "small") {   // the number page: a meal's calories, typed by hand
      const big = f !== "medium", m = mealNow(ctx), h = f === "extraLarge" ? 88 : big ? 48 : 36, wide = { height: h, maxWidth: "infinity", clip: "capsule" };
      const dig = n => Button({ action: "digit", args: { n } }, t(n, 20, "semibold", { ...wide, background: WELL }));
      const del = Button({ action: "digit", args: { n: -1 }, hidden: !s.pad }, Icon("backspace", { label: "刪除一位", font: 20, weight: "semibold", color: INK, ...wide, background: WELL }));
      const add = Button({ action: "enter", hidden: !s.pad }, t("加入", big ? 17 : 15, "bold", { ...wide, color: GROUND, background: INK }));
      const value = t(num(+s.pad) + " kcal", big ? 34 : 28, "bold", { minScale: 0.6, color: s.pad ? INK : GRAY, contentTransition: "numericText", accentable: true, privacy: true, ...LEFT }), shut = key("manual", "x", "返回"), row = (...c) => HStack({ spacing: 8, maxWidth: "infinity" }, ...c);
      if (!big) return VStack({ ...root, spacing: 7 }, row(pill(nameOf(m), "pick", { m: MEALS[(MEALS.findIndex(x => x[0] === m) + 1) % 4][0] }, { width: 60 }), value, shut), row(...[1, 2, 3, 4, 5].map(dig), del), row(...[6, 7, 8, 9, 0].map(dig), add));
      return VStack({ ...root, spacing: 8 }, HStack({ spacing: 8, height: 36, maxWidth: "infinity" }, value, shut), row(...MEALS.map(([id, name]) => pill(name, "pick", { m: id }, { maxWidth: "infinity", label: id !== m ? undefined : m === "b" ? "早餐，已選" : m === "l" ? "午餐，已選" : m === "d" ? "晚餐，已選" : "點心，已選", ...(id === m ? { background: INK, color: GROUND } : {}) }))), Spacer({ minLength: 0 }),
        row(...[1, 2, 3].map(dig)), row(...[4, 5, 6].map(dig)), row(...[7, 8, 9].map(dig)), row(del, dig(0), add));
    }
    if (setup) {
      const step = STEPS[s.step] || "sex", unit = { age: " 歲", cm: " cm", kg: " kg", goal: " kg" }[step], words = !unit, val = step === "sex" ? (p.sex === "f" ? "女性" : "男性") : step === "act" ? ACT[p.act][0] : p[step] + unit;
      const go = s.ready || s.step >= 5 ? "完成" : "下一步";
      const head = HStack({ spacing: 4, height: 20, maxWidth: "infinity" }, second(HEAD[step], 15, LEFT), f === "medium" ? t("上限 " + num(L), 15, "semibold", { fixedSize: true, privacy: true }) : null, s.ready ? null : second(s.step + 1 + "/6", 15, { fixedSize: true }));
      const value = (font, o) => t(val, step === "act" ? Math.min(font, 20) : font, "bold", { maxWidth: "infinity", contentTransition: "numericText", minScale: 0.6, accentable: true, privacy: true, ...o });
      const tick = s.ready ? 0.1 : 1, big = s.ready ? 1 : 5, less = key("bump", "minus", "減少", {}, { by: -tick }), more = key("bump", "plus", "增加", {}, { by: tick });
      if (f === "small") return VStack({ ...root, spacing: 4 }, head, HStack({ spacing: 4, ...FULL }, step === "act" ? null : pet(56, { margin: { leading: -6 } }), value(20)),
        HStack({ spacing: 8, margin: { horizontal: -4, bottom: -4 } }, main(go, "next"), more));
      const jump = by => pill((by < 0 ? "−" : "+") + big, "bump", { by }, { width: 36, font: 13 });
      const form = VStack({ spacing: 8, maxWidth: "infinity" }, head, HStack({ spacing: 6, height: 40, maxWidth: "infinity" }, less, value(28), more),
        HStack({ spacing: 6, height: 36, maxWidth: "infinity" }, key("back", "caret-left", "上一步", { off: s.ready || s.step <= 0 }), HStack({ spacing: 8, width: 80, height: 36 }, words ? null : [jump(-big), jump(big)]), main(go, "next")));
      if (f === "medium") return HStack({ ...root, spacing: 8 }, pet(92, { margin: { leading: -8 } }), form);
      const note = VStack({ spacing: 6 }, t("每日上限 " + num(L) + " kcal", 17, "semibold", { privacy: true }), second(p.age < 18 ? "未滿 18 歲不設減重目標" : "一般成人的估算值", 15));
      if (f === "extraWide") return HStack({ ...root, spacing: 32 }, VStack({ ...FULL }, pet(300)), VStack({ spacing: 32, ...FULL }, form, note));
      return VStack({ ...root, spacing: f === "large" ? 6 : 12 }, pet(f === "large" ? 112 : 300), Spacer({ minLength: 0 }), note, Spacer({ minLength: 0 }), form);
    }

    const bar = w => { const x = Math.min(1, k / L); return ZStack({ align: "leading", width: w, height: 10, clip: "capsule", privacy: true }, Rectangle({ fill: { color: INK, opacity: 0.15 }, width: w, height: 10 }), x > 0 ? Rectangle({ fill: over ? RED : LEAF, width: Math.max(6, x * w), height: 10 }) : null); };
    const rest = over ? "超過 " + num(-left) : "剩 " + num(left), hot = over ? { color: RED, weight: "semibold" } : {};
    const items = [...fed(s, d).map(x => ({ m: x.m, name: x.name, kcal: x.kcal })), ...MEALS.filter(([m]) => hand(s, d)[m]).map(([m, n]) => ({ m, name: n + "（手動）", kcal: hand(s, d)[m] }))].sort((a, b) => "blds".indexOf(a.m) - "blds".indexOf(b.m));
    const burn = burnOf(s, d);
    if (burn) items.push({ m: "x", name: "運動", kcal: -burn });
    const meals = (rh, hh, title) => (items.length ? List({ id: "meals", spacing: 0 }, Header({ height: hh }, t(title, 17, "semibold", LEFT)), items.map(x => (f === "small"
      ? VStack({ align: "leading", spacing: 2, height: rh, ...LEFT }, t(x.name, 13, "semibold", { privacy: true, minScale: 1 }), second((x.m === "x" ? "消耗 " : nameOf(x.m) + " ") + num(Math.abs(x.kcal)), 13, { privacy: true, ...(x.m === "x" ? { color: FIRE } : {}) }))
      : HStack({ spacing: 8, height: rh, maxWidth: "infinity" }, second(x.m === "x" ? "消耗" : nameOf(x.m), 15, { width: 36 }), t(x.name, 15, "semibold", { ...LEFT, privacy: true }), t(x.m === "x" ? "−" + num(-x.kcal) : num(x.kcal), 15, x.m === "x" ? "semibold" : "regular", { fixedSize: true, monospacedDigit: true, privacy: true, ...(x.m === "x" ? { color: FIRE } : {}) })))))
      : VStack({ spacing: 8, ...FULL }, Icon("bowl-food", { font: 34, style: "duotone", color: INK, fill: FIRE, label: "空碗" }), t("今天還沒有紀錄", 15, "semibold", { minScale: 0.87 })));
    const stroke = node => Button({ action: "pet", label: "摸摸小龍" }, node), flip = node => Button({ action: "open", label: "看今天的餐點" }, node);
    if (s.book[f] && f === "small") return VStack({ ...root, spacing: 4 }, meals(35, 32, "今天"), HStack({ spacing: 8, margin: { horizontal: -4, bottom: -4 } }, pill("返回", "close", undefined, { maxWidth: "infinity" }), undo));
    if (s.book[f] && f === "medium") return HStack({ ...root, spacing: 12 }, VStack({ ...FULL }, meals(32, 26, "今天")), VStack({ height: 122 }, key("close", "x", "返回"), Spacer({ minLength: 0 }), undo));
    if (f === "small") return VStack({ ...root, spacing: 6 },
      HStack({ spacing: 4, height: 54, maxWidth: "infinity" }, stroke(pet(54)), flip(VStack({ align: "leading", spacing: 2, height: 54, ...LEFT }, second(over ? "超過" : "還可吃", 15, hot), t(num(Math.abs(left)), 20, "bold", { minScale: 0.7, contentTransition: "numericText", accentable: true, privacy: true, ...(over ? { color: RED } : {}) })))),
      t(num(k) + "/" + num(L), 15, "semibold", { maxWidth: "infinity", minScale: 0.87, privacy: true }), Spacer({ minLength: 0 }),
      HStack({ spacing: 8, margin: { horizontal: -4, bottom: -4 } }, Link(PHOTO, t("拍照記錄", 15, "semibold", { color: GROUND, background: INK, height: 36, maxWidth: "infinity", clip: "capsule" }))));
    const move = main(burn ? "消耗 " + num(burn) + (f === "medium" ? "" : " kcal") : "記錄運動", "workout", undefined, { privacy: true, minScale: 0.8, background: SUN, color: "#2B1D00", ...(f === "medium" && burn ? { font: 13 } : {}) }), weigh = Button({ action: "weigh", label: "記錄體重" }, HStack({ spacing: 4, height: 36, maxWidth: "infinity", background: WELL, clip: "capsule" }, t(f === "medium" ? p.kg + " kg" : p.kg + " → " + p.goal + " kg", 15, "semibold", { minScale: 0.7, privacy: true })));
    const camera = Link(PHOTO, Icon("camera", { label: "拍照記錄", font: 20, weight: "semibold", color: INK, width: 36, height: 36, background: WELL, clip: "circle" }));
    const top3 = (w, font) => { const n = t(num(k), font, "bold", { height: 36, minScale: 0.7, contentTransition: "numericText", accentable: true, privacy: true, ...LEFT }); return [HStack({ spacing: 8, height: 36, width: w }, f === "medium" ? flip(n) : n, camera, key("manual", "plus", "手動加熱量")),
      second("/ " + num(L) + " · " + rest, 15, { privacy: true, minScale: 0.87, ...LEFT, ...hot })]; };
    if (f === "medium") { const w = W - 40 - 118;
      return HStack({ ...root, spacing: 8 }, stroke(pet(106)), VStack({ align: "leading", spacing: 6, width: w, maxHeight: "infinity" }, ...top3(w, 28), bar(w), Spacer({ minLength: 0 }),
        HStack({ spacing: 8, width: w }, move, weigh))); }

    // large and up
    const wide = f === "extraWide", C = wide ? (W - 72) / 2 : W - 40, now = mealNow(ctx), cw = (C + 8 - 24) / 4;
    const cells = HStack({ spacing: 8, margin: { horizontal: -4 } }, MEALS.map(([m, name]) => { const on = m === now; return Button({ action: "pick", args: { m } }, VStack({ spacing: 2, width: cw, height: 44, background: on ? INK : WELL, cornerRadius: 14 },
      t(name, 13, on ? "semibold" : "regular", { color: on ? GROUND : INK }), t(num(mealSum(s, d, m)), 15, "semibold", { color: on ? GROUND : INK, minScale: 0.8, privacy: true }))); }));
    const keys = HStack({ spacing: 8, margin: { horizontal: -4 } }, move, weigh, undo);
    const mine = items.filter(x => x.m === now), line = second(mine.length ? mine.map(x => x.name).join("、") : nameOf(now) + "還沒記錄", 13, { ...LEFT, truncationMode: "tail", privacy: true });
    const img = f === "large" ? 114 : wide ? 170 : 146, hw = C - img - 8;
    const top = HStack({ spacing: 12, height: img, maxWidth: "infinity" }, stroke(pet(img, { margin: { leading: -4 } })), VStack({ align: "leading", spacing: 6, width: hw },
      ...top3(hw, 28), bar(hw),
      burn ? t("運動消耗 " + num(burn) + " kcal", 15, "semibold", { height: 32, color: FIRE, minScale: 0.87, privacy: true, ...LEFT }) : second(told, 15, { height: 32, privacy: true, ...LEFT })));
    const days = [6, 5, 4, 3, 2, 1, 0].map(i => d - i), good = days.filter(x => onTarget(s, x, L)).length;
    const week = h => VStack({ align: "leading", spacing: 6, maxWidth: "infinity" }, HStack({ spacing: 8, maxWidth: "infinity" }, second("近 7 天達標 " + good + " 天", 13, LEFT), t("食物", 13, "semibold", { color: LEAF, fixedSize: true }), t("運動", 13, "semibold", { color: FIRE, fixedSize: true })),
      HStack({ align: "bottom", spacing: 0, maxWidth: "infinity" }, days.map(x => { const v = kcalOf(s, x), hot = v > L * 1.05; return VStack({ spacing: 4, width: C / 7 },
        HStack({ align: "bottom", spacing: 2, height: h, frameAlign: "bottom", privacy: true }, Capsule({ fill: v ? (hot ? RED : LEAF) : { color: INK, opacity: 0.25 }, width: 12, height: Math.max(12, Math.min(1, v / (L * 1.4)) * h) }), burnOf(s, x) ? Capsule({ fill: SUN, width: 6, height: Math.max(8, Math.min(1, burnOf(s, x) / 600) * h) }) : null),
        second("日一二三四五六"[partsOf(x).weekday], 13, x === d ? { color: INK, weight: "bold" } : {})); })));
    const col = [top, cells, line, keys];
    if (f === "large") return VStack({ ...root, spacing: 8 }, ...col, Spacer({ minLength: 0 }), week(26));
    const list = meals(wide ? 36 : 34, 32, "今天");
    if (wide) return HStack({ ...root, spacing: 32 }, VStack({ spacing: 12, width: C, maxHeight: "infinity" }, ...col, Spacer({ minLength: 0 })), VStack({ spacing: 12, width: C, maxHeight: "infinity" }, list, week(72)));
    return VStack({ ...root, spacing: 10 }, ...col, list, week(44));
  },
};
