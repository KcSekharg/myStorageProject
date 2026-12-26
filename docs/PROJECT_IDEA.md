# Project idea — CrowdStorage (CEO view)

> **Doc 01** · [Document index](./DOCUMENT_INDEX.md)

**One-line:** CrowdStorage is building and validating a platform that could coordinate spare storage on managed edge devices into a distributed storage service for a focused business use case.

**Related:** [CEO_STRATEGY.md](./CEO_STRATEGY.md) (how we execute), [ARCHITECTURE.md](./ARCHITECTURE.md) (how it works technically), [PRICING.md](./PRICING.md) (how money flows).

---

## Vision

Every connected device with spare storage becomes part of a **single logical data center**—invisible to end users, dependable for customers, and fairly compensated for hosts.

The intended product would let eligible hosts **share a defined slice of disk and uptime** under clear rules; CrowdStorage would coordinate encryption, placement, replication, billing, and support. This operating model and its reliability still need validation.

---

## Mission

| Stakeholder | Mission |
|-------------|---------|
| **Customers** | A tested storage option for a focused workload, with measurable restores and transparent total cost |
| **Hosts** | A clear, consent-based way to contribute capacity under transparent rules and payout terms |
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

Capacity is **fragmented**; buyers want **one API and one bill**. Existing distributed-storage products show that the category is active, but earning buyer trust remains difficult: reliability, replication, support, compliance, and total economics all need evidence.

---

## Solution

**CrowdStorage is exploring a storage marketplace**; the diagram describes the intended product, not a production-ready service:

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
3. **Replication** — The intended design places data across **multiple hosts** without naming other hosts to end users; recovery after host loss must be demonstrated before making durability claims.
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

Target buyers and workloads are **hypotheses to validate**, not a selected market. The initial hypothesis is a focused backup or archive use case where the customer keeps an authoritative copy elsewhere until CrowdStorage has demonstrated recovery and service quality. Select one vertical only after buyer discovery ([CEO_STRATEGY.md](./CEO_STRATEGY.md)).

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

### Year 1 (validation and design partner phase)

- Repeated buyer evidence for **one workload**, followed by a design partner willing to test it
- A host cohort sized to that pilot, with reliability and recovery measured before broader recruitment
- Restore and host-loss results that meet acceptance criteria agreed with the design partner
- **Legal + KYC + payout** path ready before any applicable production use or host payments
- Customer and host workflows usable by the pilot participants

### Year 3 (company phase)

- Multi-region supply, repeatable enterprise sales
- Positive **gross margin** on storage after payouts and relay
- Known for **one** validated wedge before considering broader storage workloads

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
| AWS S3 / GCS / Azure | Established alternatives; compete only where a specific workload shows better total cost or a meaningful regional/service advantage |
| Backblaze B2, Wasabi | Established alternatives; a distributed design is not itself a customer benefit without proven recovery, support, and economics |
| Storj, Sia, Filecoin | Active distributed-storage alternatives; differentiate through a validated customer segment, operating model, and evidence—not simply by claiming decentralization |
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

> **CrowdStorage is validating** whether a managed network of edge devices can serve a focused business storage workload. The team is testing customer demand, recovery behavior, trust requirements, and fully loaded cost before making production or savings claims.

---

## Elevator pitch (host — one sentence)

> CrowdStorage is testing a consent-based way to contribute managed device storage. Capacity, privacy protections, eligibility, and any compensation will be clearly explained before a host is asked to participate.

---

## Elevator pitch (customer — one sentence)

> We are exploring a distributed storage option for a specific business workload. Before offering a service, we will agree on restore, security, and service criteria and show how the pilot performs against them.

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