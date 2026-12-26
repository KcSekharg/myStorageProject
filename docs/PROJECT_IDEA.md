# Project idea — CrowdStorage (CEO view)

> **Doc 01** · [Document index](./DOCUMENT_INDEX.md)

**One-line:** Turn the world’s **unused disk and bandwidth** into a **distributed cloud**, sold to businesses like object storage (S3/GCS)—with hosts paid for reliable contribution, not for showing up for a day.

**Related:** [CEO_STRATEGY.md](./CEO_STRATEGY.md) (how we execute), [ARCHITECTURE.md](./ARCHITECTURE.md) (how it works technically), [PRICING.md](./PRICING.md) (how money flows).

---

## Vision

Every connected device with spare storage becomes part of a **single logical data center**—invisible to end users, dependable for customers, and fairly compensated for hosts.

We are not asking consumers to “run a datacenter.” We ask them to **share a slice of disk and uptime** under clear rules; we handle encryption, placement, replication, billing, and support.

---

## Mission

| Stakeholder | Mission |
|-------------|---------|
| **Customers** | Durable, S3-style storage at competitive economics, with regional spread |
| **Hosts** | Passive income from idle hardware, with transparent rules and monthly payouts |
| **Company** | Operate the **trust layer**: placement, replication, metering, compliance, payouts |

---

## Problem

### For cloud buyers

- Object storage and egress bills grow with data gravity.
- Cold/archive and regional copies are expensive at hyperscaler list prices.
- Some workloads need **geographic spread** without owning regions worldwide.

### For device owners

- Phones, laptops, Pis, and office PCs sit **mostly empty** and online.
- There is no safe, standardized way to **monetize spare capacity** without exposing raw disk or violating platform policies.

### For the market

Capacity is **fragmented**; buyers want **one API and one bill**. No one has productized **crowd edge** at enterprise durability standards—because **trust, replication, and economics** are hard.

---

## Solution

**CrowdStorage** is a **storage marketplace**:

```text
┌─────────────────┐         ┌──────────────────────┐         ┌─────────────────┐
│  Business       │  PUT/GET │  CrowdStorage        │  sync   │  Host agents     │
│  customers      │ ───────► │  control plane       │ ◄────── │  (edge devices)  │
│  (S3-like API)  │         │  encrypt · place ·   │         │  encrypted shards│
└─────────────────┘         │  meter · pay hosts    │         └─────────────────┘
                            └──────────────────────┘
```

1. **Server (control plane)** — Registers agents, ingests telemetry (disk, network, latency, region, battery), places data, runs wallets and customer APIs.
2. **Agent (host app)** — Runs in background after setup; user chooses **how many GB** to share; device stores **encrypted replicas** and proves it is still holding them.
3. **Replication** — Same customer data is copied across **multiple hosts** without naming other hosts to end users, so one device going offline does not lose the object.
4. **Economics** — Customers pay for **stored GB-months** and **egress**; hosts earn from a **revenue-linked pool** weighted by allocation, uptime, bandwidth, region, and proof-of-storage—not daily cash-out (reduces churn fraud).

---

## Core product rules (from the original idea)

These are **feature and policy pillars**, not optional marketing:

| Rule | Why |
|------|-----|
| **Minimum online period (e.g. 7 days)** before earnings vest | Stops “install, earn, uninstall” abuse |
| **Replication across agents** | Durability; hosts are shards, not the whole story |
| **Hosts not told which other devices** hold copies | Privacy + simplicity; legally disclosed in agreements |
| **Monthly vesting / withdrawal** | Aligns payout with stable supply |
| **Early leave → forfeit unvested** | Protects customers rebuilding replicas |
| **User-selected storage cap** | Consent and capacity ceiling on every device |

Supported devices over time: **laptops, Raspberry Pis, IoT/edge boxes, mobiles**—with **desktop/edge first** in go-to-market ([CEO_STRATEGY.md](./CEO_STRATEGY.md)).

---

## Business model

### Revenue (customers)

Sell storage like a cloud vendor:

- **Storage** ($/GB-month by tier: standard, infrequent, archive)
- **Egress** ($/GB)
- Optional **API request** metering

Target buyers: companies that would otherwise use **S3, GCS, Azure Blob**, or regional backup/CDN vendors—starting with **one vertical** (backup, archive, media cold storage).

### Cost of goods (hosts)

- **Provider pool** ≈ share of customer revenue after **platform fee** (operations, rebuild, sales, legal).
- Host pay is a **score**: allocated GB × uptime × bandwidth × region × trust × proof success.
- **Replication factor** is built into customer pricing; host pool funds multiple copies.

Detail: [PRICING.md](./PRICING.md).

### Defensibility (long term)

- **Placement + rebuild** algorithms and operational playbooks  
- **Host supply network** (partners + installers)  
- **Enterprise trust** (SLA dashboards, SOC2, references)  
- **Unit economics** tuned per region and workload  

---

## Why now

- **Edge compute and storage** narratives are mainstream; APIs are standardized (S3).
- Devices are **more online, more storage-rich**; remote work left idle PCs.
- **Egress and archive** pain is visible in every FinOps conversation.
- Encryption and attestation tooling make **untrusted hardware storing ciphertext** more credible than a decade ago.

---

## What success looks like

### Year 1 (design partner phase)

- One **paying customer** and **hundreds of qualified hosts** in **one region**
- Demonstrated **re-replication** when hosts drop
- **Legal + KYC + payout** path live
- Host **installer** and customer **usage dashboard**, not only CLI/API

### Year 3 (company phase)

- Multi-region supply, repeatable enterprise sales
- Positive **gross margin** on storage after payouts and relay
- Known for **one** wedge (e.g. “affordable immutable backup”) before broad “replace S3” claims

---

## What we are not (CEO clarity)

| We are not | We are |
|------------|--------|
| A consumer “free cloud drive” | B2B object storage + host marketplace |
| A crypto token project | Fiat monthly earnings and bank withdrawal |
| Tor or anonymous storage | KYC, AUP, suspend/wipe for abuse |
| Hyperscaler replacement day one | Edge/cold/regional wedge |

---

## Competitive landscape (simplified)

| Alternative | CrowdStorage angle |
|-------------|-------------------|
| AWS S3 / GCS / Azure | Undercut or differentiate on **cold/archive + egress** with edge economics |
| Backblaze B2, Wasabi | Similar buyers; we add **distributed edge** story if durability proven |
| Filecoin / decentralized storage | We prioritize **enterprise API, SLAs, fiat, legal** over token incentives |
| P2P file apps | We enforce **encryption, replication, metering, ToS** |

---

## Risks we accept upfront

- **Host churn** → replication, vesting, proof-of-storage  
- **Abuse content** → AUP, blocklists, suspension  
- **Buyer skepticism** → encryption, dashboards, design partners, compliance roadmap  
- **Mobile background limits** → mobile hosts later; Wi‑Fi/charging scoring when we ship  

Full risk table: [CEO_STRATEGY.md](./CEO_STRATEGY.md).

---

## Elevator pitch (internal / investor)

> **CrowdStorage** aggregates spare disk from PCs and edge devices into encrypted, replicated object storage sold to businesses via a standard API. Hosts earn monthly when they stay online and pass storage proofs; customers get scalable storage without building datacenters. We take a platform fee and own the trust, placement, and billing layer.

---

## Elevator pitch (host — one sentence)

> Install our small background app, choose how much unused disk to share, stay online, and get paid monthly—your drive only holds encrypted copies, not other people’s readable files.

---

## Elevator pitch (customer — one sentence)

> S3-compatible storage backed by a distributed edge network—with metering, tiers, and durability built on automatic replication across independent hosts.

---

## Document index

| Doc | Purpose |
|-----|---------|
| **PROJECT_IDEA.md** (this file) | Vision, problem/solution, business idea |
| [CEO_STRATEGY.md](./CEO_STRATEGY.md) | Priorities, OKRs, org, repo changes |
| [ARCHITECTURE.md](./ARCHITECTURE.md) | System design |
| [PRICING.md](./PRICING.md) | Customer vs host money |
| [TERMS_OUTLINE.md](./TERMS_OUTLINE.md) | Policy pillars for legal |
| [SERVER_DEPLOYMENT.md](./SERVER_DEPLOYMENT.md) | Operate the API |
| [AGENT_INSTALL.md](./AGENT_INSTALL.md) | Onboard hosts |

---

*This document states the **idea and intent** of the company. Execution order and hard tradeoffs live in [CEO_STRATEGY.md](./CEO_STRATEGY.md).*