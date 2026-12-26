# Pricing — customers vs edge providers

> **Doc 08** · [Document index](./DOCUMENT_INDEX.md)

## Principles

1. **Customers** pay for **stored GB-months**, **egress GB**, and optional **API requests** (like S3).
2. **Agents** earn a **share of attributable revenue** minus **platform fee**, weighted by **score**, not raw GB alone.
3. **Replication** (e.g. 3×) is a **cost layer**: customer price includes durability; agent pool splits **per-GB replica compensation** so total payout ≈ `stored_logical_GB × replica_factor × unit_payout`, capped by revenue.

## Customer pricing (suggested retail)

Benchmark against S3 Standard (~$0.023/GB-mo); edge can undercut on cold/archive or win on egress in specific regions.

| Tier | Storage ($/GB-mo) | Egress ($/GB) | Min bill | Durability |
|------|-------------------|---------------|----------|------------|
| **Edge Standard** | 0.018 | 0.08 | $25/mo | 3 replicas |
| **Edge Infrequent** | 0.010 | 0.10 | $10/mo | 3 replicas, retrieval fee $0.01/GB |
| **Edge Archive** | 0.004 | 0.12 | $5/mo | 5 replicas EC, 12h restore SLA |

**API metering** (optional): $0.40 / million PUT, $0.04 / million GET (below hyperscaler list for wedge).

**Enterprise**: committed capacity discounts (e.g. 20% at 100 TiB-mo), custom residency (EU-only placement).

### Customer invoice (monthly)

```
storage_charge = avg_logical_GB × tier_storage_rate
egress_charge  = egress_GB × tier_egress_rate
api_charge     = puts×PUT_rate + gets×GET_rate
subtotal       = storage_charge + egress_charge + api_charge
invoice        = max(subtotal, min_bill)
```

**Logical GB** = user-visible object bytes; physical replica bytes are internal.

## Agent payout model

### Contribution score (per agent, per hour)

```
score = allocated_GB × uptime_factor × bandwidth_factor × region_factor × reliability_factor
```

| Factor | Definition | Range |
|--------|------------|-------|
| `uptime_factor` | Rolling 7d heartbeat availability | 0 if &lt; 7d qualified; 0.5–1.0 |
| `bandwidth_factor` | min(upload_mbps, download_mbps) / 50 Mbps capped at 1 | 0.2–1.0 |
| `region_factor` | Scarcity / demand multiplier per geo | 0.8–1.35 |
| `reliability_factor` | No failed proofs, stable IP | 0–1 |

### Revenue split

```
gross_customer_revenue     = sum(invoices for month)
platform_fee               = 25% of gross   # ops, sales, legal, rebuild
provider_pool              = 75% of gross

agent_share_i              = provider_pool × (score_i / sum(score_all))
```

### Per-GB sanity check

Target **blended agent cost** ≈ **35–45%** of what you charge for storage (before egress margin):

| You charge (Standard) | Pool to agents (75%) | Implied ~$/GB-mo per replica slice |
|-----------------------|----------------------|-------------------------------------|
| $0.018 | $0.0135 | ~$0.0045/replica if 3× |

Adjust `region_factor` so high-demand metros attract supply without blowing margin.

## Anti-churn economics (aligned with product rules)

| Rule | Economic effect |
|------|-----------------|
| **7-day minimum online** before credits vest | `uptime_factor = 0` until qualified |
| Credits **vest** on 30-day epoch | daily accrual, monthly withdrawal |
| **Forfeit** on early offline | unvested credits return to pool |
| Replication hidden | churn of one agent does not expose data; rebuild cost absorbed by platform fee |

## Example month

- Customer uses **10 TB** average Standard, **2 TB** egress.  
  - Storage: 10,240 × 0.018 = **$184.32**  
  - Egress: 2,048 × 0.08 = **$163.84**  
  - **Total ≈ $348**  
- Platform fee 25% → **$87**  
- Provider pool **$261** split by scores across agents hosting those replicas.

An agent offering **200 GB**, qualified uptime, 0.8 bandwidth, region 1.1, sharing 0.02% of global score → ~**$0.05/mo** at this scale; at **1 PB** aggregate and same share → **~$50/mo**. Scale and tuning matter—model is linear in pool.

## Internal dashboards

- **Gross margin** = revenue − agent payouts − egress passthrough (if you buy transit).  
- **Replica fill rate** = assigned / allocated.  
- **Rebuild queue depth** after agent loss.

## MVP implementation

Server module `app/services/pricing.py` implements score + vesting hooks used by heartbeat and ledger (see `app/services/ledger.py`).