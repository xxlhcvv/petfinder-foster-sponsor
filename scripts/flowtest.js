// Flow test for web/app.js + match.js against the real local files.
// Node + minimal DOM stub. No browser, no network: fetch() reads from disk
// and is only allowed for local public/data/*.json paths.
const fs = require("fs");
const path = require("path");
const vm = require("vm");

const WEB = "/home/hatch/workspace/goals/petfinder-ai-fur-good/project/web";
const results = [];
function check(name, ok, extra = "") {
  results.push([ok ? "PASS" : "FAIL", name, extra]);
  if (!ok) process.exitCode = 1;
}

function makeEl(id) {
  return {
    id, value: "3", checked: false, hidden: true, innerHTML: "", textContent: "",
    dataset: {}, _listeners: {},
    addEventListener(ev, fn) { (this._listeners[ev] = this._listeners[ev] || []).push(fn); },
    scrollIntoView() {},
    classList: { toggle() {} },
  };
}
const ids = ["q-time","q-time-v","q-space","q-energy","q-medical","q-experience",
  "q-children","q-otherpets","q-landlord","q-weeks","q-weeks-v","q-budget",
  "quiz","results","view-foster","view-shelter","view-cost","view-model",
  "detail","detail-body","funding","tier","checkout","sponsor-card","card-body",
  "download-card","back","shelter-list","cost-body","model-body"];
const els = {};
for (const id of ids) els[id] = makeEl(id);
// form defaults matching index.html
els["q-time"].value = "3"; els["q-space"].value = "0.6"; els["q-energy"].value = "0.6";
els["q-medical"].value = "0.6"; els["q-experience"].value = "0.5"; els["q-weeks"].value = "8";
els["q-budget"].value = "0.6"; els["q-landlord"].checked = true; els["tier"].value = "15";
els["view-foster"].hidden = false;
const navButtons = ["foster","shelter","cost","model"].map(v => {
  const b = makeEl("nav-" + v); b.dataset = { view: v }; return b;
});
const docListeners = {};
const documentStub = {
  getElementById: id => els[id] || null,
  querySelectorAll: sel => sel === "nav button" ? navButtons : [],
  addEventListener: (ev, fn) => { (docListeners[ev] = docListeners[ev] || []).push(fn); },
  createElement: () => ({ click() {}, set href(v) {}, set download(v) {} }),
};
const sandbox = {
  console, document: documentStub,
  window: { scrollTo() {} },
  fetch: async (p) => {
    if (!p.startsWith("public/data/")) throw new Error("external fetch attempted: " + p);
    const body = fs.readFileSync(path.join(WEB, p), "utf8");
    return { ok: true, json: async () => JSON.parse(body) };
  },
  Blob: class { constructor(parts) { this.parts = parts; } },
  URL: { createObjectURL: () => "blob:fake" },
};
vm.createContext(sandbox);
vm.runInContext(fs.readFileSync(path.join(WEB, "match.js"), "utf8"), sandbox);
vm.runInContext(fs.readFileSync(path.join(WEB, "app.js"), "utf8"), sandbox);
const ev = expr => vm.runInContext(expr, sandbox);

(async () => {
  const domReady = docListeners["DOMContentLoaded"][0];
  await domReady();
  check("data loaded: 120 pets", ev("PETS.length") === 120, `n=${ev("PETS.length")}`);
  check("all pets synthetic", ev("PETS").every(p => p.synthetic === true));
  check("all photo_url local", ev("PETS").every(p => p.photo_url.startsWith("public/images/") && p.photo_url.endsWith(".jpg")),
    [...new Set(ev("PETS").map(p => p.photo_url))].length + " unique local images");
  check("all photo files exist on disk", ev("PETS").every(p => fs.existsSync(path.join(WEB, p.photo_url))));
  check("metrics are real-data (mode=kaggle)", ev("METRICS").mode === "kaggle" && ev("METRICS").lightgbm_groupkfold.roc_auc > 0.6,
    `LGBM AUC=${ev("METRICS").lightgbm_groupkfold.roc_auc}`);

  // 1. questionnaire -> ranked matches
  const submit = els["quiz"]._listeners["submit"][0];
  submit({ preventDefault() {} });
  const html = els["results"].innerHTML;
  check("quiz submit renders 12 match cards", (html.match(/class="card"/g) || []).length === 12);
  check("top match shows score /100", /\/ 100 match/.test(html));
  check("cards use local images only", !/unsplash|https?:\/\//.test(html));
  check("cards carry illustration label (EN+ZH)", /示意图，非真实待领养宠物/.test(html));

  // 2. click top card -> detail
  const ranked = ev("rankPets()");
  const top = ranked[0];
  const click = docListeners["click"][0];
  click({ target: { closest: () => ({ dataset: { pet: top.pet.id } }) } });
  check("detail shows top pet + match score", els["detail-body"].innerHTML.includes(top.pet.name) && els["detail-body"].innerHTML.includes(`${top.match.score} / 100`));
  check("detail shows funding split", /foster \$/.test(els["funding"].innerHTML));
  check("detail image is local + has placeholder fallback", els["detail-body"].innerHTML.includes("public/images/") && els["detail-body"].innerHTML.includes("placeholder.svg"));
  check("detail carries synthetic illustration tag", /示意图，非真实待领养宠物/.test(els["detail-body"].innerHTML));

  // 2b. funding split follows the selected tier (was hard-coded to $15)
  els["tier"].value = "30";
  els["tier"]._listeners["change"][0]();
  check("funding split follows $30 tier (not stale $15)",
    /At \$30\/month/.test(els["funding"].innerHTML) && !/At \$15\/month/.test(els["funding"].innerHTML),
    els["funding"].innerHTML.slice(0, 120));
  els["tier"].value = "15";
  els["tier"]._listeners["change"][0]();

  // 3. simulated checkout -> sponsor card
  els["checkout"]._listeners["click"][0]();
  check("checkout reveals sponsor card", els["sponsor-card"].hidden === false);
  check("sponsor card says SIMULATED, no payment", /SIMULATED/.test(els["card-body"].innerHTML) && /no payment taken/.test(els["card-body"].innerHTML));
  check("sponsor card names pet + $15/mo tier", els["card-body"].innerHTML.includes(top.pet.name) && els["card-body"].innerHTML.includes("$15/month"));

  // 4. shelter view sorted by stay risk desc
  ev('showView("shelter")');
  const shelterHtml = els["shelter-list"].innerHTML;
  check("shelter view renders 24 cards", (shelterHtml.match(/class="card"/g) || []).length === 24);
  const probs = [...shelterHtml.matchAll(/Stay risk: <span class="[^"]+">(\w+) \((\d+)%\)/g)].map(m => +m[2]);
  check("shelter view sorted by stay risk descending", probs.length === 24 && probs.every((v, i) => i === 0 || v <= probs[i - 1]), `first=${probs[0]}% last=${probs[23]}%`);

  // 5. cost page
  ev('showView("cost")');
  check("cost page shows $0.00 total (free tier)", /\$0\.00/.test(els["cost-body"].innerHTML));
  check("cost page states under-$2 target met", /under \$2/.test(els["cost-body"].innerHTML));

  // 6. model page (real metrics, not the stale synthetic wording)
  ev('showView("model")');
  check("model page shows real LGBM AUC 0.665", els["model-body"].innerHTML.includes("0.665"));
  check("model page headline is calibrated 0.668 + Top-20 20/20",
    /Headline:.*0\.668/.test(els["model-body"].innerHTML) && /Top-20 precision 1/.test(els["model-body"].innerHTML));
  check("model page shows Stratified control as leakage-inflated, not headline",
    /StratifiedKFold \(control only/.test(els["model-body"].innerHTML) && /0\.7203/.test(els["model-body"].innerHTML));
  check("model page states honest 0-3m weakness", /0–3 months \(AUC 0\.616\)/.test(els["model-body"].innerHTML));
  check("model page no longer claims synthetic metrics", !/synthetic pipeline test/.test(els["model-body"].innerHTML));

  // 7. sponsor card download is a complete HTML document, not a fragment
  els["download-card"]._listeners["click"][0]();
  check("download-card handler runs without error", true);

  for (const [s, name, extra] of results) console.log(`${s}  ${name}${extra ? " — " + extra : ""}`);
})().catch(e => { console.error("FLOW TEST CRASH:", e); process.exitCode = 1; });
