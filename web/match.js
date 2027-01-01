// Foster matching score -- JavaScript twin of src/matching.py.
// MUST stay in sync with the Python formula. The cross-language test
// (tests/test_matching.py, using node) checks both agree to 1e-6.
//
// Dimensions: energy, space, time, medical_care, experience,
// child_safety, other_pets, budget. Weights sum to 1.
//   B = 1 - sum(w_i * |n_i - h_i|)
//   M = 100 * V * B^0.5 * (0.6 + 0.4*U) * A^0.5
//   A = min(1, foster_weeks / min_weeks_needed)

const DIMENSIONS = ["energy", "space", "time", "medical_care",
  "experience", "child_safety", "other_pets", "budget"];
const WEIGHTS = [0.15, 0.15, 0.20, 0.20, 0.10, 0.05, 0.05, 0.10];

function clamp01(x) { return Math.max(0, Math.min(1, x)); }

function baseFit(needs, capability) {
  let s = 0;
  for (let i = 0; i < 8; i++) s += WEIGHTS[i] * Math.abs(clamp01(needs[i]) - clamp01(capability[i]));
  return 1 - s;
}

function availability(fosterWeeks, minWeeks) {
  if (minWeeks <= 0) return 1;
  return Math.min(1, Math.max(0, fosterWeeks) / minWeeks);
}

function checkVeto(needs, family, fosterWeeks, minWeeks) {
  if (family.hasYoungChildren && needs[5] > 0.5)
    return "hard: home has young children, but this pet needs a child-free home";
  if (!family.landlordAllowsPets)
    return "hard: landlord does not allow pets";
  if ((family.experience || 0) <= 0.05 && needs[3] > 0.8)
    return "hard: pet needs intensive medical care, but foster has no experience";
  if (fosterWeeks < 0.5 * minWeeks)
    return "hard: foster stay is shorter than half the minimum this pet needs";
  return null;
}

function matchScore(needs, capability, urgency, fosterWeeks, minWeeks, family) {
  family = family || {};
  const veto = checkVeto(needs, family, fosterWeeks, minWeeks);
  const b = baseFit(needs, capability);
  const a = availability(fosterWeeks, minWeeks);
  const u = clamp01(urgency);
  const score = veto ? 0 : 100 * Math.sqrt(b) * (0.6 + 0.4 * u) * Math.sqrt(a);
  const contributions = WEIGHTS.map((w, i) =>
    Math.round(w * (1 - Math.abs(clamp01(needs[i]) - clamp01(capability[i]))) * 1e4) / 1e4);
  return {
    score: Math.round(score * 100) / 100,
    baseFit: Math.round(b * 1e4) / 1e4,
    urgency: Math.round(u * 1e4) / 1e4,
    availability: Math.round(a * 1e4) / 1e4,
    vetoed: veto !== null,
    vetoReason: veto,
    contributions,
  };
}

if (typeof module !== "undefined") module.exports = { DIMENSIONS, WEIGHTS, baseFit, availability, checkVeto, matchScore };
