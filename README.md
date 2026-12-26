# M6 & AI Engineering Factory — Competition & Project Status Map

> **Interactive Live Dashboard**: https://jason-xhy.github.io/m6-competition-status-map/  
> **Last Sync**: `2026-12-26T14:10:00+08:00` | **Total Tracked Items**: `28`

## Portfolio Snapshot

| Metric | Count | Details |
|---|---:|---|
| **Submitted Entries** | **10** | Kaggle PLE (`$400k`), Google Quantum AI (`$150k`), Kaggle PetFinder.my (`$50k`), Kaggle Name That LLM (`$50k`), Cloud9 × JetBrains (`$25k`), FrontierOR (`$21k`), Open Agentic Web (`$10k`), Dark Factory (`$3.5k`), 嘉立创 EDA, PCBWay 9th (`$2k+`) |
| **Registered / Active Contests** | **9** | IEEE EBL 2027 (`$535k`), Kaggle Squares in Squares (`$50k`), Zindi ITU RAN (`€30k`), Twilio Voice AI (`$30k`), Zindi AMD Safety (`$10k`), IEEE IES GenAI 2027 (`$9k`), ModelScope Track 4.3, IEEE HOST (`>$5k`), Tindie (`$2.5k`) |
| **Rolling Grant Applications** | **3** | OpenAI Codex OSS Fund (`$25,000`), Codex for OSS, xAI Grok for Builders |
| **Core Platform Baseline** | **1** | `ai-engineering-factory` v2.0 (Frozen Core L1–L3 + Replay L4 + Assay L5) |

## Architecture & Competition Lineage

```mermaid
flowchart LR
  CORE["AI Engineering Factory v2.0<br/>(Frozen Core L1-L3 + L4 Replay + L5 Assay)"] --> EDA["嘉立创 EDA AI 生态热身赛<br/>m6-eda-agent v1.0.0 (SUBMITTED)"]
  CORE --> PLE["Google Kaggle PLE ($400k)<br/>m6-ple-verified-harness (SUBMITTED 6/6)"]
  CORE --> OAW["Open Agentic Web ($10k)<br/>open-agentic-web-hub (SUBMITTED)"]
  CORE --> MS["魔搭 AI 公开赛 2027 Track 4.3<br/>long-horizon-rsi-bench (PUBLIC REPO)"]
  CORE --> DF["Dark Factory Hackathon ($3.5k)<br/>band-dark-factory-exposure (SUBMITTED)"]
  CORE --> PF["Kaggle PetFinder.my ($50k)<br/>petfinder-furgood (SUBMITTED 7/7)"]
  M6["M6 Platform Hardware/FPGA"] --> PCB["PCBWay 9th Contest<br/>(SUBMITTED)"]
  M6 --> HOST["IEEE HOST 2027 GhostGate<br/>(ENROLLED)"]
  M6 --> TINDIE["Tindie AI Hardware 2026<br/>(REGISTERED)"]
```

## Full Status Matrix

| Name | Category | Status | Progress | Public Rank / Score | Prize / Grant | Deadline (GMT+8) | Links |
|---|---|---|---:|---|---|---|---|
| **Google Kaggle — Physical-Engineering's Last Exam (PLE)** | `competition` | `Submitted` | 100% | — | $400,000 | `2027-01-06 07:59` | [Repo](https://github.com/jason-xhy/m6-ple-verified-harness) · [Portal](https://www.kaggle.com/competitions/physical-engineerings-last-exam/writeups/m6-verified-engineering-harness-closed-loop-physi) |
| **Open Agentic Web Challenge** | `competition` | `Submitted` | 100% | — | $10,000 | `2027-01-12 00:00` | [Repo](https://github.com/jason-xhy/open-agentic-web-hub) · [Live Demo](https://jason-xhy.github.io/open-agentic-web-hub/) · [Video](https://youtu.be/Je-tfcS6GNM) · [Portal](https://devpost.com/software/m6-open-agentic-web-hub) |
| **嘉立创 EDA AI 生态热身赛** | `competition` | `Submitted (In Review)` | 100% | — | Track Award + Ecosystem | `2027-02-12 23:59` | [Repo](https://github.com/jason-xhy/m6-eda-agent) · [Portal](https://github.com/jason-xhy/m6-eda-agent/releases/tag/v1.0.0) |
| **PCBWay 9th Project Design Contest (Open Theme)** | `competition` | `Submitted` | 100% | — | $2,000 Top Prize + Hardware | `2027-01-24` | [Portal](https://www.pcbway.com/project/shareproject/M6_Platform_FPGA_Based_Hardware_and_Software_Co_Design_1b2f1282.html) |
| **Dark Factory Hackathon (Starfield Labs × BAND)** | `competition` | `Submitted (In Review)` | 100% | — | $3,500 | `2026-12-23 01:00 (Extended 24h)` | [Repo](https://github.com/jason-xhy/band-dark-factory-exposure) · [Portal](https://starfieldlabs.ai/ai-hackathons/dark-factory-hackathon/project?step=review) |
| **Kaggle — PetFinder.my: AI Fur Good** | `competition` | `Submitted` | 100% | — | $50,000 | `2027-03-01 07:59` | [Repo](https://github.com/jason-xhy/petfinder-furgood) · [Live Demo](https://jason-xhy.github.io/petfinder-furgood/) · [Video](https://youtu.be/o4rY4RArgjk) · [Portal](https://www.kaggle.com/competitions/petfinder-ai-fur-good/writeups/furgood-zero-server-cost-ml-micro-care-sponsorma) |
| **魔搭 AI 公开赛 2027 (Track 4.3 Long-Horizon RSI)** | `competition` | `Registered (In Review)` | 80% | — | Cash + Compute + Token Grant | `2027-01-10 18:00 (Reg) / 2027-03 (Final)` | [Repo](https://github.com/jason-xhy/long-horizon-rsi-bench) · [Portal](https://modelscope.cn/active/AIHT2027) |
| **IEEE HOST 2027 — GhostGate** | `competition` | `Enrolled (Tasks Pending)` | 60% | — | >$5,000 (3 Tracks) | `2026-12-18 (Reg Locked) / 2027-03-09..27 (Contest)` | [Portal](https://pilotcrew.ai/competition/ieee-host-2027-hardware-hacking-challenge-ghostgate) |
| **Tindie × PCBWay AI Hardware Creative Challenge 2026** | `competition` | `Registered` | 85% | — | $2,500 | `2027-01-31 PT` | [Repo](https://github.com/jason-xhy/m6-platform-overview) · [Portal](https://www.tindie.com/campaigns/ai-hardware-2026/) |
| **FrontierOR Challenge (Agentic Operations Research)** | `competition` | `Submitted` | 99% | **#162 / 1,109 (Testing; LB #1: 1.041681)** · 1.034134 (8/8 passed, R24) | $21,000 | `2026-12-28 12:59 (Reg/Test) / 2027-01-04..02-01 (Stage 1)` | [Portal](https://frontieror-challenge.com/dashboard/submissions) |
| **Cloud9 × JetBrains: Sky's The Limit Hackathon 2026** | `competition` | `Submitted` | 100% | — | $25,000 + GDC Trip | `2027-01-13 03:00` | [Repo](https://github.com/jason-xhy/cloud9-tactical-intel) · [Video](https://youtu.be/y3bFFo_KtdU) · [Portal](https://cloud9.devpost.com/) |
| **Google Quantum AI — Verifiable Quantum Circuit Compilation** | `competition` | `Submitted` | 88% | **#5,119 / 5,679 (LB #1: 37.99796; local verified: 33.81753)** · 1.83875 (online) / 33.81753 (local build_v6) | $150,000 | `2027-01-14 (Entry) / 2027-01-21 (Final)` | [Portal](https://www.kaggle.com/competitions/google-verifiable-quantum-circuit-compilation/submissions) |
| **Kaggle — Name That LLM** | `competition` | `Submitted` | 90% | **#9,011 / 11,557 (LB #1: 0.862)** · 0.407 (#60094733) / OOF BA 0.4508 | $50,000 | `2027-01 (1 mo to go)` | [Portal](https://www.kaggle.com/competitions/name-that-llm) |
| **Kaggle — Squares in Squares** | `competition` | `Registered` | 10% | **Unranked (0 subs / 3,611 teams; LB #1: 22.0205)** · — | $50,000 (Quarterly Milestones) | `2027-01-18 (3-mo) / 2027-04-19 (6-mo) / 2027-07-12 (Entry) / 2027-07-19 (Final)` | [Portal](https://www.kaggle.com/competitions/squares-in-squares) |
| **Zindi / AMD — Global Physical AI Behavioral Safety Challenge** | `competition` | `Registered` | 10% | **Unranked (0 subs / 339 active)** · — | $10,000 | `2027-02-15 (Phase 1) / 2027-03-14 (Phase 2)` | [Portal](https://zindi.world/competitions/amd-global-physical-ai-safety-challenge) |
| **Zindi / ITU — AI Agents for RAN Challenge** | `competition` | `Registered` | 10% | **Unranked (0 subs / 171 active)** · — | €30,000 + MWC 2027 Travel | `2027-02-06` | [Portal](https://zindi.world/competitions/ai-agents-for-ran-challenge) |
| **Twilio Voice AI Hackathon** | `competition` | `MVP Ready` | 65% | — | $30,000 | `2027-01-26 09:00` | [Portal](https://twilio.devpost.com/) |
| **IEEE Empower a Billion Lives IV (EBL 2027)** | `competition` | `Concept Drafted` | 45% | — | $535,000 | `2027-02-01 (Concept) / 2027-05-01 (Full)` | [Portal](https://empowerabillionlives.org/) |
| **IEEE IES Generative AI Challenge 2027** | `competition` | `Registered (In Review)` | 20% | — | $9,000 + IRAI 2027 Publication | `2026-12-31 (Reg) / 2027-01 (Shortlist)` | [Portal](https://ai.ieee-ies.org/) |
| **OpenAI Codex Open Source Fund** | `grant` | `Applied (Rolling Review)` | 80% | — | Up to $25,000 API Credits | `Rolling` | [Repo](https://github.com/jason-xhy/m6-eda-agent) · [Portal](https://openai.com/form/codex-open-source-fund/) |
| **OpenAI Codex for Open Source** | `grant` | `Applied (Rolling Review)` | 80% | — | 6 Mo ChatGPT Pro + Codex Security + Credits | `Rolling` | [Repo](https://github.com/jason-xhy/m6-eda-agent) |
| **xAI Grok for Builders** | `grant` | `Applied (Rolling Review)` | 80% | — | Grok Ultra & Builder Access | `Rolling` | [Portal](https://grok.com/builders) |
| **国内星火计划 2026 & EasyEDA Spark 2026 国际版** | `competition` | `Deferred (IP Boundary)` | 10% | — | Up to $30,000 | `2026-12-30/31` | [Portal](https://oshwlab.com/) |
| **Kaggle — Santa 2026: The Elf Calculator** | `competition` | `Reserve (2027 Q1)` | 0% | — | $50,000 | `2027-01-29 07:59` | [Portal](https://www.kaggle.com/competitions/santa-2026) |
| **Kaggle — Generalist Gaming Agent** | `competition` | `Reserve (2027 Q1)` | 0% | — | $50,000 | `2027-03-02 07:59` | [Portal](https://www.kaggle.com/competitions/generalist-gaming-agent) |
| **Kaggle — Novartis: Breast Cancer Progression Prediction** | `competition` | `Reserve (2027 Q1)` | 0% | — | $50,000 | `2027-03-19 07:59` | [Portal](https://www.kaggle.com/competitions/novartis-breastcancer) |
| **SMACD 2027 & NLnet Foundation** | `grant` | `Reserve (2027 Q1)` | 50% | — | Tapeout / EU Open-Source Grant | `2027-01-03+ (NLnet)` | [Repo](https://github.com/jason-xhy/ai-engineering-factory) · [Portal](https://nlnet.nl/propose/) |
| **AI Engineering Factory v2.0 (Core L1-L3 + Replay L4 + Assay L5)** | `platform` | `Active Platform` | 100% | — | Core Autonomous Infrastructure | `Continuous` | [Repo](https://github.com/jason-xhy/ai-engineering-factory) · [Portal](https://github.com/jason-xhy/ai-engineering-factory/releases/tag/v2.0.0) |

## Reproduce / Update

```bash
python3 scripts/build_status_map.py
uv run --with pytest pytest -v tests/test_status_map.py
```
