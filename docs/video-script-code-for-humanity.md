# Video script — Code for Humanity submission (DRAFT, 2027-01-01)

- Project: Foster Sponsor (PetFinder.my AI Fur Good entry, submitted to Code for Humanity)
- Length: ≤ 3:00 (target 2:45–2:55 spoken, to leave editing headroom)
- Format: screen recording of the live demo (foster-sponsor.pages.dev) + voiceover.
  No one appears on camera. The yellow SYNTHETIC DEMO DATA banner must be
  visible in every shot — do not crop it out.
- Language: English voiceover, English on-screen text (the demo UI is English).
- Numbers to quote (only these): LightGBM GroupKFold calibrated ROC-AUC 0.668,
  Top-20 precision 20/20, 14,993 real Kaggle rows, 120 synthetic demo pets,
  cost $0.00 / 1,000 MAU on the free tier. NEVER quote Stratified 0.720.
- Honest lines that must stay in: demo pets are synthetic, checkout is
  simulated, no real money moves, conversion rates are assumptions.

## 0:00–0:30 — The problem (30 s, ~75 words)

> "Every year, thousands of shelter pets wait months for a home. The ones
> who wait longest are the hardest to place — and the hardest for a busy
> shelter to spot in a list of hundreds. Foster families want to help, but
> they don't know which pet fits their home, their time, or their experience.
> And sponsors want to give — but they want to see exactly which pet their
> money helps. Foster Sponsor connects those three people around one pet."

On screen: live demo homepage, slow scroll over the questionnaire intro.
Show the yellow synthetic banner. No real pet photos — the demo's
illustration photos only.

## 0:30–1:30 — How it works: the model (60 s, ~150 words)

> "First, the model. We trained a stay-risk model on 14,993 real adoption
> records from the PetFinder.my competition data. It predicts the chance a
> pet is still waiting after 31 days. We validated it the strict way:
> GroupKFold by rescuer, so pets from the same rescuer never leak across
> folds. The headline result is a calibrated ROC-AUC of 0.668 — modest, and
> we say so honestly. What matters for a shelter is the top of the list:
> of the 20 pets the model flags as highest-risk, all 20 really do wait
> 31 days or more. That is the list staff check first.
>
> Then matching. A foster family answers 8 questions — time, space, energy,
> medical care, experience, children, other pets, budget. The browser scores
> every pet on those 8 dimensions and ranks the best fits. Hard vetoes
> protect both sides: a pet that needs a child-free home is never matched
> to a family with young children."

On screen: Model & method page (headline 0.668 + Top-20 20/20 visible),
then the questionnaire. Keep each shot ≥ 4 seconds so viewers can read.

## 1:30–2:30 — Demo walkthrough (60 s, ~140 words, mostly live actions)

Narration is light here — let the clicks do the talking.

> "Here is the whole flow, live. One minute of questions… and Luna comes
> out on top — 71 out of 100. Open her card: stay risk, why she may be
> waiting, and the minimum foster stay. Then sponsorship: pick 15 dollars a
> month, and see exactly where it goes — foster, food, medical, transport.
> Checkout is simulated — no card, no charge — and it makes a shareable
> sponsorship card. The shelter view is the other side of the same data:
> pets sorted by stay risk, highest first, so staff follow up where it
> matters most. And the whole thing costs nothing to run: zero dollars per
> thousand users on the free tier, because scores are pre-computed and
> matching runs in the browser."

On screen, in order: fill questionnaire (default answers) → results,
top card Luna → detail page → tier $15 → SIMULATED checkout → sponsor
card → shelter view (sorted, 96% first) → cost page ($0.00 total).
Each step: one clear action, hold 3–5 s.

## 2:30–3:00 — Close: who it helps, what is honest (30 s, ~75 words)

> "Foster Sponsor is for the pets who wait longest, the families who can
> foster them, and the sponsors who want their money tied to one real
> animal. Everything in this demo is synthetic — the pets, the sponsors,
> the donations — and the checkout is simulated. The model is real, the
> cost is real, and the code is open source. If it helps even a few pets
> find a foster home sooner, it has done its job."

On screen: back to homepage, banner visible. End card (5 s): project name,
demo URL foster-sponsor.pages.dev, GitHub repo URL, "Synthetic demo data ·
Simulated checkout — no real payment."

## Recording notes

- Record at 1920×1080, browser zoom 100%, hide bookmarks bar and any
  personal tabs. Use a fresh browser profile so no account names show.
- Do the walkthrough twice and keep the cleaner take; the questionnaire
  defaults already produce Luna on top, so do not change answers mid-take.
- Voiceover: record after the screen capture, narrating over the footage
  (easier to hit the timings than live narration). Pace ~150 words/min.
- Before export, re-watch once with sound off: every shot must be readable
  in 3–5 s, and the synthetic banner must appear in every shot.
- Upload as Unlisted to YouTube; the user submits the link themselves.
