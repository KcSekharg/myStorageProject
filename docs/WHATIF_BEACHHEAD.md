# What if A / What if B — beachhead futures

> **Doc 25** · [Document index](./DOCUMENT_INDEX.md)

**Context:** Scenario planning for the two beachheads in [BEACHHEAD_STRESS_TEST.md](./BEACHHEAD_STRESS_TEST.md) (Doc 24). These are **hypothetical 18-month arcs**, not forecasts. Use them for hiring, spend, and messaging discipline.

**Shared assumptions (both scenarios)**

- Control plane at **v0.7+** in production for pilot; legal and Stripe go-live per [GO_LIVE_PLAN.md](./GO_LIVE_PLAN.md) (Doc 15).
- **One design partner** before broad host recruitment.
- Customer data is a **secondary copy** until durability is proven in writing.
- Host supply is **desktop / Pi / MSP-managed**, not open mobile.

---

# What if A — India SaaS backup / file retention

**Choice:** CrowdStorage commits **GTM-001** to Indian B2B SaaS **secondary retention** in `ap-south`, SKU **Edge Infrequent**, founder-led sales.

## A — The story we intend (success path)

**Month 0–3**

- Counsel signs templates for India; cyber policy bound.
- Design partner **PayrollFlow** (fictional name) — 40-person HR SaaS in Bengaluru — signs pilot: 20 TiB of daily DB dumps + audit PDFs, primary stays on AWS Mumbai.
- You onboard **80 qualified hosts** in South India (MSP bundle + Pi partners), not 500.
- Weekly restore drill: random 1% of objects, median restore &lt;4h; one controlled host-offline rebuild in &lt;18h.

**Month 4–9**

- Pilot converts to **$1.8k/mo** contract (storage + capped egress); first Stripe invoice paid.
- Case study (anonymized): “35% lower fully loaded retention cost vs S3 IA for this workload.”
- **Second logo** in same vertical (compliance logs); host pool **220**, proof pass **74%**.
- Revenue-linked payouts live; top hosts earn predictable monthly transfer, no “crypto” framing.

**Month 12–18**

- **12 paying customers**, ~400 TiB logical, **$4.5k–8k MRR** (mixed sizes).
- Gross margin positive on storage line after rebuild and relay truth (Finance sign-off **GTM-007**).
- Raise or extend runway on **narrow wedge** narrative: “India retention layer for SaaS,” not “global S3 killer.”
- Optional: IoT fleet feature used by **one** customer for edge log gateways — not the core story.

**What investors hear**

> We own **secondary retention for Indian SaaS** with measured restore SLOs and managed edge supply. Hyperscalers keep primary; we win the long-tail copy.

**What customers hear**

> Encrypted replicas on managed edge in India; API you already understand; we prove restore every month.

## A — What if we're wrong (failure paths)

| Failure mode | Early signal | Likely cause | Response |
|--------------|--------------|--------------|----------|
| **No paid conversion after pilot** | Month 6, partner still “evaluating” | Pain not acute; AWS credits; trust | Kill vanity pilot; interview 10 churned prospects; pivot SKU or segment |
| **Rebuild SLO misses** | Queue age &gt;48h twice | Host churn in one city; too few regions | Freeze sales; add supply or reduce replication temporarily with legal consent |
| **Margin collapse** | Relay &gt;15% of gross | NAT-heavy hosts; free egress in contract | Egress caps; relay pricing; shift supply to wired business lines |
| **Legal / content scare** | AUP incident | Host disk abuse | Suspend/wipe playbook; pause host marketing |
| **“Cheap S3” positioning** | Deals stall on security questionnaire | Wrong message | Re-message secondary copy + drills only |

**A — irreversible miss (18 months out)**

- &lt;3 paying logos, &lt;100 TiB, hosts churn faster than recruitment → **supply-first marketplace never worked in India** for this ops model. Likely pivot: **pure software** placement layer for MSPs, or shutdown / acqui-hire.

## A — Key bets (explicit)

1. Indian SaaS will pay for **secondary** retention if restore is **demonstrated**, not claimed.  
2. **ap-south supply** can be recruited without consumer-mobile hosts.  
3. **25% platform fee** covers rebuild + support at pilot scale.  
4. DPDP posture + templates suffice for domestic SMB SaaS pilots.

## A — Quarterly milestones (scorecard)

| Quarter | Must be true |
|---------|----------------|
| **Q1** | Signed partner, LEG-001/002, prod deploy, QA-001 |
| **Q2** | Paid invoice PAY-004, &gt;70% proof pass, rebuild median &lt;24h |
| **Q3** | 2nd paying customer, case study, 200+ qualified hosts |
| **Q4** | Margin model signed by Finance; 10+ interviews validated repeatability |

---

# What if B — EU GDPR-adjacent archive

**Choice:** CrowdStorage commits **GTM-001** to **EU-only placement** archive for SMB/mid-market, SKU **Edge Archive**, sales via security + Legal first.

## B — The story we intend (success path)

**Month 0–3**

- **EU counsel** rewrites subprocessor schedule: hosts as subprocessors, fragment disclosure, EU residency appendix.
- Design partner **LedgerEU** (fictional) — Frankfurt fintech, 120 employees — needs **7-year** document archive, infrequent access, **no US shard routing**.
- Engineering: placement policy **hard-fails** non-EU agents for EU customer buckets; audited in staging.
- **60 hosts** in DE/NL/PL (business broadband + small MSPs); SOC2 roadmap letter to partner.

**Month 4–9**

- Pilot → **€2.2k/mo** committed archive tier; DPA signed; DPIA references CrowdStorage subprocessors.
- Restore test quarterly with partner witness; 12h archive SLA met on sample set (not full erasure coding yet).
- Word-of-mouth in **DPO network** — second lead from compliance consultant, not cold outbound.
- **EU Connect + KYC** live for hosts; payouts in EUR.

**Month 12–18**

- **8 paying customers**, ~600 TiB archive logical, **€12–18k MRR**; higher trust, slower growth than A.
- Premium pricing: **residency + operator** vs tokenized decentralized storage.
- SOC2 Type I scheduled; enterprise pipeline for **partner #6+** with SSO (ENG-005) on roadmap.

**What investors hear**

> **Managed EU archive** with enforceable placement and centralized support — decentralized supply without Web3 buyer UX.

**What customers hear**

> Your archive stays in the EU by policy and placement; we are the processor you can name in your RoPA.

## B — What if we're wrong (failure paths)

| Failure mode | Early signal | Likely cause | Response |
|--------------|--------------|--------------|----------|
| **Stuck in Legal** | Month 4, no byte stored | DPA negotiation, Schrems/transfer fears | Narrow to EU-only company + EU-only hosts; no group companies abroad |
| **Placement violation** | Audit finds ap-south replica | Bug or mis-config | Sev-1; partner exit; freeze EU sales |
| **Thin revenue per TiB** | Archive price too low vs Glacier | Wrong tier | Raise min bill; committed capacity contracts |
| **Host supply too sparse** | Rebuild SLO miss in DE | EU home fiber churn | Pay higher region_factor; MSP contracts |
| **SOC2 delay** | Deals die in security review | No Type I timeline | Publish control mapping + bridge letter; delay enterprise tier |

**B — irreversible miss (18 months out)**

- One pilot, no second EU logo, Legal cost &gt;€150k, MRR &lt;€5k → **EU enterprise gate too heavy for current team**. Pivot: sell **placement software** to EU MSP or retreat to A with EU interviews only.

## B — Key bets (explicit)

1. EU buyers will trust **new operator** if **DPA + placement audit** are strong, even without SOC2 Type II day one.  
2. **EU-only enforcement** in code is achievable before erasure coding at scale.  
3. Archive tier margin works at **3× replication** with honest restore SLA (no 5× EC until proven).  
4. Host payouts via Connect satisfy host expectation without token volatility.

## B — Quarterly milestones (scorecard)

| Quarter | Must be true |
|---------|----------------|
| **Q1** | EU legal review, placement policy in prod, EU host seed pool |
| **Q2** | DPA signed, pilot data live, zero cross-border placement incidents |
| **Q3** | Paid archive contract, 2nd lead in pipeline, KYC/Connect EUR |
| **Q4** | SOC2 Type I planned; MRR trajectory to €10k+ or explicit pivot |

---

# A vs B — side-by-side “what if we chose only one”

| Question | **What if A only** | **What if B only** |
|----------|-------------------|-------------------|
| **Year-1 MRR (realistic band)** | $3k–15k USD | €8k–25k if Legal clears; else ~€0 |
| **Team stress** | Sales + supply + ops | Legal + security + engineering policy |
| **Fundraising story** | Volume SaaS wedge, India growth | Trust / residency, slower, higher ACV potential |
| **Biggest hidden cost** | Relay + rebuild in dense Indian NAT | Counsel + SOC2 + SSO |
| **Exit comparable** | Regional cloud MSP roll-up | EU compliance-focused storage niche |

---

# How to use this doc

1. **Weekly leadership:** Pick one scenario; ask “are we on the success or failure signals?”  
2. **When CEO confirms beachhead:** Move the chosen scenario’s Q1 milestones into [BACKLOG.md](./BACKLOG.md) and OKRs in [CEO_STRATEGY.md](./CEO_STRATEGY.md) §10.  
3. **When rejecting a beachhead:** Archive the other scenario here — do not dual-track sales externally.

**Cross-reference:** Recommendation to **start with A** remains in Doc 24 unless CEO records otherwise.

---

## Revision log

| Date | Change |
|------|--------|
| 2026-12-26 | Initial What if A / What if B scenarios |