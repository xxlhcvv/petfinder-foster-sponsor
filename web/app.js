// Foster Sponsor demo app. All matching runs in the browser (match.js).
// Pet data is synthetic (see pets.json data_notice) and pre-scored offline.
let PETS = [];
let METRICS = null;
let COST = null;
let currentPet = null;
let currentMatch = null;

async function loadJSON(path) {
  const r = await fetch(path);
  if (!r.ok) throw new Error("failed to load " + path);
  return r.json();
}

function esc(s) { return String(s).replace(/[&<>"]/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c])); }

function familyFromForm() {
  const timeH = +document.getElementById("q-time").value;
  return {
    capability: [
      +document.getElementById("q-energy").value,          // energy
      +document.getElementById("q-space").value,           // space
      Math.min(1, timeH / 6),                             // time
      +document.getElementById("q-medical").value,         // medical_care
      +document.getElementById("q-experience").value,      // experience
      document.getElementById("q-children").checked ? 0.2 : 0.9, // child_safety capability
      document.getElementById("q-otherpets").checked ? 0.8 : 0.5, // other_pets
      +document.getElementById("q-budget").value,          // budget
    ],
    family: {
      hasYoungChildren: document.getElementById("q-children").checked,
      landlordAllowsPets: document.getElementById("q-landlord").checked,
      experience: +document.getElementById("q-experience").value,
    },
    weeks: +document.getElementById("q-weeks").value,
  };
}

function rankPets() {
  const { capability, family, weeks } = familyFromForm();
  return PETS.map(pet => {
    const m = matchScore(pet.needs, capability, pet.stay_prob, weeks, pet.min_weeks, family);
    return { pet, match: m };
  }).sort((a, b) => b.match.score - a.match.score);
}

function riskClass(band) { return band === "High" ? "risk-high" : band === "Medium" ? "risk-medium" : "risk-low"; }

function cardHTML({ pet, match }, showScore) {
  const veto = match.vetoed ? `<p class="veto">Not a fit: ${esc(match.vetoReason)}</p>` : "";
  const score = showScore ? `<p class="score">${match.score} / 100 match</p>` : "";
  return `<article class="card" data-pet="${esc(pet.id)}">
    <img src="${esc(pet.photo_url)}" onerror="this.onerror=null;this.src='public/images/placeholder.svg'" alt="Illustration photo of a ${esc(pet.type.toLowerCase())} (not the real pet)">
    <div class="body">
      <h3>${esc(pet.name)} · ${esc(pet.type)}</h3>
      ${score}${veto}
      <p>Stay risk: <span class="${riskClass(pet.stay_risk_band)}">${esc(pet.stay_risk_band)} (${Math.round(pet.stay_prob * 100)}%)</span></p>
      <p>${pet.age_months} months · ${esc(pet.health)} · ${esc(pet.breed)}</p>
      <p><span class="badge">Sponsor from $5/mo</span> ${pet.sponsored_count ? `<span class="badge">${pet.sponsored_count} synthetic sponsors</span>` : ""}</p>
      <p><span class="synthetic-tag">SYNTHETIC · 合成数据</span> <strong>Photo is an illustration, not the real pet. 示意图，非真实待领养宠物。</strong></p>
    </div></article>`;
}

function showDetail(pet, match) {
  currentPet = pet; currentMatch = match;
  document.getElementById("view-foster").hidden = true;
  document.getElementById("detail").hidden = false;
  const reasons = (pet.reasons || []).map(r => `<li>${esc(r)}</li>`).join("");
  const f = pet.funding;
  document.getElementById("detail-body").innerHTML = `
    <h2>${esc(pet.name)} · ${esc(pet.type)}</h2>
    <p><span class="synthetic-tag">SYNTHETIC · 合成数据</span> <strong>Photo is an illustration, not the real pet. 示意图，非真实待领养宠物。</strong></p>
    <img src="${esc(pet.photo_url)}" onerror="this.onerror=null;this.src='public/images/placeholder.svg'" alt="Illustration photo (not the real pet)">
    <p>Match: <strong>${match.score} / 100</strong> ${match.vetoed ? `<span class="veto">${esc(match.vetoReason)}</span>` : ""}</p>
    <p>Stay risk: <span class="${riskClass(pet.stay_risk_band)}">${esc(pet.stay_risk_band)} — ${Math.round(pet.stay_prob * 100)}% chance of still waiting after 31 days</span> (model, pre-computed offline)</p>
    <p>${esc(pet.description)}</p>
    <h3>Why this pet may be waiting</h3><ul>${reasons}</ul>
    <p>Minimum foster stay: ${pet.min_weeks} weeks. Age ${pet.age_months} months, ${esc(pet.health)}, adoption fee $${pet.fee_usd}.</p>`;
  // Funding split scales with the selected tier: the stored split is for
  // $15/month, so every tier reuses the same shares (foster/food/medical/
  // transport), never a stale "$15" line under a $5 or $30 tier.
  window._renderFunding = () => {
    const tier = +document.getElementById("tier").value;
    const k = tier / 15;
    const fmt = v => "$" + (Math.round(v * k * 100) / 100).toFixed(2);
    document.getElementById("funding").innerHTML = `
      <p>At $${tier}/month (example split): foster ${fmt(f.foster)} · food ${fmt(f.food)} · medical ${fmt(f.medical)} · transport ${fmt(f.transport)}. ${esc(f.note)}</p>`;
  };
  window._renderFunding();
  document.getElementById("sponsor-card").hidden = true;
  window.scrollTo(0, 0);
}

function renderCost() {
  const c = COST.monthly_cost_per_1000_mau_usd;
  document.getElementById("cost-body").innerHTML = `
    <table><tr><th>Item</th><th>Cost / 1,000 MAU / month</th></tr>
    <tr><td>Hosting (Cloudflare Pages, static)</td><td>$${c.hosting_cloudflare_pages_static.toFixed(2)}</td></tr>
    <tr><td>Bandwidth (5.4 GB)</td><td>$${c.bandwidth_cloudflare_pages.toFixed(2)}</td></tr>
    <tr><td>Inference — browser matching</td><td>$${c.inference_browser_matching.toFixed(2)}</td></tr>
    <tr><td>Inference — offline batch risk scores</td><td>$${c.inference_offline_batch_risk_scores.toFixed(2)}</td></tr>
    <tr><td><strong>Total (free tier)</strong></td><td><strong>$${c.total_free_tier.toFixed(2)}</strong></td></tr>
    <tr><td>Worst case (AWS CloudFront pricing)</td><td>$${c.total_worst_case_aws_cloudfront.toFixed(2)}</td></tr></table>
    <p>Target: under $2 / 1,000 MAU / month — met even in the worst case.</p>
    <h3>Fundraising sensitivity (assumptions, not measured)</h3>
    <p>At $5/month sponsorship: 2% conversion → $${COST.fundraising_sensitivity_assumptions.conversion_2pct} / 1,000 MAU / month;
       4% → $${COST.fundraising_sensitivity_assumptions.conversion_4pct};
       8% → $${COST.fundraising_sensitivity_assumptions.conversion_8pct}.</p>`;
}

function renderModel() {
  const m = METRICS;
  const row = (k, v) => `<tr><td>${k}</td><td>${v.roc_auc}</td><td>${v.pr_auc}</td><td>${v.brier}</td><td>${v.top20_precision}</td></tr>`;
  const cal = m.lightgbm_groupkfold_calibrated;
  const ageSeg = (m.segments && m.segments.AgeBin || []).map(s =>
    `${s.segment}: AUC ${s.roc_auc === null ? "n/a" : s.roc_auc} (n=${s.n})`).join(" · ");
  document.getElementById("model-body").innerHTML = `
    <p><strong>Headline: LightGBM, GroupKFold by rescuer, calibrated — ROC-AUC ${cal.roc_auc.toFixed(3)}, Top-20 precision ${cal.top20_precision} (${cal.top20_hits}/20).</strong>
       14,993 real Kaggle Adoption Prediction rows; stay rate 49.7%. The shelter follows up the 20 highest-risk pets first — all 20 of them really do wait 31+ days.</p>
    <p><strong>Data: ${esc(m.data_notice || "")}</strong> Mode: ${esc(m.mode || "synthetic")}. Metrics are from the real Kaggle Adoption Prediction data; demo pet cards in the foster flow remain synthetic.</p>
    <table><tr><th>Model / validation</th><th>ROC-AUC</th><th>PR-AUC</th><th>Brier</th><th>Top-20 precision</th></tr>
    ${row("Logistic Regression — GroupKFold", m.logistic_regression_groupkfold)}
    ${row("LightGBM — GroupKFold", m.lightgbm_groupkfold)}
    ${row("LightGBM — GroupKFold, calibrated (headline)", cal)}
    ${m.lightgbm_stratifiedkfold_control ? row("LightGBM — StratifiedKFold (control only — leakage-inflated, not the headline)", m.lightgbm_stratifiedkfold_control) : ""}
    </table>
    <p>PR-AUC baseline (positive rate) is ${m.lightgbm_groupkfold.pr_baseline}. GroupKFold groups by rescuer so the same rescuer's pets never leak across folds; the Stratified control lets them leak, which inflates AUC by +0.055 — that is why it is shown only as a control.</p>
    <p><strong>Honest error analysis (by age):</strong> ${ageSeg}. Weakest is 0–3 months (AUC 0.616) — most pets are that young and they are adopted fastest, so the signal is weakest there. Model v2 is testing target encoding to improve exactly this segment.</p>`;
}

function showView(name) {
  for (const v of ["foster", "shelter", "cost", "model"])
    document.getElementById("view-" + v).hidden = v !== name;
  document.getElementById("detail").hidden = true;
  document.querySelectorAll("nav button").forEach(b => b.classList.toggle("active", b.dataset.view === name));
  if (name === "shelter") {
    const sorted = [...PETS].sort((a, b) => b.stay_prob - a.stay_prob);
    document.getElementById("shelter-list").innerHTML = sorted.slice(0, 24).map(pet => {
      const m = { score: 0, vetoed: false, vetoReason: null, contributions: [] };
      return cardHTML({ pet, match: m }, false);
    }).join("");
  }
  if (name === "cost") renderCost();
  if (name === "model") renderModel();
  if (name === "foster") document.getElementById("view-foster").hidden = false;
}

document.addEventListener("DOMContentLoaded", async () => {
  try {
    const [petsData, metrics, cost] = await Promise.all([
      loadJSON("public/data/pets.json"), loadJSON("public/data/metrics.json"), loadJSON("public/data/cost.json"),
    ]);
    PETS = petsData.pets; METRICS = metrics; COST = cost;
  } catch (e) {
    document.getElementById("results").innerHTML = "<p>Could not load demo data: " + esc(e.message) + "</p>";
    return;
  }
  document.getElementById("q-time").addEventListener("input", e => document.getElementById("q-time-v").textContent = e.target.value + "h");
  document.getElementById("q-weeks").addEventListener("input", e => document.getElementById("q-weeks-v").textContent = e.target.value + " weeks");
  document.querySelectorAll("nav button").forEach(b => b.addEventListener("click", () => showView(b.dataset.view)));
  document.getElementById("quiz").addEventListener("submit", e => {
    e.preventDefault();
    const ranked = rankPets();
    document.getElementById("results").innerHTML =
      "<h3>Your matches (best first)</h3>" + ranked.slice(0, 12).map(r => cardHTML(r, true)).join("") +
      "<p><small>Scores are computed in your browser from the 8-dimension formula. Vetoed pets score 0 and show the reason.</small></p>";
    document.getElementById("results").scrollIntoView({ behavior: "smooth", block: "start" });
  });
  document.getElementById("tier").addEventListener("change", () => { if (window._renderFunding) window._renderFunding(); });
  document.addEventListener("click", e => {
    const card = e.target.closest(".card");
    if (card) {
      const pet = PETS.find(p => p.id === card.dataset.pet);
      if (pet) {
        const ranked = rankPets().find(r => r.pet.id === pet.id);
        showDetail(pet, ranked ? ranked.match : { score: 0, vetoed: false, contributions: [] });
      }
    }
  });
  document.getElementById("back").addEventListener("click", () => showView("foster"));
  document.getElementById("checkout").addEventListener("click", () => {
    const tier = +document.getElementById("tier").value;
    document.getElementById("sponsor-card").hidden = false;
    document.getElementById("card-body").innerHTML = `
      <p><strong>SIMULATED sponsorship — no payment taken.</strong></p>
      <p>You sponsor <strong>${esc(currentPet.name)}</strong> (${esc(currentPet.type)}) for <strong>$${tier}/month</strong>.</p>
      <p>Stay risk ${Math.round(currentPet.stay_prob * 100)}% · match ${currentMatch ? currentMatch.score : "?"} / 100 · min. foster ${currentPet.min_weeks} weeks.</p>
      <p>Funds (example split at $${tier}): foster, food, medical and transport — settled monthly to the shelter/rescuer with receipts in the real product.</p>`;
  });
  document.getElementById("download-card").addEventListener("click", () => {
    // A complete, self-contained HTML document (not a bare fragment), so the
    // downloaded card opens correctly on its own in any browser.
    const doc = `<!DOCTYPE html><html lang="en"><head><meta charset="utf-8">` +
      `<title>Foster Sponsor card — ${esc(currentPet.name)} (SIMULATED)</title></head><body>` +
      `<h1>Foster Sponsor — SIMULATED sponsorship card</h1>` +
      document.getElementById("card-body").innerHTML +
      `<p><small>Synthetic demo data. No real pet, no real payment. Foster Sponsor — PetFinder.my AI Fur Good.</small></p>` +
      `</body></html>`;
    const blob = new Blob([doc], { type: "text/html" });
    const a = document.createElement("a");
    a.href = URL.createObjectURL(blob); a.download = "foster-sponsor-card.html"; a.click();
  });
});
