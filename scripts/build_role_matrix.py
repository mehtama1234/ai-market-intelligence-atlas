from __future__ import annotations

import argparse
import json
import re
import sqlite3
import sys
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

from jsonschema import Draft202012Validator, FormatChecker

SCRIPTS_DIR = Path(__file__).resolve().parent
ROOT_DIR = SCRIPTS_DIR.parent
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

from build_crosswalk import (  # noqa: E402
    BANNED_CLICHES,
    D16_COMPANIES,
    DEFAULT_DB_PATH,
    EXPECTED_SQLITE_SHA256,
    assign_posting_primary_domain,
    compute_sha256,
)
from validate_corpus import (  # noqa: E402
    scan_banned_cliches,
    scan_unexplained_acronyms,
    validate_plain_copy,
)

DEFAULT_DOMAINS_PATH = ROOT_DIR / "data" / "domains.json"
DEFAULT_CROSSWALK_PATH = ROOT_DIR / "data" / "crosswalk.json"
DEFAULT_SCHEMA_PATH = ROOT_DIR / "schemas" / "role_matrix.schema.json"
DEFAULT_OUTPUT_PATH = ROOT_DIR / "data" / "role_matrix.json"

JOB_FAMILY_DEFS: list[dict[str, Any]] = [
    {
        "family_id": "JF01",
        "name": "Frontier Research & Pre-Training",
        "plain_name": "Frontier Model Research",
        "flagship_repos": ["mech-trust-os", "continual-rl-os", "worldaction-os"],
        "skill_gaps_plain": (
            "Few researchers combine large training data recipes with transparent model checks. "
            "Most labs keep internal training scripts separate from public safety audits."
        ),
        "skill_gaps_technical": (
            "Pre-training data-mixture ablations, scaling-law diagnostics, mechanistic interpretability "
            "probes (sparse autoencoders), and spatial world-model rollout stability."
        ),
    },
    {
        "family_id": "JF02",
        "name": "Post-Training & Alignment",
        "plain_name": "Model Tuning & Safety Checks",
        "flagship_repos": ["dataforge-align", "mech-trust-os"],
        "skill_gaps_plain": (
            "Teams tune models quickly without catching leaked test answers or biased ratings. "
            "Automated model graders often drift away from expert human judgment."
        ),
        "skill_gaps_technical": (
            "MinHash/LSH holdout contamination checks, preference-pair length-bias auditing, "
            "calibrated DPO/RLHF sweeps, and OpenTelemetry trace-replay evaluation gates."
        ),
    },
    {
        "family_id": "JF03",
        "name": "Applied AI & RAG",
        "plain_name": "Applied AI & Search Apps",
        "flagship_repos": ["vericite-rag", "ai-platform-mesh", "semantic-trust-plane"],
        "skill_gaps_plain": (
            "Many search apps pull wrong documents or drop user access rules. "
            "Teams struggle to link every generated sentence back to an exact source quote."
        ),
        "skill_gaps_technical": (
            "Hybrid BM25 + dense retrieval with Reciprocal Rank Fusion, ACL-aware sync lineage, "
            "character-offset chunk provenance, and citation abstention gates."
        ),
    },
    {
        "family_id": "JF04",
        "name": "Agents & Coding Systems",
        "plain_name": "Software Agents & Coding Tools",
        "flagship_repos": ["meridian", "agentic-enterprise-platform", "ai-platform-mesh"],
        "skill_gaps_plain": (
            "Software agents need safe isolated test boxes and strict permission boundaries. "
            "Few teams pair code generation with formal proof checks and honest test graders."
        ),
        "skill_gaps_technical": (
            "Ephemeral sandboxed execution, repo-scale AST retrieval, idempotent tool contracts, "
            "Lean 4/static-analysis verification, and anti-reward-hacking grading harnesses."
        ),
    },
    {
        "family_id": "JF05",
        "name": "Inference & Serving",
        "plain_name": "Fast Model Serving & Voice",
        "flagship_repos": ["inferlens-bench", "auralis-voice-os", "voice-turn-latency"],
        "skill_gaps_plain": (
            "Traffic spikes slow down model replies and break live voice conversations. "
            "Few systems engineers master both memory math and real-time audio streaming."
        ),
        "skill_gaps_technical": (
            "EWMA latency-aware routing, KV-cache capacity planning, FP8/INT4 serving quantization, "
            "circuit-broken failover, and sub-300ms full-duplex ASR/TTS turn orchestration."
        ),
    },
    {
        "family_id": "JF06",
        "name": "GPU Kernels & Compilers",
        "plain_name": "Chip Kernels & Compilers",
        "flagship_repos": ["llm-training-inference", "inference-north-star", "inferlens-bench"],
        "skill_gaps_plain": (
            "Writing fast math kernels across different chip makers takes rare hardware skill. "
            "Multi-chip training networks also break when collective links slow down."
        ),
        "skill_gaps_technical": (
            "Triton/CUDA/CUTLASS/ROCm fused kernels, MLIR/XLA/TVM graph lowering stacks, "
            "NCCL/RCCL collective communications, and RDMA/InfiniBand cluster fault recovery."
        ),
    },
    {
        "family_id": "JF07",
        "name": "AI Hardware & Silicon",
        "plain_name": "Custom Chips & Optics",
        "flagship_repos": ["ai-hardware-analysis", "llm-training-inference"],
        "skill_gaps_plain": (
            "Chip teams need lab testers who bridge circuit design and live system heat limits. "
            "Optical chip links and factory chip packaging add new test delays."
        ),
        "skill_gaps_technical": (
            "Post-silicon lab bring-up, RTL/DFT verification coverage, co-packaged optical I/O "
            "characterization, OSAT packaging yield diagnostics, and rack thermal budgets."
        ),
    },
    {
        "family_id": "JF08",
        "name": "Robotics & Physical AI",
        "plain_name": "Robots & Flight Systems",
        "flagship_repos": ["sim2real-envelope", "gauntlet-sim2real", "silentgrid-c2"],
        "skill_gaps_plain": (
            "Simulated robot moves often fail when transferred onto real factory floors or aircraft. "
            "Teams lack shared safety limits and fast sensor-fault shutdown logs."
        ),
        "skill_gaps_technical": (
            "Contact-rich MuJoCo/Isaac domain randomization, whole-body RL actuator torque bounds, "
            "contested GNC flight software, and deterministic sensor-fault abort telemetry."
        ),
    },
    {
        "family_id": "JF09",
        "name": "Security & Safety/Red-Team",
        "plain_name": "AI Security & Attack Testing",
        "flagship_repos": ["trustplane-firewall", "si-rmf-2-pac", "verifiable-rules-platform"],
        "skill_gaps_plain": (
            "Attackers hide instructions inside normal text and trick tools into leaking private data. "
            "Security teams need automated attack tests before every model update."
        ),
        "skill_gaps_technical": (
            "Obfuscation-aware prompt-injection decoding, per-tool capability tokens, reversible PII "
            "redaction vaults, fraud mandate ledgers, and cryptographic SHA-256 audit chains."
        ),
    },
    {
        "family_id": "JF10",
        "name": "Clinical/Bio & Regulated AI",
        "plain_name": "Medical & Biology AI",
        "flagship_repos": ["clinical-audit-workbench", "ai-for-sciences", "neuro-foundation-platform"],
        "skill_gaps_plain": (
            "Hospitals require doctor sign-off and strict patient privacy before trusting model outputs. "
            "Drug labs need software predictions linked directly to real wet-lab tests."
        ),
        "skill_gaps_technical": (
            "HIPAA Safe Harbor PHI de-identification, 21 CFR Part 11 SaMD audit vaults, clinical "
            "abstention queues, all-atom protein modeling, and closed-loop wet-lab assay pipelines."
        ),
    },
    {
        "family_id": "JF11",
        "name": "Forward-Deployed & Solutions/GTM",
        "plain_name": "Customer Engineers & Sales",
        "flagship_repos": ["ai-platform-mesh", "agentic-enterprise-platform", "grid-forecast-dispatch"],
        "skill_gaps_plain": (
            "Field engineers rebuild custom checks and permission wrappers at every customer site. "
            "Sales and customer teams lack shared proof of real workflow time savings."
        ),
        "skill_gaps_technical": (
            "Forward-deployed integration playbooks, customer-specific permission scoping, "
            "deployment ROI/rework telemetry, and repeatable pilot-to-production rollout gates."
        ),
    },
    {
        "family_id": "JF12",
        "name": "AI Product/Design & Governance Ops",
        "plain_name": "Product, Design & Policy Ops",
        "flagship_repos": ["verifiable-rules-platform", "si-rmf-2-pac", "agentic-commerce-os"],
        "skill_gaps_plain": (
            "Product and policy teams struggle to turn complex rules into daily system checks. "
            "Designers need clearer ways to show users when model answers are uncertain."
        ),
        "skill_gaps_technical": (
            "AI PRD evaluation scoring, human-in-the-loop UX uncertainty patterns, continuous GRC "
            "policy-as-tests workflows, and auditable trust-and-safety escalation operations."
        ),
    },
]

# Deterministic, zero-double-counting title/theme/span regexes for JF01-JF12
RX_JF11 = re.compile(
    r"\b(forward[\s-]?deployed|deployed\s+engineer|fde\b|deployment\s+(engineer|manager|strategist|lead)|"
    r"solutions?\s+(architect|engineer)|sales\s+engineer|account\s+executive|business\s+development|"
    r"sales\s+development|bdr\b|sdr\b|technical\s+account|key\s+account|"
    r"customer\s+(engineer|solutions|success|support)|ai\s+support|gtm\b|go[\s-]?to[\s-]?market|"
    r"enablement|engagement\s+manager|partner\s+development|partnerships?|head\s+of\s+sales|"
    r"vice\s+president\s+of\s+sales|field\s+(engineer|application)|fae\b|transformation\s+lead|"
    r"commercial\s+sales|revenue|presales|pre-sales)\b",
    re.I,
)
RX_JF12 = re.compile(
    r"\b(product\s+(manager|management|owner|lead|staff|design)|head\s+of\s+product|"
    r"ux\s+design|ui\s+design|designer|trust\s*(&|and)\s*safety|policy\s+ops|ai\s+policy|"
    r"governance|grc\b|compliance|legal\s+product|counsel|paralegal|regulatory\s+affairs|"
    r"program\s+manager|technical\s+program|operations\s+manager|scaling\s+operations|"
    r"quality\s+and\s+learning\s+manager|recruiter|talent|people\s+ops|chief\s+of\s+staff|"
    r"strategy\s+(associate|lead|manager))\b",
    re.I,
)
RX_JF06 = re.compile(
    r"\b(kernel|triton|cuda|mlir|xla|tvm|llvm|nccl|rccl|rdma|infiniband|collective|"
    r"all[\s-]?reduce|compiler|cutlass|ptx|rocm|tensorrt|gpu\s+programming|"
    r"accelerator\s+compiler|lowering\s+stack|distributed\s+training)\b",
    re.I,
)
RX_JF09 = re.compile(
    r"\b(security|red[\s-]?team|jailbreak|adversarial|threat|detection\s*(&|and)\s*response|"
    r"appsec|infosec|product\s+security|cyber|vulnerability|"
    r"fraud\s+(guardrail|detection|prevention|strategy)|privacy\s+engineer|cryptograph|"
    r"confidential\s+comput)\b",
    re.I,
)
RX_JF10 = re.compile(
    r"\b(clinical|medical|patient|ehr\b|healthcare|biolog|bioinformatics|protein|"
    r"drug\s+(design|discovery)|genomic|wet[\s-]?lab|assay|pharma|therapeutic|histology|"
    r"pathology|radiology|computational\s+chemist|life\s+sciences|molecular)\b",
    re.I,
)
RX_JF07 = re.compile(
    r"\b(silicon|asic\b|rtl\b|fpga\b|vlsi|verification\s+engineer|design\s+verification|"
    r"physical\s+design|dft\b|analog|mixed[\s-]?signal|photonics|"
    r"optical\s+(link|interconnect|transceiver|engineer|payload)|chiplet|packaging|osat\b|pcb\b|"
    r"board\s+design|hardware\s+(engineer|architect|validation|bring[\s-]?up)|post[\s-]?silicon|"
    r"firmware|embedded\s+(systems|software))\b",
    re.I,
)
RX_JF08 = re.compile(
    r"\b(robot|robotics|humanoid|sim[\s-]?to[\s-]?real|sim2real|mujoco|isaac|whole[\s-]?body|"
    r"locomotion|manipulation|actuator|mechatronic|autonom(y|ous)|"
    r"flight\s+(software|test|control)|guidance|gnc\b|avionics|drone|uav\b|aerial|"
    r"vehicle\s+systems|lidar|slam\b|kinematics|motion\s+planning|control\s+systems|"
    r"manufacturing\s+engineer|installations\s+specialist|facilities\s+maintenance|"
    r"supplier\s+quality|field\s+robotics|perception\s+engineer)\b",
    re.I,
)
RX_JF01_STRONG = re.compile(
    r"\b(pre[\s-]?train|pretraining|pre-training|frontier\s+model|foundation\s+model|"
    r"world\s+model|mechanistic|interpretability|sparse\s+autoencoder|scaling\s+law|"
    r"superalignment|base\s+model|spatial\s+intelligence)\b",
    re.I,
)
RX_JF01_RESEARCH = re.compile(
    r"\b(research\s+scientist|ai\s+researcher|ml\s+research|research\s+engineer)\b",
    re.I,
)
RX_JF02 = re.compile(
    r"\b(post[\s-]?training|rlhf|dpo\b|alignment|reward\s+model|preference|evals?\b|"
    r"evaluation|observability|telemetry|data\s+(curation|quality|mixture|annotation)|"
    r"synthetic\s+data|red[\s-]?teaming|safety\s+training|fine[\s-]?tun|benchmark)\b",
    re.I,
)
RX_JF04 = re.compile(
    r"\b(agents?\b|agentic|multi[\s-]?agent|coding|code\s+gen|codebase|devtools|dev\s*tools|"
    r"developer\s+tools|ci/cd|cicd|formal\s+verif|theorem|lean4?|static\s+analysis|"
    r"workflow\s+orchestration|sandbox|tool\s+use|ide\b|automation\s+engineer)\b",
    re.I,
)
RX_JF05 = re.compile(
    r"\b(inference|serving|runtime|latency|throughput|voice|speech|audio|asr\b|tts\b|"
    r"webrtc|streaming|kv[\s-]?cache|quantization|vllm|sglang|tensorrt|network\s+engineer|"
    r"sre\b|site\s+reliability|fleet\s+reliability|infrastructure\s+engineer|"
    r"platform\s+infrastructure|compute\s+cloud|ml\s+performance|ml\s+infra|distributed\s+systems)\b",
    re.I,
)
RX_JF03 = re.compile(
    r"\b(rag\b|retrieval|search|vector|knowledge\s+graph|embedding|context|applied\s+ai|"
    r"applied\s+ml|ai\s+engineer|machine\s+learning\s+engineer|ml\s+engineer|data\s+scientist|"
    r"data\s+engineer|analytics\s+engineer|software\s+engineer|full[\s-]?stack|backend|"
    r"product\s+engineer|web\s+crawling|database)\b",
    re.I,
)


def classify_posting_job_family(posting: dict[str, Any], domain_id: str) -> str:
    title = posting["title"]
    tid = posting["canonical_theme_id"]
    company = posting["company"]
    hay = f"{title} {posting.get('raw_subthemes_json', '[]')} {posting.get('evidence_spans_json', '[]')}"

    if RX_JF11.search(title):
        return "JF11"
    if RX_JF12.search(title):
        return "JF12"
    if RX_JF06.search(title) or (domain_id == "D19" and RX_JF06.search(hay)):
        return "JF06"
    if RX_JF09.search(title) or (tid == "T06" and RX_JF09.search(hay)):
        return "JF09"
    if RX_JF10.search(title) or tid in {"T09", "T10"}:
        return "JF10"
    if RX_JF07.search(title) or (tid == "T08" and domain_id == "D8"):
        return "JF07"
    if RX_JF08.search(title) or tid in {"T07", "T14"}:
        return "JF08"
    if RX_JF01_STRONG.search(title):
        return "JF01"
    if RX_JF02.search(title):
        return "JF02"
    if domain_id == "D18":
        return "JF01"
    if RX_JF04.search(title) or domain_id == "D16" or company in D16_COMPANIES:
        return "JF04"
    if RX_JF05.search(title) or tid in {"T04", "T12"}:
        return "JF05"
    if RX_JF01_RESEARCH.search(title):
        return "JF01"
    if RX_JF03.search(title) or tid in {"T02", "T11", "T15"}:
        return "JF03"
    if tid in {"T01", "T05"}:
        return "JF02"
    if tid == "T03":
        return "JF04"
    if tid == "T06":
        return "JF09"
    if tid == "T13":
        return "JF08" if re.search(r"robot|field|autonomous|hardware", hay, re.I) else "JF03"
    return "JF03"


def build_role_matrix(
    db_path: Path = DEFAULT_DB_PATH,
    domains_path: Path = DEFAULT_DOMAINS_PATH,
    crosswalk_path: Path = DEFAULT_CROSSWALK_PATH,
    schema_path: Path = DEFAULT_SCHEMA_PATH,
) -> dict[str, Any]:
    pre_sha = compute_sha256(db_path)
    if pre_sha != EXPECTED_SQLITE_SHA256:
        raise RuntimeError(
            f"SQLite SHA-256 mismatch before build: {pre_sha} != {EXPECTED_SQLITE_SHA256}"
        )

    domains_doc = json.loads(domains_path.read_text(encoding="utf-8"))
    crosswalk_doc = json.loads(crosswalk_path.read_text(encoding="utf-8"))

    domain_meta = {d["domain_id"]: d for d in domains_doc["domains"]}
    cw_domain_meta = {d["domain_id"]: d for d in crosswalk_doc["domains"]}
    domain_order = [d["domain_id"] for d in domains_doc["domains"]]
    jf_meta = {jf["family_id"]: jf for jf in JOB_FAMILY_DEFS}
    jf_order = [jf["family_id"] for jf in JOB_FAMILY_DEFS]

    # Build keyword index for each domain's skill_demand_gaps from crosswalk.json
    domain_gap_specs: dict[str, list[tuple[str, list[str]]]] = {}
    for did, cw_dom in cw_domain_meta.items():
        gaps = []
        for sg in cw_dom.get("skill_demand_gaps", []):
            # Match keywords from skill_technical and gap id/demand signals
            kws = re.findall(r"[a-z0-9-]{4,}", f"{sg['skill_plain']} {sg['skill_technical']}".lower())
            gaps.append((sg["gap_id"], kws))
        domain_gap_specs[did] = gaps

    conn = sqlite3.connect(f"file:{db_path}?mode=ro", uri=True)
    conn.row_factory = sqlite3.Row
    try:
        rows = conn.execute(
            """
            SELECT posting_id, company, title, canonical_theme_id,
                   raw_subthemes_json, evidence_spans_json
            FROM postings
            ORDER BY posting_id
            """
        ).fetchall()
    finally:
        conn.close()

    cell_postings: dict[tuple[str, str], list[dict[str, Any]]] = defaultdict(list)
    jf_postings: dict[str, list[dict[str, Any]]] = defaultdict(list)
    dom_postings: dict[str, list[dict[str, Any]]] = defaultdict(list)

    for r in rows:
        item = {
            "posting_id": r["posting_id"],
            "company": r["company"],
            "title": r["title"],
            "canonical_theme_id": r["canonical_theme_id"],
            "raw_subthemes_json": r["raw_subthemes_json"] or "[]",
            "evidence_spans_json": r["evidence_spans_json"] or "[]",
        }
        dom_id = assign_posting_primary_domain(item)
        jf_id = classify_posting_job_family(item, dom_id)
        cell_postings[(jf_id, dom_id)].append(item)
        jf_postings[jf_id].append(item)
        dom_postings[dom_id].append(item)

    # Verify exact domain posting counts match crosswalk.json
    for did in domain_order:
        expected_count = cw_domain_meta[did]["primary_postings_count"]
        actual_count = len(dom_postings[did])
        if actual_count != expected_count:
            raise RuntimeError(
                f"Domain {did} posting count mismatch: {actual_count} != {expected_count}"
            )

    # Build job_families metadata (12)
    job_families_out: list[dict[str, Any]] = []
    for jfid in jf_order:
        jdef = jf_meta[jfid]
        posts = jf_postings[jfid]
        if not posts:
            raise RuntimeError(f"Job family {jfid} has 0 postings")
        dom_counts = Counter(
            did for did in domain_order for _ in cell_postings[(jfid, did)]
        )
        top_doms = [
            did
            for did, _ in sorted(
                ((d, c) for d, c in dom_counts.items() if c > 0),
                key=lambda kv: (-kv[1], int(kv[0][1:])),
            )[:4]
        ]
        job_families_out.append(
            {
                "family_id": jfid,
                "name": jdef["name"],
                "plain_name": jdef["plain_name"],
                "total_postings": len(posts),
                "unique_companies": len({p["company"] for p in posts}),
                "top_domains": top_doms,
                "flagship_repos": jdef["flagship_repos"],
                "skill_gaps_plain": jdef["skill_gaps_plain"],
                "skill_gaps_technical": jdef["skill_gaps_technical"],
            }
        )

    # Build domain summaries (20)
    domains_out: list[dict[str, Any]] = []
    for did in domain_order:
        dinfo = domain_meta[did]
        posts = dom_postings[did]
        jf_counts = Counter(
            jfid for jfid in jf_order for _ in cell_postings[(jfid, did)]
        )
        top_jfs = [
            jfid
            for jfid, _ in sorted(
                ((jf, c) for jf, c in jf_counts.items() if c > 0),
                key=lambda kv: (-kv[1], int(kv[0][2:])),
            )[:4]
        ]
        domains_out.append(
            {
                "domain_id": did,
                "name": dinfo["name"],
                "plain_name": dinfo["plain_name"],
                "total_postings": len(posts),
                "unique_companies": len({p["company"] for p in posts}),
                "top_job_families": top_jfs,
            }
        )

    # Build 240 matrix cells (12 x 20)
    cells_out: list[dict[str, Any]] = []
    for jfid in jf_order:
        jrepos = jf_meta[jfid]["flagship_repos"]
        for did in domain_order:
            drepos = domain_meta[did]["flagship_repos"]
            posts = cell_postings[(jfid, did)]
            dom_total = len(dom_postings[did])
            count = len(posts)
            companies = {p["company"] for p in posts}
            share_pct = round((100.0 * count / dom_total) if dom_total else 0.0, 2)

            title_counts = Counter(p["title"] for p in posts)
            comp_counts = Counter(p["company"] for p in posts)
            sample_titles = [
                t for t, _ in sorted(title_counts.items(), key=lambda kv: (-kv[1], kv[0]))[:4]
            ]
            sample_companies = [
                c for c, _ in sorted(comp_counts.items(), key=lambda kv: (-kv[1], kv[0]))[:5]
            ]

            linked_gaps: list[str] = []
            if count > 0:
                cell_hay = " ".join(
                    f"{p['title']} {p['evidence_spans_json']}".lower() for p in posts[:25]
                )
                for gid, kws in domain_gap_specs.get(did, []):
                    if any(kw in cell_hay for kw in kws):
                        linked_gaps.append(gid)
                if not linked_gaps and domain_gap_specs.get(did):
                    linked_gaps = [domain_gap_specs[did][0][0]]

            combined_repos: list[str] = []
            for repo in drepos + jrepos:
                if repo not in combined_repos:
                    combined_repos.append(repo)

            cells_out.append(
                {
                    "family_id": jfid,
                    "domain_id": did,
                    "posting_count": count,
                    "company_count": len(companies),
                    "share_of_domain_pct": share_pct,
                    "sample_titles": sample_titles,
                    "sample_companies": sample_companies,
                    "linked_skill_gaps": linked_gaps,
                    "flagship_repos": combined_repos[:3],
                }
            )

    payload: dict[str, Any] = {
        "schema_version": "1.0.0",
        "generated_at": domains_doc["generated_at"],
        "wave": "wave-4",
        "sqlite_sha256": EXPECTED_SQLITE_SHA256,
        "total_postings": len(rows),
        "job_families": job_families_out,
        "domains": domains_out,
        "cells": cells_out,
        "what_this_does_not_show": (
            "Counts reflect one primary job family and one primary domain per posting from the fixed "
            "3,341-posting snapshot. They do not show total team headcount, salaries, or roles outside public boards."
        ),
    }

    # Verify exact accounting invariants
    total_cell_postings = sum(c["posting_count"] for c in cells_out)
    if total_cell_postings != 3341:
        raise RuntimeError(f"Cell posting sum {total_cell_postings} != 3341")

    for did in domain_order:
        col_sum = sum(c["posting_count"] for c in cells_out if c["domain_id"] == did)
        cw_cnt = cw_domain_meta[did]["primary_postings_count"]
        if col_sum != cw_cnt:
            raise RuntimeError(f"Domain column {did} sum {col_sum} != crosswalk {cw_cnt}")

    for jf_obj in job_families_out:
        jfid = jf_obj["family_id"]
        row_sum = sum(c["posting_count"] for c in cells_out if c["family_id"] == jfid)
        if row_sum != jf_obj["total_postings"]:
            raise RuntimeError(f"Family row {jfid} sum {row_sum} != {jf_obj['total_postings']}")

    # Self-check schema, plain-English rules, acronyms, and banned cliches
    schema = json.loads(schema_path.read_text(encoding="utf-8"))
    Draft202012Validator(schema, format_checker=FormatChecker()).validate(payload)

    plain_checks: list[tuple[str, str]] = [
        ("role_matrix.what_this_does_not_show", payload["what_this_does_not_show"]),
    ]
    for jf in job_families_out:
        plain_checks.append((f"job_families[{jf['family_id']}].plain_name", jf["plain_name"]))
        plain_checks.append((f"job_families[{jf['family_id']}].skill_gaps_plain", jf["skill_gaps_plain"]))
    for dom in domains_out:
        plain_checks.append((f"domains[{dom['domain_id']}].plain_name", dom["plain_name"]))

    plain_errs = validate_plain_copy(plain_checks)
    if plain_errs:
        raise RuntimeError("Plain-English check failed:\n" + "\n".join(plain_errs[:10]))

    cliche_errs = scan_banned_cliches(payload, "role_matrix.json")
    if cliche_errs:
        raise RuntimeError("Banned cliche check failed:\n" + "\n".join(cliche_errs[:10]))

    # Check no unexplained acronyms in plain fields
    for loc, txt in plain_checks:
        hits = scan_unexplained_acronyms({"plain": txt}, loc)
        if hits:
            raise RuntimeError("Unexplained acronym in plain field:\n" + "\n".join(hits))

    for word in BANNED_CLICHES:
        if word in payload["what_this_does_not_show"].lower():
            raise RuntimeError(f"Cliche {word} in boundary")

    post_sha = compute_sha256(db_path)
    if post_sha != EXPECTED_SQLITE_SHA256:
        raise RuntimeError(
            f"SQLite SHA-256 changed after build: {post_sha} != {EXPECTED_SQLITE_SHA256}"
        )

    return payload


def main() -> int:
    parser = argparse.ArgumentParser(description="Build deterministic R3 role_matrix.json")
    parser.add_argument("--db-path", type=Path, default=DEFAULT_DB_PATH)
    parser.add_argument("--domains", type=Path, default=DEFAULT_DOMAINS_PATH)
    parser.add_argument("--crosswalk", type=Path, default=DEFAULT_CROSSWALK_PATH)
    parser.add_argument("--schema", type=Path, default=DEFAULT_SCHEMA_PATH)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT_PATH)
    args = parser.parse_args()

    payload = build_role_matrix(
        db_path=args.db_path,
        domains_path=args.domains,
        crosswalk_path=args.crosswalk,
        schema_path=args.schema,
    )
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    nonzero = sum(1 for c in payload["cells"] if c["posting_count"] > 0)
    print(
        f"Wrote {args.output} | postings={payload['total_postings']} "
        f"| job_families={len(payload['job_families'])} | domains={len(payload['domains'])} "
        f"| cells={len(payload['cells'])} (non_zero={nonzero})"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
