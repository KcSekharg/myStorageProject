# Beachhead stress test — margin, legal, sales

> **Doc 24** · [Document index](./DOCUMENT_INDEX.md)

**Purpose:** Compare two CEO-strategy candidates ([CEO_STRATEGY.md](./CEO_STRATEGY.md) §2) before committing **GTM-001** and host scale (**GTM-003**). Numbers use [PRICING.md](./PRICING.md) defaults (25% platform fee, 3× replicas, Edge Infrequent / Archive tiers).

**Not a decision record** — validate with 10–15 buyer interviews and one signed design partner.

---

## 1. Options compared

| Dimension | **A — India SaaS backup / retention** | **B — EU GDPR-adjacent archive** | **C — Game/media cold assets** (reference) |
|-----------|----------------------------------------|-------------------------------------|-----------------------------------------------|
| **ICP** | Indian B2B SaaS (20–200 employees), compliance logs, user file retention, DB backup **secondary** copy | EU SMB/mid-market, DPA-driven, “data in EU” narrative, infrequent access | Studios / CDN origin spill, patch binaries, old builds |
| **Workload** | Secondary backup; customer keeps primary in RDS/S3 | Archive tier; legal hold, long retention | Large objects, rare full restore |
| **SKU** | Edge **Infrequent** ($0.010/GB-mo) or Standard | Edge **Archive** + EU placement pledge | Archive; egress bursts on launch day |
| **Price wedge** | vs AWS Mumbai ap-south-1 list + egress to global users | vs hyperscaler EU + US CLOUD act anxiety (careful claims) | vs S3 + CDN egress on origin pull |
| **Sales cycle** | 4–12 weeks; founder/PM-led | 8–20 weeks; security + Legal | 12+ weeks; procurement + technical eval |
| **Supply region** | `ap-south` (matches default `BEACHHEAD_REGION`) | EU nodes only; harder cross-border shards | Multi-region OK if disclosed |

---

## 2. Unit economics (illustrative)

Assumptions: **3 replicas**, **75%** to host pool, **fill rate 70%** (allocated GB used), **rebuild/relay 8%** of gross revenue absorbed in platform 25%.

### Design partner size — 50 TiB logical, Infrequent (A)

| Line | Calculation | Monthly USD |
|------|-------------|-------------|
| Storage | 50 × 1024 × $0.010 | ~$524 |
| Egress | 2% of stored/month ≈ 1 TiB × $0.10 | ~$102 |
| Min bill | — | ≥ $25 |
| **Gross** | | **~$626** |
| Platform (25%) | ops, rebuild, support | ~$157 |
| Host pool (75%) | | ~$470 |
| Implied $/logical GB-mo to pool | $470 / (50×1024) | ~$0.0092 |

**Blended agent slice** (3 replicas): pool must cover ~3× physical replica-months at score-weighted pay → ~$0.003/GiB-mo per replica equivalent if scores uniform. Within [PRICING.md](./PRICING.md) sanity band (~35–45% of storage list to agents).

**Risk to margin:** Unmetered **relay/NAT** egress and **rebuild storms** if host churn &gt;20%/month in one metro — budget **10–15%** of gross for repair in year one.

### Design partner — 50 TiB logical, Archive (B)

| Line | Monthly USD |
|------|-------------|
| Storage @ $0.004/GB-mo | ~$210 |
| Rare egress 0.5 TiB @ $0.12 | ~$61 |
| **Gross** | **~$271** |
| Platform 25% | ~$68 |
| Host pool | ~$203 |

**Archive is thinner revenue** per TiB but lower restore expectation; **5× EC** (roadmap) raises COGS — do not sell Archive until erasure/rebuild story is proven or stay at 3× with honest SLA.

### C — 200 TiB cold game assets

High storage, **spiky egress** (launch patch). One bad patch day can **wipe quarter margin** without egress caps in contract. Better as year-2 segment unless partner accepts egress tier caps upfront.

---

## 3. Legal & compliance

| Topic | **A — India** | **B — EU** |
|-------|---------------|------------|
| **Customer data on third-party devices** | DPDP Act 2023: notice, purpose, reasonable security; processor agreements; cross-border rules if shards leave India | GDPR: controller/processor roles, **DPA**, subprocessors list, **Article 28** terms; “EU-only placement” must be **technically enforceable** (region tags + no ap-south replicas) |
| **Host liability / content** | IT Act, AUP, takedown playbook ([legal/](./legal/)) | GDPR breach notification; host as subprocessors vs independent controllers — **counsel must choose model** |
| **Payments** | Stripe India / local entity questions; Connect + KYC for host payouts | PSD2, tax, host payouts may need EU entity or partner |
| **Insurance** | Cyber liability before prod payloads (**LEG-002**) | Same + higher buyer expectation for **SOC 2** timeline (**LEG-003**) |
| **Pilot gate** | Signed Customer Agreement + documented **secondary-copy** scope | Signed DPA + **EU residency appendix** + DPIA helper doc |

**Verdict:** **A is faster to first pilot legally** if shards stay in India and partner data is not EU data subjects’ only copy. **B requires more legal spend before first byte** but stronger **pricing power** if residency claim is credible.

---

## 4. Sales motion

### A — India SaaS backup / retention

| Element | Recommendation |
|---------|------------------|
| **Message** | “Predictable **secondary** retention + S3-style API; you keep primary in AWS/GCP; we hold encrypted replicas on managed edge in India.” |
| **Motion** | Founder-led outbound to 50 SaaS CTOs; offer **3-month pilot** fixed fee ($500–2k) + usage cap |
| **Champion** | VP Eng or DevOps; Finance cares about **AWS bill line item** |
| **Proof** | Restore drill report: % objects, median time, rebuild after simulated host loss |
| **Landmine** | “Cheaper than S3” without restore proof → churn at renewal |

### B — EU archive

| Element | Recommendation |
|---------|------------------|
| **Message** | “Infrequent access archive with **contractual EU placement** and encryption; not a primary database.” |
| **Motion** | Security questionnaire + DPA first; pilot only after Legal sign-off |
| **Champion** | DPO / SecOps; **Legal blocks** without subprocessor transparency |
| **Proof** | Region placement audit, SOC2 roadmap letter, customer-held keys optional (roadmap) |
| **Landmine** | Marketing “GDPR compliant cloud” without counsel → deal death |

### Win-rate heuristic (pre-data)

| | A | B |
|--|---|---|
| Time to first paid pilot | **Shorter** | Longer |
| ACV at 50 TiB (Infrequent vs Archive) | **Higher** | Lower per TiB, higher trust premium possible |
| Engineering for launch | Region scoring already `ap-south` | **Must implement EU-only placement policy** in placement + legal |

---

## 5. Supply side (500-host goal)

| | **A — India** | **B — EU** |
|--|---------------|------------|
| **Host sources** | MSPs, coworking labs, wired home fiber, Pi partners in metros | SMB spare NAS, Pi, **stricter** home broadband variance |
| **Proof pass target** | &gt;70% achievable with desktop/Linux first | Same; winter churn on consumer lines |
| **NAT / relay** | Common; **price relay GB** in contract | Same |
| **Fraud** | Vesting + cap payouts essential | + KYC before Connect |

**A aligns with current config** (`BEACHHEAD_REGION=ap-south`) and host acquisition story (PC repair, ISPs in CEO strategy).

---

## 6. Competitive snapshot (this beachhead)

| Buyer alternative | **A** | **B** |
|-------------------|-------|-------|
| AWS S3 / Glacier / Deep Archive Mumbai/Frankfurt | Default choice; you win on **fully loaded pilot TCO** + simplicity for **one** workload | Glacier + EU region often “good enough” |
| Storj / Wasabi / Backblaze B2 | Storj: global, S3, known brand; B2: backup brand | EU providers (e.g. local clouds) + Storj EU |
| **CrowdStorage wedge** | **Managed edge in India** + revenue-linked host pool + IoT/fleet console for partner devices | **Residency narrative** + managed operator (not token marketplace) |

You do **not** beat hyperscalers on headline $/GB for hot storage. You win on **scoped workload + operated restore drill + regional supply story**.

---

## 7. Scorecard (1 = weak, 5 = strong)

| Criterion | Weight | **A India SaaS retention** | **B EU archive** |
|-----------|--------|---------------------------|------------------|
| Speed to design partner | 25% | **5** | 3 |
| Margin at pilot scale | 20% | **4** | 3 |
| Legal cost / delay | 20% | **4** | 2 |
| Differentiation vs AWS | 15% | 3 | **4** |
| Supply recruitability | 10% | **4** | 3 |
| Long-term ACV expansion | 10% | 4 | **5** |
| **Weighted** | | **~4.1** | **~3.0** |

---

## 8. Recommendation (hypothesis)

**Lead with A — Indian SaaS backup / file retention (secondary copy)** for the first 12–18 months.

**Rationale:**

1. Matches default **ap-south** posture and faster **LEG-001** path for a domestic pilot.
2. **Higher $/TiB** at Infrequent tier and clearer DevOps buyer than DPO-first EU sales.
3. **Restore proof** matters to both segments; you can publish a case study in English for global investors without claiming EU residency prematurely.
4. **IoT/company fleet** narrative ([DASHBOARDS.md](./DASHBOARDS.md)) fits Indian SaaS shipping edge log collectors — optional upsell, not day-one requirement.

**Parallel track (low cost):** Run **5 EU buyer interviews** only; if 3+ demand signed DPA + EU-only placement before pilot, revisit B for **partner #2**, not partner #1.

**Defer C** (game/media) until egress metering and burst pricing are battle-tested.

---

## 9. Actions if CEO accepts A

| # | Action | Backlog / doc |
|---|--------|----------------|
| 1 | Set `BEACHHEAD_REGION=ap-south` in prod staging; region_factor in pricing for scarcity metros | GTM-001 |
| 2 | Freeze SKU: **Edge Infrequent only** (`single_public_tier` / enforce in prod) | Doc 02, PRICING |
| 3 | Design partner LOI: **secondary copy**, max TiB, restore RTO, egress cap | GTM-002, Doc 15 |
| 4 | Interview script: 10 Indian SaaS CTOs — document in CRM, not slides | CEO_STRATEGY §2 |
| 5 | Legal: India counsel review Customer Agreement + host disclosure of fragments | LEG-001 |
| 6 | Pilot success metrics: rebuild median &lt;24h, proof pass &gt;70%, one paid invoice | OPS-002, GTM-004, PAY-004 |

---

## 10. Revision log

| Date | Change |
|------|--------|
| 2026-12-26 | Initial stress test (A vs B vs C); recommendation A pending CEO confirm |

**Scenarios:** [WHATIF_BEACHHEAD.md](./WHATIF_BEACHHEAD.md) (Doc **25**) — 18-month success/failure narratives for A and B.

**Next:** CEO marks choice in [BACKLOG.md](./BACKLOG.md) GTM-001 and updates [CEO_STRATEGY.md](./CEO_STRATEGY.md) §2 with chosen segment name.