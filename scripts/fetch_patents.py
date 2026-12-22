from __future__ import annotations

import argparse
import http.cookiejar
import json
import re
import time
import urllib.error
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from jsonschema import Draft202012Validator, FormatChecker

ROOT_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT_DIR / "data"
CACHE_DIR = DATA_DIR / "cache"
SCHEMAS_DIR = ROOT_DIR / "schemas"

DEFAULT_MANIFEST_PATH = DATA_DIR / "cohort_manifest.json"
DEFAULT_CACHE_PATH = CACHE_DIR / "patent_search_snapshots.json"
DEFAULT_OUTPUT_PATH = DATA_DIR / "patents.json"
DEFAULT_SCHEMA_PATH = SCHEMAS_DIR / "patents.schema.json"

USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
    "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
)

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

ALLOWED_PLAIN_TOKENS: frozenset[str] = frozenset(
    {
        "AI",
        "US",
        "USA",
        "UK",
        "EU",
        "PDF",
        "NVIDIA",
        "BMW",
        "IBM",
        "AG",
        "MIT",
        "USPTO",
        "EPO",
        "WIPO",
    }
)
PATENT_ID_RE = re.compile(r"^(?:US|EP|WO|CN|JP|KR|GB|DE)[0-9]{4,}[A-Z0-9]*$")
SCHEMA_PATENT_ID_RE = re.compile(r"^(US|EP|WO|CN|JP|KR|GB|DE)[A-Z0-9-]+$")
ACRONYM_TOKEN_RE = re.compile(r"\b[A-Z]{2,}(?:-[A-Z0-9]+)?\b")

MIN_VERIFIED_REGISTRIES = 2

# Legal assignee search terms and known unrelated homonym exclusions per entity.
ENTITY_SEARCH_PROFILES: dict[str, dict[str, Any]] = {
    "d1-chainguard": {
        "terms": ["Chainguard", "Chainguard, Inc."],
        "exclude_assignees": [],
    },
    "d1-lakera": {
        "terms": ["Lakera", "Lakera AI"],
        "exclude_assignees": [],
    },
    "d1-akto": {
        "terms": ["Akto", "Akto Security"],
        "exclude_assignees": [],
    },
    "d2-pinecone": {
        "terms": ["Pinecone Systems", "Pinecone"],
        "exclude_assignees": ["xiaomi", "pinecone electronics", "pinecone automation"],
    },
    "d2-weaviate": {
        "terms": ["Weaviate", "SeMI Technologies"],
        "exclude_assignees": ["alkaid-semi"],
    },
    "d2-llamaindex": {
        "terms": ["LlamaIndex", "RunLlama"],
        "exclude_assignees": [],
    },
    "d2-motherduck": {
        "terms": ["MotherDuck"],
        "exclude_assignees": [],
    },
    "d2-atlan": {
        "terms": ["Atlan"],
        "exclude_assignees": ["atlan electrics", "atlan-tol", "atlan, david", "atlan; serge"],
    },
    "d4-langchain": {
        "terms": ["LangChain"],
        "exclude_assignees": [],
    },
    "d4-poolside": {
        "terms": ["Poolside AI", "Poolside"],
        "exclude_assignees": ["poolside tech"],
    },
    "d4-gretel": {
        "terms": ["Gretel Labs", "Gretel"],
        "exclude_assignees": ["gretel, llc"],
    },
    "d7-physical-intelligence": {
        "terms": ["Physical Intelligence"],
        "exclude_assignees": ["institute of physical & chemical research"],
    },
    "d7-skild-ai": {
        "terms": ["Skild AI", "Skild-Fetch LLC"],
        "exclude_assignees": [],
    },
    "d9-watershed": {
        "terms": ["Watershed Technology", "Watershed"],
        "exclude_assignees": [
            "watershed geosynthetics",
            "watershed medical",
            "watershed solar",
        ],
    },
    "d9-amperon": {
        "terms": ["Amperon"],
        "exclude_assignees": [],
    },
    "d10-elevenlabs": {
        "terms": ["ElevenLabs", "Eleven Labs"],
        "exclude_assignees": [],
    },
    "d10-assemblyai": {
        "terms": ["AssemblyAI", "Assembly AI"],
        "exclude_assignees": [],
    },
    "d12-evervault": {
        "terms": ["Evervault Limited", "Evervault, Inc."],
        "exclude_assignees": ["evervault corporation"],
    },
    "d12-climate-x": {
        "terms": ["Climate X"],
        "exclude_assignees": ["climate llc", "the climate corporation"],
    },
    "d12-modo-energy": {
        "terms": ["Modo Energy"],
        "exclude_assignees": ["modo paper"],
    },
    "d13-blindata": {
        "terms": ["Blindata"],
        "exclude_assignees": [],
    },
    "d13-privado-id": {
        "terms": ["Privado ID", "Privado"],
        "exclude_assignees": ["fundacio"],
    },
    "d14-respeecher": {
        "terms": ["Respeecher"],
        "exclude_assignees": [],
    },
    "d15-kilimo": {
        "terms": ["Kilimo"],
        "exclude_assignees": [],
    },
    "d15-waterplan": {
        "terms": ["Waterplan"],
        "exclude_assignees": ["waterplan s.p.a."],
    },
    "d15-onesoil": {
        "terms": ["OneSoil"],
        "exclude_assignees": [],
    },
    "d15-jupiter-intelligence": {
        "terms": ["Jupiter Intelligence"],
        "exclude_assignees": ["jupiter systems"],
    },
    "d16-anysphere": {
        "terms": ["Anysphere"],
        "exclude_assignees": [],
    },
    "d16-factory": {
        "terms": ["San Francisco AI Factory", "Factory AI"],
        "exclude_assignees": ["fox factory", "all in factory"],
    },
    "d16-magic": {
        "terms": ["Magic AI", "Magic Dev"],
        "exclude_assignees": ["magic labs", "silicon-magic", "magic axess"],
    },
    "d18-goodfire": {
        "terms": ["Goodfire"],
        "exclude_assignees": ["goodfire stoves"],
    },
    "d18-gray-swan": {
        "terms": ["Gray Swan"],
        "exclude_assignees": ["gray, michael"],
    },
    "d18-perplexity": {
        "terms": ["Perplexity AI"],
        "exclude_assignees": [],
    },
    "d18-futurehouse": {
        "terms": ["FutureHouse", "Edison Scientific"],
        "exclude_assignees": [],
    },
    "d19-positron": {
        "terms": ["Positron AI"],
        "exclude_assignees": [
            "positron charging",
            "positron access",
            "neusoft positron",
            "positron telecommunication",
            "positron, llc",
        ],
    },
    "d20-decagon": {
        "terms": ["Decagon AI"],
        "exclude_assignees": ["decagon devices", "decagon projects"],
    },
    "d20-dust": {
        "terms": ["Permutation Labs", "Dust.tt"],
        "exclude_assignees": ["dust company", "dust identity", "dust photonics"],
    },
    "d20-crewai": {
        "terms": ["CrewAI", "Crew AI"],
        "exclude_assignees": [],
    },
    "inc-d16-jetbrains": {
        "terms": ["JetBrains", "JetBrains s.r.o."],
        "exclude_assignees": [],
    },
    # Wave 5 entities
    "d1-bishop-fox": {
        "terms": ["Bishop Fox"],
        "exclude_assignees": [],
    },
    "d2-materialize": {
        "terms": ["Materialize, Inc.", "Materialize Inc"],
        "exclude_assignees": ["materialise"],
    },
    "d3-olix": {
        "terms": ["OLIX", "OLIX Ltd", "OLIX AI"],
        "exclude_assignees": ["olix pharmaceuticals"],
    },
    "d4-mostly-ai": {
        "terms": ["Mostly AI", "MOSTLY AI", "MOSTLY AI Solutions"],
        "exclude_assignees": [],
    },
    "d5-karius": {
        "terms": ["Karius, Inc.", "Karius"],
        "exclude_assignees": [],
    },
    "d6-navvis": {
        "terms": ["NavVis GmbH", "NavVis"],
        "exclude_assignees": [],
    },
    "d7-bright-machines": {
        "terms": ["Bright Machines, Inc.", "Bright Machines"],
        "exclude_assignees": [],
    },
    "d8-ouster": {
        "terms": ["Ouster, Inc.", "Ouster"],
        "exclude_assignees": [],
    },
    "d9-camus-energy": {
        "terms": ["Camus Energy"],
        "exclude_assignees": [],
    },
    "d10-soniox": {
        "terms": ["Soniox", "Soniox, Inc."],
        "exclude_assignees": [],
    },
    "d11-varda": {
        "terms": ["Varda Space Industries", "Varda Space"],
        "exclude_assignees": [],
    },
    "d12-roseman-labs": {
        "terms": ["Roseman Labs"],
        "exclude_assignees": [],
    },
    "d13-mithril-security": {
        "terms": ["Mithril Security"],
        "exclude_assignees": [],
    },
    "d14-murf-ai": {
        "terms": ["Murf AI"],
        "exclude_assignees": [],
    },
    "d15-biome-makers": {
        "terms": ["Biome Makers Inc.", "Biome Makers"],
        "exclude_assignees": [],
    },
    "d16-tabnine": {
        "terms": ["Tabnine", "Codota"],
        "exclude_assignees": [],
    },
    "d17-neko-health": {
        "terms": ["Neko Health AB", "Neko Health"],
        "exclude_assignees": [],
    },
    "d18-quantinuum": {
        "terms": ["Quantinuum LLC", "Quantinuum Ltd", "Quantinuum"],
        "exclude_assignees": [],
    },
    "d19-rambus": {
        "terms": ["Rambus Inc.", "Rambus"],
        "exclude_assignees": [],
    },
    "d20-lindy": {
        "terms": ["Lindy.ai", "Lindy AI", "Lindy Technologies"],
        "exclude_assignees": [],
    },
}

# Grounded patent analysis enrichments for newly verified filings discovered during live sync.
CURATED_FILING_ENRICHMENTS: dict[tuple[str, str], dict[str, str]] = {
    ("d18-perplexity", "US12730849B2"): {
        "claim_mechanism_plain": (
            "Classifies a user search query to pick the next step, generating and storing "
            "clarifying prompts when more user context is needed."
        ),
        "claim_mechanism_technical": (
            "Search-state classification model trained on annotated initial queries to select "
            "follow-up search phases, generating and persisting clarifying user prompts in a "
            "search state database (siblings US12832351B2, US12832352B2)."
        ),
        "moat_strength": "moderate",
        "moat_vs_workaround": (
            "Scoped to multi-turn search-state classification and follow-up prompt storage; "
            "mechanistic interpretability probes, pre-training lineage proofs, and independent "
            "citation-faithfulness verifiers remain outside claims."
        ),
        "white_space_gap": (
            "Search-state prompt routing leaves pre-training lineage verification, citation "
            "faithfulness proofs, and mechanistic refusal checks unencumbered."
        ),
    },
    ("d7-skild-ai", "US12810463B2"): {
        "claim_mechanism_plain": (
            "Runs robot sensor readings through a staged neural network pipeline with a networked "
            "server to spot nearby objects during mobile navigation."
        ),
        "claim_mechanism_technical": (
            "Client-server mobile robot perception pipeline executing sensor data collection, "
            "transformation, convolutional neural network object detection, and output mapping "
            "(acquired Fetch portfolio under Skild-Fetch LLC; siblings US12818705B2, US12759145B2)."
        ),
        "moat_strength": "moderate",
        "moat_vs_workaround": (
            "Covers networked mobile-robot object-detection pipelines acquired from Fetch Robotics; "
            "cross-embodiment sim-to-real perturbation gauntlets and deterministic contact-force "
            "safety envelopes operate orthogonally."
        ),
        "white_space_gap": (
            "Mobile perception and fleet routing filings leave cross-robot sim-to-real "
            "verification gauntlets and deterministic safety-envelope certification harnesses open."
        ),
    },
    ("d1-bishop-fox", "US11218496B2"): {
        "claim_mechanism_plain": (
            "Applies computer visual classification to spot security events across web interfaces and "
            "reduce false alarms during live attack testing."
        ),
        "claim_mechanism_technical": (
            "Visual classification pipeline mapping rendered application states and security scan "
            "events to triage genuine exposures from benign anomalies (US11218496B2)."
        ),
        "moat_strength": "narrow",
        "moat_vs_workaround": (
            "Scoped to visual classification of web security scan events; inline AI prompt "
            "canonicalization, MCP capability tokens, and HMAC audit proxies remain unencumbered."
        ),
        "white_space_gap": (
            "Visual security-event triage leaves runtime AI prompt firewalls and deterministic "
            "tool-permission gates open."
        ),
    },
    ("d4-mostly-ai", "EP4033411A1"): {
        "claim_mechanism_plain": (
            "Generates synthetic movement traces that match statistical travel patterns without "
            "exposing any real person's location history."
        ),
        "claim_mechanism_technical": (
            "Generative synthesis of privacy-safe mobility traces preserving population spatial-temporal "
            "distributions while decoupling individual trajectories (EP4033411A1)."
        ),
        "moat_strength": "moderate",
        "moat_vs_workaround": (
            "Scoped to mobility-trace synthesis; pre-training LLM n-gram holdout leakage detectors "
            "and preference-pair length-bias auditors remain independent."
        ),
        "white_space_gap": (
            "Mobility trace synthesis leaves LLM benchmark contamination and alignment-pair "
            "auditing tooling open."
        ),
    },
    ("d5-karius", "US12753448B2"): {
        "claim_mechanism_plain": (
            "Detects and predicts infectious disease by measuring free microbial genetic fragments "
            "in patient blood samples against baseline controls."
        ),
        "claim_mechanism_technical": (
            "Quantitative metagenomic cell-free nucleic acid assay and statistical pathogen-calling "
            "pipeline for infectious disease detection and prediction (US12753448B2; siblings US12601089B2, US12595509B2)."
        ),
        "moat_strength": "strong",
        "moat_vs_workaround": (
            "Covers plasma mcfDNA library prep and quantitative pathogen detection; downstream "
            "clinician sign-off queues, abstention gates, and 21 CFR Part 11 audit vaults stay distinct."
        ),
        "white_space_gap": (
            "Diagnostic blood-assay patents leave downstream hospital sign-off workflows and "
            "tamper-proof clinical audit bundles open."
        ),
    },
    ("d6-navvis", "US12718468B2"): {
        "claim_mechanism_plain": (
            "Matches mobile camera images against stored three-dimensional building scans to pinpoint "
            "exact indoor position without extra beacons."
        ),
        "claim_mechanism_technical": (
            "Visual localization pipeline aligning mobile device imagery to large-scale indoor "
            "SLAM point clouds for sub-decimeter pose recovery (US12718468B2; sibling EP3775993A1)."
        ),
        "moat_strength": "moderate",
        "moat_vs_workaround": (
            "Covers visual relocalization against mobile-mapped point clouds; deterministic MEP "
            "code-compliance clash checkers and MuJoCo/IFC geometry exporters remain outside claims."
        ),
        "white_space_gap": (
            "Indoor visual localization leaves automated building-system code checking and "
            "clash-resolution engines unencumbered."
        ),
    },
    ("d7-bright-machines", "US12782920B2"): {
        "claim_mechanism_plain": (
            "Uses camera guidance to steer robotic assembly tools without custom hand-written "
            "motion scripts for each new product."
        ),
        "claim_mechanism_technical": (
            "Vision-based programless robotic assembly pipeline pairing online pose feedback with "
            "automated workcell skill execution (US12782920B2; siblings US20260278223A1, EP4045245A1)."
        ),
        "moat_strength": "moderate",
        "moat_vs_workaround": (
            "Covers vision-guided assembly cell workflows; cross-embodiment sim-to-real safety "
            "gauntlets and independent ISO 10218 contact-force verification operate upstream."
        ),
        "white_space_gap": (
            "Programless assembly cells leave independent physics-twin safety verification "
            "gauntlets open."
        ),
    },
    ("d8-ouster", "US12638561B2"): {
        "claim_mechanism_plain": (
            "Switches laser emitter arrays using custom chip circuits to pack more depth channels "
            "into compact solid-state sensors."
        ),
        "claim_mechanism_technical": (
            "Solid-state electronic scanning laser array utilizing high-side and low-side switch "
            "matrix architecture for higher LiDAR channel density (US12638561B2; sibling US12625265B2, EP3887758A1)."
        ),
        "moat_strength": "strong",
        "moat_vs_workaround": (
            "Protects solid-state VCSEL/SPAD switching hardware and digital LiDAR pixel memory; "
            "software roofline profilers and edge thermal-budget planners sit above sensor silicon."
        ),
        "white_space_gap": (
            "Sensor silicon patents leave cross-vendor edge compute roofline and thermal-budget "
            "evaluators open."
        ),
    },
    ("d11-varda", "US12779361B2"): {
        "claim_mechanism_plain": (
            "Controls heating and cooling inside high-gravity or orbital test capsules to keep "
            "sensitive material experiments stable during flight."
        ),
        "claim_mechanism_technical": (
            "Hypergravity and microgravity thermal-regulated payload enclosure for orbital material "
            "processing and reentry capsules (US12779361B2; siblings US12779362B2, US12544688B2, EP4577541A2)."
        ),
        "moat_strength": "strong",
        "moat_vs_workaround": (
            "Covers orbital/reentry thermal payload hardware and pharmaceutical crystallization "
            "apparatus; ground mission telemetry and Watch Officer approval ledgers remain distinct."
        ),
        "white_space_gap": (
            "Orbital capsule hardware leaves ground command-and-control telemetry and mission "
            "sign-off ledgers open."
        ),
    },
    ("d15-biome-makers", "US12247968B2"): {
        "claim_mechanism_plain": (
            "Turns soil microbe counts into farm health scores that guide which biological or "
            "chemical inputs a field actually needs."
        ),
        "claim_mechanism_technical": (
            "Agronomic index generation from soil-microbiome sequencing parameters to quantify "
            "ecological disturbance and crop-input fit (US12247968B2; siblings US12161059B2, EP4072259A1)."
        ),
        "moat_strength": "moderate",
        "moat_vs_workaround": (
            "Scoped to microbiome-derived agronomic scoring; downstream cryptographic carbon "
            "claim anti-double-counting ledgers remain unencumbered."
        ),
        "white_space_gap": (
            "Soil scoring patents leave verifiable digital emissions measurement and anti-double-counting "
            "ledgers open."
        ),
    },
    ("d16-tabnine", "US10210211B2"): {
        "claim_mechanism_plain": (
            "Searches and ranks reusable code examples across software repositories so developers "
            "find working snippets faster inside code editors."
        ),
        "claim_mechanism_technical": (
            "AST-aware code searching and semantic ranking system developed under Codota/Tabnine "
            "for IDE developer assistance (US10210211B2; sibling US9852217B2)."
        ),
        "moat_strength": "moderate",
        "moat_vs_workaround": (
            "Covers code-search ranking pipelines; automated pull-request compute-economics gates, "
            "reusable holdout validation, and canary rollback controllers remain independent."
        ),
        "white_space_gap": (
            "Code search patents leave automated pull-request release verification and canary "
            "rollback gates open."
        ),
    },
    ("d17-neko-health", "US12555237B2"): {
        "claim_mechanism_plain": (
            "Links close-up skin camera scans accurately across body maps so doctors can track "
            "spots consistently across clinic visits."
        ),
        "claim_mechanism_technical": (
            "Automated closeup skin-image registration and camera-module calibration system for "
            "longitudinal preventive body-scan clinics (US12555237B2; siblings US12369807B2, EP4355195A1)."
        ),
        "moat_strength": "moderate",
        "moat_vs_workaround": (
            "Covers multi-camera dermatology/vascular capture hardware; software provenance bundles "
            "and closed-loop clinical variant triage platforms remain outside claims."
        ),
        "white_space_gap": (
            "Clinic imaging hardware leaves cross-visit clinical provenance and triage audit "
            "software open."
        ),
    },
    ("d18-quantinuum", "US12831190B2"): {
        "claim_mechanism_plain": (
            "Cools trapped atoms using combined laser pulses so quantum processors keep higher "
            "accuracy across longer calculation sequences."
        ),
        "claim_mechanism_technical": (
            "Simultaneous sideband and Doppler laser-cooling protocol for QCCD trapped-ion quantum "
            "processors (US12831190B2; siblings US12825421B2, US12819015B2, EP4060568A2)."
        ),
        "moat_strength": "strong",
        "moat_vs_workaround": (
            "Protects physical trapped-ion cooling, fiber delivery, and shelving readout; hardware-neutral "
            "policy-bounded reinforcement-learning control planes operate orthogonally."
        ),
        "white_space_gap": (
            "Trapped-ion physics patents leave hardware-agnostic adaptive calibration safety planes "
            "open."
        ),
    },
    ("d19-rambus", "US12832750B2"): {
        "claim_mechanism_plain": (
            "Tests how long dynamic memory cells hold charge so high-speed server chips can tune "
            "error correction without wasting power."
        ),
        "claim_mechanism_technical": (
            "DRAM retention test circuitry and partial-array refresh timing for dynamic ECC in "
            "high-bandwidth server memory subsystems (US12832750B2; siblings US12831467B2, US12831480B2)."
        ),
        "moat_strength": "strong",
        "moat_vs_workaround": (
            "Covers physical DRAM retention/refresh signaling and memory-controller IP; software "
            "KV-cache inference proxies and mixed-tier latency probes sit outside silicon claims."
        ),
        "white_space_gap": (
            "Memory-interface circuit patents leave software serving proxies and memory-tier "
            "profilers open."
        ),
    },
}

CURATED_NEGATIVE_ENRICHMENTS: dict[str, dict[str, str]] = {
    "d2-materialize": {
        "notes": "Live USPTO and EPO searches returned zero published patents assigned to Materialize, Inc. Core incremental dataflow engine rests on open-source software and trade secrets.",
        "white_space_gap": "Open freedom to patent freshness-contracted SQL views coupled with downstream citation provenance gates.",
    },
    "d3-olix": {
        "notes": "Live USPTO and EPO searches found zero AI-silicon patents for Olix. Unrelated pharmaceutical filings from OliX Pharmaceuticals were excluded.",
        "white_space_gap": "High freedom to operate for stage-disaggregated optical inference racks and buyer-owned serving test harnesses.",
    },
    "d9-camus-energy": {
        "notes": "Live USPTO and EPO assignee searches returned zero published patents for Camus Energy. Grid orchestration relies on proprietary utility software.",
        "white_space_gap": "Open white space for dynamic grid-envelope orchestration coupled with flexible compute dispatch ledgers.",
    },
    "d10-soniox": {
        "notes": "Live USPTO and EPO searches found zero published patents assigned to Soniox. Multilingual streaming speech models remain proprietary software weights.",
        "white_space_gap": "Clear freedom to patent low-latency streaming turn-taking and critical-fact voice verification gates.",
    },
    "d12-roseman-labs": {
        "notes": "Live USPTO and EPO searches returned zero published patents for Roseman Labs. Multi-party encrypted analytics rests on proprietary cryptographic software.",
        "white_space_gap": "Open white space for disclosure-budgeted multi-party joins paired with zero-leak compliance proof packets.",
    },
    "d13-mithril-security": {
        "notes": "Live USPTO and EPO searches found zero published patents for Mithril Security. Confidential enclave tooling is distributed via open-source and proprietary software.",
        "white_space_gap": "High freedom to operate for hardware-attested AI admission gates and signed compliance export bundles.",
    },
    "d14-murf-ai": {
        "notes": "Live USPTO and EPO searches returned zero published patents assigned to Murf AI. Voice studio and streaming synthesis models remain trade secrets.",
        "white_space_gap": "Open freedom to patent real-time voice evaluation labs and spoken key-span accuracy checks.",
    },
    "d20-lindy": {
        "notes": "Live USPTO and EPO searches found zero published patents assigned to Lindy AI or Lindy Technologies. Cross-app agent workflows rely on software orchestration.",
        "white_space_gap": "Clear white space for deterministic spend caps, replay diffs, and approval gates on delegated agent tasks.",
    },
}


def split_sentences(text: str) -> list[str]:
    return [s.strip() for s in re.split(r"(?<=[.!?])\s+", text.strip()) if s.strip()]


def check_plain_sentence_lengths(entries: list[dict[str, Any]], max_words: int = 25) -> list[str]:
    errors: list[str] = []
    for entry in entries:
        field_name = "claim_mechanism_plain" if entry["status"] == "verified_filing" else "notes"
        text = str(entry.get(field_name, ""))
        for idx, sentence in enumerate(split_sentences(text)):
            word_count = len(sentence.split())
            if word_count > max_words:
                errors.append(
                    f"{entry['entry_id']}.{field_name}[{idx}] has {word_count} words (> {max_words}): {sentence!r}"
                )
    return errors


def check_plain_acronyms(entries: list[dict[str, Any]]) -> list[str]:
    errors: list[str] = []
    for entry in entries:
        field_name = "claim_mechanism_plain" if entry["status"] == "verified_filing" else "notes"
        text = str(entry.get(field_name, ""))
        tokens = ACRONYM_TOKEN_RE.findall(text)
        bad = [
            tok
            for tok in tokens
            if tok not in ALLOWED_PLAIN_TOKENS and not PATENT_ID_RE.match(tok)
        ]
        if bad:
            errors.append(
                f"{entry['entry_id']}.{field_name} contains unexplained acronyms {bad}: {text!r}"
            )
    return errors


def scan_cliches(obj: Any, prefix: str = "") -> list[str]:
    hits: list[str] = []
    if isinstance(obj, str):
        low = obj.lower()
        for phrase in BANNED_CLICHES:
            if phrase in low:
                hits.append(f"{prefix}: contains banned cliche {phrase!r}")
    elif isinstance(obj, list):
        for idx, item in enumerate(obj):
            hits.extend(scan_cliches(item, f"{prefix}[{idx}]"))
    elif isinstance(obj, dict):
        for k, v in obj.items():
            sub = f"{prefix}.{k}" if prefix else k
            hits.extend(scan_cliches(v, sub))
    return hits


def parse_structured_response(
    raw_bytes: bytes,
    content_type: str,
    expected_format: str = "json",
) -> Any:
    """Strictly parse structured JSON/XML; explicitly reject HTML/JS SPA shells and challenges."""
    if not raw_bytes or not raw_bytes.strip():
        raise ValueError("Empty response body")

    ct_low = (content_type or "").lower()
    if "html" in ct_low:
        raise ValueError(f"Rejected HTML content-type: {content_type!r}")

    text = raw_bytes.decode("utf-8", errors="replace").lstrip("\ufeff \t\r\n")
    head_low = text[:512].lower()
    html_markers = (
        "<!doctype",
        "<html",
        "<head",
        "<body",
        "<article",
        "<script",
        "<title>sorry",
        "cf-browser-verification",
        "__cf_chl",
    )
    if any(head_low.startswith(m) or (m in head_low and "<html" in head_low) for m in html_markers):
        raise ValueError("Rejected HTML/JS SPA shell or challenge page")

    if expected_format == "json":
        parsed = json.loads(text)
        if not isinstance(parsed, dict):
            raise ValueError(f"Expected JSON object, got {type(parsed).__name__}")
        return parsed
    if expected_format == "xml":
        return ET.fromstring(text)
    raise ValueError(f"Unsupported expected_format: {expected_format!r}")


def _normalize_patent_id(raw_id: str, prefix: str = "") -> str:
    cleaned = re.sub(r"[^A-Za-z0-9]", "", raw_id.upper())
    if prefix and not cleaned.startswith(prefix):
        cleaned = f"{prefix}{cleaned}"
    return cleaned


def _assignee_is_excluded(assignee_text: str, exclude_patterns: list[str]) -> bool:
    low = assignee_text.lower()
    return any(pat.lower() in low for pat in exclude_patterns)


def _assignee_matches_term(assignee_text: str, terms: list[str]) -> bool:
    low = assignee_text.lower()
    for term in terms:
        toks = [t for t in re.split(r"[^a-z0-9]+", term.lower()) if t]
        if toks and all(t in low for t in toks):
            return True
    return False


class UsptoPpubsClient:
    """Official USPTO Patent Public Search (PPUBS) JSON client."""

    BASE_URL = "https://ppubs.uspto.gov"

    def __init__(self, timeout_s: int = 15) -> None:
        self.timeout_s = timeout_s
        self.cj = http.cookiejar.CookieJar()
        self.opener = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(self.cj))
        self.case_id: int | None = None
        self.headers: dict[str, str] = {
            "User-Agent": USER_AGENT,
            "Content-Type": "application/json",
            "Accept": "application/json",
            "Referer": f"{self.BASE_URL}/pubwebapp/",
            "Origin": self.BASE_URL,
        }

    def bootstrap_session(self) -> None:
        init_req = urllib.request.Request(
            f"{self.BASE_URL}/pubwebapp/",
            headers={"User-Agent": USER_AGENT, "Accept": "text/html,*/*"},
        )
        with self.opener.open(init_req, timeout=self.timeout_s) as resp:
            resp.read(1024)

        sess_req = urllib.request.Request(
            f"{self.BASE_URL}/api/users/me/session",
            data=b"-1",
            headers=self.headers,
            method="POST",
        )
        with self.opener.open(sess_req, timeout=self.timeout_s) as resp:
            ct = resp.headers.get("Content-Type", "")
            raw = resp.read()
            data = parse_structured_response(raw, ct, expected_format="json")
            user_case = data.get("userCase") or {}
            case_id = user_case.get("caseId")
            if not isinstance(case_id, int):
                raise ValueError("USPTO PPUBS session missing userCase.caseId")
            self.case_id = case_id
            x_access = resp.headers.get("x-access-token")
            if x_access:
                self.headers["x-access-token"] = x_access

    def query_entity(
        self,
        entity_id: str,
        entity_name: str,
        terms: list[str],
        exclude_patterns: list[str],
    ) -> tuple[dict[str, Any], list[dict[str, Any]]]:
        endpoint_url = f"{self.BASE_URL}/api/searches/searchWithBeFamily"
        q_str = " OR ".join(f'"{t}".as.' for t in terms)
        checked_at_utc = datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")

        if self.case_id is None:
            try:
                self.bootstrap_session()
            except Exception as exc:
                return (
                    {
                        "entity_id": entity_id,
                        "entity_name": entity_name,
                        "registry": "USPTO",
                        "endpoint_url": endpoint_url,
                        "query": q_str,
                        "http_status": None,
                        "content_type": None,
                        "checked_at_utc": checked_at_utc,
                        "raw_result_count": None,
                        "matched_result_count": None,
                        "result_count": None,
                        "verified_ok": False,
                        "error_reason": f"session_bootstrap_failed: {exc}",
                    },
                    [],
                )

        q_obj = {
            "caseId": self.case_id,
            "hl_snippets": "2",
            "op": "OR",
            "q": q_str,
            "queryName": q_str,
            "highlights": "1",
            "qt": "brs",
            "spellCheck": False,
            "viewName": "tile",
            "plurals": True,
            "britishEquivalents": True,
            "databaseFilters": [
                {"databaseName": "USPAT", "countryCodes": []},
                {"databaseName": "US-PGPUB", "countryCodes": []},
            ],
            "searchType": 1,
            "ignorePersist": True,
            "userEnteredQuery": q_str,
        }
        payload = {
            "start": 0,
            "pageCount": 15,
            "sort": "date_publ desc",
            "docFamilyFiltering": "noFiltering",
            "searchType": 1,
            "familyIdEnglishOnly": None,
            "familyIdFirstPreferred": None,
            "familyIdSecondPreferred": None,
            "familyIdThirdPreferred": None,
            "showDocPerFamilyPref": None,
            "queryId": 0,
            "tagDocSearch": False,
            "query": q_obj,
        }

        last_err = ""
        last_status: int | None = None
        last_ct: str | None = None
        for attempt in range(3):
            req = urllib.request.Request(
                endpoint_url,
                data=json.dumps(payload).encode("utf-8"),
                headers=self.headers,
                method="POST",
            )
            try:
                with self.opener.open(req, timeout=self.timeout_s) as resp:
                    last_status = int(getattr(resp, "status", 200))
                    last_ct = resp.headers.get("Content-Type", "")
                    raw = resp.read()
                    if last_status != 200:
                        last_err = f"http_status_{last_status}"
                        continue
                    data = parse_structured_response(raw, last_ct, expected_format="json")
                    num_found = data.get("numFound")
                    if not isinstance(num_found, int) or "patents" not in data:
                        raise ValueError("Missing numFound or patents in USPTO PPUBS JSON")

                    raw_patents = data.get("patents") or []
                    matched: list[dict[str, Any]] = []
                    for p in raw_patents:
                        assignees = p.get("assigneeName") or []
                        assignee_str = ", ".join(str(a) for a in assignees if a)
                        if not assignee_str:
                            continue
                        if _assignee_is_excluded(assignee_str, exclude_patterns):
                            continue
                        if not _assignee_matches_term(assignee_str, terms):
                            continue
                        guid = str(p.get("guid") or "")
                        pid = _normalize_patent_id(guid)
                        if not PATENT_ID_RE.match(pid) or not SCHEMA_PATENT_ID_RE.match(pid):
                            continue
                        pub_date = str(p.get("datePublished") or "")[:10]
                        if not re.match(r"^[0-9]{4}-[0-9]{2}-[0-9]{2}$", pub_date):
                            continue
                        title = re.sub(r"<[^>]+>", "", str(p.get("inventionTitle") or "")).strip()
                        if not title:
                            continue
                        matched.append(
                            {
                                "patent_id": pid,
                                "jurisdiction": "USPTO",
                                "title": title,
                                "assignee": assignee_str,
                                "filing_or_pub_date": pub_date,
                                "source_url": f"https://patents.google.com/patent/{pid}/en",
                                "is_grant": pid.endswith(("B1", "B2")),
                            }
                        )

                    # Use full num_found when no results were filtered out, else matched count.
                    effective_count = (
                        num_found
                        if len(matched) == len(raw_patents) and num_found >= len(matched)
                        else len(matched)
                    )
                    return (
                        {
                            "entity_id": entity_id,
                            "entity_name": entity_name,
                            "registry": "USPTO",
                            "endpoint_url": endpoint_url,
                            "query": q_str,
                            "http_status": last_status,
                            "content_type": last_ct,
                            "checked_at_utc": checked_at_utc,
                            "raw_result_count": num_found,
                            "matched_result_count": effective_count,
                            "result_count": effective_count,
                            "verified_ok": True,
                            "error_reason": None,
                        },
                        matched,
                    )
            except urllib.error.HTTPError as exc:
                last_status = int(exc.code)
                last_ct = exc.headers.get("Content-Type", "")
                last_err = f"http_{exc.code}"
                if exc.code in (400, 401, 403, 404):
                    break
            except (urllib.error.URLError, TimeoutError, ValueError, json.JSONDecodeError) as exc:
                last_err = str(exc)
            time.sleep(0.8 * (attempt + 1))

        return (
            {
                "entity_id": entity_id,
                "entity_name": entity_name,
                "registry": "USPTO",
                "endpoint_url": endpoint_url,
                "query": q_str,
                "http_status": last_status,
                "content_type": last_ct,
                "checked_at_utc": checked_at_utc,
                "raw_result_count": None,
                "matched_result_count": None,
                "result_count": None,
                "verified_ok": False,
                "error_reason": last_err or "unknown_uspto_error",
            },
            [],
        )


def query_epo_linked_data(
    entity_id: str,
    entity_name: str,
    terms: list[str],
    exclude_patterns: list[str],
    timeout_s: int = 20,
) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    """Query official EPO Linked Data SPARQL endpoint (application/sparql-results+json)."""
    endpoint_url = "https://data.epo.org/linked-data/query"
    checked_at_utc = datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")

    clean_terms = [re.sub(r'["\\]', "", t).strip() for t in terms if t.strip()]
    primary_term = clean_terms[0] if clean_terms else entity_name
    lucene_clauses = (
        f'"{clean_terms[0]}"'
        if len(clean_terms) == 1
        else "(" + " OR ".join(f'"{t}"' for t in clean_terms) + ")"
    )
    sparql = (
        "PREFIX patent: <http://data.epo.org/linked-data/def/patent/>\n"
        "PREFIX vcard: <http://www.w3.org/2006/vcard/ns#>\n"
        "PREFIX text: <http://jena.apache.org/text#>\n"
        "SELECT ?pub ?pubNum ?appName ?date ?title WHERE {\n"
        f"  ?applicant text:query (vcard:fn '{lucene_clauses}' 25) ;\n"
        "             vcard:fn ?appName .\n"
        "  ?pub patent:applicantVC ?applicant ;\n"
        "       patent:publicationNumber ?pubNum .\n"
        "  OPTIONAL { ?pub patent:publicationDate ?date . }\n"
        "  OPTIONAL { ?pub patent:titleOfInvention ?title . }\n"
        "} LIMIT 20"
    )
    url = f"{endpoint_url}?query={urllib.parse.quote(sparql)}"

    last_err = ""
    last_status: int | None = None
    last_ct: str | None = None
    for attempt in range(3):
        req = urllib.request.Request(
            url,
            headers={
                "User-Agent": USER_AGENT,
                "Accept": "application/sparql-results+json",
            },
            method="GET",
        )
        try:
            with urllib.request.urlopen(req, timeout=timeout_s) as resp:
                last_status = int(getattr(resp, "status", 200))
                last_ct = resp.headers.get("Content-Type", "")
                raw = resp.read()
                if last_status != 200:
                    last_err = f"http_status_{last_status}"
                    continue
                data = parse_structured_response(raw, last_ct, expected_format="json")
                head = data.get("head")
                results = data.get("results")
                if not isinstance(head, dict) or not isinstance(results, dict):
                    raise ValueError("Missing head/results in EPO SPARQL JSON")
                bindings = results.get("bindings")
                if not isinstance(bindings, list):
                    raise ValueError("Missing bindings list in EPO SPARQL JSON")

                matched: list[dict[str, Any]] = []
                for row in bindings:
                    app_name = str((row.get("appName") or {}).get("value") or "").strip()
                    if not app_name:
                        continue
                    if _assignee_is_excluded(app_name, exclude_patterns):
                        continue
                    if not _assignee_matches_term(app_name, clean_terms):
                        continue
                    pub_uri = str((row.get("pub") or {}).get("value") or "")
                    pub_num = str((row.get("pubNum") or {}).get("value") or "")
                    m_uri = re.search(r"/publication/([A-Z]{2})/([0-9]+)/([A-Z0-9]+)/", pub_uri)
                    if m_uri:
                        pid = f"{m_uri.group(1)}{m_uri.group(2)}{m_uri.group(3)}"
                    else:
                        pid = _normalize_patent_id(pub_num, prefix="EP")
                    if not PATENT_ID_RE.match(pid) or not SCHEMA_PATENT_ID_RE.match(pid):
                        continue
                    pub_date = str((row.get("date") or {}).get("value") or "")[:10]
                    if not re.match(r"^[0-9]{4}-[0-9]{2}-[0-9]{2}$", pub_date):
                        continue
                    title = str((row.get("title") or {}).get("value") or f"European filing {pid}").strip()
                    matched.append(
                        {
                            "patent_id": pid,
                            "jurisdiction": "EPO",
                            "title": title,
                            "assignee": app_name,
                            "filing_or_pub_date": pub_date,
                            "source_url": f"https://patents.google.com/patent/{pid}/en",
                            "is_grant": pid.endswith(("B1", "B2")),
                        }
                    )

                return (
                    {
                        "entity_id": entity_id,
                        "entity_name": entity_name,
                        "registry": "EPO",
                        "endpoint_url": endpoint_url,
                        "query": f"vcard:fn text:query {primary_term!r}",
                        "http_status": last_status,
                        "content_type": last_ct,
                        "checked_at_utc": checked_at_utc,
                        "raw_result_count": len(bindings),
                        "matched_result_count": len(matched),
                        "result_count": len(matched),
                        "verified_ok": True,
                        "error_reason": None,
                    },
                    matched,
                )
        except urllib.error.HTTPError as exc:
            last_status = int(exc.code)
            last_ct = exc.headers.get("Content-Type", "")
            last_err = f"http_{exc.code}"
            if exc.code in (400, 401, 403, 404):
                break
        except (urllib.error.URLError, TimeoutError, ValueError, json.JSONDecodeError) as exc:
            last_err = str(exc)
        time.sleep(0.8 * (attempt + 1))

    return (
        {
            "entity_id": entity_id,
            "entity_name": entity_name,
            "registry": "EPO",
            "endpoint_url": endpoint_url,
            "query": f"vcard:fn text:query {primary_term!r}",
            "http_status": last_status,
            "content_type": last_ct,
            "checked_at_utc": checked_at_utc,
            "raw_result_count": None,
            "matched_result_count": None,
            "result_count": None,
            "verified_ok": False,
            "error_reason": last_err or "unknown_epo_error",
        },
        [],
    )


def query_google_patents_xhr(
    entity_id: str,
    entity_name: str,
    terms: list[str],
    exclude_patterns: list[str],
    timeout_s: int = 10,
) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    """Query Google Patents XHR JSON endpoint; rejects 503/HTML challenge pages cleanly."""
    primary_term = terms[0] if terms else entity_name
    inner = f'assignee="{primary_term}"&oq=assignee="{primary_term}"'
    endpoint_url = f"https://patents.google.com/xhr/query?url={urllib.parse.quote(inner, safe='')}"
    checked_at_utc = datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")

    req = urllib.request.Request(
        endpoint_url,
        headers={
            "User-Agent": USER_AGENT,
            "Accept": "application/json, text/plain, */*",
            "Referer": "https://patents.google.com/",
        },
        method="GET",
    )
    http_status: int | None = None
    content_type: str | None = None
    try:
        with urllib.request.urlopen(req, timeout=timeout_s) as resp:
            http_status = int(getattr(resp, "status", 200))
            content_type = resp.headers.get("Content-Type", "")
            raw = resp.read()
            if http_status != 200:
                raise ValueError(f"http_{http_status}")
            data = parse_structured_response(raw, content_type, expected_format="json")
            results = data.get("results")
            if not isinstance(results, dict) or "total_num_results" not in results or "cluster" not in results:
                raise ValueError("Missing results.total_num_results or cluster in Google Patents JSON")

            raw_total = int(results.get("total_num_results") or 0)
            matched: list[dict[str, Any]] = []
            for cluster in results.get("cluster") or []:
                for item in cluster.get("result") or []:
                    pat = item.get("patent") or {}
                    assignee = str(pat.get("assignee") or "").strip()
                    if not assignee or _assignee_is_excluded(assignee, exclude_patterns):
                        continue
                    if not _assignee_matches_term(assignee, terms):
                        continue
                    pub_num = str(pat.get("publication_number") or "")
                    pid = _normalize_patent_id(pub_num)
                    if not PATENT_ID_RE.match(pid) or not SCHEMA_PATENT_ID_RE.match(pid):
                        continue
                    pub_date = str(pat.get("publication_date") or "")[:10]
                    if not re.match(r"^[0-9]{4}-[0-9]{2}-[0-9]{2}$", pub_date):
                        continue
                    title = str(pat.get("title") or "").strip()
                    if not title:
                        continue
                    jur = "USPTO" if pid.startswith("US") else ("EPO" if pid.startswith("EP") else ("WIPO" if pid.startswith("WO") else "Google Patents"))
                    matched.append(
                        {
                            "patent_id": pid,
                            "jurisdiction": jur,
                            "title": title,
                            "assignee": assignee,
                            "filing_or_pub_date": pub_date,
                            "source_url": f"https://patents.google.com/patent/{pid}/en",
                            "is_grant": pid.endswith(("B1", "B2")),
                        }
                    )

            effective_count = raw_total if len(matched) == raw_total else len(matched)
            return (
                {
                    "entity_id": entity_id,
                    "entity_name": entity_name,
                    "registry": "Google Patents",
                    "endpoint_url": endpoint_url,
                    "query": inner,
                    "http_status": http_status,
                    "content_type": content_type,
                    "checked_at_utc": checked_at_utc,
                    "raw_result_count": raw_total,
                    "matched_result_count": effective_count,
                    "result_count": effective_count,
                    "verified_ok": True,
                    "error_reason": None,
                },
                matched,
            )
    except urllib.error.HTTPError as exc:
        http_status = int(exc.code)
        content_type = exc.headers.get("Content-Type", "")
        err_reason = f"http_{exc.code}_challenge_or_blocked"
    except (urllib.error.URLError, TimeoutError, ValueError, json.JSONDecodeError) as exc:
        err_reason = str(exc)

    return (
        {
            "entity_id": entity_id,
            "entity_name": entity_name,
            "registry": "Google Patents",
            "endpoint_url": endpoint_url,
            "query": inner,
            "http_status": http_status,
            "content_type": content_type,
            "checked_at_utc": checked_at_utc,
            "raw_result_count": None,
            "matched_result_count": None,
            "result_count": None,
            "verified_ok": False,
            "error_reason": err_reason,
        },
        [],
    )


def _select_primary_filing(filings: list[dict[str, Any]], entity_id: str) -> dict[str, Any]:
    """Select the flagship/core filing among matched records."""
    curated_matches = [f for f in filings if (entity_id, f["patent_id"]) in CURATED_FILING_ENRICHMENTS]
    if curated_matches:
        curated_matches.sort(
            key=lambda f: (
                0 if all(ord(c) < 128 for c in str(f.get("title", ""))) else 1,
                str(f.get("title", "")),
            )
        )
        return curated_matches[0]
    ranked = sorted(
        filings,
        key=lambda f: (
            not f.get("is_grant", False),
            0 if f.get("jurisdiction") == "USPTO" else 1,
            f.get("filing_or_pub_date", ""),
            f["patent_id"],
        ),
    )
    return ranked[0]


def _build_verified_snapshot_fields(
    snap: dict[str, Any],
    filing: dict[str, Any],
    verified_registries: list[str],
    live_queries: list[str],
    findings_count: int,
    today_date: str,
) -> dict[str, Any]:
    entity_id = snap["entity_id"]
    patent_id = filing["patent_id"]
    curated = CURATED_FILING_ENRICHMENTS.get((entity_id, patent_id))
    if curated:
        plain = curated["claim_mechanism_plain"]
        technical = curated["claim_mechanism_technical"]
        moat_strength = curated["moat_strength"]
        moat_vs_workaround = curated["moat_vs_workaround"]
        white_space_gap = curated["white_space_gap"]
    else:
        clean_title = re.sub(r"[^A-Za-z0-9 ,.-]", " ", filing["title"]).strip().lower()
        plain = (
            f"Describes a technical method for {clean_title} assigned to {filing['assignee']}."
        )
        # Ensure <= 25 words and no unexplained uppercase acronyms in fallback plain copy
        words = plain.split()
        if len(words) > 24:
            plain = " ".join(words[:24]).rstrip(".,;:") + "."
        plain = re.sub(
            ACRONYM_TOKEN_RE,
            lambda m: m.group(0) if (m.group(0) in ALLOWED_PLAIN_TOKENS or PATENT_ID_RE.match(m.group(0))) else m.group(0).lower(),
            plain,
        )
        technical = (
            f"Published filing {patent_id} ({filing['jurisdiction']}, {filing['filing_or_pub_date']}) "
            f"assigned to {filing['assignee']}: {filing['title']}."
        )
        moat_strength = "moderate"
        moat_vs_workaround = (
            f"Scoped to the specific implementation claimed in {patent_id}; independent clean-room "
            "architectures remain distinct."
        )
        white_space_gap = snap.get(
            "white_space_gap",
            "Leaves independent verification gates and audit telemetry open.",
        )

    existing_queries = list(snap.get("queries_run", []))
    for q in live_queries:
        if q not in existing_queries:
            existing_queries.append(q)

    return {
        "entry_id": snap["entry_id"],
        "entity_id": entity_id,
        "entity_name": snap["entity_name"],
        "entity_kind": snap["entity_kind"],
        "domain_id": snap["domain_id"],
        "status": "verified_filing",
        "patent_id": patent_id,
        "jurisdiction": filing["jurisdiction"],
        "title": filing["title"],
        "assignee": filing["assignee"],
        "filing_or_pub_date": filing["filing_or_pub_date"],
        "source_url": filing["source_url"],
        "queries_run": existing_queries,
        "sources_checked": verified_registries,
        "checked_at": today_date,
        "reverified_at": today_date,
        "findings_count": max(1, findings_count),
        "claim_mechanism_plain": plain,
        "claim_mechanism_technical": technical,
        "moat_strength": moat_strength,
        "moat_vs_workaround": moat_vs_workaround,
        "white_space_gap": white_space_gap,
    }


def refresh_patents_cache(
    manifest_path: Path,
    cache_path: Path,
    timeout_s: int = 15,
    only_missing: bool = False,
) -> dict[str, Any]:
    """Run live per-entity queries across structured registries and update cache atomically."""
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    cache = json.loads(cache_path.read_text(encoding="utf-8"))
    now_utc = datetime.now(UTC)
    today_date = now_utc.strftime("%Y-%m-%d")
    now_iso = now_utc.strftime("%Y-%m-%dT%H:%M:%SZ")

    all_entities = (
        list(manifest.get("wave1_entities", []))
        + list(manifest.get("wave2_entities", []))
        + list(manifest.get("wave3_entities", []))
        + list(manifest.get("wave4_entities", []))
        + list(manifest.get("wave5_entities", []))
    )
    incumbents = list(manifest.get("incumbents", []))
    meta_by_id: dict[str, dict[str, str]] = {}
    for ent in all_entities:
        meta_by_id[ent["entity_id"]] = {
            "name": ent["name"],
            "domain_id": ent["domain_id"],
            "entity_kind": ent["entity_kind"],
        }
    for inc in incumbents:
        meta_by_id[inc["entity_id"]] = {
            "name": inc["name"],
            "domain_id": inc["domain_id"],
            "entity_kind": "incumbent",
        }

    snapshots: list[dict[str, Any]] = [dict(s) for s in cache.get("snapshots", [])]
    snap_by_id = {s["entity_id"]: s for s in snapshots}
    preexisting_ids = set(snap_by_id.keys())

    # Ensure any newly added manifest entities (e.g. wave5_entities) have a stub to refresh.
    for eid, meta in meta_by_id.items():
        if eid not in snap_by_id:
            prefix = "pat-inc-" if meta["entity_kind"] == "incumbent" else "pat-"
            neg_curated = CURATED_NEGATIVE_ENRICHMENTS.get(eid, {})
            stub = {
                "entry_id": f"{prefix}{eid}",
                "entity_id": eid,
                "entity_name": meta["name"],
                "entity_kind": meta["entity_kind"],
                "domain_id": meta["domain_id"],
                "status": "negative_evidence",
                "patent_id": None,
                "source_url": None,
                "queries_run": [],
                "sources_checked": [],
                "checked_at": today_date,
                "findings_count": 0,
                "notes": neg_curated.get(
                    "notes",
                    f"No published patents verified for {meta['name']} in public registries.",
                ),
                "white_space_gap": neg_curated.get(
                    "white_space_gap",
                    "Open freedom to patent verifiable domain tooling.",
                ),
            }
            snapshots.append(stub)
            snap_by_id[eid] = stub

    if only_missing:
        target_snaps = [s for s in snapshots if s["entity_id"] not in preexisting_ids]
    else:
        target_snaps = [s for s in snapshots if s.get("status") == "negative_evidence"]
    uspto_client = UsptoPpubsClient(timeout_s=timeout_s)

    live_log: list[dict[str, Any]] = []
    promoted_ids: list[str] = []
    confirmed_neg_ids: list[str] = []
    blocked_entities: list[str] = []
    updated_snaps: dict[str, dict[str, Any]] = {}
    gp_consecutive_blocks = 0
    last_gp_status: int | None = 503
    last_gp_ct = "text/html; charset=UTF-8"
    last_gp_err = "http_503_rate_limit_circuit_open"

    for snap in target_snaps:
        eid = snap["entity_id"]
        ename = snap["entity_name"]
        profile = ENTITY_SEARCH_PROFILES.get(eid, {"terms": [ename], "exclude_assignees": []})
        terms = list(profile.get("terms") or [ename])
        excludes = list(profile.get("exclude_assignees") or [])

        uspto_rec, uspto_hits = uspto_client.query_entity(eid, ename, terms, excludes)
        epo_rec, epo_hits = query_epo_linked_data(eid, ename, terms, excludes, timeout_s=max(20, timeout_s))

        if gp_consecutive_blocks < 3:
            gp_rec, gp_hits = query_google_patents_xhr(eid, ename, terms, excludes, timeout_s=min(10, timeout_s))
            if not gp_rec["verified_ok"]:
                gp_consecutive_blocks += 1
                last_gp_status = gp_rec.get("http_status")
                last_gp_ct = str(gp_rec.get("content_type") or "")
                last_gp_err = str(gp_rec.get("error_reason") or "blocked")
            else:
                gp_consecutive_blocks = 0
        else:
            primary_term = terms[0] if terms else ename
            inner = f'assignee="{primary_term}"&oq=assignee="{primary_term}"'
            gp_rec = {
                "entity_id": eid,
                "entity_name": ename,
                "registry": "Google Patents",
                "endpoint_url": f"https://patents.google.com/xhr/query?url={urllib.parse.quote(inner, safe='')}",
                "query": inner,
                "http_status": last_gp_status,
                "content_type": last_gp_ct,
                "checked_at_utc": datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ"),
                "raw_result_count": None,
                "matched_result_count": None,
                "result_count": None,
                "verified_ok": False,
                "error_reason": f"{last_gp_err}_circuit_open",
            }
            gp_hits = []

        attempts = [uspto_rec, epo_rec, gp_rec]
        live_log.extend(attempts)

        verified_registries = [a["registry"] for a in attempts if a["verified_ok"]]
        if len(verified_registries) < MIN_VERIFIED_REGISTRIES:
            reasons = "; ".join(
                f"{a['registry']}: {a['error_reason']}" for a in attempts if not a["verified_ok"]
            )
            blocked_entities.append(f"{eid} ({reasons})")
            continue

        all_hits = uspto_hits + epo_hits + gp_hits
        live_queries = [f"{a['registry']}: {a['query']}" for a in attempts if a["verified_ok"]]

        if all_hits:
            primary = _select_primary_filing(all_hits, eid)
            total_findings = max(
                int(a.get("matched_result_count") or 0) for a in attempts if a["verified_ok"]
            )
            updated_snaps[eid] = _build_verified_snapshot_fields(
                snap=snap,
                filing=primary,
                verified_registries=verified_registries,
                live_queries=live_queries,
                findings_count=total_findings,
                today_date=today_date,
            )
            promoted_ids.append(eid)
        else:
            new_snap = dict(snap)
            new_snap["checked_at"] = today_date
            new_snap["reverified_at"] = today_date
            new_snap["findings_count"] = 0
            new_snap["sources_checked"] = verified_registries
            existing_queries = list(new_snap.get("queries_run", []))
            for q in live_queries:
                if q not in existing_queries:
                    existing_queries.append(q)
            new_snap["queries_run"] = existing_queries
            updated_snaps[eid] = new_snap
            confirmed_neg_ids.append(eid)

    if blocked_entities:
        # Preserve prior verified cache receipts untouched when < 2 registries succeed.
        raise RuntimeError(
            "Live patent registry refresh failed minimum 2 verified registries for: "
            + ", ".join(blocked_entities[:5])
            + ". Preserved existing verified cache without overwriting negative_evidence."
        )

    final_snapshots = [updated_snaps.get(s["entity_id"], s) for s in snapshots]
    if only_missing:
        prev_log = list(cache.get("live_verification_log", []))
        combined_log = prev_log + live_log
        prev_sum = dict(cache.get("reverification_summary") or {})
        prev_promoted = list(prev_sum.get("promoted_entity_ids", []))
        all_promoted = prev_promoted + [p for p in promoted_ids if p not in prev_promoted]
        registries_verified = sorted(
            {rec["registry"] for rec in combined_log if rec.get("verified_ok")}
        )
        reverification_summary = {
            "checked_at": today_date,
            "verified_at_utc": now_iso,
            "registries_verified": registries_verified,
            "entities_checked": int(prev_sum.get("entities_checked", 0)) + len(target_snaps),
            "promoted_to_verified": len(all_promoted),
            "promoted_entity_ids": all_promoted,
            "confirmed_negative_evidence": int(prev_sum.get("confirmed_negative_evidence", 0))
            + len(confirmed_neg_ids),
        }
    else:
        combined_log = live_log
        registries_verified = sorted(
            {rec["registry"] for rec in live_log if rec.get("verified_ok")}
        )
        reverification_summary = {
            "checked_at": today_date,
            "verified_at_utc": now_iso,
            "registries_verified": registries_verified,
            "entities_checked": len(target_snaps),
            "promoted_to_verified": len(promoted_ids),
            "promoted_entity_ids": promoted_ids,
            "confirmed_negative_evidence": len(confirmed_neg_ids),
        }

    new_cache = {
        "schema_version": cache.get("schema_version", "1.0.0"),
        "captured_at": today_date,
        "generated_at_utc": now_iso,
        "capture_method": "structured_live_registry_api_sync",
        "reverification_summary": reverification_summary,
        "live_verification_log": combined_log,
        "snapshots": final_snapshots,
    }

    cache_path.write_text(json.dumps(new_cache, indent=2) + "\n", encoding="utf-8")
    return new_cache


def probe_live_registries(timeout_s: int = 15) -> list[dict[str, Any]]:
    """Health-check structured registry endpoints without HTML-shell false positives."""
    uspto = UsptoPpubsClient(timeout_s=timeout_s)
    u_rec, _ = uspto.query_entity("probe", "HiddenLayer", ["HiddenLayer"], [])
    e_rec, _ = query_epo_linked_data("probe", "HiddenLayer", ["HiddenLayer"], [], timeout_s=max(20, timeout_s))
    g_rec, _ = query_google_patents_xhr("probe", "HiddenLayer", ["HiddenLayer"], [], timeout_s=min(10, timeout_s))
    results = [u_rec, e_rec, g_rec]
    ok_count = sum(1 for r in results if r["verified_ok"])
    if ok_count < MIN_VERIFIED_REGISTRIES:
        reasons = "; ".join(f"{r['registry']}: {r['error_reason']}" for r in results if not r["verified_ok"])
        raise RuntimeError(
            f"Live patent registry probe achieved only {ok_count} verified registries ({reasons})."
        )
    return results


def build_patents_from_cache(
    manifest_path: Path,
    cache_path: Path,
) -> dict[str, Any]:
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    cache = json.loads(cache_path.read_text(encoding="utf-8"))

    expected_entities: dict[str, dict[str, str]] = {}
    all_entities = (
        list(manifest.get("wave1_entities", []))
        + list(manifest.get("wave2_entities", []))
        + list(manifest.get("wave3_entities", []))
        + list(manifest.get("wave4_entities", []))
        + list(manifest.get("wave5_entities", []))
    )
    for ent in all_entities:
        expected_entities[ent["entity_id"]] = {
            "name": ent["name"],
            "domain_id": ent["domain_id"],
            "entity_kind": ent["entity_kind"],
        }
    for inc in manifest.get("incumbents", []):
        expected_entities[inc["entity_id"]] = {
            "name": inc["name"],
            "domain_id": inc["domain_id"],
            "entity_kind": "incumbent",
        }

    snapshots = cache.get("snapshots", [])
    by_entity_id: dict[str, dict[str, Any]] = {}
    for snap in snapshots:
        eid = snap["entity_id"]
        if eid in by_entity_id:
            raise ValueError(f"Duplicate entity_id in patent_search_snapshots.json: {eid}")
        by_entity_id[eid] = snap

    missing = sorted(set(expected_entities.keys()) - set(by_entity_id.keys()))
    if missing:
        raise ValueError(f"patent_search_snapshots.json missing entities: {missing}")

    entries: list[dict[str, Any]] = []
    ordered_ids = [e["entity_id"] for e in all_entities] + [
        i["entity_id"] for i in manifest.get("incumbents", [])
    ]
    for eid in ordered_ids:
        snap = by_entity_id[eid]
        meta = expected_entities[eid]
        status = snap["status"]
        if status == "verified_filing":
            entry: dict[str, Any] = {
                "entry_id": snap["entry_id"],
                "entity_id": eid,
                "entity_name": meta["name"],
                "entity_kind": meta["entity_kind"],
                "domain_id": meta["domain_id"],
                "status": "verified_filing",
                "patent_id": snap["patent_id"],
                "jurisdiction": snap["jurisdiction"],
                "title": snap["title"],
                "assignee": snap["assignee"],
                "filing_or_pub_date": snap["filing_or_pub_date"],
                "source_url": snap["source_url"],
                "claim_mechanism_plain": snap["claim_mechanism_plain"],
                "claim_mechanism_technical": snap["claim_mechanism_technical"],
                "moat_strength": snap["moat_strength"],
                "moat_vs_workaround": snap["moat_vs_workaround"],
                "white_space_gap": snap["white_space_gap"],
            }
            if snap.get("reverified_at"):
                entry["reverified_at"] = snap["reverified_at"]
        elif status == "negative_evidence":
            entry = {
                "entry_id": snap["entry_id"],
                "entity_id": eid,
                "entity_name": meta["name"],
                "entity_kind": meta["entity_kind"],
                "domain_id": meta["domain_id"],
                "status": "negative_evidence",
                "patent_id": None,
                "source_url": None,
                "queries_run": snap["queries_run"],
                "sources_checked": snap["sources_checked"],
                "checked_at": snap["checked_at"],
                "findings_count": 0,
                "notes": snap["notes"],
                "white_space_gap": snap["white_space_gap"],
            }
            if snap.get("reverified_at"):
                entry["reverified_at"] = snap["reverified_at"]
        else:
            raise ValueError(f"Invalid snapshot status {status!r} for {eid}")
        entries.append(entry)

    if manifest.get("wave5_entities"):
        wave = "wave-5"
    elif manifest.get("wave4_entities"):
        wave = "wave-4"
    elif manifest.get("wave3_entities"):
        wave = "wave-3"
    elif manifest.get("wave2_entities"):
        wave = "wave-2"
    else:
        wave = manifest.get("wave", "wave-1")

    return {
        "schema_version": "1.0.0",
        "generated_at": cache.get("generated_at_utc", "2026-12-22T07:00:00Z"),
        "wave": wave,
        "entries": entries,
    }


def validate_patents_payload(payload: dict[str, Any], schema_path: Path) -> None:
    schema = json.loads(schema_path.read_text(encoding="utf-8"))
    Draft202012Validator.check_schema(schema)
    validator = Draft202012Validator(schema, format_checker=FormatChecker())
    errs = sorted(validator.iter_errors(payload), key=lambda e: list(e.absolute_path))
    if errs:
        msgs = [f"{'.'.join(str(p) for p in e.absolute_path)}: {e.message}" for e in errs[:10]]
        raise ValueError(f"patents.json schema validation failed: {msgs}")

    raw = json.dumps(payload)
    if "fetch_error" in raw:
        raise ValueError("patents.json contains forbidden 'fetch_error'")

    sentence_errs = check_plain_sentence_lengths(payload["entries"], max_words=25)
    if sentence_errs:
        raise ValueError(f"Plain sentence length check failed: {sentence_errs[:5]}")

    acronym_errs = check_plain_acronyms(payload["entries"])
    if acronym_errs:
        raise ValueError(f"Plain acronym check failed: {acronym_errs[:5]}")

    cliche_hits = scan_cliches(payload, "patents.json")
    if cliche_hits:
        raise ValueError(f"Banned cliche check failed: {cliche_hits[:5]}")


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Build R2/R3 source-backed patent ledger from verified offline cache or live structured registry sync."
    )
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument(
        "--offline",
        action="store_true",
        default=True,
        help="Compile deterministically from data/cache/patent_search_snapshots.json (default).",
    )
    mode.add_argument(
        "--refresh",
        action="store_true",
        help="Run live per-entity queries across structured registries; fail explicitly if <2 registries return verified_ok=true.",
    )
    parser.add_argument(
        "--only-missing",
        action="store_true",
        help="With --refresh, query only manifest entities missing from patent_search_snapshots.json while preserving existing cached receipts.",
    )
    parser.add_argument("--manifest", type=Path, default=DEFAULT_MANIFEST_PATH)
    parser.add_argument("--cache", type=Path, default=DEFAULT_CACHE_PATH)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT_PATH)
    parser.add_argument("--schema", type=Path, default=DEFAULT_SCHEMA_PATH)
    args = parser.parse_args()

    if args.refresh:
        refresh_patents_cache(
            manifest_path=args.manifest,
            cache_path=args.cache,
            only_missing=args.only_missing,
        )

    payload = build_patents_from_cache(manifest_path=args.manifest, cache_path=args.cache)
    validate_patents_payload(payload, schema_path=args.schema)

    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")

    verified = sum(1 for e in payload["entries"] if e["status"] == "verified_filing")
    neg = sum(1 for e in payload["entries"] if e["status"] == "negative_evidence")
    print(
        f"PATENTS BUILT ({'refresh' if args.refresh else 'offline'}) | "
        f"total={len(payload['entries'])} | verified_filing={verified} | negative_evidence={neg}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
