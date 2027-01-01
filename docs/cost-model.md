# Cost model — Foster Sponsor (per 1,000 monthly active users)

All figures are reproducible assumptions; see `web/public/data/cost.json`
for the machine-readable version. No real users and no real donations yet.

## Assumptions

- 6 sessions / user / month; first paint ~0.9 MB gzip; 5.4 GB bandwidth per
  1,000 MAU per month.
- Risk scores are pre-computed offline in the Kaggle Notebook; matching runs
  in the browser (8-dimension weighted distance, <1 ms). There is no
  per-request inference.

## Monthly cost per 1,000 MAU

| Item | Free tier | Worst case (AWS CloudFront) |
|---|---|---|
| Hosting (Cloudflare Pages, static) | $0.00 | — |
| Bandwidth (5.4 GB) | $0.00 | $0.46 (@ $0.085/GB) |
| Inference — browser matching | $0.00 | $0.00 |
| Inference — offline batch risk scores | $0.00 | <$0.01 amortised |
| Storage (static ~3 MB) | $0.00 | $0.00 |
| **Total** | **$0.00** | **$0.46** |

Target: under $2 / 1,000 MAU / month — met even in the worst case. At
16 sessions / user / month the worst case is ~$1.22, still under target.

## Fundraising sensitivity (assumptions, not measured)

Monthly sponsorship $5. Per 1,000 MAU per month:

| Conversion | Raised |
|---|---|
| 2% | $100 |
| 4% | $200 |
| 8% | $400 |

Payment fees: at $5/month, 2.9% + $0.30 is ~9% of a sponsorship.
Recommend a $5 minimum and quarterly billing (fee share ~6%).
