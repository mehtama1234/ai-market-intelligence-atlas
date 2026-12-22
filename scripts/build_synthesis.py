from __future__ import annotations

import json
import math
import re
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

HEX40_RE = re.compile(r"^[0-9a-f]{40}$")
HEX64_RE = re.compile(r"^[0-9a-fA-F]{64}$")

ROOT_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT_DIR / "data"
OUTPUT_PATH = DATA_DIR / "synthesis.json"

WEIGHTS: dict[str, float] = {
    "hiring_demand_score": 0.30,
    "patent_white_space_score": 0.30,
    "literature_bottleneck_score": 0.25,
    "flagship_readiness_score": 0.15,
}

PATENT_WHITE_SPACE_WEIGHTS: dict[str, float] = {
    "narrow": 0.85,
    "moderate": 0.45,
    "strong": 0.15,
}

LITERATURE_GAP_WEIGHTS: dict[str, float] = {
    "academic_only": 1.00,
    "open_source_library": 0.75,
    "startup_productized": 0.35,
    "incumbent_deployed": 0.15,
}


@dataclass(frozen=True)
class PocketSpec:
    opportunity_id: str
    domain_id: str
    title_plain: str
    title_technical: str
    cluster_ids: tuple[str, ...]
    gap_ids: tuple[str, ...]
    entity_ids: tuple[str, ...]
    patent_entry_ids: tuple[str, ...]
    paper_ids: tuple[str, ...]
    flagship_repo: str
    evidence_tag: str
    gap_summary_plain: str
    gap_summary_technical: str
    what_this_does_not_show: str


POCKET_SPECS: tuple[PocketSpec, ...] = (
    # D1 — AI Security & Firewalls
    PocketSpec(
        opportunity_id="ws-d1-01",
        domain_id="D1",
        title_plain="Runtime Prompt Checks and Tool Permission Gates",
        title_technical="Inline Prompt Normalization & Signed MCP Capability Firewalls",
        cluster_ids=("rc-d1-01", "rc-d1-02"),
        gap_ids=("gap-d1-01", "gap-d1-02"),
        entity_ids=("d1-hiddenlayer", "d1-lakera", "d1-akto"),
        patent_entry_ids=("pat-d1-hiddenlayer", "pat-d1-lakera", "pat-d1-akto", "pat-inc-d1-paloalto"),
        paper_ids=("lit-d1-02", "lit-d1-03", "lit-d1-04"),
        flagship_repo="trustplane-firewall",
        evidence_tag="Public evidence",
        gap_summary_plain=(
            "Teams hire heavily for live agent guards while startup patent protection stays open. "
            "Open benchmarks show prompt filters still break under multi-step tool attacks."
        ),
        gap_summary_technical=(
            "151 cluster postings across 53 firm mentions seek inline prompt-injection and MCP permission controls, "
            "yet Lakera and Akto show negative patent evidence and AgentDojo highlights severe utility-security tradeoffs."
        ),
        what_this_does_not_show=(
            "Does not show private enterprise firewall detection rates or unpublished pending patent applications."
        ),
    ),
    PocketSpec(
        opportunity_id="ws-d1-02",
        domain_id="D1",
        title_plain="Reversible Data Vaults and Tamper-Proof Audit Logs",
        title_technical="Reversible PII Tokenization & Hash-Chained Model Supply-Chain Ledgers",
        cluster_ids=("rc-d1-03",),
        gap_ids=("gap-d1-03",),
        entity_ids=("d1-chainguard", "d1-wiz", "d1-zama"),
        patent_entry_ids=("pat-d1-chainguard", "pat-d1-wiz", "pat-d1-zama", "pat-inc-d1-cisco"),
        paper_ids=("lit-d1-01", "lit-d1-05", "lit-d1-06"),
        flagship_repo="trustplane-firewall",
        evidence_tag="Our reading",
        gap_summary_plain=(
            "Companies need private customer details scrubbed before prompts leave local servers. "
            "Existing cloud disk scanners miss live message streams and signed audit logs."
        ),
        gap_summary_technical=(
            "129 postings across 58 firms target privacy and supply-chain auditing while Chainguard lacks patent filings "
            "and Wiz/Zama filings omit sub-50ms reversible PII vault proxies with hash-chained SQLite logs."
        ),
        what_this_does_not_show=(
            "Does not measure internal compliance budgets or private bank encryption benchmarks."
        ),
    ),
    # D2 — Grounded RAG & Knowledge
    PocketSpec(
        opportunity_id="ws-d2-01",
        domain_id="D2",
        title_plain="Exact Quote Proof and Safe Abstention Rules",
        title_technical="Sub-Span Citation Verification & Threshold Abstention in Hybrid RAG",
        cluster_ids=("rc-d2-01", "rc-d2-02"),
        gap_ids=("gap-d2-01", "gap-d2-02"),
        entity_ids=("d2-pinecone", "d2-weaviate", "d2-llamaindex", "d2-hebbia"),
        patent_entry_ids=(
            "pat-d2-pinecone",
            "pat-d2-weaviate",
            "pat-d2-llamaindex",
            "pat-d2-hebbia",
            "pat-inc-d2-elastic",
        ),
        paper_ids=("lit-d2-01", "lit-d2-02", "lit-d2-03", "lit-d2-04"),
        flagship_repo="vericite-rag",
        evidence_tag="Public evidence",
        gap_summary_plain=(
            "Search builders hire fast while major retrieval startups hold zero patents here. "
            "Teams still struggle to tie every answer sentence back to an exact quote."
        ),
        gap_summary_technical=(
            "428 combined cluster postings contrast with negative patent evidence across Pinecone, Weaviate, LlamaIndex, and Hebbia, "
            "leaving sub-span offset verification and calibrated abstention open for VeriCite RAG."
        ),
        what_this_does_not_show=(
            "Does not capture private customer retrieval accuracy on proprietary corporate document corpora."
        ),
    ),
    PocketSpec(
        opportunity_id="ws-d2-02",
        domain_id="D2",
        title_plain="Fresh Document Permissions and Source Change Tracking",
        title_technical="Document-Level ACL Sync & Incremental Ingestion Lineage Guards",
        cluster_ids=("rc-d2-03",),
        gap_ids=("gap-d2-03",),
        entity_ids=("d2-motherduck", "d2-atlan"),
        patent_entry_ids=("pat-d2-motherduck", "pat-d2-atlan", "pat-inc-d2-databricks"),
        paper_ids=("lit-d2-05", "lit-d2-06"),
        flagship_repo="vericite-rag",
        evidence_tag="Our reading",
        gap_summary_plain=(
            "Stale documents and loose access rights break company search tools quietly. "
            "Data catalog vendors have not patented strict ingestion checks or stale-answer stops."
        ),
        gap_summary_technical=(
            "MotherDuck shows negative patent evidence and Databricks claims focus on lakehouse lineage rather than "
            "heading-aware SHA-256 chunk provenance and deterministic permission-aware CI regression gates."
        ),
        what_this_does_not_show=(
            "Does not measure internal enterprise identity connector latency across commercial SaaS platforms."
        ),
    ),
    # D3 — Inference & Serving
    PocketSpec(
        opportunity_id="ws-d3-01",
        domain_id="D3",
        title_plain="Multi-Provider Speed Routing and Outage Failover",
        title_technical="Vendor-Neutral EWMA Circuit Breaking & Multi-Upstream Inference Routing",
        cluster_ids=("rc-d3-01", "rc-d3-03"),
        gap_ids=("gap-d3-01", "gap-d3-03"),
        entity_ids=("d3-tenstorrent", "d3-sambanova-systems", "d3-deepgram", "d3-groq"),
        patent_entry_ids=(
            "pat-d3-tenstorrent",
            "pat-d3-sambanova-systems",
            "pat-d3-deepgram",
            "pat-d3-groq",
            "pat-inc-d3-nvidia",
        ),
        paper_ids=("lit-d3-01", "lit-d3-02", "lit-d3-04"),
        flagship_repo="inferlens-bench",
        evidence_tag="Public evidence",
        gap_summary_plain=(
            "Chip vendors patent single-system hardware while hiring surges for multi-provider traffic routers. "
            "Independent software that shifts loads across busy clouds stays wide open."
        ),
        gap_summary_technical=(
            "375 cluster postings target fast routing and reliability while Tenstorrent, SambaNova, Groq, and NVIDIA patents "
            "focus on single-vendor execution rather than cross-provider EWMA failover and TTFT/ITL SLO profiling."
        ),
        what_this_does_not_show=(
            "Does not include unpublished cloud inference unit costs or confidential hardware supply contracts."
        ),
    ),
    PocketSpec(
        opportunity_id="ws-d3-02",
        domain_id="D3",
        title_plain="Chip Memory Planning and Compression Trade-Off Checks",
        title_technical="Cross-Accelerator KV-Cache Roofline Modeling & Quantization SLO Sizing",
        cluster_ids=("rc-d3-02",),
        gap_ids=("gap-d3-02",),
        entity_ids=("d3-etched", "d3-lightmatter"),
        patent_entry_ids=("pat-d3-etched", "pat-d3-lightmatter", "pat-inc-d3-amd"),
        paper_ids=("lit-d3-03", "lit-d3-05", "lit-d3-06"),
        flagship_repo="inferlens-bench",
        evidence_tag="Our reading",
        gap_summary_plain=(
            "Teams struggle to predict model speed and memory limits before buying new chips. "
            "Silicon patents protect physical parts, leaving cross-chip planning software clear."
        ),
        gap_summary_technical=(
            "Etched, Lightmatter, and AMD hold strong physical hardware patents that omit vendor-neutral KV-cache "
            "capacity planners, HBM ridge models, and concurrency latency sweep benchmarks."
        ),
        what_this_does_not_show=(
            "Does not reflect unannounced pre-tapeout compiler benchmarks from private silicon teams."
        ),
    ),
    # D4 — Post-Training & Alignment
    PocketSpec(
        opportunity_id="ws-d4-01",
        domain_id="D4",
        title_plain="Training Set Leak Checks and Preference Bias Audits",
        title_technical="Holdout N-Gram Contamination Quarantine & DPO Preference-Pair Bias Auditing",
        cluster_ids=("rc-d4-01",),
        gap_ids=("gap-d4-01", "gap-d4-02"),
        entity_ids=("d4-scale-ai", "d4-poolside", "d4-snorkel-ai", "d4-labelbox"),
        patent_entry_ids=(
            "pat-d4-scale-ai",
            "pat-d4-poolside",
            "pat-d4-snorkel-ai",
            "pat-d4-labelbox",
            "pat-inc-d4-google",
        ),
        paper_ids=("lit-d4-01", "lit-d4-02", "lit-d4-03", "lit-d4-04"),
        flagship_repo="dataforge-align",
        evidence_tag="Public evidence",
        gap_summary_plain=(
            "Leaked test answers and biased human ratings quietly distort tuned models. "
            "Labeling leaders hold narrow or zero patents over automated training hygiene gates."
        ),
        gap_summary_technical=(
            "Poolside exhibits negative patent evidence and Scale AI, Snorkel AI, and Labelbox filings omit "
            "8/13-gram holdout quarantine plus length-bias and label-flip DPO pair auditing."
        ),
        what_this_does_not_show=(
            "Does not reveal proprietary frontier-lab post-training mixture weights or internal human rater error rates."
        ),
    ),
    PocketSpec(
        opportunity_id="ws-d4-02",
        domain_id="D4",
        title_plain="Live Trace Drift Checks and Judge Grading Calibration",
        title_technical="Production Trace-to-Preference Replay & Calibrated Grader Drift Monitoring",
        cluster_ids=("rc-d4-02", "rc-d4-03"),
        gap_ids=("gap-d4-03",),
        entity_ids=("d4-langchain", "d4-gretel"),
        patent_entry_ids=("pat-d4-langchain", "pat-d4-gretel", "pat-inc-d4-microsoft"),
        paper_ids=("lit-d4-05", "lit-d4-06"),
        flagship_repo="dataforge-align",
        evidence_tag="Our reading",
        gap_summary_plain=(
            "Over four hundred trace and evaluation roles seek reliable drift tracking and grader checks. "
            "Leading trace and synthetic data firms hold zero patents in this layer."
        ),
        gap_summary_technical=(
            "489 combined cluster postings across 251 mentions pair with negative patent evidence for LangChain and Gretel, "
            "opening space for hash-chained ablation ledgers and trace-to-DPO calibration gates."
        ),
        what_this_does_not_show=(
            "Does not capture private customer trace retention policies or closed internal evaluation suites."
        ),
    ),
    # D5 — Clinical & Regulated AI
    PocketSpec(
        opportunity_id="ws-d5-01",
        domain_id="D5",
        title_plain="Uncertain Case Holds and Signed Doctor Approvals",
        title_technical="Calibrated Clinical Abstention Gates & 21 CFR Part 11 HITL Sign-Off Queues",
        cluster_ids=("rc-d5-01",),
        gap_ids=("gap-d5-01", "gap-d5-02"),
        entity_ids=("d5-abridge", "d5-ambience-healthcare", "d5-formation-bio"),
        patent_entry_ids=(
            "pat-d5-abridge",
            "pat-d5-ambience-healthcare",
            "pat-d5-formation-bio",
            "pat-inc-d5-epic",
        ),
        paper_ids=("lit-d5-01", "lit-d5-02", "lit-d5-03", "lit-d5-04"),
        flagship_repo="clinical-audit-workbench",
        evidence_tag="Public evidence",
        gap_summary_plain=(
            "Hospitals need AI tools that pause on hard cases and log doctor approvals. "
            "Current medical record patents leave portable audit packets and safe stops open."
        ),
        gap_summary_technical=(
            "178 clinical safety postings seek verifiable human-in-the-loop sign-off while Abridge, Ambience, and Epic filings "
            "omit temperature-scaled abstention and immutable Merkle-root regulatory inspection exports."
        ),
        what_this_does_not_show=(
            "Does not constitute clinical validation or regulatory clearance for hospital deployment."
        ),
    ),
    PocketSpec(
        opportunity_id="ws-d5-02",
        domain_id="D5",
        title_plain="Locked Lab Assay Records and Medical Image Audits",
        title_technical="Closed-Loop Wet-Lab Assay Provenance & Cross-Modal Pathology Audit Bundles",
        cluster_ids=("rc-d5-02", "rc-d5-03"),
        gap_ids=("gap-d5-03",),
        entity_ids=("d5-pathai", "d5-isomorphic-labs", "d5-paige"),
        patent_entry_ids=(
            "pat-d5-pathai",
            "pat-d5-isomorphic-labs",
            "pat-d5-paige",
            "pat-inc-d5-siemens-healthineers",
        ),
        paper_ids=("lit-d5-05", "lit-d5-06"),
        flagship_repo="clinical-audit-workbench",
        evidence_tag="Our reading",
        gap_summary_plain=(
            "Drug and imaging teams hire heavily to tie AI predictions to lab records. "
            "Existing imaging patents miss patient privacy scrubbing and tamper-proof export bundles."
        ),
        gap_summary_technical=(
            "326 postings span assay design and clinical imaging while PathAI, Isomorphic Labs, and Paige patents "
            "leave longitudinal Safe Harbor de-identification and out-of-distribution abstention ledgers unencumbered."
        ),
        what_this_does_not_show=(
            "Does not include proprietary pharmaceutical trial outcomes or internal wet-lab error rates."
        ),
    ),
    # D6 — Multi-Agent Systems
    PocketSpec(
        opportunity_id="ws-d6-01",
        domain_id="D6",
        title_plain="Multi-Tenant Agent Spending Caps and Two-Person Approval",
        title_technical="BYOK Zero-Leak Agent Meshes, FinOps Caps & Maker-Checker Policy Studios",
        cluster_ids=("rc-d6-01",),
        gap_ids=("gap-d6-01",),
        entity_ids=("d6-sierra", "d6-harvey", "d6-cognition"),
        patent_entry_ids=("pat-d6-sierra", "pat-d6-harvey", "pat-d6-cognition", "pat-inc-d6-servicenow"),
        paper_ids=("lit-d6-01", "lit-d6-02", "lit-d6-03", "lit-d6-05"),
        flagship_repo="ai-platform-mesh",
        evidence_tag="Public evidence",
        gap_summary_plain=(
            "Over eight hundred job roles focus on deploying customer software agents safely. "
            "Competitor patents leave strict tenant spending limits and rollback gates open."
        ),
        gap_summary_technical=(
            "843 customer-site agent postings across 210 firm mentions highlight demand for guarded autonomy tiers, while Sierra, Harvey, "
            "Cognition, and ServiceNow filings omit BYOK zero-leak meshes and deterministic 24-probe CI release gates."
        ),
        what_this_does_not_show=(
            "Does not reveal private enterprise seat-license pricing or unannounced agent error rates."
        ),
    ),
    PocketSpec(
        opportunity_id="ws-d6-02",
        domain_id="D6",
        title_plain="Pre-Build Clash Checks and Physical Site Agent Rules",
        title_technical="Deterministic Multi-Agent MEPF Clash Compilers & Sealed Physical Sign-Off",
        cluster_ids=("rc-d6-02", "rc-d6-03"),
        gap_ids=("gap-d6-02", "gap-d6-03"),
        entity_ids=("d6-figure-ai", "d6-anduril", "d6-cluster-mepf-agents"),
        patent_entry_ids=(
            "pat-d6-figure-ai",
            "pat-d6-anduril",
            "pat-d6-cluster-mepf-agents",
            "pat-inc-d6-autodesk",
        ),
        paper_ids=("lit-d6-04", "lit-d6-06"),
        flagship_repo="atlas-mep",
        evidence_tag="Our reading",
        gap_summary_plain=(
            "Building and site teams need software checks that catch layout clashes before work starts. "
            "Existing patents verify jobs after construction rather than before execution."
        ),
        gap_summary_technical=(
            "984 combined cluster postings link physical autonomy and built-world engineering, yet Autodesk and reality-capture "
            "patents verify post-install geometry rather than zero-clash deterministic compilers with explicit engineer seals."
        ),
        what_this_does_not_show=(
            "Does not substitute for licensed professional engineer sign-off or physical site inspections."
        ),
    ),
    # D7 — Robotics, Humanoids & Sim-to-Real
    PocketSpec(
        opportunity_id="ws-d7-01",
        domain_id="D7",
        title_plain="Simulator Stress Maps Before Real Factory Floors",
        title_technical="Domain-Randomization Coverage & Mahalanobis Sim-to-Real Shift Envelopes",
        cluster_ids=("rc-d7-01",),
        gap_ids=("gap-d7-01",),
        entity_ids=("d7-apptronik", "d7-physical-intelligence", "d7-waabi", "d7-skild-ai"),
        patent_entry_ids=(
            "pat-d7-apptronik",
            "pat-d7-physical-intelligence",
            "pat-d7-waabi",
            "pat-d7-skild-ai",
            "pat-inc-d7-boston-dynamics",
        ),
        paper_ids=("lit-d7-01", "lit-d7-02", "lit-d7-03", "lit-d7-05"),
        flagship_repo="sim2real-envelope",
        evidence_tag="Public evidence",
        gap_summary_plain=(
            "Robot startups hold zero patents on cross-machine simulator safety wrappers. "
            "Teams need clear failure boundaries before moving learned skills onto factory floors."
        ),
        gap_summary_technical=(
            "Physical Intelligence and Skild AI carry negative patent evidence while Apptronik and Boston Dynamics protect actuators; "
            "cross-embodiment domain-randomization coverage and failure-boundary grids remain open for Sim2Real Envelope."
        ),
        what_this_does_not_show=(
            "Does not include proprietary teleoperation dataset sizes or unpublished factory hardware failure logs."
        ),
    ),
    PocketSpec(
        opportunity_id="ws-d7-02",
        domain_id="D7",
        title_plain="Force Limits, Sensor Fault Stops and Fleet Audits",
        title_technical="ISO 10218 Torque-Zone Gauntlets & Deterministic Sensor-Fault Abort Ledgers",
        cluster_ids=("rc-d7-02", "rc-d7-03"),
        gap_ids=("gap-d7-02", "gap-d7-03"),
        entity_ids=("d7-agility-robotics", "d7-1x-technologies"),
        patent_entry_ids=("pat-d7-agility-robotics", "pat-d7-1x-technologies", "pat-inc-d7-fanuc"),
        paper_ids=("lit-d7-04", "lit-d7-06"),
        flagship_repo="gauntlet-sim2real",
        evidence_tag="Our reading",
        gap_summary_plain=(
            "Humanoid and factory robots need strict torque caps and safe stops when sensors fail. "
            "Open-source tests exist, but automated pre-release safety gauntlets lack patent lock-in."
        ),
        gap_summary_technical=(
            "Agility Robotics, 1X, and FANUC filings omit deterministic T4 perturbation gauntlets, human-zone clearance gates, "
            "and over-the-air policy regression ledgers connecting whole-body control to field diagnostics."
        ),
        what_this_does_not_show=(
            "Does not certify physical workplace compliance or replace on-site safety commissioning."
        ),
    ),
    # D8 — AI Hardware, Custom Silicon & Optical Fabrics
    PocketSpec(
        opportunity_id="ws-d8-01",
        domain_id="D8",
        title_plain="Independent Speed Checks Across Custom AI Chips",
        title_technical="Cross-Accelerator Roofline Sizing & Pre-Tapeout Readiness Verification",
        cluster_ids=("rc-d8-01", "rc-d8-02"),
        gap_ids=("gap-d8-01", "gap-d8-02"),
        entity_ids=("d8-d-matrix", "d8-cerebras", "d8-matx", "d8-furiosaai"),
        patent_entry_ids=(
            "pat-d8-d-matrix",
            "pat-d8-cerebras",
            "pat-d8-matx",
            "pat-d8-furiosaai",
            "pat-inc-d8-intel",
        ),
        paper_ids=("lit-d8-02", "lit-d8-03", "lit-d8-05", "lit-d8-06"),
        flagship_repo="ai-hardware-analysis",
        evidence_tag="Public evidence",
        gap_summary_plain=(
            "Custom chip makers protect physical silicon designs while hiring compiler and test leads. "
            "Neutral software that compares memory ceilings and cost across chips remains open."
        ),
        gap_summary_technical=(
            "87 cluster postings seek compiler and bring-up validators while d-Matrix, Cerebras, MatX, FuriosaAI, and Intel "
            "patents cover hardware circuits rather than vendor-neutral roofline and pre-tapeout readiness gates."
        ),
        what_this_does_not_show=(
            "Does not reflect confidential foundry yield curves or unreleased customer silicon samples."
        ),
    ),
    PocketSpec(
        opportunity_id="ws-d8-02",
        domain_id="D8",
        title_plain="Light Link Scaling and Chip Heat Budget Modeling",
        title_technical="Multi-Chiplet Optical Scale-Out & Analog PVT Thermal-Throttling Budgets",
        cluster_ids=("rc-d8-03",),
        gap_ids=("gap-d8-03",),
        entity_ids=("d8-mythic", "d8-ayar-labs"),
        patent_entry_ids=("pat-d8-mythic", "pat-d8-ayar-labs", "pat-inc-d8-broadcom"),
        paper_ids=("lit-d8-01", "lit-d8-04"),
        flagship_repo="ai-hardware-analysis",
        evidence_tag="Our reading",
        gap_summary_plain=(
            "Optical links and dense AI racks push heat and power limits hard. "
            "Physical link patents miss cluster-level thermal budgets and quantization error modeling."
        ),
        gap_summary_technical=(
            "102 cluster postings across 37 firms target power and link reliability, while Ayar Labs, Mythic, and Broadcom "
            "patents leave software-level 4-to-256 chiplet collective modeling and DVFS thermal budgets open."
        ),
        what_this_does_not_show=(
            "Does not replace physical thermal chamber qualification or optical transceiver yield testing."
        ),
    ),
    # D9 — Energy, Grid Dispatch & Industrial Automation
    PocketSpec(
        opportunity_id="ws-d9-01",
        domain_id="D9",
        title_plain="Weather-Aware Battery Dispatch and Carbon Ledgers",
        title_technical="Probabilistic Load-Forecast BESS Scheduling & Primary Scope-3 Dispatch Audit",
        cluster_ids=("rc-d9-01",),
        gap_ids=("gap-d9-01",),
        entity_ids=("d9-redwood-materials", "d9-amperon", "d9-watershed"),
        patent_entry_ids=(
            "pat-d9-redwood-materials",
            "pat-d9-amperon",
            "pat-d9-watershed",
            "pat-inc-d9-siemens-energy",
        ),
        paper_ids=("lit-d9-01", "lit-d9-02", "lit-d9-03", "lit-d9-05"),
        flagship_repo="grid-forecast-dispatch",
        evidence_tag="Public evidence",
        gap_summary_plain=(
            "Battery and grid operators need dispatch plans that handle weather uncertainty safely. "
            "Forecast and climate software startups hold zero patents blocking this audit layer."
        ),
        gap_summary_technical=(
            "Amperon and Watershed show negative patent evidence while Redwood Materials patents target chemistry, "
            "leaving receding-horizon battery degradation dispatch and carbon-ledger coupling wide open."
        ),
        what_this_does_not_show=(
            "Does not represent live utility interconnection approvals or regional tariff settlements."
        ),
    ),
    PocketSpec(
        opportunity_id="ws-d9-02",
        domain_id="D9",
        title_plain="Flexible Factory Power Shifts and Yard Safety Rules",
        title_technical="Merit-Order Industrial Compute/EV Curtailment & Yard Workcell Safety Ledgers",
        cluster_ids=("rc-d9-02", "rc-d9-03"),
        gap_ids=("gap-d9-02", "gap-d9-03"),
        entity_ids=("d9-path-robotics", "d9-phaidra", "d9-outrider"),
        patent_entry_ids=(
            "pat-d9-path-robotics",
            "pat-d9-phaidra",
            "pat-d9-outrider",
            "pat-inc-d9-schneider-electric",
        ),
        paper_ids=("lit-d9-04", "lit-d9-06"),
        flagship_repo="gridcompute-os",
        evidence_tag="Our reading",
        gap_summary_plain=(
            "Over three hundred factory roles seek engineers who link automation with safe power shifting. "
            "Equipment patents protect physical hardware rather than hash-chained load sign-off ledgers."
        ),
        gap_summary_technical=(
            "329 combined cluster postings target industrial automation and cooling, while Path Robotics, Phaidra, Outrider, "
            "and Schneider Electric filings omit 60s SLA flexible-load orchestration and signed curtailment audits."
        ),
        what_this_does_not_show=(
            "Does not cover private factory throughput benchmarks or site-specific electrical safety permits."
        ),
    ),
    # D10 — Real-Time Voice & Multimodal Turn Control
    PocketSpec(
        opportunity_id="ws-d10-01",
        domain_id="D10",
        title_plain="Natural Voice Interruptions and Speaker Consent Proof",
        title_technical="Sub-300ms Full-Duplex Turn Control & Consent-Signed Acoustic Provenance",
        cluster_ids=("rc-d10-01", "rc-d10-03"),
        gap_ids=("gap-d10-01", "gap-d10-03"),
        entity_ids=("d10-elevenlabs", "d10-hume-ai", "d10-descript-voice"),
        patent_entry_ids=(
            "pat-d10-elevenlabs",
            "pat-d10-hume-ai",
            "pat-d10-descript-voice",
            "pat-inc-d10-genesys",
        ),
        paper_ids=("lit-d10-04", "lit-d10-05", "lit-d10-06"),
        flagship_repo="auralis-voice-os",
        evidence_tag="Public evidence",
        gap_summary_plain=(
            "Voice startups ship fast without patent locks on live interruption handling or voice consent. "
            "Open research tools leave commercial turn-taking and safety checks unbundled."
        ),
        gap_summary_technical=(
            "ElevenLabs has negative patent evidence and Descript holds narrow editing patents, leaving full-duplex "
            "interruption relays, local synthesis consent grants, and audio quality labs open for Auralis Voice OS."
        ),
        what_this_does_not_show=(
            "Does not include private enterprise call-center drop rates or unpublished audio preference ratings."
        ),
    ),
    PocketSpec(
        opportunity_id="ws-d10-02",
        domain_id="D10",
        title_plain="Live Audio Jitter Budgets and Deepfake Latency Checks",
        title_technical="End-of-Speech to First-Audio-Byte Jitter Attribution & Inline Deepfake Budgeting",
        cluster_ids=("rc-d10-02",),
        gap_ids=("gap-d10-02",),
        entity_ids=("d10-assemblyai", "d10-polyai", "d10-resemble-ai"),
        patent_entry_ids=(
            "pat-d10-assemblyai",
            "pat-d10-polyai",
            "pat-d10-resemble-ai",
            "pat-inc-d10-twilio",
        ),
        paper_ids=("lit-d10-01", "lit-d10-02", "lit-d10-03"),
        flagship_repo="voice-turn-latency",
        evidence_tag="Our reading",
        gap_summary_plain=(
            "Live voice bots lag when speech recognition, model thinking, and safety checks pile up. "
            "Telephony patents miss vendor-neutral turn delay simulators and inline deepfake budgets."
        ),
        gap_summary_technical=(
            "AssemblyAI shows negative patent evidence and Resemble AI has narrow coverage, leaving cross-vendor "
            "EoS-to-FAB p95 jitter attribution and inline deepfake latency budgeting unencumbered."
        ),
        what_this_does_not_show=(
            "Does not measure proprietary cellular carrier packet loss across live regional networks."
        ),
    ),
    # D11 — Aerospace, Contested Autonomy & Mission Assurance
    PocketSpec(
        opportunity_id="ws-d11-01",
        domain_id="D11",
        title_plain="Safe Autonomy Under Radio Blackouts and Human Sign-Off",
        title_technical="DDIL Tactical Energy/Signature Budgets & Watch-Officer Mission Sign-Off",
        cluster_ids=("rc-d11-01", "rc-d11-02"),
        gap_ids=("gap-d11-01", "gap-d11-02"),
        entity_ids=("d11-helsing", "d11-saronic", "d11-shield-ai", "d11-epirus"),
        patent_entry_ids=(
            "pat-d11-helsing",
            "pat-d11-saronic",
            "pat-d11-shield-ai",
            "pat-d11-epirus",
            "pat-inc-d11-lockheed-martin",
        ),
        paper_ids=("lit-d11-01", "lit-d11-02", "lit-d11-03", "lit-d11-06"),
        flagship_repo="silentgrid-c2",
        evidence_tag="Public evidence",
        gap_summary_plain=(
            "Defense autonomy research sits heavily in academic papers with narrow software patent moats. "
            "Teams need clear power budgets and human watch sign-off when radio links drop."
        ),
        gap_summary_technical=(
            "Saronic and Shield AI carry narrow patent coverage while three linked papers remain academic_only, "
            "exposing a gap for DDIL tactical power/signature budgets with Watch Officer sign-off ledgers."
        ),
        what_this_does_not_show=(
            "Does not reflect classified defense test ranges, export-controlled hardware specs, or private subcontracts."
        ),
    ),
    PocketSpec(
        opportunity_id="ws-d11-02",
        domain_id="D11",
        title_plain="Multi-Vehicle Mission Replay and Instant Kill Switches",
        title_technical="Cross-Domain Tactical Autonomy Kill Switches & Circular Sign-Off Policy Rollback",
        cluster_ids=("rc-d11-03",),
        gap_ids=("gap-d11-03",),
        entity_ids=("d11-true-anomaly", "d11-cluster-tactical-autonomy"),
        patent_entry_ids=(
            "pat-d11-true-anomaly",
            "pat-d11-cluster-tactical-autonomy",
            "pat-inc-d11-l3harris",
        ),
        paper_ids=("lit-d11-04", "lit-d11-05"),
        flagship_repo="agentic-enterprise-platform",
        evidence_tag="Our reading",
        gap_summary_plain=(
            "Coordinating multiple autonomous vehicles relies heavily on academic control theory today. "
            "Existing radio and spacecraft patents leave policy rollback and kill switches open."
        ),
        gap_summary_technical=(
            "Both linked papers are academic_only while L3Harris waveform and True Anomaly maneuver patents omit "
            "deterministic rules-of-engagement replay diffs, kill switches, and dual-approval escalation gates."
        ),
        what_this_does_not_show=(
            "Does not represent operational defense readiness or classified orbital conjunction telemetry."
        ),
    ),
    # D12 — Financial Services, Risk Underwriting & Fraud Audit Trails
    PocketSpec(
        opportunity_id="ws-d12-01",
        domain_id="D12",
        title_plain="Credit Risk Proof and Audited Model Decisions",
        title_technical="Explainable Credit Risk Underwriting & SEC/FINRA Covenant Audit Trails",
        cluster_ids=("rc-d12-01", "rc-d12-03"),
        gap_ids=("gap-d12-01", "gap-d12-03"),
        entity_ids=(
            "d12-climate-x",
            "d12-modo-energy",
            "d12-cluster-fintech-underwriting",
            "d12-hazy",
        ),
        patent_entry_ids=(
            "pat-d12-climate-x",
            "pat-d12-modo-energy",
            "pat-d12-hazy",
            "pat-d12-cluster-fintech-underwriting",
            "pat-inc-d12-fico",
        ),
        paper_ids=("lit-d12-01", "lit-d12-02", "lit-d12-03", "lit-d12-05"),
        flagship_repo="gpuspv-credit",
        evidence_tag="Public evidence",
        gap_summary_plain=(
            "Finance teams hire model risk builders while startups hold few patents here. "
            "Lenders still need clear credit rejection reasons and clean audit logs."
        ),
        gap_summary_technical=(
            "73 combined cluster postings seek underwriting explainability and SEC/FINRA governance while Climate X and Modo Energy "
            "show negative patent evidence and FICO filings omit GPU-SPV covenant checks and hash-chained credit packs."
        ),
        what_this_does_not_show=(
            "Does not reveal private bank underwriting loss curves or confidential credit bureau weights."
        ),
    ),
    PocketSpec(
        opportunity_id="ws-d12-02",
        domain_id="D12",
        title_plain="Signed Payment Limits and Live Fraud Checks",
        title_technical="Ed25519 Agent Mandate Ledgers & Inline Financial Fraud Guardrails",
        cluster_ids=("rc-d12-02",),
        gap_ids=("gap-d12-02",),
        entity_ids=("d12-evervault", "d12-floodflash"),
        patent_entry_ids=("pat-d12-evervault", "pat-d12-floodflash", "pat-inc-d12-visa"),
        paper_ids=("lit-d12-04", "lit-d12-06"),
        flagship_repo="agentic-commerce-os",
        evidence_tag="Our reading",
        gap_summary_plain=(
            "Payment teams need signed spending rules and tamper-proof dispute records. "
            "Existing card network patents leave signed software agent payment checks wide open."
        ),
        gap_summary_technical=(
            "Evervault shows negative patent evidence and FloodFlash holds a narrow UK parametric trigger patent, "
            "leaving Ed25519 payment mandate ledgers and cross-border dispute evidence bundles unencumbered."
        ),
        what_this_does_not_show=(
            "Does not measure private processor chargeback rates or confidential card-network fraud thresholds."
        ),
    ),
    # D13 — Legal Workflows, E-Discovery & Regulatory Citation Provenance
    PocketSpec(
        opportunity_id="ws-d13-01",
        domain_id="D13",
        title_plain="Exact Contract Quote Proof and Safe Stops",
        title_technical="Sub-Span Legal Citation Verification & E-Discovery Abstention Gates",
        cluster_ids=("rc-d13-01", "rc-d13-02"),
        gap_ids=("gap-d13-01", "gap-d13-02"),
        entity_ids=("d13-document-crunch", "d13-cluster-legal-ediscovery"),
        patent_entry_ids=(
            "pat-d13-document-crunch",
            "pat-d13-cluster-legal-ediscovery",
            "pat-inc-d13-thomson-reuters",
        ),
        paper_ids=("lit-d13-01", "lit-d13-02", "lit-d13-03", "lit-d13-04"),
        flagship_repo="vericite-rag",
        evidence_tag="Public evidence",
        gap_summary_plain=(
            "Legal tools still invent fake case citations when evidence is thin. "
            "Teams need exact character quote proof and clear pause rules."
        ),
        gap_summary_technical=(
            "48 combined cluster postings seek contract extraction and e-discovery grounding while open benchmarks show high legal "
            "hallucination rates and Document Crunch, Everlaw, and Thomson Reuters filings omit sub-span offset abstention."
        ),
        what_this_does_not_show=(
            "Does not replace licensed attorney review or reflect privileged law-firm evaluation sets."
        ),
    ),
    PocketSpec(
        opportunity_id="ws-d13-02",
        domain_id="D13",
        title_plain="Private Cross-Firm Queries and Rule Checklists",
        title_technical="Confidential Cross-Org Compliance Proofs & Automated Control Attestation",
        cluster_ids=("rc-d13-03",),
        gap_ids=("gap-d13-03",),
        entity_ids=("d13-blindata", "d13-duality-technologies", "d13-enveil", "d13-privado-id"),
        patent_entry_ids=(
            "pat-d13-blindata",
            "pat-d13-privado-id",
            "pat-d13-duality-technologies",
            "pat-d13-enveil",
            "pat-inc-d13-relx",
        ),
        paper_ids=("lit-d13-05", "lit-d13-06"),
        flagship_repo="si-rmf-2-pac",
        evidence_tag="Our reading",
        gap_summary_plain=(
            "Compliance teams must prove rules were followed without moving private client files. "
            "Encryption patents leave portable rule checklists and signed audit packets open."
        ),
        gap_summary_technical=(
            "Blindata and Privado ID carry negative patent evidence while Duality and Enveil protect homomorphic math, "
            "leaving Si-RMF-2 PAC 52/20 control gates and OKF-Exchange proof packets open."
        ),
        what_this_does_not_show=(
            "Does not certify legal compliance under regional privacy rules or audit confidential regulator filings."
        ),
    ),
    # D14 — Adaptive Education, Creative Tooling & Content Provenance
    PocketSpec(
        opportunity_id="ws-d14-01",
        domain_id="D14",
        title_plain="Textbook Grounded Tutoring and Fair Quiz Scoring",
        title_technical="Psychometric Item Calibration & Sub-Span Textbook Grounding Gates",
        cluster_ids=("rc-d14-01",),
        gap_ids=("gap-d14-01",),
        entity_ids=("d14-yoodli", "d14-cluster-adaptive-edtech"),
        patent_entry_ids=("pat-d14-yoodli", "pat-d14-cluster-adaptive-edtech", "pat-inc-d14-pearson"),
        paper_ids=("lit-d14-01", "lit-d14-02"),
        flagship_repo="vericite-rag",
        evidence_tag="Public evidence",
        gap_summary_plain=(
            "Learning apps hire measurement engineers to keep tutors accurate and fair. "
            "Existing patents miss exact textbook quote checks and grader bias audits."
        ),
        gap_summary_technical=(
            "29 learning-science cluster postings pair with incumbent-deployed tutor systems that lack deterministic sub-span "
            "curriculum citation verification and calibrated preference-pair bias audits."
        ),
        what_this_does_not_show=(
            "Does not measure private student test score gains or closed school-district safety audits."
        ),
    ),
    PocketSpec(
        opportunity_id="ws-d14-02",
        domain_id="D14",
        title_plain="Signed Voice Rights and Media Origin Tags",
        title_technical="C2PA Content Provenance, Synthetic Voice Consent & Localization Latency",
        cluster_ids=("rc-d14-02", "rc-d14-03"),
        gap_ids=("gap-d14-02", "gap-d14-03"),
        entity_ids=("d14-audioshake", "d14-respeecher", "d14-wellsaid-labs", "d14-papercup"),
        patent_entry_ids=(
            "pat-d14-respeecher",
            "pat-d14-audioshake",
            "pat-d14-wellsaid-labs",
            "pat-d14-papercup",
            "pat-inc-d14-adobe",
        ),
        paper_ids=("lit-d14-03", "lit-d14-04", "lit-d14-05", "lit-d14-06"),
        flagship_repo="auralis-voice-os",
        evidence_tag="Our reading",
        gap_summary_plain=(
            "Studios and schools need clear proof of speaker permission and media origin. "
            "Current audio tools leave signed voice consent ledgers and watermark checks unbundled."
        ),
        gap_summary_technical=(
            "Respeecher shows negative patent evidence while AudioShake, WellSaid, and Papercup patents focus on synthesis "
            "or stem separation rather than C2PA watermark gates and cryptographic voice-consent relays."
        ),
        what_this_does_not_show=(
            "Does not include private music-label licensing deals or unreleased watermarking robustness benchmarks."
        ),
    ),
    # D15 — Precision Agriculture, Water Infrastructure & Earth Observation
    PocketSpec(
        opportunity_id="ws-d15-01",
        domain_id="D15",
        title_plain="Verified Farm Water Ledgers and Sensor Health Checks",
        title_technical="Anti-Double-Counting Agricultural dMRV Ledgers & Earth Risk Telemetry",
        cluster_ids=("rc-d15-02", "rc-d15-03"),
        gap_ids=("gap-d15-02", "gap-d15-03"),
        entity_ids=("d15-kilimo", "d15-waterplan", "d15-jupiter-intelligence"),
        patent_entry_ids=(
            "pat-d15-kilimo",
            "pat-d15-waterplan",
            "pat-d15-jupiter-intelligence",
            "pat-inc-d15-trimble",
        ),
        paper_ids=("lit-d15-02", "lit-d15-03", "lit-d15-04", "lit-d15-05"),
        flagship_repo="fleetcarbon-dmrv",
        evidence_tag="Public evidence",
        gap_summary_plain=(
            "Water and climate startups hold zero patents blocking verified field telemetry ledgers. "
            "Buyers need strict checks against duplicate claims and broken farm meters."
        ),
        gap_summary_technical=(
            "Kilimo, Waterplan, and Jupiter Intelligence all carry negative patent evidence while hydrology and satellite "
            "papers still struggle with ground-meter calibration and anti-double-counting dMRV audit trails."
        ),
        what_this_does_not_show=(
            "Does not reflect private utility water contracts or proprietary farm yield measurements."
        ),
    ),
    PocketSpec(
        opportunity_id="ws-d15-02",
        domain_id="D15",
        title_plain="Farm Robot Safety Limits and Muddy Sensor Stops",
        title_technical="Field-Robot Sim-to-Real Envelopes & Multisensor Fault-Abort Gates",
        cluster_ids=("rc-d15-01",),
        gap_ids=("gap-d15-01",),
        entity_ids=("d15-carbon-robotics", "d15-onesoil", "d15-cluster-ag-earth-telemetry"),
        patent_entry_ids=(
            "pat-d15-onesoil",
            "pat-d15-carbon-robotics",
            "pat-d15-cluster-ag-earth-telemetry",
            "pat-inc-d15-john-deere",
        ),
        paper_ids=("lit-d15-01", "lit-d15-06"),
        flagship_repo="sim2real-envelope",
        evidence_tag="Our reading",
        gap_summary_plain=(
            "Outdoor farm robots face dust, mud, and shifting light that break lab models. "
            "Equipment patents protect physical tractors rather than cross-fleet sensor fault stops."
        ),
        gap_summary_technical=(
            "OneSoil shows negative patent evidence while Carbon Robotics and Deere filings focus on physical implements, "
            "leaving Mahalanobis sim-to-real shift bounds and GNSS/stereo fault-abort telemetry open."
        ),
        what_this_does_not_show=(
            "Does not cover seasonal crop-damage liability or private field-trial uptime logs."
        ),
    ),
    # D16 — Autonomous Coding Agents, DevTools & Formal Verification
    PocketSpec(
        opportunity_id="ws-d16-01",
        domain_id="D16",
        title_plain="Sandboxed Coding Agents and Verified Patch Receipts",
        title_technical="Isolated Sandbox Coding Harnesses & Lean-Checked Patch Provenance",
        cluster_ids=("rc-d16-01", "rc-d16-02"),
        gap_ids=("gap-d16-01", "gap-d16-02"),
        entity_ids=("d16-anysphere", "d16-factory", "d16-replit", "d16-magic"),
        patent_entry_ids=(
            "pat-d16-anysphere",
            "pat-d16-factory",
            "pat-d16-replit",
            "pat-d16-magic",
            "pat-inc-d16-github",
        ),
        paper_ids=("lit-d16-01", "lit-d16-02", "lit-d16-05", "lit-d16-06"),
        flagship_repo="meridian",
        evidence_tag="Public evidence",
        gap_summary_plain=(
            "Coding agent startups hold few patents on safe sandboxes and proof-checked edits. "
            "Teams still struggle to stop agents from gaming software tests."
        ),
        gap_summary_technical=(
            "40 cluster postings seek sandboxed execution and formal verification while Anysphere, Factory, and Magic show "
            "negative patent evidence and LeanDojo/LiveCodeBench gaps persist."
        ),
        what_this_does_not_show=(
            "Does not reveal private coding benchmark pass rates or internal enterprise sandbox security incidents."
        ),
    ),
    PocketSpec(
        opportunity_id="ws-d16-02",
        domain_id="D16",
        title_plain="Clean Code Training Data and Multi-Repo Change Gates",
        title_technical="Repo-Scale AST Context Lineage & Contamination-Free DevTool CI Gates",
        cluster_ids=("rc-d16-03",),
        gap_ids=("gap-d16-03",),
        entity_ids=("d16-augment-code", "d16-sourcegraph"),
        patent_entry_ids=("pat-d16-augment-code", "pat-d16-sourcegraph", "pat-inc-d16-jetbrains"),
        paper_ids=("lit-d16-03", "lit-d16-04"),
        flagship_repo="ai-platform-mesh",
        evidence_tag="Our reading",
        gap_summary_plain=(
            "Code tools need clean training repositories and strict release checks before merging changes. "
            "Current patents leave cross-team leak audits and safe rollout checks open."
        ),
        gap_summary_technical=(
            "19 code-lineage cluster postings pair with negative JetBrains patent evidence and Augment/Sourcegraph filings "
            "that omit contamination filtering and deterministic release gates."
        ),
        what_this_does_not_show=(
            "Does not measure proprietary repository index sizes or private enterprise pull-request merge rates."
        ),
    ),
    # D17 — Biotech, Drug Discovery, Genomics & Wet-Lab AI
    PocketSpec(
        opportunity_id="ws-d17-01",
        domain_id="D17",
        title_plain="Closed-Loop Lab Robot Checks and Assay Audit Trails",
        title_technical="Closed-Loop Wet-Lab Assay Feedback & Verifiable Protein Synthesis Provenance",
        cluster_ids=("rc-d17-01", "rc-d17-02"),
        gap_ids=("gap-d17-01", "gap-d17-02"),
        entity_ids=(
            "d17-generate-biomedicines",
            "d17-insitro",
            "d17-atomic",
            "d17-emerald-cloud-lab",
        ),
        patent_entry_ids=(
            "pat-d17-generate-biomedicines",
            "pat-d17-insitro",
            "pat-d17-atomic",
            "pat-d17-emerald-cloud-lab",
            "pat-inc-d17-roche",
        ),
        paper_ids=("lit-d17-01", "lit-d17-02", "lit-d17-04", "lit-d17-06"),
        flagship_repo="ai-for-sciences",
        evidence_tag="Public evidence",
        gap_summary_plain=(
            "Drug design startups hold patents on specific molecules but miss shared lab audit trails. "
            "Connecting computer designs safely to real lab robots stays open."
        ),
        gap_summary_technical=(
            "103 combined cluster postings connect structure prediction and wet-lab automation while academic_only "
            "chemical-agent research and startup patents omit vendor-neutral assay provenance."
        ),
        what_this_does_not_show=(
            "Does not reflect unpublished clinical trial outcomes or proprietary wet-lab assay failure rates."
        ),
    ),
    PocketSpec(
        opportunity_id="ws-d17-02",
        domain_id="D17",
        title_plain="Portable Specimen Records and Multi-Lab Bio Pipelines",
        title_technical="Federated Multi-Terabyte Bio Data Governance & Assay-to-Model Lineage",
        cluster_ids=("rc-d17-03",),
        gap_ids=("gap-d17-03",),
        entity_ids=("d17-owkin", "d17-recursion"),
        patent_entry_ids=("pat-d17-owkin", "pat-d17-recursion", "pat-inc-d17-illumina"),
        paper_ids=("lit-d17-03", "lit-d17-05"),
        flagship_repo="neuro-foundation-platform",
        evidence_tag="Our reading",
        gap_summary_plain=(
            "Biotech teams hire heavily to govern huge cell and tissue datasets across partner labs. "
            "Existing sequence patents miss cross-lab specimen lineage and drift checks."
        ),
        gap_summary_technical=(
            "81 bio-data infrastructure postings across 20 firms seek governed pipelines while Owkin, Recursion, and Illumina "
            "filings omit cross-vendor assay drift and specimen ledgers."
        ),
        what_this_does_not_show=(
            "Does not disclose private biopharma partnership data-sharing agreements or clinical cohort sizes."
        ),
    ),
    # D18 — Frontier Pre-Training, World Models & Mechanistic Interpretability
    PocketSpec(
        opportunity_id="ws-d18-01",
        domain_id="D18",
        title_plain="Glass-Box Weight Checks and Signed Safety Receipts",
        title_technical="Mechanistic Sparse-Autoencoder Receipts & Hardware-Signed Circuit Breakers",
        cluster_ids=("rc-d18-02",),
        gap_ids=("gap-d18-02",),
        entity_ids=("d18-goodfire", "d18-gray-swan", "d18-futurehouse"),
        patent_entry_ids=(
            "pat-d18-goodfire",
            "pat-d18-gray-swan",
            "pat-d18-futurehouse",
            "pat-inc-d18-meta",
        ),
        paper_ids=("lit-d18-02", "lit-d18-03", "lit-d18-06"),
        flagship_repo="mech-trust-os",
        evidence_tag="Public evidence",
        gap_summary_plain=(
            "Glass-box model inspection startups hold zero patents blocking auditable safety receipts. "
            "Teams need clear internal model checks before high-stakes use."
        ),
        gap_summary_technical=(
            "54 interpretability and safety postings pair with negative patent evidence for Goodfire, Gray Swan, and FutureHouse, "
            "leaving SAE feature receipts and circuit breakers open."
        ),
        what_this_does_not_show=(
            "Does not include proprietary frontier-lab red-team failure logs or closed model weight inspections."
        ),
    ),
    PocketSpec(
        opportunity_id="ws-d18-02",
        domain_id="D18",
        title_plain="Pre-Training Data Audits and Spatial World-Model Bounds",
        title_technical="Pre-Training Mixture Ablation Ledgers & 3D World-Model Safety Envelopes",
        cluster_ids=("rc-d18-01", "rc-d18-03"),
        gap_ids=("gap-d18-01", "gap-d18-03"),
        entity_ids=("d18-normal-computing", "d18-perplexity", "d18-cortical-labs"),
        patent_entry_ids=(
            "pat-d18-normal-computing",
            "pat-d18-perplexity",
            "pat-d18-cortical-labs",
            "pat-inc-d18-deepmind",
        ),
        paper_ids=("lit-d18-01", "lit-d18-04", "lit-d18-05"),
        flagship_repo="continual-rl-os",
        evidence_tag="Our reading",
        gap_summary_plain=(
            "Labs need clean records of training data mixes and safe bounds for 3D world models. "
            "Existing hardware and model filings leave portable training ledgers open."
        ),
        gap_summary_technical=(
            "70 combined pre-training and world-model postings contrast with negative Perplexity patent evidence and "
            "DeepMind/Normal filings omitting open ablation and spatial-envelope ledgers."
        ),
        what_this_does_not_show=(
            "Does not reveal private pre-training token budgets or unannounced spatial simulation datasets."
        ),
    ),
    # D19 — GPU Kernels, Compilers & Distributed Training Systems
    PocketSpec(
        opportunity_id="ws-d19-01",
        domain_id="D19",
        title_plain="Portable Chip Kernels and Cross-Hardware Compiler Checks",
        title_technical="Cross-Accelerator Kernel Fusion Verification & MLIR/XLA Roofline Lowering",
        cluster_ids=("rc-d19-01", "rc-d19-02"),
        gap_ids=("gap-d19-01", "gap-d19-02"),
        entity_ids=("d19-graphcore", "d19-quadric", "d19-rebellions", "d19-positron"),
        patent_entry_ids=(
            "pat-d19-graphcore",
            "pat-d19-quadric",
            "pat-d19-rebellions",
            "pat-d19-positron",
            "pat-inc-d19-amd-rocm",
        ),
        paper_ids=("lit-d19-01", "lit-d19-02", "lit-d19-03", "lit-d19-06"),
        flagship_repo="llm-training-inference",
        evidence_tag="Public evidence",
        gap_summary_plain=(
            "Chipmakers patent private hardware instructions while teams hire kernel and compiler builders. "
            "Neutral software that checks speed and accuracy across different chips remains open."
        ),
        gap_summary_technical=(
            "53 kernel and compiler postings seek portable Triton/MLIR lowering while Positron holds negative patent evidence "
            "and Graphcore/Quadric/AMD filings omit cross-silicon parity proofs."
        ),
        what_this_does_not_show=(
            "Does not measure unreleased pre-silicon compiler speedups or private vendor kernel libraries."
        ),
    ),
    PocketSpec(
        opportunity_id="ws-d19-02",
        domain_id="D19",
        title_plain="Cluster Network Bottleneck Models and Training Recovery",
        title_technical="NCCL/RDMA Collective Straggler Attribution & Distributed Checkpoint Recovery",
        cluster_ids=("rc-d19-03",),
        gap_ids=("gap-d19-03",),
        entity_ids=("d19-cornelis-networks", "d19-upscale-ai"),
        patent_entry_ids=("pat-d19-cornelis-networks", "pat-d19-upscale-ai", "pat-inc-d19-nvidia-cuda"),
        paper_ids=("lit-d19-04", "lit-d19-05"),
        flagship_repo="inference-north-star",
        evidence_tag="Our reading",
        gap_summary_plain=(
            "Large training runs stall when network switches slow down or fail. "
            "Switch patents protect hardware routing rather than neutral cluster stall and recovery models."
        ),
        gap_summary_technical=(
            "35 collective-comms postings across 19 firms highlight distributed training reliability while Cornelis, Upscale, "
            "and NVIDIA filings omit vendor-neutral straggler and restart simulation."
        ),
        what_this_does_not_show=(
            "Does not reflect confidential hyperscaler network topologies or private cluster failure rates."
        ),
    ),
    # D20 — Forward-Deployed AI, AI Product/GTM & Governance/Trust-Safety Ops
    PocketSpec(
        opportunity_id="ws-d20-01",
        domain_id="D20",
        title_plain="Field Rollout Gates and Measurable Product Value Checks",
        title_technical="Forward-Deployed Rollout Gatekeepers & Agent UX Rework Telemetry",
        cluster_ids=("rc-d20-01", "rc-d20-02"),
        gap_ids=("gap-d20-01", "gap-d20-02"),
        entity_ids=("d20-decagon", "d20-glean", "d20-dust", "d20-crewai"),
        patent_entry_ids=(
            "pat-d20-decagon",
            "pat-d20-glean",
            "pat-d20-dust",
            "pat-d20-crewai",
            "pat-inc-d20-palantir",
        ),
        paper_ids=("lit-d20-01", "lit-d20-02", "lit-d20-03", "lit-d20-06"),
        flagship_repo="ai-platform-mesh",
        evidence_tag="Public evidence",
        gap_summary_plain=(
            "Companies hire hundreds of field engineers and product leads to make AI tools work on site. "
            "Leading agent startups hold zero patents on reusable rollout checks."
        ),
        gap_summary_technical=(
            "405 combined field and product postings contrast with negative patent evidence across Decagon, Dust, and CrewAI, "
            "leaving standardized rollout gatekeepers and rework ROI ledgers open."
        ),
        what_this_does_not_show=(
            "Does not reveal private enterprise customer contract values or internal deployment rework hours."
        ),
    ),
    PocketSpec(
        opportunity_id="ws-d20-02",
        domain_id="D20",
        title_plain="Verifiable Policy Rules and Signed Customer Trust Packs",
        title_technical="Deterministic Policy-as-Code Trust Packs & Operational GRC Attestation",
        cluster_ids=("rc-d20-03",),
        gap_ids=("gap-d20-03",),
        entity_ids=("d20-calypsoai", "d20-opaque-systems"),
        patent_entry_ids=("pat-d20-calypsoai", "pat-d20-opaque-systems", "pat-inc-d20-salesforce"),
        paper_ids=("lit-d20-04", "lit-d20-05"),
        flagship_repo="verifiable-rules-platform",
        evidence_tag="Our reading",
        gap_summary_plain=(
            "Trust and policy teams need signed proof that live AI follows company rules. "
            "Vendor platforms lock safety checks inside closed tools instead of portable rule packs."
        ),
        gap_summary_technical=(
            "78 trust-ops and GRC postings across 41 firms seek auditable rule enforcement while CalypsoAI, Opaque, "
            "and Salesforce filings omit portable deterministic policy-as-code proof packs."
        ),
        what_this_does_not_show=(
            "Does not certify regulatory compliance or reflect private enterprise security audit outcomes."
        ),
    ),
)


def load_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def compute_hiring_score(postings: int, companies: int, max_postings: int, max_companies: int) -> float:
    post_norm = math.log1p(postings) / math.log1p(max_postings) if max_postings > 0 else 0.0
    comp_norm = math.log1p(companies) / math.log1p(max_companies) if max_companies > 0 else 0.0
    return round(min(100.0, (0.65 * post_norm + 0.35 * comp_norm) * 100.0), 2)


def compute_patent_score(entries: list[dict[str, Any]]) -> float:
    if not entries:
        return 0.0
    total = 0.0
    for entry in entries:
        if entry["status"] == "negative_evidence":
            total += 1.0
        else:
            moat = entry.get("moat_strength", "strong")
            total += PATENT_WHITE_SPACE_WEIGHTS.get(moat, 0.15)
    return round((total / len(entries)) * 100.0, 2)


def compute_literature_score(papers: list[dict[str, Any]]) -> float:
    if not papers:
        return 0.0
    status_total = sum(
        LITERATURE_GAP_WEIGHTS.get(p["commercialization_status"], 0.15) for p in papers
    )
    status_share = status_total / len(papers)
    avg_bottlenecks = sum(len(p["unsolved_bottlenecks"]) for p in papers) / len(papers)
    bottleneck_density = min(1.0, avg_bottlenecks / 3.0)
    return round((0.70 * status_share + 0.30 * bottleneck_density) * 100.0, 2)


def repo_receipt_ok(rec: dict[str, Any] | None) -> float:
    if not rec:
        return 0.0
    sha_ok = bool(HEX64_RE.match(str(rec.get("artifact_sha256") or "")))
    ci_or_caps = (int(rec.get("ci_workflow_count") or 0) >= 1) or bool(rec.get("verified_capabilities"))
    head_sha = rec.get("git_head_sha")
    kind = rec.get("receipt_kind")
    git_or_workspace = bool(head_sha and HEX40_RE.match(str(head_sha))) or kind in {
        "workspace_artifact_receipt",
        "portfolio_package",
    }
    return 1.0 if (sha_ok and ci_or_caps and git_or_workspace) else 0.0


def make_flagship_receipt(rec: dict[str, Any]) -> dict[str, Any]:
    return {
        "repo_slug": rec["repo_slug"],
        "git_head_sha": rec.get("git_head_sha"),
        "artifact_path": rec["artifact_path"],
        "artifact_sha256": rec["artifact_sha256"],
        "ci_workflow_count": int(rec["ci_workflow_count"]),
    }


def compute_flagship_score(
    dossier_rows: list[dict[str, Any]],
    package_count: int,
    pkg_denom: float,
    repo_slugs: list[str],
    telemetry_by_slug: dict[str, dict[str, Any]],
) -> float:
    if not dossier_rows:
        return 0.0
    hook_ok = sum(
        1
        for d in dossier_rows
        if d["questions"]["q7_flagship_fit"]["integration_mode"]
        in {"upstream_gate", "complement", "downstream_audit"}
        and bool(d["questions"]["q7_flagship_fit"]["concrete_hook"].strip())
    )
    hook_cov = hook_ok / len(dossier_rows)
    pkg_norm = min(1.0, package_count / pkg_denom)
    q7_pkg_score = 0.60 * hook_cov + 0.40 * pkg_norm
    if repo_slugs:
        receipt_mean = sum(repo_receipt_ok(telemetry_by_slug.get(slug)) for slug in repo_slugs) / len(repo_slugs)
    else:
        receipt_mean = 0.0
    return round((0.40 * q7_pkg_score + 0.60 * receipt_mean) * 100.0, 2)


def compute_composite(sub_scores: dict[str, float]) -> float:
    val = sum(WEIGHTS[k] * sub_scores[k] for k in WEIGHTS)
    return round(val, 2)


def build_synthesis() -> dict[str, Any]:
    manifest = load_json(DATA_DIR / "cohort_manifest.json")
    crosswalk = load_json(DATA_DIR / "crosswalk.json")
    dossiers_doc = load_json(DATA_DIR / "dossiers.json")
    patents_doc = load_json(DATA_DIR / "patents.json")
    literature_doc = load_json(DATA_DIR / "literature.json")
    telemetry_doc = load_json(DATA_DIR / "flagship_telemetry.json")

    telemetry_by_slug: dict[str, dict[str, Any]] = {
        r["repo_slug"]: r for r in telemetry_doc["flagship_repos"]
    }

    domains = crosswalk["domains"]
    domains_by_id = {d["domain_id"]: d for d in domains}
    dossiers_by_id = {d["entity_id"]: d for d in dossiers_doc["dossiers"]}
    patents_by_id = {p["entry_id"]: p for p in patents_doc["entries"]}
    papers_by_id = {p["paper_id"]: p for p in literature_doc["papers"]}

    all_entities = (
        manifest["wave1_entities"]
        + manifest.get("wave2_entities", [])
        + manifest.get("wave3_entities", [])
        + manifest.get("wave4_entities", [])
        + manifest.get("wave5_entities", [])
    )
    entities_by_id = {e["entity_id"]: e for e in all_entities}

    # Verify pocket specs trace cleanly to corpus
    clusters_by_id: dict[str, dict[str, Any]] = {}
    gaps_by_id: dict[str, dict[str, Any]] = {}
    for d in domains:
        for rc in d["under_explored_role_clusters"]:
            clusters_by_id[rc["cluster_id"]] = rc
        for sg in d["skill_demand_gaps"]:
            gaps_by_id[sg["gap_id"]] = sg

    opp_count_by_domain: dict[str, int] = {d["domain_id"]: 0 for d in domains}
    for spec in POCKET_SPECS:
        opp_count_by_domain[spec.domain_id] += 1
        for cid in spec.cluster_ids:
            if cid not in clusters_by_id:
                raise ValueError(f"{spec.opportunity_id}: unknown cluster_id {cid}")
        for gid in spec.gap_ids:
            if gid not in gaps_by_id:
                raise ValueError(f"{spec.opportunity_id}: unknown gap_id {gid}")
        for eid in spec.entity_ids:
            if eid not in entities_by_id or eid not in dossiers_by_id:
                raise ValueError(f"{spec.opportunity_id}: unknown entity_id {eid}")
        for pid in spec.patent_entry_ids:
            if pid not in patents_by_id:
                raise ValueError(f"{spec.opportunity_id}: unknown patent_entry_id {pid}")
        for lid in spec.paper_ids:
            if lid not in papers_by_id:
                raise ValueError(f"{spec.opportunity_id}: unknown paper_id {lid}")

    # Domain-level scores
    max_dom_postings = max(d["primary_postings_count"] for d in domains)
    max_dom_companies = max(d["unique_companies_count"] for d in domains)

    domain_scores: list[dict[str, Any]] = []
    for d in domains:
        did = d["domain_id"]
        dom_patents = [p for p in patents_doc["entries"] if p["domain_id"] == did]
        dom_papers = [p for p in literature_doc["papers"] if p["domain_id"] == did]
        dom_dossiers = [x for x in dossiers_doc["dossiers"] if x["domain_id"] == did]
        dom_packages = {pk for sg in d["skill_demand_gaps"] for pk in sg["linked_packages"]}

        flagship_repos: list[str] = []
        for x in dom_dossiers:
            repo = x["questions"]["q7_flagship_fit"]["flagship_repo"]
            if repo not in flagship_repos:
                flagship_repos.append(repo)

        neg_cnt = sum(1 for p in dom_patents if p["status"] == "negative_evidence")
        nar_cnt = sum(1 for p in dom_patents if p.get("moat_strength") == "narrow")
        ver_cnt = sum(1 for p in dom_patents if p["status"] == "verified_filing")
        open_bots = sum(len(p["unsolved_bottlenecks"]) for p in dom_papers)

        sub_scores = {
            "hiring_demand_score": compute_hiring_score(
                d["primary_postings_count"],
                d["unique_companies_count"],
                max_dom_postings,
                max_dom_companies,
            ),
            "patent_white_space_score": compute_patent_score(dom_patents),
            "literature_bottleneck_score": compute_literature_score(dom_papers),
            "flagship_readiness_score": compute_flagship_score(
                dom_dossiers,
                len(dom_packages),
                pkg_denom=6.0,
                repo_slugs=flagship_repos,
                telemetry_by_slug=telemetry_by_slug,
            ),
        }
        flagship_receipts = [
            make_flagship_receipt(telemetry_by_slug[slug]) for slug in flagship_repos
        ]
        domain_scores.append(
            {
                "domain_id": did,
                "wave": d["wave"],
                "domain_name": d["name"],
                "domain_plain_name": d["plain_name"],
                "primary_postings_count": d["primary_postings_count"],
                "unique_companies_count": d["unique_companies_count"],
                "verified_patents_count": ver_cnt,
                "negative_evidence_count": neg_cnt,
                "narrow_moat_count": nar_cnt,
                "papers_count": len(dom_papers),
                "open_bottlenecks_count": open_bots,
                "flagship_repos": flagship_repos,
                "flagship_receipts": flagship_receipts,
                "sub_scores": sub_scores,
                "composite_score": compute_composite(sub_scores),
                "opportunity_count": opp_count_by_domain[did],
            }
        )

    # Opportunity-level scores (scoped to matched cluster/patent/paper/entity inputs)
    opp_cluster_totals: dict[str, tuple[int, int]] = {}
    for spec in POCKET_SPECS:
        posts = sum(clusters_by_id[cid]["posting_count"] for cid in spec.cluster_ids)
        comps = sum(clusters_by_id[cid]["company_count"] for cid in spec.cluster_ids)
        opp_cluster_totals[spec.opportunity_id] = (posts, comps)

    max_opp_postings = max(v[0] for v in opp_cluster_totals.values())
    max_opp_companies = max(v[1] for v in opp_cluster_totals.values())

    raw_opps: list[dict[str, Any]] = []
    for spec in POCKET_SPECS:
        dom = domains_by_id[spec.domain_id]
        posts, comps = opp_cluster_totals[spec.opportunity_id]
        opp_patents = [patents_by_id[pid] for pid in spec.patent_entry_ids]
        opp_papers = [papers_by_id[lid] for lid in spec.paper_ids]
        opp_dossiers = [dossiers_by_id[eid] for eid in spec.entity_ids]
        opp_packages = {pk for gid in spec.gap_ids for pk in gaps_by_id[gid]["linked_packages"]}

        # Build traceable concrete_hook from matched entity dossier hooks targeting flagship_repo
        matching_hooks = [
            d["questions"]["q7_flagship_fit"]["concrete_hook"]
            for d in opp_dossiers
            if d["questions"]["q7_flagship_fit"]["flagship_repo"] == spec.flagship_repo
        ]
        if not matching_hooks:
            matching_hooks = [
                d["questions"]["q7_flagship_fit"]["concrete_hook"]
                for d in dossiers_doc["dossiers"]
                if d["domain_id"] == spec.domain_id
                and d["questions"]["q7_flagship_fit"]["flagship_repo"] == spec.flagship_repo
            ]
        concrete_hook = matching_hooks[0]

        sub_scores = {
            "hiring_demand_score": compute_hiring_score(
                posts, comps, max_opp_postings, max_opp_companies
            ),
            "patent_white_space_score": compute_patent_score(opp_patents),
            "literature_bottleneck_score": compute_literature_score(opp_papers),
            "flagship_readiness_score": compute_flagship_score(
                opp_dossiers,
                len(opp_packages),
                pkg_denom=3.0,
                repo_slugs=[spec.flagship_repo],
                telemetry_by_slug=telemetry_by_slug,
            ),
        }
        raw_opps.append(
            {
                "opportunity_id": spec.opportunity_id,
                "rank": 0,  # populated after deterministic sort
                "domain_id": spec.domain_id,
                "wave": dom["wave"],
                "title_plain": spec.title_plain,
                "title_technical": spec.title_technical,
                "composite_score": compute_composite(sub_scores),
                "sub_scores": sub_scores,
                "evidence_tag": spec.evidence_tag,
                "cluster_ids": list(spec.cluster_ids),
                "entity_ids": list(spec.entity_ids),
                "patent_entry_ids": list(spec.patent_entry_ids),
                "paper_ids": list(spec.paper_ids),
                "flagship_repo": spec.flagship_repo,
                "flagship_receipt": make_flagship_receipt(telemetry_by_slug[spec.flagship_repo]),
                "concrete_hook": concrete_hook,
                "gap_summary_plain": spec.gap_summary_plain,
                "gap_summary_technical": spec.gap_summary_technical,
                "what_this_does_not_show": spec.what_this_does_not_show,
            }
        )

    raw_opps.sort(key=lambda item: (-item["composite_score"], item["domain_id"], item["opportunity_id"]))
    for idx, item in enumerate(raw_opps, start=1):
        item["rank"] = idx

    return {
        "schema_version": "1.0.0",
        "generated_at": datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "wave": "wave-5",
        "rubric": {
            "weights": WEIGHTS,
            "methodology_plain": (
                "Each area and gap gets a score up to one hundred from four public signals. "
                "Hiring demand counts thirty percent, open patent space thirty percent, and research gaps twenty-five percent. "
                "Software readiness counts fifteen percent using local code checks, folder files, and linked tool hooks."
            ),
            "methodology_technical": (
                "Composite White-Space Score = 0.30*hiring_demand_score (log-normalized postings and company density from crosswalk.json) "
                "+ 0.30*patent_white_space_score (weighted negative_evidence=1.00, narrow=0.85, moderate=0.45, strong=0.15 across linked patents.json entries) "
                "+ 0.25*literature_bottleneck_score (0.70 commercialization-status gap weight + 0.30 unsolved_bottlenecks density from literature.json) "
                "+ 0.15*flagship_readiness_score (0.40*(0.60*hook_cov + 0.40*pkg_norm) + 0.60*mean(repo_receipt_ok) backed by flagship_telemetry.json)."
            ),
        },
        "domain_scores": domain_scores,
        "opportunities": raw_opps,
        "what_this_does_not_show": (
            "Rankings reflect public job postings, cached patent searches, and selected research papers only. "
            "Scores do not show private revenue, confidential patent filings, or internal startup execution speed."
        ),
    }


def main() -> int:
    synthesis = build_synthesis()
    OUTPUT_PATH.write_text(json.dumps(synthesis, indent=2) + "\n", encoding="utf-8")
    print(
        f"Wrote {OUTPUT_PATH} | domains={len(synthesis['domain_scores'])} "
        f"| opportunities={len(synthesis['opportunities'])} "
        f"| top={synthesis['opportunities'][0]['opportunity_id']} ({synthesis['opportunities'][0]['composite_score']})"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
