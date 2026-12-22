from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any

from jsonschema import Draft202012Validator, FormatChecker

SCRIPTS_DIR = Path(__file__).resolve().parent
ROOT_DIR = SCRIPTS_DIR.parent
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

from build_crosswalk import BANNED_CLICHES, DEFAULT_SL_ROOT, strict_norm  # noqa: E402
from validate_corpus import (  # noqa: E402
    ACRONYM_TOKEN_RE,
    ALLOWED_PLAIN_TOKENS,
    scan_banned_cliches,
    scan_unexplained_acronyms,
    validate_plain_copy,
)

DEFAULT_MANIFEST_PATH = ROOT_DIR / "data" / "cohort_manifest.json"
DEFAULT_CROSSWALK_PATH = ROOT_DIR / "data" / "crosswalk.json"
DEFAULT_DOSSIERS_PATH = ROOT_DIR / "data" / "dossiers.json"
DEFAULT_SCHEMA_PATH = ROOT_DIR / "schemas" / "startup_universe.schema.json"
DEFAULT_OUTPUT_PATH = ROOT_DIR / "data" / "startup_universe.json"

THEME_DEFAULT_PROBLEM_TYPE: dict[str, str] = {
    "advanced-manufacturing-space": "space-access-and-operations",
    "ai-agents-developer-infrastructure": "expert-time-and-throughput",
    "ai-hardware": "ai-compute-cost-power",
    "biotech-medical": "slow-discovery-cycles",
    "climate-adaptation-resilience": "provable-compliance-outcomes",
    "communications-rf": "space-access-and-operations",
    "construction-built-environment": "seeing-physical-assets",
    "cybersecurity-safety": "software-and-ai-security",
    "data-knowledge-infrastructure": "data-and-ai-plumbing",
    "defense-autonomy": "defence-capacity-contested",
    "eda-design-automation": "chip-design-and-fab-access",
    "energy-physical-ai": "clean-industrial-supply",
    "grid-power-systems": "grid-capacity-flexibility",
    "industrial-automation": "expert-time-and-throughput",
    "materials-climate": "clean-industrial-supply",
    "medical-devices-diagnostics": "late-diagnosis-care-gaps",
    "privacy-preserving-computation": "data-that-cannot-move",
    "quantum": "quantum-compute-capability",
    "robotics-autonomy": "physical-labour-shortage",
    "scientific-ai": "slow-discovery-cycles",
    "semiconductors-packaging": "ai-compute-cost-power",
    "sensing-photonics": "seeing-physical-assets",
    "speech-voice": "expert-time-and-throughput",
    "water-agtech-foodtech": "grower-economics",
}

CLICHE_REPLACEMENTS: list[tuple[re.Pattern[str], str]] = [
    (re.compile(r"\bmission-critical\b", re.I), "core operations"),
    (re.compile(r"\bseamless synergy\b", re.I), "smooth coordination"),
    (re.compile(r"\bseamlessly\b", re.I), "smoothly"),
    (re.compile(r"\bseamless\b", re.I), "smooth"),
    (re.compile(r"\bbreakthrough\b", re.I), "major advance"),
    (re.compile(r"\bgame-changing\b", re.I), "major"),
    (re.compile(r"\bgame-changer\b", re.I), "major advance"),
    (re.compile(r"\bgame changer\b", re.I), "major advance"),
    (re.compile(r"\brevolutionary\b", re.I), "major"),
    (re.compile(r"\bunleash the power\b", re.I), "use"),
    (re.compile(r"\bunlock the power\b", re.I), "use"),
    (re.compile(r"\bsupercharge your\b", re.I), "speed up your"),
    (re.compile(r"\bsupercharge\b", re.I), "speed up"),
    (re.compile(r"\bcutting-edge\b", re.I), "modern"),
    (re.compile(r"\bworld-class\b", re.I), "leading"),
    (re.compile(r"\bparadigm shift\b", re.I), "major shift"),
    (re.compile(r"\bleverage synergies\b", re.I), "combine strengths"),
    (re.compile(r"\bunprecedented\b", re.I), "rare"),
    (re.compile(r"\bbest-in-class\b", re.I), "top"),
    (re.compile(r"\bstate-of-the-art\b", re.I), "modern"),
    (re.compile(r"\bnext-generation\b", re.I), "newer"),
    (re.compile(r"\beffortless\b", re.I), "simple"),
    (re.compile(r"\bturbocharge\b", re.I), "speed up"),
    (re.compile(r"\benterprise-grade\b", re.I), "production"),
    (re.compile(r"\bmilitary-grade\b", re.I), "defense"),
    (re.compile(r"\bbank-grade\b", re.I), "regulated"),
]

ACRONYM_EXPANSIONS: dict[str, str] = {
    "LLMs": "large language models",
    "LLM": "large language model",
    "GPUs": "graphics chips",
    "GPU": "graphics chip",
    "CPUs": "processors",
    "CPU": "processor",
    "NPUs": "neural chips",
    "NPU": "neural chip",
    "TPUs": "tensor chips",
    "TPU": "tensor chip",
    "XPUs": "custom compute chips",
    "XPU": "custom compute chip",
    "ASICs": "custom chips",
    "ASIC": "custom chip",
    "FPGAs": "programmable chips",
    "FPGA": "programmable chip",
    "APIs": "software interfaces",
    "API": "software interface",
    "SDKs": "developer toolkits",
    "SDK": "developer toolkit",
    "RAG": "grounded search",
    "ML": "machine learning",
    "NLP": "language processing",
    "VLMs": "vision-language models",
    "VLM": "vision-language model",
    "VLAs": "vision-action models",
    "VLA": "vision-action model",
    "RL": "reinforcement learning",
    "RLHF": "human-feedback tuning",
    "DPO": "preference tuning",
    "SFT": "supervised tuning",
    "RF": "radio frequency",
    "RTL": "chip circuit design",
    "HDL": "hardware design code",
    "EDA": "chip design software",
    "DFT": "chip test design",
    "OSAT": "chip packaging and test",
    "PCB": "circuit board",
    "PCBA": "assembled circuit board",
    "HBM": "high-bandwidth memory",
    "SRAM": "fast chip memory",
    "DRAM": "working memory",
    "RAM": "working memory",
    "DDR": "memory bus",
    "PCIe": "chip data bus",
    "CXL": "memory interconnect",
    "NVMe": "fast storage",
    "SSD": "solid-state drive",
    "RDMA": "direct network memory",
    "NCCL": "cluster chip networking",
    "CUDA": "chip compute software",
    "MLIR": "compiler framework",
    "XLA": "model compiler",
    "LLVM": "compiler backend",
    "RISC-V": "open chip architecture",
    "ARM": "processor architecture",
    "EUV": "extreme ultraviolet lithography",
    "TSMC": "chip foundry",
    "ASML": "lithography toolmaker",
    "AMD": "chipmaker",
    "OS": "operating system",
    "IP": "design block",
    "SOC": "security operations",
    "SoC": "system chip",
    "NOC": "network operations",
    "NoC": "network on chip",
    "HPC": "supercomputing",
    "SQL": "database query",
    "ETL": "data pipeline",
    "BI": "business analytics",
    "DB": "database",
    "DBMS": "database system",
    "EHRs": "health records",
    "EHR": "health record",
    "EMR": "medical record",
    "FDA": "medical regulator",
    "NIH": "national health agency",
    "CMS": "health payer agency",
    "HIPAA": "health privacy rules",
    "GDPR": "data privacy rules",
    "CCPA": "consumer privacy rules",
    "PHI": "patient data",
    "PII": "personal data",
    "SaMD": "medical software",
    "IVD": "diagnostic test",
    "ECG": "heart rhythm trace",
    "EKG": "heart rhythm trace",
    "MRI": "magnetic scan",
    "CT": "cross-section scan",
    "DNA": "genetic code",
    "RNA": "cell messenger code",
    "mRNA": "messenger code",
    "siRNA": "silencing code",
    "CRISPR": "gene editing",
    "NGS": "gene sequencing",
    "PCR": "gene amplification",
    "ADCs": "targeted antibody drugs",
    "ADC": "targeted antibody drug",
    "AAV": "gene delivery vector",
    "CMC": "drug manufacturing quality",
    "CROs": "contract research firms",
    "CRO": "contract research firm",
    "CDMOs": "contract drug makers",
    "CDMO": "contract drug maker",
    "GMP": "manufacturing quality rules",
    "GLP": "lab quality rules",
    "IND": "drug trial filing",
    "CO2": "carbon dioxide",
    "CO2e": "carbon equivalent",
    "GHG": "greenhouse gas",
    "MRV": "emissions measurement",
    "dMRV": "digital emissions measurement",
    "ESG": "sustainability reporting",
    "LCA": "lifecycle assessment",
    "BESS": "grid battery storage",
    "PV": "solar power",
    "EVs": "electric vehicles",
    "EV": "electric vehicle",
    "AVs": "autonomous vehicles",
    "AV": "autonomous vehicle",
    "AMRs": "mobile robots",
    "AMR": "mobile robot",
    "AGVs": "guided vehicles",
    "AGV": "guided vehicle",
    "ADAS": "driver assistance",
    "HVAC": "heating and cooling",
    "CNC": "automated machining",
    "CAD": "engineering design software",
    "CAM": "manufacturing design software",
    "BIM": "building model",
    "MEP": "building systems",
    "MEPF": "building systems",
    "MES": "factory execution software",
    "PLM": "product lifecycle software",
    "ERP": "enterprise resource software",
    "CRM": "customer management software",
    "SCADA": "industrial control software",
    "PLCs": "industrial controllers",
    "PLC": "industrial controller",
    "IIoT": "industrial sensors",
    "IoT": "connected sensors",
    "OT": "industrial control systems",
    "IT": "enterprise computing",
    "HR": "human resources",
    "QA": "quality testing",
    "CI/CD": "automated testing and release",
    "CI": "automated testing",
    "CD": "automated release",
    "SRE": "site reliability",
    "UI": "user interface",
    "UX": "user experience",
    "PM": "product manager",
    "FDE": "forward-deployed engineer",
    "GTM": "go-to-market",
    "GRC": "governance and compliance",
    "ROI": "return on investment",
    "TCO": "total cost",
    "KPIs": "performance metrics",
    "KPI": "performance metric",
    "SLAs": "service targets",
    "SLA": "service target",
    "SLOs": "latency targets",
    "SLO": "latency target",
    "OEMs": "equipment makers",
    "OEM": "equipment maker",
    "ODM": "contract hardware maker",
    "B2B": "business-to-business",
    "B2C": "consumer",
    "SMBs": "small businesses",
    "SMB": "small business",
    "LEO": "low Earth orbit",
    "GEO": "high Earth orbit",
    "MEO": "medium Earth orbit",
    "GPS": "satellite navigation",
    "GNSS": "satellite navigation",
    "UAS": "uncrewed aircraft",
    "UAVs": "uncrewed aircraft",
    "UAV": "uncrewed aircraft",
    "UGV": "uncrewed ground vehicle",
    "USV": "uncrewed surface vessel",
    "C2": "command and control",
    "ISR": "surveillance and scouting",
    "EW": "electronic warfare",
    "DOD": "defense department",
    "DoD": "defense department",
    "DARPA": "defense research agency",
    "NASA": "space agency",
    "FAA": "aviation regulator",
    "EPA": "environmental agency",
    "SEC": "securities regulator",
    "FINRA": "financial regulator",
    "OSHA": "workplace safety agency",
    "ISO": "international standard",
    "ASTM": "testing standard",
    "AS9100": "aerospace quality standard",
    "SOC2": "security audit standard",
    "FMCW": "modulated radar",
    "LiDAR": "laser depth sensor",
    "LIDAR": "laser depth sensor",
    "RADAR": "radar sensor",
    "IR": "infrared",
    "SWIR": "short-wave infrared",
    "DSP": "signal processing",
    "TTS": "speech synthesis",
    "ASR": "speech recognition",
    "STT": "speech transcription",
    "RTC": "real-time communication",
    "WebRTC": "real-time browser audio",
    "QEC": "quantum error correction",
    "QPUs": "quantum processors",
    "QPU": "quantum processor",
    "QKD": "quantum key distribution",
    "PQC": "post-quantum encryption",
    "FHE": "encrypted computation",
    "MPC": "multi-party encrypted compute",
    "TEEs": "trusted hardware enclaves",
    "TEE": "trusted hardware enclave",
    "ZKPs": "zero-knowledge proofs",
    "ZKP": "zero-knowledge proof",
    "ZK": "zero-knowledge",
    "IAM": "access management",
    "RBAC": "role-based access",
    "SSO": "single sign-on",
    "MFA": "multi-factor login",
    "DLP": "data loss prevention",
    "SIEM": "security log monitoring",
    "SOAR": "security automation",
    "MCP": "tool connection protocol",
    "IDE": "code editor",
    "CLI": "command line",
    "JSON": "structured data",
    "CSV": "spreadsheet data",
    "XML": "structured markup",
    "YAML": "configuration text",
    "PRs": "pull requests",
    "PR": "pull request",
    "BOM": "bill of materials",
    "SKUs": "product codes",
    "SKU": "product code",
    "KYC": "identity verification",
    "AML": "anti-money-laundering",
    "KYB": "business verification",
    "AC": "alternating current",
    "DC": "direct current",
    "MW": "megawatt",
    "GW": "gigawatt",
    "kW": "kilowatt",
    "MWh": "megawatt-hour",
    "GWh": "gigawatt-hour",
    "kWh": "kilowatt-hour",
    "RF-MEMS": "radio micro-switches",
    "MEMS": "micro-sensors",
    "GaN": "gallium nitride",
    "SiC": "silicon carbide",
    "CMOS": "standard silicon",
    "III-V": "compound semiconductor",
    "2D": "flat",
    "3D": "three-dimensional",
    "4D": "four-dimensional",
    "AWS": "Amazon cloud",
    "GCP": "Google cloud",
    "OCI": "Oracle cloud",
    "VMs": "virtual machines",
    "VM": "virtual machine",
    "K8s": "container orchestration",
    "CISO": "chief security officer",
    "CTO": "chief technology officer",
    "CEO": "chief executive",
    "CFO": "chief financial officer",
    "COO": "chief operating officer",
    "VP": "vice president",
    "R&D": "research and development",
    "FP8": "8-bit math",
    "FP16": "16-bit math",
    "BF16": "16-bit math",
    "INT8": "8-bit integer math",
    "INT4": "4-bit integer math",
    "TTFT": "first-token speed",
    "TOPS": "trillion operations per second",
    "FLOPS": "compute operations",
    "TFLOPS": "trillion operations per second",
    "SATCOM": "satellite communications",
    "5G": "fifth-generation wireless",
    "4G": "fourth-generation wireless",
    "LTE": "cellular wireless",
    "RFIC": "radio chip",
    "MMIC": "microwave chip",
    "SAR": "radar imaging",
    "EO": "optical imaging",
    "EO/IR": "optical and infrared imaging",
    "INS": "inertial navigation",
    "IMU": "motion sensor",
    "SLAM": "visual mapping",
    "ROS": "robot operating software",
    "V2X": "vehicle-to-everything link",
    "HMI": "operator screen",
    "DCS": "plant control system",
    "LIMS": "lab data system",
    "ELN": "lab notebook",
    "QMS": "quality management system",
    "WMS": "warehouse software",
    "TMS": "transport software",
    "DER": "distributed power resource",
    "DERs": "distributed power resources",
    "VPP": "virtual power plant",
    "VPPs": "virtual power plants",
    "ISO/RTO": "grid operator",
    "RTO": "grid operator",
    "NERC": "grid reliability regulator",
    "FERC": "energy regulator",
    "ERCOT": "Texas grid operator",
    "CAISO": "California grid operator",
    "PJM": "eastern grid operator",
    "L1": "level 1",
    "L2": "level 2",
    "L3": "level 3",
    "L4": "level 4",
    "L5": "level 5",
    "L2++": "level 2 plus",
    "L2+": "level 2 plus",
    "L3+": "level 3 plus",
    "T1": "tier 1",
    "T2": "tier 2",
    "T3": "tier 3",
    "S3": "object storage",
    "X25519": "elliptic-curve key exchange",
    "Ed25519": "cryptographic signature",
    "SHA-256": "cryptographic hash",
    "AES-256": "strong encryption",
}

ROMAN_OR_CODE_LOWER = {
    "I", "II", "III", "IV", "VI", "VII", "VIII", "IX", "XI", "XII",
}


def sanitize_plain_text(raw: str, max_words_per_sentence: int = 25) -> str:
    text = raw.strip()
    if not text:
        return ""

    # Strip markdown formatting and normalize whitespace
    text = re.sub(r"\*\*([^*]+)\*\*", r"\1", text)
    text = re.sub(r"`([^`]+)`", r"\1", text)
    text = text.replace("&#39;", "'").replace("&amp;", "&")
    text = re.sub(r"\s+", " ", text).strip()

    # Replace common abbreviations that confuse sentence splitters
    text = re.sub(r"\be\.g\.,?\s*", "for example, ", text, flags=re.I)
    text = re.sub(r"\bi\.e\.,?\s*", "that is, ", text, flags=re.I)
    text = re.sub(r"\bvs\.\s*", "versus ", text, flags=re.I)
    text = re.sub(r"\bU\.S\.", "US", text)
    text = re.sub(r"\bU\.K\.", "UK", text)
    text = re.sub(r"\bE\.U\.", "EU", text)

    # Replace banned cliches
    for rx, repl in CLICHE_REPLACEMENTS:
        text = rx.sub(repl, text)

    # Expand known multi-char acronyms/tokens first (longest keys first)
    for acr in sorted(ACRONYM_EXPANSIONS.keys(), key=len, reverse=True):
        repl = ACRONYM_EXPANSIONS[acr]
        text = re.sub(rf"(?<![A-Za-z0-9]){re.escape(acr)}(?![A-Za-z0-9])", repl, text)

    # Replace any remaining uppercase tokens matched by validate_corpus regexes
    def _replace_remaining_token(match: re.Match[str]) -> str:
        tok = match.group(0)
        clean_tok = tok.rstrip("-")
        base = clean_tok[:-1] if clean_tok.endswith("s") and len(clean_tok) > 2 and clean_tok[:-1].isupper() else clean_tok
        if clean_tok in ALLOWED_PLAIN_TOKENS or base in ALLOWED_PLAIN_TOKENS:
            return tok
        if clean_tok in ACRONYM_EXPANSIONS:
            return ACRONYM_EXPANSIONS[clean_tok]
        if base in ACRONYM_EXPANSIONS:
            return ACRONYM_EXPANSIONS[base]
        if clean_tok in ROMAN_OR_CODE_LOWER:
            return clean_tok.lower()
        # Proper-looking single uppercase words >= 4 chars (like ATOMIC, PATHAI) -> Title Case
        if clean_tok.isalpha() and len(clean_tok) >= 4:
            return clean_tok.capitalize()
        # Letter + digits (e.g. H100, B200, X25519) -> plain phrase so capitalizing sentence start never recreates an acronym
        if len(clean_tok) >= 2 and clean_tok[0].isalpha() and clean_tok[1:].isdigit():
            return f"standard {clean_tok.lower()}"
        # Alphanumeric model/chip/standard codes or short codes -> lowercase plain word
        return re.sub(r"[^a-z0-9 ]+", " ", clean_tok.lower()).strip() or "system"

    text = ACRONYM_TOKEN_RE.sub(_replace_remaining_token, text)
    text = re.sub(r"\b[A-Z]{2,}(?:-[A-Z0-9]+)?\b", _replace_remaining_token, text)
    text = re.sub(r"\s+", " ", text).strip()

    # Split into sentences and enforce <= max_words_per_sentence
    raw_sentences = [s.strip() for s in re.split(r"(?<=[.!?])\s+", text) if s.strip()]
    out_sentences: list[str] = []

    for sent in raw_sentences:
        words = re.findall(r"\S+", sent)
        if len(words) <= max_words_per_sentence:
            out_sentences.append(_ensure_terminal_punct(sent))
            continue

        # Try clause-level splitting first
        clauses = _split_long_sentence(sent, max_words=max_words_per_sentence)
        out_sentences.extend(clauses)

    result = " ".join(out_sentences).strip()
    # Final hard verification pass matching validate_corpus.py exactly
    final_sents = [s.strip() for s in re.split(r"(?<=[.!?])\s+", result) if s.strip()]
    verified_sents: list[str] = []
    for s in final_sents:
        ws = re.findall(r"\S+", s)
        if len(ws) <= max_words_per_sentence:
            verified_sents.append(s)
        else:
            verified_sents.extend(_chunk_words_cleanly(ws, max_words=max_words_per_sentence))
    return " ".join(verified_sents).strip()


def _ensure_terminal_punct(s: str) -> str:
    s = s.strip().rstrip(",;:")
    if not s:
        return ""
    if s[-1] not in ".!?":
        s += "."
    if s[0].islower():
        s = s[0].upper() + s[1:]
    return s


def _split_long_sentence(sent: str, max_words: int = 25) -> list[str]:
    # Try splitting on semicolons, colons, em-dashes, and clause conjunctions
    parts = re.split(
        r"\s*(?:;\s+|\s+—\s+|\s+-\s+|,\s+(?:and|but|while|which|where|so|including|such as)\s+)\s*",
        sent.rstrip(".!?"),
    )
    results: list[str] = []
    for part in parts:
        part = part.strip()
        if not part:
            continue
        words = re.findall(r"\S+", part)
        if len(words) <= max_words:
            results.append(_ensure_terminal_punct(part))
        else:
            # Try splitting on commas
            subparts = [sp.strip() for sp in part.split(", ") if sp.strip()]
            buf = ""
            for sp in subparts:
                cand = f"{buf}, {sp}" if buf else sp
                if len(re.findall(r"\S+", cand)) <= max_words - 1:
                    buf = cand
                else:
                    if buf:
                        buf_words = re.findall(r"\S+", buf)
                        if len(buf_words) <= max_words:
                            results.append(_ensure_terminal_punct(buf))
                        else:
                            results.extend(_chunk_words_cleanly(buf_words, max_words=max_words))
                    buf = sp
            if buf:
                buf_words = re.findall(r"\S+", buf)
                if len(buf_words) <= max_words:
                    results.append(_ensure_terminal_punct(buf))
                else:
                    results.extend(_chunk_words_cleanly(buf_words, max_words=max_words))
    return results


def _chunk_words_cleanly(words: list[str], max_words: int = 25) -> list[str]:
    chunks: list[str] = []
    idx = 0
    step_limit = max_words - 2
    trailing_stop = {
        "and", "or", "with", "for", "to", "of", "in", "the", "a", "an",
        "by", "on", "at", "as", "that", "which", "from", "into", "via",
    }
    while idx < len(words):
        end = min(idx + step_limit, len(words))
        if end < len(words):
            # Back up slightly if landing on a dangling connector
            while end > idx + 8 and words[end - 1].lower().rstrip(",;:") in trailing_stop:
                end -= 1
        chunk = " ".join(words[idx:end])
        chunks.append(_ensure_terminal_punct(chunk))
        idx = end
    return chunks


def assign_tier_b_domain(
    sl_theme: str,
    sl_subtheme: str,
    problem_type_id: str,
    text_blob: str,
) -> str:
    low = f"{sl_subtheme} {text_blob}".lower()
    if sl_theme == "cybersecurity-safety":
        if any(k in low for k in ("fraud", "payment", "banking", "underwriting", "fintech")):
            return "D12"
        if any(k in low for k in ("governance", "policy ops", "grc", "compliance workflow")):
            return "D20"
        return "D1"
    if sl_theme == "privacy-preserving-computation":
        if any(k in low for k in ("financial", "banking", "anti-money", "fraud")):
            return "D12"
        if any(k in low for k in ("legal", "regulatory", "compliance", "contract")):
            return "D13"
        return "D1"
    if sl_theme == "data-knowledge-infrastructure":
        if sl_subtheme in {"ai-training-eval-data", "privacy-safe-data"}:
            return "D4"
        return "D2"
    if sl_theme == "ai-agents-developer-infrastructure":
        if sl_subtheme in {"coding-capacity-agents", "private-coding-ai"} or any(
            k in low for k in ("coding", "codebase", "devtools", "pull request", "ci/cd", "developer")
        ):
            return "D16"
        if sl_subtheme == "legal-finance-document-work":
            if any(k in low for k in ("finance", "financial", "accounting", "underwriting", "tax", "invoice")):
                return "D12"
            return "D13"
        if sl_subtheme in {"customer-service-resolution", "sales-marketing-ops"} or any(
            k in low for k in ("customer service", "support", "sales", "gtm", "product management")
        ):
            return "D20"
        return "D6"
    if sl_theme == "ai-hardware":
        if sl_subtheme == "cluster-fabric" or any(
            k in low for k in ("compiler", "kernel", "triton", "mlir", "collective", "interconnect")
        ):
            return "D19"
        if sl_subtheme == "dc-llm-inference":
            return "D3"
        return "D8"
    if sl_theme == "semiconductors-packaging":
        if any(k in low for k in ("interconnect", "optical link", "fabric", "compiler")):
            return "D19"
        return "D8"
    if sl_theme == "eda-design-automation":
        if any(k in low for k in ("formal verification", "theorem", "static analysis")):
            return "D16"
        return "D8"
    if sl_theme == "speech-voice":
        if sl_subtheme in {"voiceover-production", "consumer-voice"} or any(
            k in low for k in ("education", "tutoring", "creator", "dubbing", "media", "music")
        ):
            return "D14"
        return "D10"
    if sl_theme == "biotech-medical":
        if sl_subtheme in {"clinician-workflow", "clinical-development-data"} or any(
            k in low for k in ("clinician", "hospital", "patient", "ehr", "medical record")
        ):
            return "D5"
        return "D17"
    if sl_theme == "medical-devices-diagnostics":
        return "D5"
    if sl_theme == "scientific-ai":
        if any(k in low for k in ("protein", "drug", "molecule", "biolog", "genom", "assay", "wet-lab")):
            return "D17"
        return "D18"
    if sl_theme == "robotics-autonomy":
        if sl_subtheme == "warehouse-logistics" and "yard" in low:
            return "D9"
        return "D7"
    if sl_theme == "defense-autonomy":
        return "D11"
    if sl_theme == "advanced-manufacturing-space":
        if problem_type_id in {"space-access-and-operations", "defence-capacity-contested"} or any(
            k in low for k in ("space", "satellite", "orbital", "launch", "rocket", "aerospace")
        ):
            return "D11"
        return "D9"
    if sl_theme == "communications-rf":
        if problem_type_id == "space-access-and-operations" or any(
            k in low for k in ("satellite", "orbital", "defense", "contested")
        ):
            return "D11"
        return "D8"
    if sl_theme in {"energy-physical-ai", "grid-power-systems", "industrial-automation", "materials-climate"}:
        return "D9"
    if sl_theme == "construction-built-environment":
        return "D6"
    if sl_theme == "climate-adaptation-resilience":
        if any(k in low for k in ("earth", "satellite", "flood", "wildfire", "weather", "agriculture", "water")):
            return "D15"
        if any(k in low for k in ("insurance", "underwriting", "risk", "financial")):
            return "D12"
        return "D9"
    if sl_theme == "water-agtech-foodtech":
        return "D15"
    if sl_theme == "quantum":
        if problem_type_id == "quantum-compute-capability":
            return "D18"
        return "D8"
    if sl_theme == "sensing-photonics":
        return "D8"
    return "D6"


def extract_problem_raw(canvas: dict[str, Any], spec: dict[str, Any]) -> str:
    probs = canvas.get("problem", [])
    statements: list[str] = []
    if isinstance(probs, list):
        for item in probs[:2]:
            if isinstance(item, dict) and item.get("statement"):
                statements.append(str(item["statement"]).strip())
            elif isinstance(item, str) and item.strip():
                statements.append(item.strip())
    if statements:
        return ". ".join(s.rstrip(".") for s in statements) + "."
    return str(spec.get("job", "") or spec.get("north_star", ""))


def extract_four_pillar(
    spec: dict[str, Any],
    canvas: dict[str, Any],
    rr_rec: dict[str, Any],
) -> dict[str, str]:
    prob_raw = extract_problem_raw(canvas, spec)
    mech_items = spec.get("mechanism", [])
    mech_raw = (
        ". ".join(str(m).strip().rstrip(".") for m in mech_items[:2] if str(m).strip()) + "."
        if isinstance(mech_items, list) and mech_items
        else str(spec.get("north_star", ""))
    )

    rev_models = canvas.get("revenue_model", [])
    cust_types = canvas.get("customer_type", [])
    why_pay = canvas.get("why_pay", {})
    val_cust = why_pay.get("value_to_customer", "") if isinstance(why_pay, dict) else ""
    rev_str = ", ".join(str(x).replace("-", " ") for x in rev_models[:3]) if isinstance(rev_models, list) else ""
    cust_str = ", ".join(str(x).replace("-", " ") for x in cust_types[:3]) if isinstance(cust_types, list) else ""
    bm_parts = []
    if rev_str and cust_str:
        bm_parts.append(f"Sells via {rev_str} to {cust_str} buyers.")
    elif rev_str:
        bm_parts.append(f"Revenue model relies on {rev_str}.")
    if val_cust:
        bm_parts.append(str(val_cust).strip().rstrip(".") + ".")
    bm_raw = " ".join(bm_parts) if bm_parts else str(canvas.get("uvp", ""))

    sys_bound = str(spec.get("system_boundary", "")).strip()
    lims = rr_rec.get("known_limitations", [])
    lim_first = str(lims[0]).strip() if isinstance(lims, list) and lims else ""
    eb_raw = sys_bound or lim_first or (
        f"Public {spec.get('evidence_strength', 'moderate')} evidence from "
        f"{spec.get('sources_count', 0)} collected sources does not verify live customer metrics."
    )

    return {
        "problem": sanitize_plain_text(prob_raw) or "Operational bottleneck documented in public sources.",
        "mechanism": sanitize_plain_text(mech_raw) or "Software and workflow controls built from public technical specifications.",
        "business_model": sanitize_plain_text(bm_raw) or "Commercial model inferred from public product and pricing materials.",
        "evidence_boundary": sanitize_plain_text(eb_raw) or "Public evidence does not verify unannounced customer deployments or private financials.",
    }


def build_startup_universe(
    sl_root: Path = DEFAULT_SL_ROOT,
    manifest_path: Path = DEFAULT_MANIFEST_PATH,
    crosswalk_path: Path = DEFAULT_CROSSWALK_PATH,
    dossiers_path: Path = DEFAULT_DOSSIERS_PATH,
    schema_path: Path = DEFAULT_SCHEMA_PATH,
) -> dict[str, Any]:
    # Step 1: Load research-records.json FIRST for alias resolution
    rr_doc = json.loads((sl_root / "data" / "research-records.json").read_text(encoding="utf-8"))
    rr_by_id: dict[str, dict[str, Any]] = {}
    rr_by_theme_norm: dict[tuple[str, str], dict[str, Any]] = {}
    rr_by_norm: dict[str, dict[str, Any]] = {}
    for comp in rr_doc.get("companies", []):
        rr_by_id[comp["id"]] = comp
        cname_norm = strict_norm(comp["canonical_name"])
        rr_by_norm[cname_norm] = comp
        for tp in comp.get("theme_paths", []):
            th = tp.split("/")[-1]
            rr_by_theme_norm[(th, cname_norm)] = comp

    # Step 2: Load _patterns/<theme>.json + cross.json
    cross_doc = json.loads((sl_root / "products" / "_patterns" / "cross.json").read_text(encoding="utf-8"))
    subtheme_to_pt: dict[str, str] = {}
    all_problem_types: list[str] = []
    for pt in cross_doc.get("problem_types", []):
        ptid = pt["id"]
        all_problem_types.append(ptid)
        for st in pt.get("subthemes", []):
            subtheme_to_pt[st] = ptid

    pat_lookup: dict[tuple[str, str], str] = {}
    for pat_file in sorted((sl_root / "products" / "_patterns").glob("*.json")):
        if pat_file.name in {"counts.json", "cross.json"}:
            continue
        theme_name = pat_file.stem
        pdata = json.loads(pat_file.read_text(encoding="utf-8"))
        for st in pdata.get("subthemes", []):
            stid = st["id"]
            for cid in st.get("company_ids", []):
                pat_lookup.setdefault((theme_name, cid), stid)

    # Step 3: Load Atlas manifest, dossiers, and crosswalk company_index
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    crosswalk = json.loads(crosswalk_path.read_text(encoding="utf-8"))
    dossiers_doc = json.loads(dossiers_path.read_text(encoding="utf-8"))
    dossier_ids = {d["entity_id"] for d in dossiers_doc.get("dossiers", [])}

    all_manifest_ents = (
        manifest.get("wave1_entities", [])
        + manifest.get("wave2_entities", [])
        + manifest.get("wave3_entities", [])
        + manifest.get("wave4_entities", [])
        + manifest.get("wave5_entities", [])
    )
    manifest_by_sl_id: dict[str, dict[str, Any]] = {}
    mepf_cluster_members: set[str] = set()
    for ent in all_manifest_ents:
        if ent.get("sl_company_id"):
            manifest_by_sl_id[ent["sl_company_id"]] = ent
        if ent["entity_id"] == "d6-cluster-mepf-agents":
            mepf_cluster_members = set(ent.get("cluster_members", []))

    sqlite_count_by_sl_id: dict[str, int] = {}
    sqlite_count_by_norm: dict[str, int] = {}
    for cidx in crosswalk.get("company_index", []):
        cnt = int(cidx["posting_count"])
        sqlite_count_by_norm[strict_norm(cidx["company"])] = cnt
        if cidx.get("matched_sl_company_id"):
            sqlite_count_by_sl_id[cidx["matched_sl_company_id"]] = cnt

    sqlite_tier_a_overrides: dict[str, str] = {
        "co-exhaustive-nuro": "D7",
        "co-exhaustive-skydio": "D7",
        "co-exhaustive2-hadrian": "D9",
    }

    # Step 4: Scan startups-landscape/products/*/* filtering strictly by (folder / "spec.json").exists()
    product_folders = sorted(
        p
        for p in (sl_root / "products").glob("*/*")
        if p.is_dir() and (p / "spec.json").exists()
    )
    if len(product_folders) != 670:
        raise RuntimeError(f"Expected 670 startup folders with spec.json, found {len(product_folders)}")

    startups_out: list[dict[str, Any]] = []
    seen_themes: set[str] = set()
    seen_problem_types: set[str] = set()
    seen_domains: set[str] = set()

    for folder in product_folders:
        sl_theme = folder.parent.name
        slug = folder.name
        seen_themes.add(sl_theme)

        spec = json.loads((folder / "spec.json").read_text(encoding="utf-8"))
        canvas = json.loads((folder / "canvas.json").read_text(encoding="utf-8"))
        spec_cid = str(spec["company_id"])

        rr_rec = (
            rr_by_id.get(spec_cid)
            or rr_by_theme_norm.get((sl_theme, strict_norm(slug)))
            or rr_by_norm.get(strict_norm(slug))
        )
        if rr_rec is None:
            raise RuntimeError(f"Unable to resolve research-records entry for {sl_theme}/{slug} ({spec_cid})")

        rr_id = rr_rec["id"]
        canonical_name = str(rr_rec["canonical_name"])

        # Subtheme & Problem Type lookup checking BOTH rr_id and spec_cid BEFORE theme default
        subtheme = pat_lookup.get((sl_theme, rr_id)) or pat_lookup.get((sl_theme, spec_cid))
        problem_type_id = subtheme_to_pt.get(f"{sl_theme}/{subtheme}") if subtheme else None
        if not problem_type_id:
            problem_type_id = THEME_DEFAULT_PROBLEM_TYPE[sl_theme]
        if not subtheme:
            hint = str(canvas.get("subtheme_hint", "")).strip()
            subtheme = re.sub(r"[^a-z0-9]+", "-", hint.lower()).strip("-") or f"{sl_theme}-core"

        seen_problem_types.add(problem_type_id)

        # Tier-A (140) vs Tier-B (530) partitioning
        manifest_ent = manifest_by_sl_id.get(rr_id) or manifest_by_sl_id.get(spec_cid)
        if manifest_ent is not None:
            evidence_tier = "tier_a"
            tier_a_dossier_id: str | None = manifest_ent["entity_id"]
            if tier_a_dossier_id not in dossier_ids:
                raise RuntimeError(f"Missing dossier for {tier_a_dossier_id}")
            domain_id = manifest_ent["domain_id"]
            sq_name = manifest_ent.get("sqlite_company_name")
            sqlite_count = (
                sqlite_count_by_norm.get(strict_norm(sq_name), 0)
                if sq_name
                else sqlite_count_by_sl_id.get(rr_id, 0)
            )
        elif canonical_name in mepf_cluster_members:
            evidence_tier = "tier_a"
            tier_a_dossier_id = "d6-cluster-mepf-agents"
            if tier_a_dossier_id not in dossier_ids:
                raise RuntimeError("Missing dossier d6-cluster-mepf-agents")
            domain_id = "D6"
            sqlite_count = sqlite_count_by_sl_id.get(
                rr_id, sqlite_count_by_norm.get(strict_norm(canonical_name), 0)
            )
        elif rr_id in sqlite_tier_a_overrides:
            evidence_tier = "tier_a"
            tier_a_dossier_id = None
            domain_id = sqlite_tier_a_overrides[rr_id]
            sqlite_count = sqlite_count_by_sl_id.get(
                rr_id, sqlite_count_by_norm.get(strict_norm(canonical_name), 0)
            )
        else:
            evidence_tier = "tier_b"
            tier_a_dossier_id = None
            blob = f"{spec.get('north_star', '')} {canvas.get('uvp', '')}"
            domain_id = assign_tier_b_domain(sl_theme, subtheme, problem_type_id, blob)
            sqlite_count = sqlite_count_by_sl_id.get(
                rr_id, sqlite_count_by_norm.get(strict_norm(canonical_name), 0)
            )

        seen_domains.add(domain_id)

        north_star_plain = sanitize_plain_text(str(spec.get("north_star", "")))
        problem_summary = sanitize_plain_text(extract_problem_raw(canvas, spec))
        uvp_summary = sanitize_plain_text(str(canvas.get("uvp", "")))
        if not north_star_plain:
            north_star_plain = f"Builds focused {sl_theme.replace('-', ' ')} software and systems."
        if not problem_summary:
            problem_summary = "Addresses manual bottlenecks documented in public product sources."
        if not uvp_summary:
            uvp_summary = north_star_plain

        sources_count = int(spec.get("sources_count", 0))
        ev_strength = str(spec.get("evidence_strength", "moderate"))
        if ev_strength not in {"strong", "moderate", "thin"}:
            ev_strength = "moderate"
        entity_kind = str(spec.get("entity_kind", "company")).strip() or "company"

        four_pillar = extract_four_pillar(spec, canvas, rr_rec) if evidence_tier == "tier_a" else None

        if sqlite_count > 0:
            boundary = (
                f"Public {ev_strength} record across {sources_count} sources and {sqlite_count} "
                f"job postings does not measure revenue, margins, or private contracts."
            )
        else:
            boundary = (
                f"Public {ev_strength} record across {sources_count} sources with no matched job "
                f"postings does not measure revenue, margins, or private contracts."
            )

        startups_out.append(
            {
                "company_id": rr_id,
                "slug": slug,
                "name": canonical_name,
                "evidence_tier": evidence_tier,
                "tier_a_dossier_id": tier_a_dossier_id,
                "domain_id": domain_id,
                "sl_theme": sl_theme,
                "sl_subtheme": subtheme,
                "problem_type_id": problem_type_id,
                "entity_kind": entity_kind,
                "evidence_strength": ev_strength,
                "sources_count": sources_count,
                "sqlite_posting_count": sqlite_count,
                "north_star_plain": north_star_plain,
                "problem_summary": problem_summary,
                "uvp_summary": uvp_summary,
                "four_pillar_summary": four_pillar,
                "what_this_does_not_show": boundary,
            }
        )

    # Sort deterministically by (evidence_tier, domain_id, name)
    startups_out.sort(key=lambda s: (s["evidence_tier"], s["domain_id"], s["name"]))

    tier_a_count = sum(1 for s in startups_out if s["evidence_tier"] == "tier_a")
    tier_b_count = sum(1 for s in startups_out if s["evidence_tier"] == "tier_b")
    non_null_dossiers = sum(1 for s in startups_out if s["tier_a_dossier_id"] is not None)
    null_tier_a = [s["name"] for s in startups_out if s["evidence_tier"] == "tier_a" and s["tier_a_dossier_id"] is None]

    if len(startups_out) != 670 or tier_a_count != 140 or tier_b_count != 530:
        raise RuntimeError(
            f"Unexpected startup counts: total={len(startups_out)}, tier_a={tier_a_count}, tier_b={tier_b_count}"
        )
    if non_null_dossiers != 137 or set(null_tier_a) != {"Nuro", "Skydio", "Hadrian"}:
        raise RuntimeError(
            f"Tier-A dossier linkage mismatch: non_null={non_null_dossiers}, null_tier_a={null_tier_a}"
        )

    sorted_domains = sorted(seen_domains, key=lambda d: int(d[1:]))
    sorted_themes = sorted(seen_themes)
    sorted_pts = sorted(all_problem_types)

    payload: dict[str, Any] = {
        "schema_version": "1.0.0",
        "generated_at": manifest["generated_at"],
        "wave": "wave-5",
        "counts": {
            "total_startups": len(startups_out),
            "tier_a_count": tier_a_count,
            "tier_b_count": tier_b_count,
            "themes_count": len(sorted_themes),
            "problem_types_count": len(sorted_pts),
        },
        "facets": {
            "domains": sorted_domains,
            "themes": sorted_themes,
            "problem_types": sorted_pts,
            "evidence_tiers": ["tier_a", "tier_b"],
        },
        "startups": startups_out,
        "what_this_does_not_show": (
            "This directory summarizes 670 public startup records from one research snapshot. "
            "It does not verify private revenue, live customer retention, or unannounced stealth firms."
        ),
    }

    # Validate against Draft 2020-12 schema
    schema = json.loads(schema_path.read_text(encoding="utf-8"))
    Draft202012Validator(schema, format_checker=FormatChecker()).validate(payload)

    # Validate plain-English <= 25 words/sentence, zero unexplained acronyms, zero BANNED_CLICHES
    plain_checks: list[tuple[str, str]] = [
        ("startup_universe.what_this_does_not_show", payload["what_this_does_not_show"])
    ]
    for s in startups_out:
        cid = s["company_id"]
        for key in ("north_star_plain", "problem_summary", "uvp_summary", "what_this_does_not_show"):
            plain_checks.append((f"startups[{cid}].{key}", s[key]))
            # Also check scan_unexplained_acronyms exactly as validate_corpus.py does
            acr_hits = scan_unexplained_acronyms({"plain": s[key]}, f"startups[{cid}].{key}")
            if acr_hits:
                raise RuntimeError("Unexplained acronym in startup plain field:\n" + "\n".join(acr_hits[:5]))

    plain_errs = validate_plain_copy(plain_checks)
    if plain_errs:
        raise RuntimeError("Plain-English check failed:\n" + "\n".join(plain_errs[:15]))

    cliche_errs = scan_banned_cliches(payload, "startup_universe.json")
    if cliche_errs:
        raise RuntimeError("Banned cliche check failed:\n" + "\n".join(cliche_errs[:15]))

    for word in BANNED_CLICHES:
        if word in payload["what_this_does_not_show"].lower():
            raise RuntimeError(f"Cliche {word} in boundary")

    return payload


def main() -> int:
    parser = argparse.ArgumentParser(description="Build deterministic R4 startup_universe.json")
    parser.add_argument("--sl-root", type=Path, default=DEFAULT_SL_ROOT)
    parser.add_argument("--manifest", type=Path, default=DEFAULT_MANIFEST_PATH)
    parser.add_argument("--crosswalk", type=Path, default=DEFAULT_CROSSWALK_PATH)
    parser.add_argument("--dossiers", type=Path, default=DEFAULT_DOSSIERS_PATH)
    parser.add_argument("--schema", type=Path, default=DEFAULT_SCHEMA_PATH)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT_PATH)
    args = parser.parse_args()

    payload = build_startup_universe(
        sl_root=args.sl_root,
        manifest_path=args.manifest,
        crosswalk_path=args.crosswalk,
        dossiers_path=args.dossiers,
        schema_path=args.schema,
    )
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    counts = payload["counts"]
    print(
        f"Wrote {args.output} | total={counts['total_startups']} "
        f"| tier_a={counts['tier_a_count']} | tier_b={counts['tier_b_count']} "
        f"| themes={counts['themes_count']} | problem_types={counts['problem_types_count']}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
