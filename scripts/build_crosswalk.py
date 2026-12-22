from __future__ import annotations

import argparse
import hashlib
import json
import re
import sqlite3
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

ROOT_DIR = Path(__file__).resolve().parent.parent
DEFAULT_DB_PATH = Path(
    r"C:\Users\mehta\.gemini\antigravity\scratch\ai-engineering-portfolio\data\canonical\expansion.sqlite"
)
DEFAULT_SL_ROOT = Path(r"C:\Users\mehta\.gemini\antigravity\scratch\startups-landscape")
DEFAULT_PORTFOLIO_PKGS = Path(
    r"C:\Users\mehta\.gemini\antigravity\scratch\ai-engineering-portfolio\packages"
)
DEFAULT_MANIFEST_PATH = ROOT_DIR / "data" / "cohort_manifest.json"
DEFAULT_OUTPUT_PATH = ROOT_DIR / "data" / "crosswalk.json"
DEFAULT_DOMAINS_OUTPUT_PATH = ROOT_DIR / "data" / "domains.json"
SCHEMAS_DIR = ROOT_DIR / "schemas"

EXPECTED_SQLITE_SHA256 = "8A7F48965217673224AEAE78CCDD8FCE76746F4A915D877748116C3655BC095B"

BANNED_CLICHES: tuple[str, ...] = (
    "game-changer",
    "game changer",
    "game-changing",
    "revolutionary",
    "unleash the power",
    "unlock the power",
    "supercharge",
    "supercharge your",
    "seamless",
    "seamlessly",
    "seamless synergy",
    "cutting-edge",
    "world-class",
    "paradigm shift",
    "leverage synergies",
    "breakthrough",
    "unprecedented",
    "best-in-class",
    "state-of-the-art",
    "next-generation",
    "effortless",
    "turbocharge",
    "mission-critical",
    "enterprise-grade",
    "military-grade",
    "bank-grade",
)

DOMAIN_CONFIG: list[dict[str, Any]] = [
    {
        "domain_id": "D1",
        "wave": "wave-1",
        "name": "AI Security & Firewalls",
        "plain_name": "Safety Door & Guardrails",
        "flagship_products": ["TrustPlane Firewall"],
        "flagship_repos": ["trustplane-firewall"],
        "disjoint_split_rule_plain": "Includes security and guardrail jobs after moving finance risk, frontier model checks, and policy ops to newer areas.",
        "disjoint_split_rule_technical": "Primary theme T06 excluding D12 fintech-risk companies, D18 frontier/interpretability regex matches, and D20 governance/trust-ops titles.",
        "primary_theme_ids": ["T06"],
        "secondary_theme_ids": ["T03", "T14"],
        "startups_landscape_themes": ["cybersecurity-safety", "privacy-preserving-computation"],
        "problem_type_briefs": [
            "software-and-ai-security",
            "data-that-cannot-move",
            "provable-compliance-outcomes",
        ],
        "skill_gaps": [
            {
                "gap_id": "gap-d1-01",
                "skill_plain": "Finding hidden text tricks and prompt attacks",
                "skill_technical": "Obfuscation-aware prompt-injection decoding (NFKC, bidi/zero-width, Base64/homoglyph)",
                "demand_signals": "T06 postings repeatedly ask for jailbreak analysis, bypass testing, and pre-release adversarial evaluations.",
                "supply_bottleneck": "Few security engineers combine Unicode/encoding parsers with live LLM red-teaming experience.",
                "linked_packages": ["prompt-inject-shield", "redteam-harness"],
                "span_keywords": ["jailbreak", "prompt", "bypass", "adversarial", "red team"],
            },
            {
                "gap_id": "gap-d1-02",
                "skill_plain": "Checking what tools and data an agent may touch",
                "skill_technical": "Per-tool MCP capability tokens, PII redaction vaults, and runtime policy enforcement",
                "demand_signals": "Companies hiring for AI runtime governance ask for fine-grained agent identity and argument checks.",
                "supply_bottleneck": "Traditional IAM teams lack deterministic tool-argument policy filters and reversible PII tokenizers.",
                "linked_packages": ["pii-redaction-gate", "mcp-perm-proxy", "policy-as-tests"],
                "span_keywords": ["policy enforcement", "governance", "identity", "access control", "pii", "privacy"],
            },
            {
                "gap_id": "gap-d1-03",
                "skill_plain": "Tamper-proof audit trails and model checks",
                "skill_technical": "Cryptographic SHA-256 audit chaining, model-card checks, and incident runbook automation",
                "demand_signals": "Regulated buyers expect verifiable release gates and immutable logs across model updates.",
                "supply_bottleneck": "Compliance analysts and backend systems engineers rarely share common audit-schema tooling.",
                "linked_packages": ["model-card-auditor", "incident-runbook-gen"],
                "span_keywords": ["audit", "compliance", "observability", "safeguard", "incident"],
            },
        ],
    },
    {
        "domain_id": "D2",
        "wave": "wave-1",
        "name": "Grounded RAG & Knowledge",
        "plain_name": "Source-Checked Answers",
        "flagship_products": ["VeriCite RAG"],
        "flagship_repos": ["vericite-rag"],
        "disjoint_split_rule_plain": "Includes search and answer-checking jobs after moving legal review and customer-facing ops roles to dedicated areas.",
        "disjoint_split_rule_technical": "Primary theme T02 excluding D13 legal-tech companies and D20 solutions/GTM/governance titles.",
        "primary_theme_ids": ["T02"],
        "secondary_theme_ids": ["T15", "T01"],
        "startups_landscape_themes": ["data-knowledge-infrastructure"],
        "problem_type_briefs": [
            "data-and-ai-plumbing",
            "expert-time-and-throughput",
        ],
        "skill_gaps": [
            {
                "gap_id": "gap-d2-01",
                "skill_plain": "Combining word search and meaning search accurately",
                "skill_technical": "Hybrid BM25 + dense retrieval with Reciprocal Rank Fusion and filtered-ANN recall",
                "demand_signals": "T02 search roles emphasize metadata-aware hybrid search, query planning, and ranking quality.",
                "supply_bottleneck": "Most app teams wire default embeddings without evaluating filtered recall or lexical-dense fusion.",
                "linked_packages": ["hybrid-rag-eval", "context-budgeter"],
                "span_keywords": ["hybrid search", "retrieval", "ranking", "query", "vector", "search"],
            },
            {
                "gap_id": "gap-d2-02",
                "skill_plain": "Tying every answer sentence back to an exact quote",
                "skill_technical": "Heading-aware chunk provenance, exact sub-span citation verification, and abstention gates",
                "demand_signals": "Enterprise knowledge roles highlight provenance, knowledge graphs, and grounded agent context.",
                "supply_bottleneck": "Standard RAG pipelines discard character offsets during chunking, preventing automated span verification.",
                "linked_packages": ["chunk-provenance", "citation-verifier"],
                "span_keywords": ["provenance", "knowledge", "context", "grounding", "unstructured"],
            },
            {
                "gap_id": "gap-d2-03",
                "skill_plain": "Keeping document permissions and data updates fresh",
                "skill_technical": "ACL-aware retrieval lineage, crawl freshness pipelines, and drift detection",
                "demand_signals": "Database and data-platform listings stress freshness, web crawling, and permission-safe indexing.",
                "supply_bottleneck": "Maintaining row-level permissions across sync pipelines remains harder than tuning prompt templates.",
                "linked_packages": ["lineage-guard"],
                "span_keywords": ["freshness", "crawl", "pipeline", "database", "lineage", "scale"],
            },
        ],
    },
    {
        "domain_id": "D3",
        "wave": "wave-1",
        "name": "Inference & Serving",
        "plain_name": "Speed & Reliability Router",
        "flagship_products": ["InferLens Bench"],
        "flagship_repos": ["inferlens-bench"],
        "disjoint_split_rule_plain": "Includes model serving and speed routing jobs after moving chip kernel and compiler work into the kernel area.",
        "disjoint_split_rule_technical": "Primary theme T04 excluding D19 kernel, compiler, and collective-comms matches.",
        "primary_theme_ids": ["T04"],
        "secondary_theme_ids": ["T05", "T08", "T12"],
        "startups_landscape_themes": ["ai-hardware", "semiconductors-packaging", "speech-voice"],
        "problem_type_briefs": [
            "ai-compute-cost-power",
            "chip-design-and-fab-access",
        ],
        "skill_gaps": [
            {
                "gap_id": "gap-d3-01",
                "skill_plain": "Routing traffic around slow or failing model servers",
                "skill_technical": "EWMA latency-aware routing, 3-state circuit breakers, and SSE TTFT/ITL profiling",
                "demand_signals": "Inference runtime postings prioritize fast container restore, batching, and zero-drop failover.",
                "supply_bottleneck": "Distributed systems engineers who understand LLM KV-cache memory math are heavily outnumbered by app developers.",
                "linked_packages": ["routing-fallback-sim", "batch-slo-sim", "kv-cache-planner"],
                "span_keywords": ["inference", "runtime", "throughput", "latency", "serving", "container"],
            },
            {
                "gap_id": "gap-d3-02",
                "skill_plain": "Matching model size and math precision to chip limits",
                "skill_technical": "GPU roofline planning, FP8/INT4 quantization tradeoffs, and custom kernel/compiler tuning",
                "demand_signals": "T08 hardware companies post heavily for compiler, kernel, and silicon validation talent.",
                "supply_bottleneck": "Compiler and RTL engineers rarely cross over with ML quantization and serving cost modeling.",
                "linked_packages": ["quant-tradeoff-lab", "serving-cost-model", "accel-roofline-calc", "edge-thermal-budget"],
                "span_keywords": ["kernel", "compiler", "silicon", "gpu", "memory", "hardware"],
            },
            {
                "gap_id": "gap-d3-03",
                "skill_plain": "Keeping live voice responses natural under tight speed budgets",
                "skill_technical": "Sub-300ms streaming ASR/TTS turn-latency engineering and edge telemetry budgets",
                "demand_signals": "Voice AI teams in T12 require end-to-end streaming inference reliability with minimal turn gaps.",
                "supply_bottleneck": "Audio DSP and real-time WebRTC runtime experience rarely overlaps with LLM serving optimization.",
                "linked_packages": ["voice-turn-latency"],
                "span_keywords": ["voice", "speech", "audio", "real-time", "streaming", "reliability"],
            },
        ],
    },
    {
        "domain_id": "D4",
        "wave": "wave-1",
        "name": "Post-Training & Alignment",
        "plain_name": "Training Data Hygiene & Tuning",
        "flagship_products": ["DataForge Align"],
        "flagship_repos": ["dataforge-align"],
        "disjoint_split_rule_plain": "Includes model tuning, evaluation, and training data jobs after moving pre-training and policy ops into Wave 4 areas.",
        "disjoint_split_rule_technical": "Primary themes T05 and T01 excluding D18 pre-training/interpretability matches and D20 product/GTM/governance titles.",
        "primary_theme_ids": ["T05", "T01"],
        "secondary_theme_ids": ["T09", "T02"],
        "startups_landscape_themes": ["data-knowledge-infrastructure", "scientific-ai"],
        "problem_type_briefs": [
            "data-and-ai-plumbing",
            "slow-discovery-cycles",
        ],
        "skill_gaps": [
            {
                "gap_id": "gap-d4-01",
                "skill_plain": "Cleaning duplicate or leaked test answers out of training sets",
                "skill_technical": "MinHash/LSH near-dedup, 8/13-gram holdout contamination audits, and synthetic data filtering",
                "demand_signals": "Post-training listings highlight data mixtures, ablation discipline, and benchmark contamination prevention.",
                "supply_bottleneck": "Model trainers often rely on ad-hoc scripts instead of reproducible contamination and dedup gates.",
                "linked_packages": ["leakage-detector", "synth-data-filter", "ablation-ledger"],
                "span_keywords": ["data", "mixture", "post-training", "contamination", "quality", "curation"],
            },
            {
                "gap_id": "gap-d4-02",
                "skill_plain": "Catching biased training pairs before tuning models",
                "skill_technical": "Preference-pair length-bias/label-flip auditing and calibrated DPO/RLHF sweeps",
                "demand_signals": "T05 roles emphasize preference optimization, reward modeling, and diagnostic alignment evals.",
                "supply_bottleneck": "Tiny T05 company count (17 firms) concentrates RLHF and preference-audit expertise in a narrow talent pool.",
                "linked_packages": ["pref-pair-auditor", "dpo-rlhf-sim"],
                "span_keywords": ["preference", "rlhf", "alignment", "reward", "training", "reasoning"],
            },
            {
                "gap_id": "gap-d4-03",
                "skill_plain": "Tracking live model drift and checking AI graders against humans",
                "skill_technical": "OpenTelemetry/OpenInference trace replay, LLM-judge calibration, and automated release gates",
                "demand_signals": "T01 observability roles focus on trace exploration, regression workflows, and calibrated eval harnesses.",
                "supply_bottleneck": "Teams deploy LLM judges without measuring correlation against domain-expert human rubrics.",
                "linked_packages": ["eval-gate", "llm-judge-calib", "trace-replay-diff", "drift-sentinel", "redteam-harness"],
                "span_keywords": ["opentelemetry", "observability", "eval", "tracing", "monitoring", "regression"],
            },
        ],
    },
    {
        "domain_id": "D5",
        "wave": "wave-1",
        "name": "Clinical & Regulated AI",
        "plain_name": "Medical Safety & Human Sign-Off",
        "flagship_products": ["Clinical Audit Workbench"],
        "flagship_repos": ["clinical-audit-workbench"],
        "disjoint_split_rule_plain": "Includes clinical care and hospital compliance jobs while wet-lab drug discovery moved to the new biotech area.",
        "disjoint_split_rule_technical": "Primary theme T10 (with T09 scientific/biomedical AI broken out cleanly to D17).",
        "primary_theme_ids": ["T10"],
        "secondary_theme_ids": ["T06", "T12", "T09"],
        "startups_landscape_themes": ["biotech-medical", "medical-devices-diagnostics"],
        "problem_type_briefs": [
            "late-diagnosis-care-gaps",
            "provable-compliance-outcomes",
            "expert-time-and-throughput",
        ],
        "skill_gaps": [
            {
                "gap_id": "gap-d5-01",
                "skill_plain": "Stripping patient identifiers and enforcing doctor sign-off",
                "skill_technical": "HIPAA Safe Harbor PHI de-identification, risk-stratified clinical abstention, and HITL sign-off queues",
                "demand_signals": "T10 clinical AI roles require EHR workflow integration, clinical safety review, and escalation controls.",
                "supply_bottleneck": "Software engineers rarely understand clinical governance, while clinicians lack ML calibration tooling.",
                "linked_packages": ["clinical-hitl-gate", "triage-abstention-lab", "consent-lineage-kit"],
                "span_keywords": ["clinical", "ehr", "patient", "governance", "safety", "healthcare"],
            },
            {
                "gap_id": "gap-d5-02",
                "skill_plain": "Building locked audit packets for medical regulators",
                "skill_technical": "21 CFR Part 11 e-signatures, immutable Merkle-root audit vaults, and SaMD QMS evidence packs",
                "demand_signals": "Regulated healthcare postings seek SaMD design controls, data governance, and auditability.",
                "supply_bottleneck": "Traditional quality-management teams rely on manual binders rather than deterministic code-backed evidence vaults.",
                "linked_packages": ["safety-case-builder", "regulated-audit-pack"],
                "span_keywords": ["regulatory", "audit", "compliance", "qms", "validation", "medical"],
            },
            {
                "gap_id": "gap-d5-03",
                "skill_plain": "Connecting biology models directly to lab experiments",
                "skill_technical": "Closed-loop wet-lab assay validation and translational computational biology pipelines",
                "demand_signals": "T09 scientific AI postings stress bridging computational model development with experimental lab assays.",
                "supply_bottleneck": "Bilingual ML + molecular biology researchers who can validate assay feedback loops remain scarce.",
                "linked_packages": ["bio-assay-loop"],
                "span_keywords": ["experimental", "validation", "biology", "protein", "drug", "assay"],
            },
        ],
    },
    {
        "domain_id": "D6",
        "wave": "wave-1",
        "name": "Multi-Agent Systems",
        "plain_name": "Multi-Step Work & Control Plane",
        "flagship_products": ["AtlasMEP", "Agentic Enterprise Platform", "AI Platform Mesh"],
        "flagship_repos": ["agentic-enterprise-platform", "ai-platform-mesh", "atlas-mep"],
        "disjoint_split_rule_plain": "Includes general agent workflow jobs after moving vertical fields, coding agents, pre-training, and field ops to newer areas.",
        "disjoint_split_rule_technical": "Primary themes T03, T11, and T15 excluding D12-D15 verticals, D16 coding agents, D18 frontier/world models, and D20 FDE/GTM/ops.",
        "primary_theme_ids": ["T03", "T11", "T15"],
        "secondary_theme_ids": ["T01", "T06", "T07", "T13", "T14"],
        "startups_landscape_themes": [
            "ai-agents-developer-infrastructure",
            "robotics-autonomy",
            "industrial-automation",
            "energy-physical-ai",
            "defense-autonomy",
            "construction-built-environment",
        ],
        "problem_type_briefs": [
            "expert-time-and-throughput",
            "physical-labour-shortage",
            "seeing-physical-assets",
            "defence-capacity-contested",
            "grid-capacity-flexibility",
        ],
        "skill_gaps": [
            {
                "gap_id": "gap-d6-01",
                "skill_plain": "Keeping multi-step software agents inside clear permission bounds",
                "skill_technical": "Bounded agent policy boxes, idempotent tool execution, and multi-hop W3C trace replay",
                "demand_signals": "T03/T11/T15 listings heavily recruit forward-deployed and agent-platform engineers for production reliability.",
                "supply_bottleneck": "Teams prototype free-form loops without idempotency keys, maker-checker gates, or spend caps.",
                "linked_packages": [
                    "agent-policy-box",
                    "tool-contract-lint",
                    "idempotent-runner",
                    "trajectory-scorer",
                    "workflow-roi-calc",
                    "adoption-rework-sim",
                    "ai-prd-scorer",
                    "rollout-gatekeeper",
                    "tco-build-vs-buy",
                    "ats-skill-mapper",
                    "portfolio-proof-cli",
                ],
                "span_keywords": ["agent", "workflow", "sandboxing", "guardrail", "forward deployed", "production"],
            },
            {
                "gap_id": "gap-d6-02",
                "skill_plain": "Proving physical robots stay safe when moved from simulation to real sites",
                "skill_technical": "Sim-to-real safety envelopes, whole-body control verification, and sensor-fault abort telemetry",
                "demand_signals": "T07 leads Wave-2 overflow (393 postings) with strong demand for simulation, controls, and functional safety.",
                "supply_bottleneck": "Bridging physics simulators with certified field-safety limits requires rare robotics systems talent.",
                "linked_packages": ["sim2real-envelope", "sensor-fault-abort", "fleet-telemetry-pack"],
                "span_keywords": ["simulation", "robotics", "control", "safety", "actuation", "telemetry"],
            },
            {
                "gap_id": "gap-d6-03",
                "skill_plain": "Checking complex building, power grid, and defense plans before action",
                "skill_technical": "Deterministic constraint solvers, grid forecast dispatch, and contested autonomy assurance",
                "demand_signals": "T13 energy (152 postings) and T14 defense (32 postings) demand verifiable domain modeling before dispatch.",
                "supply_bottleneck": "Domain simulation tools are siloed per vertical instead of sharing deterministic multi-agent verification gates.",
                "linked_packages": ["grid-forecast-dispatch"],
                "span_keywords": ["energy", "grid", "battery", "defense", "modeling", "control"],
            },
        ],
    },
    {
        "domain_id": "D7",
        "wave": "wave-2",
        "name": "Robotics, Humanoids & Sim-to-Real",
        "plain_name": "Physical Robots & Safety Limits",
        "flagship_products": ["Sim2Real Envelope", "Gauntlet Sim2Real", "AtlasMEP"],
        "flagship_repos": ["sim2real-envelope", "gauntlet-sim2real", "atlas-mep"],
        "disjoint_split_rule_plain": "Includes robotics and physical control jobs while spatial world-model roles moved to the frontier area.",
        "disjoint_split_rule_technical": "Primary theme T07 excluding World Labs spatial world-model postings assigned to D18.",
        "primary_theme_ids": ["T07"],
        "secondary_theme_ids": ["T13"],
        "startups_landscape_themes": ["robotics-autonomy"],
        "problem_type_briefs": [
            "physical-labour-shortage",
            "seeing-physical-assets",
        ],
        "skill_gaps": [
            {
                "gap_id": "gap-d7-01",
                "skill_plain": "Testing robot movement inside physics simulators before real factory floors",
                "skill_technical": "Contact-rich MuJoCo/Isaac physics simulation, domain randomization, and sim-to-real transfer verification",
                "demand_signals": "T07 robotics listings repeatedly ask for simulation platform engineers to remove real-hardware training bottlenecks.",
                "supply_bottleneck": "Few engineers combine contact-physics simulation fidelity with automated safety-envelope verification.",
                "linked_packages": ["sim2real-envelope"],
                "span_keywords": ["simulation", "sim-to-real", "physics", "virtual environment", "mujoco"],
            },
            {
                "gap_id": "gap-d7-02",
                "skill_plain": "Enforcing balance and force limits on whole-body robot controllers",
                "skill_technical": "Whole-body RL control policies bounded by actuator torque, contact-force, and joint-velocity safety envelopes",
                "demand_signals": "Humanoid builders hire heavily for whole-body reinforcement learning and visuomotor manipulation control.",
                "supply_bottleneck": "Learning-based control researchers rarely pair neural policies with deterministic actuator safety bounds.",
                "linked_packages": ["sim2real-envelope", "sensor-fault-abort"],
                "span_keywords": ["whole body", "reinforcement learning", "control", "locomotion", "visuomotor"],
            },
            {
                "gap_id": "gap-d7-03",
                "skill_plain": "Catching failing robot sensors and logging field fleet stops",
                "skill_technical": "Sensor-fault abort triggers, functional safety telemetry, and fleet calibration diagnostics",
                "demand_signals": "Commercial humanoid and autonomy deployments prioritize functional safety certification and diagnostics tooling.",
                "supply_bottleneck": "Hardware bring-up teams and fleet operations rarely share standardized abort and telemetry replay schemas.",
                "linked_packages": ["sensor-fault-abort", "fleet-telemetry-pack"],
                "span_keywords": ["safety", "diagnostics", "calibration", "deployment", "telemetry"],
            },
        ],
    },
    {
        "domain_id": "D8",
        "wave": "wave-2",
        "name": "AI Hardware, Custom Silicon & Optical Fabrics",
        "plain_name": "Custom Chips & Light Links",
        "flagship_products": ["AI Hardware Analysis", "Accel Roofline Calc", "Edge Thermal Budget"],
        "flagship_repos": ["ai-hardware-analysis"],
        "disjoint_split_rule_plain": "Includes custom chip design, optics, and silicon test jobs after moving kernel and compiler work to its own area.",
        "disjoint_split_rule_technical": "Primary theme T08 excluding D19 kernel, compiler, and collective-comms matches.",
        "primary_theme_ids": ["T08"],
        "secondary_theme_ids": ["T04"],
        "startups_landscape_themes": ["ai-hardware", "semiconductors-packaging"],
        "problem_type_briefs": [
            "ai-compute-cost-power",
            "chip-design-and-fab-access",
        ],
        "skill_gaps": [
            {
                "gap_id": "gap-d8-01",
                "skill_plain": "Mapping neural models cleanly onto custom chip memory and compute",
                "skill_technical": "MLIR/Triton accelerator compilers, custom kernel authoring, and roofline memory-bandwidth planning",
                "demand_signals": "T08 accelerator companies post heavily for compiler architects and low-level kernel optimization engineers.",
                "supply_bottleneck": "Compiler engineers who understand both transformer memory layouts and custom chip SRAM hierarchies remain scarce.",
                "linked_packages": ["accel-roofline-calc", "quant-tradeoff-lab", "serving-cost-model"],
                "span_keywords": ["compiler", "kernel", "throughput", "memory", "runtime"],
            },
            {
                "gap_id": "gap-d8-02",
                "skill_plain": "Checking new AI chips in the lab after manufacturing",
                "skill_technical": "Post-silicon bring-up, RTL/DFT verification coverage, and automated wafer-to-system lab characterization",
                "demand_signals": "Custom silicon teams show high post-silicon validation demand to bridge engineering tape-outs to volume production.",
                "supply_bottleneck": "Pre-silicon RTL verification rarely shares automated regression harnesses with post-silicon lab bring-up teams.",
                "linked_packages": ["accel-roofline-calc", "kv-cache-planner"],
                "span_keywords": ["post-silicon", "silicon", "validation", "bring up", "bring-up", "hardware"],
            },
            {
                "gap_id": "gap-d8-03",
                "skill_plain": "Managing light-based chip links, heat limits and firmware restarts",
                "skill_technical": "Co-packaged optical I/O validation, rack thermal-power budgets, and warm-restart cluster firmware",
                "demand_signals": "Optical interconnect and chip startups recruit photonics test engineers and cluster reliability specialists.",
                "supply_bottleneck": "Optical hardware testing and thermal-envelope modeling sit siloed from datacenter serving schedulers.",
                "linked_packages": ["edge-thermal-budget", "routing-fallback-sim"],
                "span_keywords": ["photonic", "firmware", "thermal", "power", "cluster", "infrastructure"],
            },
        ],
    },
    {
        "domain_id": "D9",
        "wave": "wave-2",
        "name": "Energy, Grid Dispatch & Industrial Automation",
        "plain_name": "Power Grids & Factory Control",
        "flagship_products": ["Grid Forecast Dispatch", "GridCompute OS", "VoltDispatch"],
        "flagship_repos": ["grid-forecast-dispatch", "gridcompute-os", "voltdispatch"],
        "disjoint_split_rule_plain": "Includes power grid, cooling, and factory jobs after moving farm and earth sensor companies to the agriculture area.",
        "disjoint_split_rule_technical": "Primary theme T13 excluding D15 precision-agriculture and earth-observation companies.",
        "primary_theme_ids": ["T13"],
        "secondary_theme_ids": ["T07"],
        "startups_landscape_themes": [
            "energy-physical-ai",
            "industrial-automation",
            "climate-adaptation-resilience",
            "grid-power-systems",
        ],
        "problem_type_briefs": [
            "grid-capacity-flexibility",
            "clean-industrial-supply",
            "production-without-tooling",
        ],
        "skill_gaps": [
            {
                "gap_id": "gap-d9-01",
                "skill_plain": "Scheduling grid batteries against weather, load and electricity prices",
                "skill_technical": "Grid-scale BESS dispatch optimization, price/load forecasting, and physical constraint verification",
                "demand_signals": "T13 energy firms hire system modelers and battery controls engineers for real-time dispatch software.",
                "supply_bottleneck": "Power-systems engineers rarely combine stochastic load forecasting with deterministic dispatch safety checks.",
                "linked_packages": ["grid-forecast-dispatch", "policy-as-tests"],
                "span_keywords": ["energy storage", "grid", "battery", "forecast", "trading"],
            },
            {
                "gap_id": "gap-d9-02",
                "skill_plain": "Running factory robots and yard trucks safely around workers",
                "skill_technical": "Brownfield workcell perception, embedded safety software, and industrial autonomous fleet validation",
                "demand_signals": "Industrial automation startups seek embedded safety, LiDAR perception, and factory-automation software engineers.",
                "supply_bottleneck": "Industrial plant safety rules and noisy visual conditions break standard off-the-shelf perception pipelines.",
                "linked_packages": ["sensor-fault-abort", "fleet-telemetry-pack", "safety-case-builder"],
                "span_keywords": ["factory automation", "safety", "embedded", "perception", "industrial"],
            },
            {
                "gap_id": "gap-d9-03",
                "skill_plain": "Tracking industrial cooling loads and verifiable carbon metrics",
                "skill_technical": "Liquid-cooling plant telemetry, quantitative climate risk modeling, and auditable emissions lineage",
                "demand_signals": "Data-center cooling and climate platforms hire specialists linking physical plant telemetry to financial and carbon metrics.",
                "supply_bottleneck": "Physical cooling controls and auditable climate accounting lack unified verification ledgers.",
                "linked_packages": ["edge-thermal-budget", "regulated-audit-pack"],
                "span_keywords": ["cooling", "climate", "carbon", "electrical", "modeling"],
            },
        ],
    },
    {
        "domain_id": "D10",
        "wave": "wave-2",
        "name": "Real-Time Voice & Multimodal Turn Control",
        "plain_name": "Live Voice & Turn Timing",
        "flagship_products": ["Auralis Voice OS", "Voice Turn Latency"],
        "flagship_repos": ["auralis-voice-os", "voice-turn-latency"],
        "disjoint_split_rule_plain": "Includes live voice and audio timing jobs after moving foundation model pre-training work to the frontier area.",
        "disjoint_split_rule_technical": "Primary theme T12 excluding D18 pre-training and frontier foundation-model matches.",
        "primary_theme_ids": ["T12"],
        "secondary_theme_ids": ["T04", "T05"],
        "startups_landscape_themes": ["speech-voice"],
        "problem_type_briefs": [
            "expert-time-and-throughput",
            "data-and-ai-plumbing",
            "software-and-ai-security",
        ],
        "skill_gaps": [
            {
                "gap_id": "gap-d10-01",
                "skill_plain": "Managing live voice interruptions and natural conversation turns",
                "skill_technical": "Full-duplex turn-taking, endpointing, barge-in handling, and streaming ASR-LLM-TTS orchestration",
                "demand_signals": "T12 voice-agent companies specifically recruit engineers to handle interruptions, turn-taking, and synthesis quality.",
                "supply_bottleneck": "Conversational audio modeling and low-latency dialogue state machines rarely coexist in one engineering team.",
                "linked_packages": ["voice-turn-latency", "agent-policy-box"],
                "span_keywords": ["voice", "speech", "audio", "turn-taking", "conversational"],
            },
            {
                "gap_id": "gap-d10-02",
                "skill_plain": "Keeping streaming audio servers fast under heavy traffic spikes",
                "skill_technical": "Sub-300ms streaming audio inference, edge-device quantization, and circuit-broken WebRTC serving",
                "demand_signals": "Voice and multimodal startups hire runtime engineers for low-latency serving across Transformers and state-space models.",
                "supply_bottleneck": "Real-time packet streaming constraints punish naive LLM batching strategies that inflate tail latency.",
                "linked_packages": ["voice-turn-latency", "batch-slo-sim", "routing-fallback-sim"],
                "span_keywords": ["low latency", "streaming", "inference", "real-time", "edge"],
            },
            {
                "gap_id": "gap-d10-03",
                "skill_plain": "Testing voice quality, user safety and fake speech detection",
                "skill_technical": "Automated audio evaluation harnesses, post-training voice preference tuning, and synthetic-speech provenance checks",
                "demand_signals": "T12 research postings emphasize rigorous audio benchmarks and post-training evaluation loops.",
                "supply_bottleneck": "Acoustic quality and deepfake provenance metrics lack standardized automated release gates.",
                "linked_packages": ["eval-gate", "drift-sentinel", "trace-replay-diff"],
                "span_keywords": ["eval", "evaluation", "post-training", "benchmark", "multimodal"],
            },
        ],
    },
    {
        "domain_id": "D11",
        "wave": "wave-2",
        "name": "Aerospace, Contested Autonomy & Mission Assurance",
        "plain_name": "Defense Autonomy & Flight Checks",
        "flagship_products": ["SilentGrid C2", "Agentic Enterprise Platform", "AI Platform Mesh"],
        "flagship_repos": ["silentgrid-c2", "agentic-enterprise-platform", "ai-platform-mesh"],
        "disjoint_split_rule_plain": "Includes all aerospace, flight software, and defense autonomy jobs from the defense theme.",
        "disjoint_split_rule_technical": "Exact 1:1 disjoint partition of canonical theme T14 (aerospace-defense-autonomy).",
        "primary_theme_ids": ["T14"],
        "secondary_theme_ids": ["T06", "T07"],
        "startups_landscape_themes": ["defense-autonomy"],
        "problem_type_briefs": [
            "defence-capacity-contested",
            "space-access-and-operations",
        ],
        "skill_gaps": [
            {
                "gap_id": "gap-d11-01",
                "skill_plain": "Running flight guidance software safely when radio links fail",
                "skill_technical": "Contested GNC flight software, bounded multi-agent C2 policies, and link-denied autonomy assurance",
                "demand_signals": "T14 postings concentrate on flight software, guidance navigation control, and autonomous mission planning.",
                "supply_bottleneck": "Traditional aerospace GNC teams and modern AI autonomy teams lack shared bounded-policy verification tooling.",
                "linked_packages": ["agent-policy-box", "idempotent-runner"],
                "span_keywords": ["flight", "guidance", "navigation", "tracking", "autonomy"],
            },
            {
                "gap_id": "gap-d11-02",
                "skill_plain": "Proving aircraft hardware and software survive real flight tests",
                "skill_technical": "Design verification testing, environmental qualification, and flight-test safety-case evidence chains",
                "demand_signals": "Defense and delivery drone teams hire test and evaluation leads to convert prototypes into qualified operations.",
                "supply_bottleneck": "Hardware reliability logs, simulation margins, and flight-test safety plans are still stitched together manually.",
                "linked_packages": ["safety-case-builder", "sensor-fault-abort", "incident-runbook-gen"],
                "span_keywords": ["validation", "test", "verification", "flight", "reliability"],
            },
            {
                "gap_id": "gap-d11-03",
                "skill_plain": "Simulating multi-vehicle missions and optical sensors before deployment",
                "skill_technical": "Multi-agent mission-planning simulation, orbital optical payload modeling, and deterministic margin checks",
                "demand_signals": "T14 listings emphasize modeling and simulation environments to quantify tracking performance and system margins.",
                "supply_bottleneck": "Few engineers combine orbital/aerial sensor physics with reproducible multi-agent simulation harnesses.",
                "linked_packages": ["sim2real-envelope", "policy-as-tests"],
                "span_keywords": ["simulation", "mission", "tracking", "optical", "modeling"],
            },
        ],
    },
    {
        "domain_id": "D12",
        "wave": "wave-3",
        "name": "Financial Services, Risk Underwriting & Fraud Audit Trails",
        "plain_name": "Finance Risk & Fraud Audits",
        "flagship_products": ["Semantic Trust Plane", "Agentic Commerce OS", "GPU-SPV Credit", "TrustPlane Firewall"],
        "flagship_repos": ["trustplane-firewall", "dataforge-align", "agentic-commerce-os", "gpuspv-credit", "semantic-trust-plane"],
        "disjoint_split_rule_plain": "Includes banking, credit, and fraud-check companies and finance job titles split out from general security and enterprise themes.",
        "disjoint_split_rule_technical": "T15 and T06 postings matching D12_COMPANIES or T15 finance/underwriting titles (after D17-D19 precedence).",
        "primary_theme_ids": ["T15", "T06"],
        "secondary_theme_ids": ["T02"],
        "startups_landscape_themes": [
            "privacy-preserving-computation",
            "climate-adaptation-resilience",
            "grid-power-systems",
        ],
        "problem_type_briefs": [
            "provable-compliance-outcomes",
            "data-that-cannot-move",
            "grid-capacity-flexibility",
        ],
        "skill_gaps": [
            {
                "gap_id": "gap-d12-01",
                "skill_plain": "Checking credit and insurance models with clear rules",
                "skill_technical": "Explainable underwriting lineage, adverse-action auditability, and model-risk benchmark grading",
                "demand_signals": "Fintech and cyber-insurance listings emphasize underwriting scanning engines, model risk governance, and benchmark graders.",
                "supply_bottleneck": "Credit risk teams and ML evaluation engineers rarely share reproducible adverse-action and stress-test suites.",
                "linked_packages": ["policy-as-tests", "regulated-audit-pack"],
                "span_keywords": ["underwriting", "model risk", "benchmark", "credit", "finance"],
            },
            {
                "gap_id": "gap-d12-02",
                "skill_plain": "Stopping payment fraud while letting valid agents buy",
                "skill_technical": "Ed25519 agent mandate ledgers, transaction fraud guardrails, and bounded action permissions",
                "demand_signals": "Payment networks and agentic commerce teams hire for fraud guardrails, least-privilege scoping, and approval gates.",
                "supply_bottleneck": "Fraud decision rules and signed agentic commerce mandates remain fragmented across payment processors.",
                "linked_packages": ["agent-policy-box", "idempotent-runner"],
                "span_keywords": ["fraud", "guardrails", "transaction", "mandate", "approval"],
            },
            {
                "gap_id": "gap-d12-03",
                "skill_plain": "Protecting private financial data and keeping audit trails",
                "skill_technical": "In-app PII tokenization, synthetic financial test sets, and SEC/FINRA-ready compliance audit logs",
                "demand_signals": "Regulated fintech postings ask for compliance scenario coverage, trust boundaries, and secure AI data access.",
                "supply_bottleneck": "Compliance strategists and privacy-preserving infrastructure engineers lack unified automated audit packaging.",
                "linked_packages": ["pii-redaction-gate", "model-card-auditor"],
                "span_keywords": ["compliance", "security", "trust boundaries", "audit", "evaluation"],
            },
        ],
    },
    {
        "domain_id": "D13",
        "wave": "wave-3",
        "name": "Legal Workflows, E-Discovery & Regulatory Citation Provenance",
        "plain_name": "Legal Contracts & Rule Proof",
        "flagship_products": ["VeriCite RAG", "Semantic Trust Plane", "Si-RMF-2 PAC"],
        "flagship_repos": ["vericite-rag", "semantic-trust-plane", "si-rmf-2-pac"],
        "disjoint_split_rule_plain": "Includes legal contract, litigation, and compliance companies and legal job titles split out from search and enterprise themes.",
        "disjoint_split_rule_technical": "T15 and T02 postings matching D13_COMPANIES or T15 legal/counsel/litigation titles (after D17-D19 precedence).",
        "primary_theme_ids": ["T15", "T02"],
        "secondary_theme_ids": ["T06"],
        "startups_landscape_themes": [
            "privacy-preserving-computation",
            "construction-built-environment",
            "ai-agents-developer-infrastructure",
        ],
        "problem_type_briefs": [
            "provable-compliance-outcomes",
            "data-that-cannot-move",
            "expert-time-and-throughput",
        ],
        "skill_gaps": [
            {
                "gap_id": "gap-d13-01",
                "skill_plain": "Pulling exact rules and risks out of long contracts",
                "skill_technical": "Clause-level contract risk extraction, heading-aware chunking, and legal workflow orchestration",
                "demand_signals": "Legal AI postings ask for engineers who translate messy contract and litigation work into structured pipelines.",
                "supply_bottleneck": "Few engineering teams combine legal document structure parsing with deterministic extraction contracts.",
                "linked_packages": ["chunk-provenance", "citation-verifier"],
                "span_keywords": ["legal", "workflow", "documents", "discovery", "contract"],
            },
            {
                "gap_id": "gap-d13-02",
                "skill_plain": "Checking every legal answer against its source quote",
                "skill_technical": "Sub-span legal citation verification, proprietary grading harnesses, and abstention gates",
                "demand_signals": "Legal AI labs recruit architects to build evaluation frameworks, answer graders, and context-window controls.",
                "supply_bottleneck": "Open legal retrieval benchmarks lag behind firm-specific accuracy and citation-offset requirements.",
                "linked_packages": ["hybrid-rag-eval", "eval-gate"],
                "span_keywords": ["evaluation", "eval", "grading", "benchmarks", "context"],
            },
            {
                "gap_id": "gap-d13-03",
                "skill_plain": "Keeping client data private and proving rule compliance",
                "skill_technical": "Confidential-compute cross-org queries, encrypted compliance evidence, and policy-based serving gateways",
                "demand_signals": "Legal and compliance platforms emphasize trust engineering, secure design, and policy-based infrastructure.",
                "supply_bottleneck": "Encrypted query processing and regulatory control-plane evidence remain isolated from legal search stacks.",
                "linked_packages": ["consent-lineage-kit", "lineage-guard"],
                "span_keywords": ["policy", "secure", "trust", "observability", "compliance"],
            },
        ],
    },
    {
        "domain_id": "D14",
        "wave": "wave-3",
        "name": "Adaptive Education, Creative Tooling & Content Provenance",
        "plain_name": "Learning Tools & Media Proof",
        "flagship_products": ["Auralis Voice OS", "Voice Turn Latency", "VeriCite RAG", "DataForge Align"],
        "flagship_repos": ["auralis-voice-os", "voice-turn-latency", "dataforge-align", "vericite-rag"],
        "disjoint_split_rule_plain": "Includes learning, tutoring, and media tool companies after moving World Labs into the frontier world-model area.",
        "disjoint_split_rule_technical": "T15 and T11 postings matching (D14_COMPANIES - {'World Labs'}) or T15 education titles.",
        "primary_theme_ids": ["T15", "T11"],
        "secondary_theme_ids": ["T12"],
        "startups_landscape_themes": [
            "speech-voice",
            "ai-agents-developer-infrastructure",
        ],
        "problem_type_briefs": [
            "expert-time-and-throughput",
            "software-and-ai-security",
        ],
        "skill_gaps": [
            {
                "gap_id": "gap-d14-01",
                "skill_plain": "Checking tutoring tools against real learning results",
                "skill_technical": "Psychometric item calibration, retrieval evaluation harnesses, and learner outcome regression tests",
                "demand_signals": "Education AI teams recruit researchers and applied engineers to own retrieval evals and learner ROI.",
                "supply_bottleneck": "Adaptive assessment teams lack shared automated harnesses linking retrieval grounding to student mastery.",
                "linked_packages": ["eval-gate", "llm-judge-calib"],
                "span_keywords": ["retrieval", "evaluation", "learners", "experimentation", "metrics"],
            },
            {
                "gap_id": "gap-d14-02",
                "skill_plain": "Keeping voice, video and learning tools fast and clear",
                "skill_technical": "Multilingual ASR/TTS post-training, creative media fine-tuning, and low-latency workflow hardening",
                "demand_signals": "Creative and multilingual learning firms hire engineers for custom ASR/TTS optimization and model fine-tuning.",
                "supply_bottleneck": "Multimodal post-training and production creative editing workflows require rare audio-video systems skill.",
                "linked_packages": ["voice-turn-latency", "workflow-roi-calc"],
                "span_keywords": ["asr", "tts", "fine-tune", "post-train", "multilingual", "workflow"],
            },
            {
                "gap_id": "gap-d14-03",
                "skill_plain": "Checking voice consent, media labels and student safety",
                "skill_technical": "C2PA watermarking, synthetic voice consent registries, and WCAG accessibility compliance gates",
                "demand_signals": "EdTech and accessibility startups stress responsible AI standards across testing, security, and data handling.",
                "supply_bottleneck": "Voice consent verification, watermarking, and accessibility checks remain bolted on after product release.",
                "linked_packages": ["consent-lineage-kit", "policy-as-tests"],
                "span_keywords": ["accessibility", "responsible ai", "security", "standards", "data handling"],
            },
        ],
    },
    {
        "domain_id": "D15",
        "wave": "wave-3",
        "name": "Precision Agriculture, Water Infrastructure & Earth Observation",
        "plain_name": "Farms, Water & Earth Sensors",
        "flagship_products": ["FleetCarbon dMRV", "Sim2Real Envelope", "Gauntlet Sim2Real", "Grid Forecast Dispatch"],
        "flagship_repos": ["gauntlet-sim2real", "fleetcarbon-dmrv", "sim2real-envelope", "grid-forecast-dispatch"],
        "disjoint_split_rule_plain": "Includes farm robotics, weather, and satellite companies split out from energy and enterprise themes.",
        "disjoint_split_rule_technical": "T13 and T15 postings matching D15_COMPANIES (Orchard Robotics, Jua.ai, Planet, Burro, Agtonomy, Jupiter Intelligence).",
        "primary_theme_ids": ["T13", "T15"],
        "secondary_theme_ids": ["T07"],
        "startups_landscape_themes": [
            "water-agtech-foodtech",
            "climate-adaptation-resilience",
        ],
        "problem_type_briefs": [
            "seeing-physical-assets",
            "physical-labour-shortage",
            "grower-economics",
            "provable-compliance-outcomes",
        ],
        "skill_gaps": [
            {
                "gap_id": "gap-d15-01",
                "skill_plain": "Keeping farm robots safe across rough outdoor fields",
                "skill_technical": "Stereo-depth and GNSS crop localization, field-robot perception, and sensor-fault abort telemetry",
                "demand_signals": "Agricultural robotics postings ask for stereo/GNSS sensor fusion, edge vision models, and field validation.",
                "supply_bottleneck": "Outdoor dust, uneven terrain, and variable canopies break indoor perception models without custom safety envelopes.",
                "linked_packages": ["sim2real-envelope", "sensor-fault-abort"],
                "span_keywords": ["perception", "localization", "robotics", "camera", "gnss", "vision"],
            },
            {
                "gap_id": "gap-d15-02",
                "skill_plain": "Turning satellite and weather feeds into clear field forecasts",
                "skill_technical": "Xarray/Polars geospatial pipelines, physics-informed weather simulation, and hazard risk translation",
                "demand_signals": "Earth-observation and weather startups hire for Xarray/Polars geospatial computing and climate hazard modeling.",
                "supply_bottleneck": "Numerical earth modeling and commercial risk translation sit in separate academic and finance silos.",
                "linked_packages": ["grid-forecast-dispatch", "fleet-telemetry-pack"],
                "span_keywords": ["geospatial", "weather", "earth", "climate", "xarray", "data pipelines"],
            },
            {
                "gap_id": "gap-d15-03",
                "skill_plain": "Checking water savings and field sensor logs for errors",
                "skill_technical": "dMRV water/carbon anti-double-counting ledgers, firmware validation, and repeatable field test harnesses",
                "demand_signals": "Satellite and field-telemetry firms stress repeatable testing, firmware validation, and measurable operational SLAs.",
                "supply_bottleneck": "Auditable field telemetry and firmware regression checks lack standardized cross-fleet verification packs.",
                "linked_packages": ["regulated-audit-pack", "drift-sentinel"],
                "span_keywords": ["firmware", "validated", "testing", "data", "optimization", "slas"],
            },
        ],
    },
    {
        "domain_id": "D16",
        "wave": "wave-4",
        "name": "Autonomous Coding Agents, DevTools & Formal Verification",
        "plain_name": "Coding Agents & Proof Checks",
        "flagship_products": ["Meridian", "AI Platform Mesh", "Agentic Enterprise Platform"],
        "flagship_repos": ["meridian", "ai-platform-mesh", "agentic-enterprise-platform"],
        "disjoint_split_rule_plain": "Splits software coding agent companies and developer tool, sandbox, and proof-checking titles out of the agent pool.",
        "disjoint_split_rule_technical": "T03, T11, and T15 postings matching D16_COMPANIES or RX_D16_TITLE (evaluated after D12-D15 and D20).",
        "primary_theme_ids": ["T03"],
        "secondary_theme_ids": ["T11", "T15"],
        "startups_landscape_themes": ["ai-agents-developer-infrastructure"],
        "problem_type_briefs": [
            "expert-time-and-throughput",
            "software-and-ai-security",
        ],
        "skill_gaps": [
            {
                "gap_id": "gap-d16-01",
                "skill_plain": "Running coding agents inside safe isolated developer sandboxes",
                "skill_technical": "Sandboxed container execution, repo-scale AST context retrieval, and bounded coding-agent harnesses",
                "demand_signals": "D16 coding-agent companies hire sandboxed compute, agent harness, and codebase-indexing engineers.",
                "supply_bottleneck": "Few systems engineers combine fast ephemeral sandboxes with multi-file code context indexing.",
                "linked_packages": ["agent-policy-box", "tool-contract-lint", "idempotent-runner"],
                "span_keywords": ["coding", "codebase", "sandbox", "agent", "developer"],
            },
            {
                "gap_id": "gap-d16-02",
                "skill_plain": "Checking code patches with formal proofs and honest test graders",
                "skill_technical": "Formal verification (Lean 4/static analysis), reward-hacking prevention, and adversarial coding red-team evals",
                "demand_signals": "Frontier coding labs emphasize RL grader design, specification-gaming defense, and red-team safety programs.",
                "supply_bottleneck": "Formal methods practitioners and reinforcement-learning evaluator builders rarely work inside one verification pipeline.",
                "linked_packages": ["eval-gate", "redteam-harness", "policy-as-tests"],
                "span_keywords": ["evaluation", "red-team", "reward", "grader", "safety"],
            },
            {
                "gap_id": "gap-d16-03",
                "skill_plain": "Keeping code training feeds, repository lineage and test pipelines fresh",
                "skill_technical": "Crawl data lineage, code-corpus contamination filtering, and reproducible developer CI/CD release gates",
                "demand_signals": "Coding model builders ask for pretraining data lineage, freshness signals, and automated trial-task scoring.",
                "supply_bottleneck": "Large-scale repository deduplication and license/contamination provenance remain custom internal scripts.",
                "linked_packages": ["lineage-guard", "leakage-detector", "trace-replay-diff"],
                "span_keywords": ["data", "lineage", "freshness", "pipeline", "infrastructure"],
            },
        ],
    },
    {
        "domain_id": "D17",
        "wave": "wave-4",
        "name": "Biotech, Drug Discovery, Genomics & Wet-Lab AI",
        "plain_name": "Biotech & Automated Lab AI",
        "flagship_products": ["AI for Sciences", "NeuroFlow Platform"],
        "flagship_repos": ["ai-for-sciences", "neuro-foundation-platform"],
        "disjoint_split_rule_plain": "Moves all biology, drug discovery, protein design, and lab automation jobs out of the medical care area.",
        "disjoint_split_rule_technical": "Exact 1:1 disjoint breakout of canonical theme T09 (scientific-biomedical-ai) from D5.",
        "primary_theme_ids": ["T09"],
        "secondary_theme_ids": ["T10"],
        "startups_landscape_themes": ["biotech-medical", "scientific-ai"],
        "problem_type_briefs": [
            "slow-discovery-cycles",
            "late-diagnosis-care-gaps",
        ],
        "skill_gaps": [
            {
                "gap_id": "gap-d17-01",
                "skill_plain": "Modeling protein shapes and drug molecules at atomic detail",
                "skill_technical": "All-atom biomolecular structure prediction, generative biologics design, and molecular property modeling",
                "demand_signals": "T09 biotech firms recruit scientists for all-atom structure prediction and generative drug candidate design.",
                "supply_bottleneck": "Researchers fluent in both structural biophysics and distributed generative model training remain scarce.",
                "linked_packages": ["bio-assay-loop"],
                "span_keywords": ["protein", "structure", "drug", "molecule", "biological"],
            },
            {
                "gap_id": "gap-d17-02",
                "skill_plain": "Linking computer designs straight to automated lab experiments",
                "skill_technical": "Closed-loop wet-lab assay feedback, protein purification characterization, and translational pharmacology pipelines",
                "demand_signals": "Leading biotech AI teams integrate computational design, expression/purification assays, and clinical translation in one loop.",
                "supply_bottleneck": "Wet-lab automation logs and ML retraining cycles rarely share standardized root-cause assay schemas.",
                "linked_packages": ["bio-assay-loop", "ablation-ledger"],
                "span_keywords": ["assay", "experimental", "lab", "purification", "translational"],
            },
            {
                "gap_id": "gap-d17-03",
                "skill_plain": "Managing massive lab datasets with error checks and clean governance",
                "skill_technical": "Multi-terabyte biomedical data pipelines, specimen governance, and distributed agentic research infrastructure",
                "demand_signals": "Biotech infrastructure postings prioritize parallel multi-terabyte pipelines, data quality metrics, and governance.",
                "supply_bottleneck": "High-throughput screening teams lack incremental error-catching tools that avoid full dataset reprocessing.",
                "linked_packages": ["regulated-audit-pack", "lineage-guard"],
                "span_keywords": ["pipeline", "data", "platform", "distributed", "quality"],
            },
        ],
    },
    {
        "domain_id": "D18",
        "wave": "wave-4",
        "name": "Frontier Pre-Training, World Models & Mechanistic Interpretability",
        "plain_name": "Frontier Models & Glass-Box Checks",
        "flagship_products": ["MechTrust OS", "ContinualRL OS", "WorldAction OS"],
        "flagship_repos": ["mech-trust-os", "continual-rl-os", "worldaction-os"],
        "disjoint_split_rule_plain": "Pulls pre-training, scaling laws, glass-box model inspection, and spatial world-model jobs into one frontier area.",
        "disjoint_split_rule_technical": "World Labs postings plus T05, T01, T06, T11, T12, and T15 postings matching RX_D18 (after D19).",
        "primary_theme_ids": ["T05", "T01"],
        "secondary_theme_ids": ["T06", "T11", "T12", "T15"],
        "startups_landscape_themes": ["ai-hardware", "scientific-ai", "cybersecurity-safety"],
        "problem_type_briefs": [
            "software-and-ai-security",
            "ai-compute-cost-power",
            "slow-discovery-cycles",
        ],
        "skill_gaps": [
            {
                "gap_id": "gap-d18-01",
                "skill_plain": "Shaping pre-training data mixes and checking scaling runs",
                "skill_technical": "Pre-training data-mixture ablations, scaling-law diagnostics, and multi-node foundation model training stability",
                "demand_signals": "Frontier training listings highlight training objectives, data mixtures, verifier design, and run scaling.",
                "supply_bottleneck": "Only 3 primary companies in D18 concentrate deep pre-training mixture and scaling-law engineering expertise.",
                "linked_packages": ["ablation-ledger", "leakage-detector", "synth-data-filter"],
                "span_keywords": ["pretraining", "pre-training", "foundation model", "scaling", "training"],
            },
            {
                "gap_id": "gap-d18-02",
                "skill_plain": "Opening up model weights to verify safety and stop shortcuts",
                "skill_technical": "Mechanistic interpretability, Sparse Autoencoder feature steering, and verifiable feature-reward shaping",
                "demand_signals": "Safety training and post-training roles ask for reward-signal debugging, verifier harnesses, and model inspection.",
                "supply_bottleneck": "Translating Sparse Autoencoder research probes into low-latency production compliance receipts remains rare.",
                "linked_packages": ["redteam-harness", "model-card-auditor", "dpo-rlhf-sim"],
                "span_keywords": ["interpretability", "alignment", "safety", "reward", "verifier"],
            },
            {
                "gap_id": "gap-d18-03",
                "skill_plain": "Evaluating spatial world models and token speed trade-offs",
                "skill_technical": "3D spatial intelligence world models, behavior prediction, and token-level throughput vs. latency benchmarking",
                "demand_signals": "Frontier eval and world-model teams measure tokens per second, spatial behavior planning, and provider baselines.",
                "supply_bottleneck": "Cross-provider frontier evals and 3D world-model rollout benchmarks lack shared deterministic test harnesses.",
                "linked_packages": ["eval-gate", "trajectory-scorer", "inferlens-bench" if False else "drift-sentinel"],
                "span_keywords": ["world model", "spatial", "tokens", "throughput", "eval"],
            },
        ],
    },
    {
        "domain_id": "D19",
        "wave": "wave-4",
        "name": "GPU Kernels, Compilers & Distributed Training Systems",
        "plain_name": "Chip Kernels & Cluster Training",
        "flagship_products": ["LLM Training & Inference", "Inference North Star", "InferLens Bench"],
        "flagship_repos": ["llm-training-inference", "inference-north-star", "inferlens-bench"],
        "disjoint_split_rule_plain": "Separates low-level chip kernels, model compilers, and cluster communication jobs from serving and chip design areas.",
        "disjoint_split_rule_technical": "Highest-precedence split: T04 and T08 postings matching RX_D19 (kernel, Triton/CUDA/MLIR, NCCL/RDMA, distributed training).",
        "primary_theme_ids": ["T04", "T08"],
        "secondary_theme_ids": [],
        "startups_landscape_themes": ["ai-hardware", "semiconductors-packaging", "eda-design-automation"],
        "problem_type_briefs": [
            "ai-compute-cost-power",
            "chip-design-and-fab-access",
        ],
        "skill_gaps": [
            {
                "gap_id": "gap-d19-01",
                "skill_plain": "Writing fast custom math kernels across different AI chips",
                "skill_technical": "Triton, CUDA, CUTLASS, and ROCm fused-attention kernels tuned to accelerator memory hierarchies",
                "demand_signals": "Kernel engineering roles demand peak utilization across NVIDIA GPUs and emerging custom accelerator architectures.",
                "supply_bottleneck": "Engineers who can write portable high-throughput kernels across competing chip instruction sets remain scarce.",
                "linked_packages": ["accel-roofline-calc", "quant-tradeoff-lab"],
                "span_keywords": ["kernel", "triton", "cuda", "gpu", "accelerator"],
            },
            {
                "gap_id": "gap-d19-02",
                "skill_plain": "Compiling model graphs cleanly onto chip instruction sets",
                "skill_technical": "MLIR/XLA/TVM graph lowering stacks, instruction-set execution modeling, and multi-hardware compiler runtimes",
                "demand_signals": "Hardware and runtime startups recruit ML compiler architects to map models onto memory-centric silicon.",
                "supply_bottleneck": "Compiler lowering stacks lag behind fast-changing transformer attention and state-space architectures.",
                "linked_packages": ["kv-cache-planner", "serving-cost-model"],
                "span_keywords": ["compiler", "mlir", "instruction", "lowering", "runtime"],
            },
            {
                "gap_id": "gap-d19-03",
                "skill_plain": "Keeping multi-chip training networks fast and fault-tolerant",
                "skill_technical": "NCCL/RCCL collective communications, RDMA/InfiniBand fabrics, and distributed training runtime recovery",
                "demand_signals": "Compute clouds and AI networking postings stress that networking and compute are converging at cluster scale.",
                "supply_bottleneck": "Collective communication tuning and large-scale container restore diagnostics remain isolated across vendors.",
                "linked_packages": ["routing-fallback-sim", "batch-slo-sim"],
                "span_keywords": ["networking", "distributed", "memory", "throughput", "cluster"],
            },
        ],
    },
    {
        "domain_id": "D20",
        "wave": "wave-4",
        "name": "Forward-Deployed AI, AI Product/GTM & Governance/Trust-Safety Ops",
        "plain_name": "Field Engineers, Product & Policy Ops",
        "flagship_products": ["AI Platform Mesh", "Agentic Enterprise Platform", "Verifiable Rules Platform"],
        "flagship_repos": ["ai-platform-mesh", "agentic-enterprise-platform", "verifiable-rules-platform"],
        "disjoint_split_rule_plain": "Groups customer-embedded field engineers, AI product managers, technical sales, and policy operations into one clear area.",
        "disjoint_split_rule_technical": "T11, T15, T06, T03, T01, and T02 postings matching RX_D20_TITLE (FDE, Solutions, PM/Design, GTM, Trust/Policy Ops).",
        "primary_theme_ids": ["T11", "T15"],
        "secondary_theme_ids": ["T06", "T03", "T01", "T02"],
        "startups_landscape_themes": [
            "ai-agents-developer-infrastructure",
            "cybersecurity-safety",
            "privacy-preserving-computation",
        ],
        "problem_type_briefs": [
            "expert-time-and-throughput",
            "provable-compliance-outcomes",
            "data-that-cannot-move",
        ],
        "skill_gaps": [
            {
                "gap_id": "gap-d20-01",
                "skill_plain": "Guiding enterprise customers from first test to live rollout",
                "skill_technical": "Forward-deployed AI integration, customer solutions architecture, and production rollout gatekeeping",
                "demand_signals": "D20 holds 371 postings across 120 companies led by Forward Deployed Engineers and Solutions Architects.",
                "supply_bottleneck": "Embedded customer engineers rebuild evaluation and permission scaffolds manually at every enterprise account.",
                "linked_packages": ["workflow-roi-calc", "rollout-gatekeeper", "tco-build-vs-buy"],
                "span_keywords": ["deployment", "customer", "forward", "solutions", "integration"],
            },
            {
                "gap_id": "gap-d20-02",
                "skill_plain": "Measuring product adoption, human feedback and workflow value",
                "skill_technical": "AI product management, agent UX evaluation lifecycles, and human-feedback rework telemetry",
                "demand_signals": "AI product and GTM roles emphasize end-to-end evaluation scaling and measurable workflow resolution.",
                "supply_bottleneck": "Product managers and technical sales teams lack standardized ROI and rework telemetry across pilot deployments.",
                "linked_packages": ["ai-prd-scorer", "adoption-rework-sim", "ats-skill-mapper"],
                "span_keywords": ["evaluation", "feedback", "workflow", "product", "strategy"],
            },
            {
                "gap_id": "gap-d20-03",
                "skill_plain": "Running trust checks, policy rules and customer compliance reviews",
                "skill_technical": "Operational AI governance, GRC trust-layer workflows, and auditable policy-ops sign-off",
                "demand_signals": "Trust, policy ops, and commercial compliance leads bridge technical guardrails with enterprise procurement gates.",
                "supply_bottleneck": "Governance teams rely on static questionnaires instead of continuous code-backed compliance evidence.",
                "linked_packages": ["policy-as-tests", "portfolio-proof-cli", "pii-redaction-gate"],
                "span_keywords": ["governance", "trust", "compliance", "policy", "safety"],
            },
        ],
    },
]

# Exact 15 themes mapped to primary/secondary domains, wave scope, tracks, and all 50 packages
THEME_MAPPING: dict[str, dict[str, Any]] = {
    "T01": {
        "primary_domain_id": "D4",
        "secondary_domain_ids": ["D2", "D6", "D18", "D20"],
        "wave_scope": "wave_1_core",
        "portfolio_track_ids": ["TR01"],
        "portfolio_packages": [
            "eval-gate",
            "llm-judge-calib",
            "trace-replay-diff",
            "drift-sentinel",
            "redteam-harness",
        ],
    },
    "T02": {
        "primary_domain_id": "D2",
        "secondary_domain_ids": ["D4", "D13", "D20"],
        "wave_scope": "wave_1_core",
        "portfolio_track_ids": ["TR02"],
        "portfolio_packages": [
            "hybrid-rag-eval",
            "chunk-provenance",
            "citation-verifier",
            "context-budgeter",
            "lineage-guard",
        ],
    },
    "T03": {
        "primary_domain_id": "D6",
        "secondary_domain_ids": ["D1", "D16", "D20"],
        "wave_scope": "wave_1_core",
        "portfolio_track_ids": ["TR03"],
        "portfolio_packages": [
            "agent-policy-box",
            "tool-contract-lint",
            "idempotent-runner",
            "mcp-perm-proxy",
            "trajectory-scorer",
        ],
    },
    "T04": {
        "primary_domain_id": "D3",
        "secondary_domain_ids": ["D19"],
        "wave_scope": "wave_1_core",
        "portfolio_track_ids": ["TR04"],
        "portfolio_packages": [
            "kv-cache-planner",
            "batch-slo-sim",
            "quant-tradeoff-lab",
            "routing-fallback-sim",
            "serving-cost-model",
        ],
    },
    "T05": {
        "primary_domain_id": "D4",
        "secondary_domain_ids": ["D3", "D18"],
        "wave_scope": "wave_1_core",
        "portfolio_track_ids": ["TR05"],
        "portfolio_packages": [
            "pref-pair-auditor",
            "dpo-rlhf-sim",
            "synth-data-filter",
            "leakage-detector",
            "ablation-ledger",
        ],
    },
    "T06": {
        "primary_domain_id": "D1",
        "secondary_domain_ids": ["D5", "D6", "D12", "D18", "D20"],
        "wave_scope": "wave_1_core",
        "portfolio_track_ids": ["TR06"],
        "portfolio_packages": [
            "prompt-inject-shield",
            "pii-redaction-gate",
            "model-card-auditor",
            "policy-as-tests",
            "incident-runbook-gen",
        ],
    },
    "T07": {
        "primary_domain_id": "D7",
        "secondary_domain_ids": ["D6"],
        "wave_scope": "wave_2_core",
        "portfolio_track_ids": ["TR09"],
        "portfolio_packages": [
            "sim2real-envelope",
            "sensor-fault-abort",
            "fleet-telemetry-pack",
        ],
    },
    "T08": {
        "primary_domain_id": "D8",
        "secondary_domain_ids": ["D3", "D19"],
        "wave_scope": "wave_2_core",
        "portfolio_track_ids": ["TR09"],
        "portfolio_packages": [
            "accel-roofline-calc",
            "edge-thermal-budget",
        ],
    },
    "T09": {
        "primary_domain_id": "D17",
        "secondary_domain_ids": ["D5", "D4"],
        "wave_scope": "wave_4_core",
        "portfolio_track_ids": ["TR10"],
        "portfolio_packages": [
            "bio-assay-loop",
        ],
    },
    "T10": {
        "primary_domain_id": "D5",
        "secondary_domain_ids": [],
        "wave_scope": "wave_1_core",
        "portfolio_track_ids": ["TR08"],
        "portfolio_packages": [
            "clinical-hitl-gate",
            "consent-lineage-kit",
            "safety-case-builder",
            "regulated-audit-pack",
            "triage-abstention-lab",
        ],
    },
    "T11": {
        "primary_domain_id": "D6",
        "secondary_domain_ids": ["D14", "D16", "D20"],
        "wave_scope": "wave_1_core",
        "portfolio_track_ids": ["TR07"],
        "portfolio_packages": [
            "workflow-roi-calc",
            "adoption-rework-sim",
            "ai-prd-scorer",
            "rollout-gatekeeper",
            "tco-build-vs-buy",
        ],
    },
    "T12": {
        "primary_domain_id": "D10",
        "secondary_domain_ids": ["D3", "D5", "D18"],
        "wave_scope": "wave_2_core",
        "portfolio_track_ids": ["TR10"],
        "portfolio_packages": [
            "voice-turn-latency",
        ],
    },
    "T13": {
        "primary_domain_id": "D9",
        "secondary_domain_ids": ["D6", "D3", "D15"],
        "wave_scope": "wave_2_core",
        "portfolio_track_ids": ["TR10"],
        "portfolio_packages": [
            "grid-forecast-dispatch",
        ],
    },
    "T14": {
        "primary_domain_id": "D11",
        "secondary_domain_ids": ["D6", "D1"],
        "wave_scope": "wave_2_core",
        "portfolio_track_ids": ["TR03", "TR08", "TR09"],
        "portfolio_packages": [
            "agent-policy-box",
            "safety-case-builder",
            "sensor-fault-abort",
        ],
    },
    "T15": {
        "primary_domain_id": "D6",
        "secondary_domain_ids": ["D2", "D12", "D13", "D14", "D15", "D16", "D18", "D20"],
        "wave_scope": "wave_1_core",
        "portfolio_track_ids": ["TR10"],
        "portfolio_packages": [
            "ats-skill-mapper",
            "portfolio-proof-cli",
        ],
    },
}

RX_D19 = re.compile(
    r"\b(kernel|triton|cuda|mlir|xla|tvm|llvm|nccl|rccl|rdma|infiniband|collective|all[\s-]?reduce|distributed\s+training|ml\s+performance|lowering\s+stack|training\s+runtime|training\s+performance|training\s+infra|ml\s+framework|compiler|cutlass|ptx|rocm|tensorrt|gpu\s+programming|accelerator\s+compiler)\b",
    re.I,
)
RX_D18 = re.compile(
    r"\b(pre[\s-]?train|pretraining|pre-training|frontier\s+model|foundation\s+model|world\s+model|mechanistic|interpretability|sparse\s+autoencoder|activation\s+steering|scaling\s+law|tokens\b|generative\s+modeling|3d\s+tech\s+lead|spatial\s+intelligence|base\s+model|superalignment)\b",
    re.I,
)
RX_D20_TITLE = re.compile(
    r"\b(forward[\s-]?deployed|fde\b|deployment\s+(engineer|manager|strategist)|solutions?\s+(architect|engineer)|sales\s+engineer|account\s+executive|sales\s+development|technical\s+account|customer\s+(engineer|solutions|success)|gtm\b|go[\s-]?to[\s-]?market|product\s+manager|product\s+design|ux\s+design|trust\s*(&|and)\s*safety|policy\s+ops|ai\s+policy|governance|grc\b|compliance\s+lead|enablement|engagement\s+manager|partner\s+development|head\s+of\s+sales|vice\s+president\s+of\s+sales|field\s+engineer|transformation\s+lead)\b",
    re.I,
)
D16_COMPANIES: frozenset[str] = frozenset(
    {
        "Cognition",
        "Factory",
        "Replit",
        "Cursor",
        "Coder",
        "Warp",
        "Lovable",
        "Poolside",
        "Augment Code",
        "Sourcegraph",
        "Tabnine",
        "Continue",
        "Magic",
        "Codeium",
        "Windsurf",
        "Qodo",
        "CodeRabbit",
        "Greptile",
        "Graphite",
        "Harmonic",
    }
)
RX_D16_TITLE = re.compile(
    r"\b(coding|code\s+gen|codebase|devtools|dev\s*tools|developer\s+tools|ci/cd|cicd|formal\s+verif|theorem|lean4?|static\s+analysis|agent\s+harness|developer\s+experience|developer\s+community|ide\b)\b",
    re.I,
)

D12_COMPANIES: frozenset[str] = frozenset(
    {
        "Coalition",
        "Upstart",
        "Affirm",
        "Ramp",
        "Brex",
        "Robinhood",
        "Plaid",
        "Alloy",
        "Sardine",
        "Stripe",
        "Airwallex",
        "Pace",
    }
)
D13_COMPANIES: frozenset[str] = frozenset(
    {
        "Harvey",
        "Everlaw",
        "Legora",
        "Litify",
        "Orbital",
        "SpotDraft",
        "Vanta",
        "Level Access",
    }
)
D14_COMPANIES: frozenset[str] = frozenset(
    {
        "Duolingo",
        "Coursera",
        "Kira Learning",
        "Meraki Labs",
        "Khan Academy",
        "Playlab",
        "Ello",
        "Instructure",
        "PrairieLearn",
        "Synthesia",
        "Mirage",
        "Pika",
        "World Labs",
        "AudioEye",
        "accessiBe",
    }
)
D15_COMPANIES: frozenset[str] = frozenset(
    {
        "Orchard Robotics",
        "Jua.ai",
        "Planet",
        "Burro",
        "Agtonomy",
        "Jupiter Intelligence",
    }
)


def assign_posting_primary_domain(posting: dict[str, Any]) -> str:
    tid = posting["canonical_theme_id"]
    company = posting["company"]
    title = posting["title"]
    hay = f"{title} {posting.get('raw_subthemes_json', '[]')} {posting.get('evidence_spans_json', '[]')}"
    if tid in {"T04", "T08"} and RX_D19.search(hay):
        return "D19"
    if company == "World Labs" or (
        tid in {"T05", "T01", "T06", "T11", "T12", "T15"} and RX_D18.search(hay)
    ):
        return "D18"
    if tid == "T09":
        return "D17"
    if tid in {"T15", "T06"} and (
        company in D12_COMPANIES
        or (
            tid == "T15"
            and bool(re.search(r"\b(financial|finance|underwriting|transaction risk)\b", title, re.I))
        )
    ):
        return "D12"
    if tid in {"T15", "T02"} and (
        company in D13_COMPANIES
        or (
            tid == "T15"
            and bool(re.search(r"\b(legal|counsel|paralegal|litigation)\b", title, re.I))
        )
    ):
        return "D13"
    if tid in {"T15", "T11"} and (
        company in (D14_COMPANIES - {"World Labs"})
        or (
            tid == "T15"
            and bool(re.search(r"\b(education|chatgpt education)\b", title, re.I))
        )
    ):
        return "D14"
    if tid in {"T13", "T15"} and company in D15_COMPANIES:
        return "D15"
    if tid in {"T11", "T15", "T06", "T03", "T01", "T02"} and RX_D20_TITLE.search(title):
        return "D20"
    if tid in {"T03", "T11", "T15"} and (
        company in D16_COMPANIES or RX_D16_TITLE.search(title)
    ):
        return "D16"
    return str(THEME_MAPPING[tid]["primary_domain_id"])


def compute_sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest().upper()


def strict_norm(name: str) -> str:
    return re.sub(r"[^a-z0-9]+", "", name.lower().strip())


def has_banned_cliche(text: str) -> bool:
    low = text.lower()
    return any(phrase in low for phrase in BANNED_CLICHES)


def clean_span(span: str) -> str:
    s = re.sub(r"\s+", " ", span).strip()
    s = s.replace("&#39;", "'").replace("&amp;", "&")
    return s


def load_sl_metadata(sl_root: Path) -> tuple[dict[str, dict[str, Any]], dict[str, int], dict[str, list[str]]]:
    records_path = sl_root / "data" / "research-records.json"
    records = json.loads(records_path.read_text(encoding="utf-8"))
    sl_by_norm: dict[str, dict[str, Any]] = {}
    for comp in records.get("companies", []):
        sl_by_norm[strict_norm(comp["canonical_name"])] = comp

    visions_count = len(list((sl_root / "products").glob("*/*/VISION.md")))
    canvases_count = len(list((sl_root / "products").glob("*/*/canvas.json")))
    pt_briefs = list((sl_root / "products" / "_patterns" / "briefs" / "problem-types").glob("*.md"))
    subtheme_files = sorted(
        (sl_root / "products" / "_patterns" / "briefs" / "subthemes").glob("*.md")
    )
    subthemes_by_theme: dict[str, list[str]] = {}
    total_subthemes = 0
    for md in subtheme_files:
        txt = md.read_text(encoding="utf-8")
        slugs = re.findall(r"^##\s+.*?`([a-z0-9-]+)`", txt, flags=re.M)
        subthemes_by_theme[md.stem] = slugs
        total_subthemes += len(slugs)

    sl_counts = {
        "visions": visions_count,
        "canvases": canvases_count,
        "problem_type_briefs": len(pt_briefs),
        "subtheme_briefs": total_subthemes,
    }
    return sl_by_norm, sl_counts, subthemes_by_theme


def build_crosswalk(
    db_path: Path = DEFAULT_DB_PATH,
    sl_root: Path = DEFAULT_SL_ROOT,
    manifest_path: Path = DEFAULT_MANIFEST_PATH,
    portfolio_pkgs_dir: Path = DEFAULT_PORTFOLIO_PKGS,
) -> dict[str, Any]:
    pre_sha = compute_sha256(db_path)
    if pre_sha != EXPECTED_SQLITE_SHA256:
        raise RuntimeError(
            f"SQLite SHA-256 mismatch before build: {pre_sha} != {EXPECTED_SQLITE_SHA256}"
        )

    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    sl_by_norm, sl_counts, subthemes_by_theme = load_sl_metadata(sl_root)

    # Verify disk packages count = 50
    disk_packages = sorted(p.name for p in portfolio_pkgs_dir.iterdir() if p.is_dir())
    if len(disk_packages) != 50:
        raise RuntimeError(f"Expected 50 packages in {portfolio_pkgs_dir}, found {len(disk_packages)}")

    conn = sqlite3.connect(f"file:{db_path}?mode=ro", uri=True)
    conn.row_factory = sqlite3.Row
    try:
        cur = conn.cursor()
        themes_rows = cur.execute(
            "SELECT theme_id, slug, label FROM themes ORDER BY theme_id"
        ).fetchall()
        postings_rows = cur.execute(
            """
            SELECT posting_id, company, title, canonical_theme_id,
                   secondary_theme_ids, evidence_spans_json, raw_subthemes_json
            FROM postings
            ORDER BY posting_id
            """
        ).fetchall()
    finally:
        conn.close()

    # Aggregate postings by theme and by company
    theme_postings: dict[str, list[dict[str, Any]]] = defaultdict(list)
    company_postings: dict[str, list[dict[str, Any]]] = defaultdict(list)

    all_postings: list[dict[str, Any]] = []
    for r in postings_rows:
        sec_ids = json.loads(r["secondary_theme_ids"]) if r["secondary_theme_ids"] else []
        spans = json.loads(r["evidence_spans_json"]) if r["evidence_spans_json"] else []
        item = {
            "posting_id": r["posting_id"],
            "company": r["company"],
            "title": r["title"],
            "canonical_theme_id": r["canonical_theme_id"],
            "secondary_theme_ids": sec_ids,
            "evidence_spans": spans,
            "raw_subthemes_json": r["raw_subthemes_json"] or "[]",
            "evidence_spans_json": r["evidence_spans_json"] or "[]",
        }
        item["assigned_domain_id"] = assign_posting_primary_domain(item)
        all_postings.append(item)
        theme_postings[r["canonical_theme_id"]].append(item)
        company_postings[r["company"]].append(item)

    # Build theme_to_domain_map (all 15 themes)
    theme_to_domain_map: list[dict[str, Any]] = []
    represented_tracks: set[str] = set()
    represented_packages: set[str] = set()

    for trow in themes_rows:
        tid = trow["theme_id"]
        cfg = THEME_MAPPING[tid]
        t_posts = theme_postings[tid]
        t_companies = {p["company"] for p in t_posts}
        represented_tracks.update(cfg["portfolio_track_ids"])
        represented_packages.update(cfg["portfolio_packages"])
        theme_to_domain_map.append(
            {
                "theme_id": tid,
                "slug": trow["slug"],
                "label": trow["label"],
                "unique_postings": len(t_posts),
                "unique_companies": len(t_companies),
                "primary_domain_id": cfg["primary_domain_id"],
                "secondary_domain_ids": cfg["secondary_domain_ids"],
                "wave_scope": cfg["wave_scope"],
                "portfolio_track_ids": cfg["portfolio_track_ids"],
                "portfolio_packages": cfg["portfolio_packages"],
            }
        )

    if len(represented_tracks) != 10:
        raise RuntimeError(f"Expected 10 portfolio tracks, got {len(represented_tracks)}")
    if represented_packages != set(disk_packages):
        missing = set(disk_packages) - represented_packages
        raise RuntimeError(f"Missing portfolio packages in theme map: {sorted(missing)}")

    # Build company_index (all 389 companies)
    company_index: list[dict[str, Any]] = []
    exact_overlaps = 0
    for comp_name, c_posts in company_postings.items():
        dom_counts = Counter(p["assigned_domain_id"] for p in c_posts)
        # Tie-break deterministically by integer domain ordering (D1..D15)
        primary_dom = sorted(dom_counts.items(), key=lambda kv: (-kv[1], int(kv[0][1:])))[0][0]
        theme_ids = sorted({p["canonical_theme_id"] for p in c_posts})
        sl_match = sl_by_norm.get(strict_norm(comp_name))
        matched_sl_id = sl_match["id"] if sl_match else None
        if matched_sl_id:
            exact_overlaps += 1
        company_index.append(
            {
                "company": comp_name,
                "primary_domain_id": primary_dom,
                "posting_count": len(c_posts),
                "theme_ids": theme_ids,
                "matched_sl_company_id": matched_sl_id,
            }
        )
    company_index.sort(key=lambda x: (-x["posting_count"], x["company"]))

    # Index cohort_manifest role clusters and entities by domain
    clusters_by_domain: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for rc in manifest["role_clusters"]:
        clusters_by_domain[rc["domain_id"]].append(rc)

    entities_by_domain: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for ent in (
        manifest["wave1_entities"]
        + manifest.get("wave2_entities", [])
        + manifest.get("wave3_entities", [])
        + manifest.get("wave4_entities", [])
        + manifest.get("wave5_entities", [])
    ):
        entities_by_domain[ent["domain_id"]].append(ent)

    primary_comp_counts = Counter(c["primary_domain_id"] for c in company_index)

    # Build domains array (D1-D20)
    domains_out: list[dict[str, Any]] = []
    domains_index_out: list[dict[str, Any]] = []
    for dcfg in DOMAIN_CONFIG:
        dom_id = dcfg["domain_id"]
        pri_tids = set(dcfg["primary_theme_ids"])
        sec_tids = set(dcfg["secondary_theme_ids"])

        primary_posts = [p for p in all_postings if p["assigned_domain_id"] == dom_id]
        if dom_id in {"D12", "D13", "D14", "D15", "D16", "D17", "D18", "D19", "D20"}:
            sec_inclusive_posts = primary_posts
        else:
            sec_inclusive_posts = [
                p
                for p in all_postings
                if p["assigned_domain_id"] == dom_id
                or p["canonical_theme_id"] in sec_tids
                or any(st in pri_tids for st in p["secondary_theme_ids"])
            ]
        unique_dom_companies = {p["company"] for p in primary_posts}

        # Collect subtheme_ids from startups-landscape themes for this domain
        dom_subthemes: list[str] = []
        for sl_th in dcfg["startups_landscape_themes"]:
            for sub in subthemes_by_theme.get(sl_th, []):
                if sub not in dom_subthemes:
                    dom_subthemes.append(sub)

        # Compute under_explored_role_clusters from real SQLite postings
        role_clusters_out: list[dict[str, Any]] = []
        for rc in clusters_by_domain[dom_id]:
            kws = [k.lower() for k in rc["match_keywords"]]
            matched_posts = []
            for p in sec_inclusive_posts:
                hay = (p["title"] + " " + " ".join(p["evidence_spans"][:3])).lower()
                if any(kw in hay for kw in kws):
                    matched_posts.append(p)
            # Fallback to primary_posts title scan if needed
            if not matched_posts:
                matched_posts = primary_posts[:5]

            comp_counter = Counter(p["company"] for p in matched_posts)
            title_counter = Counter(p["title"] for p in matched_posts)
            sample_companies = [c for c, _ in comp_counter.most_common(5)]
            sample_titles = [t for t, _ in title_counter.most_common(4)]
            role_clusters_out.append(
                {
                    "cluster_id": rc["cluster_id"],
                    "title_plain": rc["title_plain"],
                    "title_technical": rc["title_technical"],
                    "posting_count": len(matched_posts),
                    "company_count": len(comp_counter),
                    "sample_companies": sample_companies,
                    "sample_titles": sample_titles,
                    "why_under_explored": rc["why_under_explored"],
                    "startup_gap_note": rc["startup_gap_note"],
                    "status_tag": "Public evidence",
                }
            )

        # Build skill_demand_gaps with clean SQLite evidence_span_examples
        skill_gaps_out: list[dict[str, Any]] = []
        for sg in dcfg["skill_gaps"]:
            skws = [k.lower() for k in sg["span_keywords"]]
            examples: list[str] = []
            seen_examples: set[str] = set()
            for p in primary_posts + sec_inclusive_posts:
                for raw_sp in p["evidence_spans"]:
                    if not isinstance(raw_sp, str):
                        continue
                    sp = clean_span(raw_sp)
                    if len(sp) < 28 or len(sp) > 190:
                        continue
                    if has_banned_cliche(sp):
                        continue
                    low = sp.lower()
                    if any(kw in low for kw in skws):
                        formatted = f"{p['company']} ({p['title']}): {sp}"
                        if formatted not in seen_examples and not has_banned_cliche(formatted):
                            seen_examples.add(formatted)
                            examples.append(formatted)
                            if len(examples) >= 3:
                                break
                if len(examples) >= 3:
                    break
            if not examples:
                raise RuntimeError(f"No clean SQLite evidence spans found for {sg['gap_id']}")
            skill_gaps_out.append(
                {
                    "gap_id": sg["gap_id"],
                    "skill_plain": sg["skill_plain"],
                    "skill_technical": sg["skill_technical"],
                    "demand_signals": sg["demand_signals"],
                    "supply_bottleneck": sg["supply_bottleneck"],
                    "linked_packages": sg["linked_packages"],
                    "evidence_span_examples": examples,
                }
            )
            unknown_pkgs = set(sg["linked_packages"]) - set(disk_packages)
            if unknown_pkgs:
                raise RuntimeError(f"Unknown linked_packages in {sg['gap_id']}: {sorted(unknown_pkgs)}")

        # Build startup_hiring_mappings (exact 7 entities per domain matching cohort_manifest)
        startup_mappings_out: list[dict[str, Any]] = []
        dom_cluster_ids = [rc["cluster_id"] for rc in clusters_by_domain[dom_id]]
        for ent in entities_by_domain[dom_id]:
            sq_name = ent["sqlite_company_name"]
            c_posts = company_postings.get(sq_name, []) if sq_name else []
            in_db = len(c_posts) > 0
            c_themes = sorted({p["canonical_theme_id"] for p in c_posts})

            if in_db:
                has_pri_theme = any(t in pri_tids for t in c_themes)
                if len(c_posts) >= 5 and has_pri_theme:
                    status = "direct_ats_match"
                elif len(c_posts) >= 5:
                    status = "adjacent_cluster_proxy"
                else:
                    status = "thin_ats_coverage"
            elif ent["entity_kind"] == "cluster":
                status = "adjacent_cluster_proxy"
            else:
                status = "unmatched_in_sqlite"

            # Match entity to relevant role clusters in its domain
            hired_rcs: list[str] = []
            if c_posts:
                for rc in clusters_by_domain[dom_id]:
                    kws = [k.lower() for k in rc["match_keywords"]]
                    for p in c_posts:
                        hay = (p["title"] + " " + " ".join(p["evidence_spans"][:2])).lower()
                        if any(kw in hay for kw in kws):
                            hired_rcs.append(rc["cluster_id"])
                            break
            if not hired_rcs:
                hired_rcs = [dom_cluster_ids[0]]

            startup_mappings_out.append(
                {
                    "entity_id": ent["entity_id"],
                    "name": ent["name"],
                    "sl_slug": ent["sl_slug"],
                    "sl_theme": ent["sl_theme"],
                    "in_expansion_sqlite": in_db,
                    "sqlite_company_name": sq_name,
                    "sqlite_posting_count": len(c_posts),
                    "sqlite_themes": c_themes,
                    "hired_role_clusters": hired_rcs,
                    "hiring_signal_status": status,
                }
            )

        domains_out.append(
            {
                "domain_id": dom_id,
                "wave": dcfg["wave"],
                "name": dcfg["name"],
                "plain_name": dcfg["plain_name"],
                "flagship_products": dcfg["flagship_products"],
                "primary_theme_ids": dcfg["primary_theme_ids"],
                "secondary_theme_ids": dcfg["secondary_theme_ids"],
                "primary_postings_count": len(primary_posts),
                "including_secondary_postings_count": len(sec_inclusive_posts),
                "unique_companies_count": len(unique_dom_companies),
                "startups_landscape_themes": dcfg["startups_landscape_themes"],
                "problem_type_briefs": dcfg["problem_type_briefs"],
                "subtheme_ids": dom_subthemes,
                "under_explored_role_clusters": role_clusters_out,
                "skill_demand_gaps": skill_gaps_out,
                "startup_hiring_mappings": startup_mappings_out,
            }
        )
        domains_index_out.append(
            {
                "domain_id": dom_id,
                "wave": dcfg["wave"],
                "name": dcfg["name"],
                "plain_name": dcfg["plain_name"],
                "flagship_repos": dcfg["flagship_repos"],
                "primary_theme_ids": dcfg["primary_theme_ids"],
                "secondary_theme_ids": dcfg["secondary_theme_ids"],
                "disjoint_split_rule_plain": dcfg["disjoint_split_rule_plain"],
                "disjoint_split_rule_technical": dcfg["disjoint_split_rule_technical"],
                "primary_postings_count": len(primary_posts),
                "unique_companies_count": len(unique_dom_companies),
                "primary_companies_count": int(primary_comp_counts[dom_id]),
                "startups_landscape_themes": dcfg["startups_landscape_themes"],
                "human_boundary_note": (
                    f"Primary posting count ({len(primary_posts)}) reflects disjoint assignment across the fixed 3,341-posting snapshot; "
                    "does not measure live job-board openings or unposted team headcount."
                ),
            }
        )

    post_sha = compute_sha256(db_path)
    if post_sha != EXPECTED_SQLITE_SHA256:
        raise RuntimeError(
            f"SQLite SHA-256 changed after build: {post_sha} != {EXPECTED_SQLITE_SHA256}"
        )

    crosswalk_payload = {
        "schema_version": "1.0.0",
        "generated_at": manifest["generated_at"],
        "provenance": {
            "expansion_sqlite_path": str(db_path),
            "expansion_sqlite_sha256": EXPECTED_SQLITE_SHA256,
            "startups_landscape_counts": sl_counts,
        },
        "totals": {
            "unique_postings": len(all_postings),
            "unique_companies": len(company_index),
            "controlled_themes": len(theme_to_domain_map),
            "portfolio_tracks": len(represented_tracks),
            "portfolio_packages": len(represented_packages),
            "company_exact_overlaps": exact_overlaps,
            "wave1_domains": sum(1 for d in domains_out if d["wave"] == "wave-1"),
            "wave2_domains": sum(1 for d in domains_out if d["wave"] == "wave-2"),
            "wave3_domains": sum(1 for d in domains_out if d["wave"] == "wave-3"),
            "wave4_domains": sum(1 for d in domains_out if d["wave"] == "wave-4"),
            "total_domains": len(domains_out),
        },
        "theme_to_domain_map": theme_to_domain_map,
        "domains": domains_out,
        "company_index": company_index,
    }
    domains_payload = {
        "schema_version": "1.0.0",
        "generated_at": manifest["generated_at"],
        "wave": "wave-5",
        "total_domains": len(domains_index_out),
        "total_postings": len(all_postings),
        "total_companies": len(company_index),
        "domains": domains_index_out,
    }
    return crosswalk_payload, domains_payload


def main() -> int:
    parser = argparse.ArgumentParser(description="Build deterministic R1 crosswalk.json and domains.json")
    parser.add_argument("--db-path", type=Path, default=DEFAULT_DB_PATH)
    parser.add_argument("--sl-root", type=Path, default=DEFAULT_SL_ROOT)
    parser.add_argument("--manifest", type=Path, default=DEFAULT_MANIFEST_PATH)
    parser.add_argument("--packages-dir", type=Path, default=DEFAULT_PORTFOLIO_PKGS)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT_PATH)
    parser.add_argument("--domains-output", type=Path, default=DEFAULT_DOMAINS_OUTPUT_PATH)
    args = parser.parse_args()

    payload, domains_payload = build_crosswalk(
        db_path=args.db_path,
        sl_root=args.sl_root,
        manifest_path=args.manifest,
        portfolio_pkgs_dir=args.packages_dir,
    )
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    args.domains_output.parent.mkdir(parents=True, exist_ok=True)
    args.domains_output.write_text(json.dumps(domains_payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(
        f"Wrote {args.output} & {args.domains_output} | domains={payload['totals']['total_domains']} "
        f"| postings={payload['totals']['unique_postings']} "
        f"| companies={payload['totals']['unique_companies']} "
        f"| overlaps={payload['totals']['company_exact_overlaps']} "
        f"| packages={payload['totals']['portfolio_packages']}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
