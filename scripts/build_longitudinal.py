from __future__ import annotations

import argparse
import hashlib
import json
import re
import sqlite3
from collections import Counter
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from jsonschema import Draft202012Validator, FormatChecker

ROOT_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT_DIR / "data"
CACHE_DIR = DATA_DIR / "cache"
SCHEMAS_DIR = ROOT_DIR / "schemas"

DEFAULT_DB_PATH = Path(
    r"C:\Users\mehta\.gemini\antigravity\scratch\ai-engineering-portfolio\data\canonical\expansion.sqlite"
)
BASELINE_PATH = CACHE_DIR / "wave_snapshots_baseline.json"
OUTPUT_PATH = DATA_DIR / "longitudinal.json"
SCHEMA_PATH = SCHEMAS_DIR / "longitudinal.schema.json"

EXPECTED_SQLITE_SHA256 = "8A7F48965217673224AEAE78CCDD8FCE76746F4A915D877748116C3655BC095B"

CHOKEPOINT_SPECS: tuple[tuple[str, str, str, str, str], ...] = (
    (
        "hbm_memory",
        "High-speed chip memory limits",
        "HBM / SRAM Bandwidth & KV-Cache Memory Wall",
        r"\b(hbm|memory|sram|dram|kv[\s-]?cache|bandwidth|memory wall)\b",
        "ai-hardware-analysis",
    ),
    (
        "power_cooling",
        "Rack power and liquid cooling limits",
        "Rack Power Delivery, Liquid Cooling & Thermal Envelope",
        r"\b(power|cooling|thermal|liquid|watt|energy|tdp|dvfs|efficiency)\b",
        "gridcompute-os",
    ),
    (
        "photonics_optical",
        "Optical chip-to-chip light links",
        "Co-Packaged Photonics, Optical Fabrics & RDMA Scale-Out",
        r"\b(optical|photonic|photonics|interconnect|nvlink|cpo|fabric|rdma|networking)\b",
        "ai-hardware-analysis",
    ),
    (
        "fab_packaging",
        "Chip packaging and factory test checks",
        "RTL Verification, Foundry Packaging & Post-Silicon Bring-Up",
        r"\b(silicon|rtl|tape[\s-]?out|asic|chiplet|foundry|packaging|bring[\s-]?up|dft|post[\s-]?silicon|verification)\b",
        "inferlens-bench",
    ),
    (
        "sovereign_export",
        "Cross-border supply and export rules",
        "Cross-Border Neocloud Capacity & Sovereign Compute Controls",
        r"\b(europe|eu|uk|korea|canada|sovereign|export|cross[\s-]?border|global|neocloud|distributed|multi[\s-]?region|european|tokyo|london|paris|seoul|toronto|munich|zurich|amsterdam)\b",
        "agentic-commerce-os",
    ),
)

REGION_SPECS: tuple[tuple[str, str, str, str], ...] = (
    (
        "north_america",
        "North America hub cities",
        "North America (Bay Area, New York, Seattle, Austin, Toronto)",
        r"\b(san francisco|bay area|palo alto|mountain view|sunnyvale|santa clara|san jose|new york|nyc|seattle|austin|boston|toronto|canada|united states|usa|us|california|texas|raleigh|durham|cambridge,\s*ma)\b",
    ),
    (
        "asia_pacific",
        "Asia-Pacific chip and cloud hubs",
        "Asia-Pacific (Seoul, Tokyo, Taiwan, Singapore, Bengaluru)",
        r"\b(seoul|korea|tokyo|japan|singapore|taiwan|taipei|india|bengaluru|bangalore|apac|asia)\b",
    ),
    (
        "europe_uk",
        "Europe and UK hubs",
        "Europe & UK (London, Paris, Munich, Zurich, Amsterdam, Warsaw)",
        r"\b(london|uk|united kingdom|paris|france|munich|berlin|germany|zurich|switzerland|amsterdam|netherlands|europe|eu|warsaw|poland|bristol|dublin|ireland)\b",
    ),
)


def compute_sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest().upper()


def load_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def query_supply_chain_rows(db_path: Path) -> list[dict[str, Any]]:
    conn = sqlite3.connect(f"file:{db_path}?mode=ro", uri=True)
    try:
        cur = conn.cursor()
        rows = cur.execute(
            """
            SELECT canonical_theme_id, company, title, source_url,
                   first_seen_date, last_seen_date, first_cycle, last_cycle,
                   capture_count, cycles_json, raw_subthemes_json, evidence_spans_json
            FROM postings
            WHERE canonical_theme_id IN ('T08', 'T04')
            """
        ).fetchall()
    finally:
        conn.close()

    records: list[dict[str, Any]] = []
    for r in rows:
        cycles = json.loads(r[9] or "[]")
        records.append(
            {
                "theme_id": r[0],
                "company": r[1],
                "title": r[2] or "",
                "source_url": r[3] or "",
                "first_seen_date": r[4] or "",
                "last_seen_date": r[5] or "",
                "first_cycle": r[6] or "",
                "last_cycle": r[7] or "",
                "capture_count": int(r[8] or 0),
                "cycles": cycles,
                "raw_subthemes_json": r[10] or "[]",
                "evidence_spans_json": r[11] or "[]",
            }
        )
    return records


def build_domain_delta_note_plain(
    post_w5: int,
    live_ats_net_w5: int,
    dossiers_w5: int,
    pat_w4: int,
    pat_w5: int,
    score_w4: float,
    score_w5: float,
) -> str:
    pat_diff = pat_w5 - pat_w4
    if pat_diff > 0:
        pat_phrase = f"Verified patents rose by {pat_diff} to {pat_w5} across {dossiers_w5} startups."
    else:
        pat_phrase = f"Verified patents held at {pat_w5} across {dossiers_w5} startups."
    net_sign = "+" if live_ats_net_w5 >= 0 else ""
    return (
        f"Baseline held at {post_w5} postings while live job boards shifted {net_sign}{live_ats_net_w5}. "
        f"{pat_phrase} Opportunity score moved from {score_w4:.2f} to {score_w5:.2f}."
    )


def build_domain_delta_note_technical(
    dom_id: str,
    wave: str,
    post_w1: int,
    post_w2: int,
    post_w3: int,
    post_w4: int,
    post_w5: int,
    live_ats_net_w5: int,
    live_ats_churn_w5: float,
    delta_w1_w2: int,
    delta_w2_w3: int,
    delta_w3_w4: int,
    pat_w2: int,
    pat_w3: int,
    pat_w4: int,
    pat_w5: int,
    score_w3: float | None,
    score_w4: float,
    score_w5: float,
) -> str:
    score_d34 = (score_w4 - score_w3) if score_w3 is not None else 0.0
    score_d45 = score_w5 - score_w4
    s3_txt = f"{score_w3:.2f}" if score_w3 is not None else "n/a"
    return (
        f"{dom_id} ({wave}) fixed partition W1={post_w1} -> W2={post_w2} ({delta_w1_w2:+d}) -> "
        f"W3={post_w3} ({delta_w2_w3:+d}) -> W4={post_w4} ({delta_w3_w4:+d}) -> W5={post_w5} (+0); "
        f"live ATS W5 net={live_ats_net_w5:+d} (churn={live_ats_churn_w5:.2f}%); "
        f"verified patents W2={pat_w2} -> W3={pat_w3} -> W4={pat_w4} -> W5={pat_w5} ({pat_w5 - pat_w4:+d}); "
        f"composite {s3_txt} -> {score_w4:.2f} ({score_d34:+.2f}) -> {score_w5:.2f} ({score_d45:+.2f})."
    )


def build_longitudinal(db_path: Path = DEFAULT_DB_PATH) -> dict[str, Any]:
    pre_sha = compute_sha256(db_path)
    if pre_sha != EXPECTED_SQLITE_SHA256:
        raise RuntimeError(f"Pre-check SQLite SHA-256 mismatch: {pre_sha} != {EXPECTED_SQLITE_SHA256}")

    baseline = load_json(BASELINE_PATH)
    crosswalk = load_json(DATA_DIR / "crosswalk.json")
    dossiers_doc = load_json(DATA_DIR / "dossiers.json")
    patents_doc = load_json(DATA_DIR / "patents.json")
    literature_doc = load_json(DATA_DIR / "literature.json")
    synthesis = load_json(DATA_DIR / "synthesis.json")
    ats_doc = load_json(DATA_DIR / "ats_deltas.json")
    telemetry_doc = load_json(DATA_DIR / "flagship_telemetry.json")

    w1 = baseline["wave_1"]
    w2 = baseline["wave_2"]
    w3 = baseline["wave_3"]
    w4 = baseline["wave_4"]

    now_utc = datetime.now(UTC)
    now_iso = now_utc.strftime("%Y-%m-%dT%H:%M:%SZ")
    today_date = now_utc.strftime("%Y-%m-%d")

    pat_entries = patents_doc["entries"]
    w5_verified = sum(1 for p in pat_entries if p["status"] == "verified_filing")
    w5_negative = sum(1 for p in pat_entries if p["status"] == "negative_evidence")
    dossiers_by_dom = Counter(d["domain_id"] for d in dossiers_doc["dossiers"])

    snapshot_summaries: list[dict[str, Any]] = [
        {
            "wave": "wave-1",
            "snapshot_date": w1["snapshot_date"],
            "domains_count": w1["domains_count"],
            "total_postings": w1["total_postings"],
            "total_companies": w1["total_companies"],
            "dossiers_count": w1["dossiers_count"],
            "patent_entries_count": w1["patent_entries_count"],
            "verified_patents_count": w1["verified_patents_count"],
            "negative_evidence_count": w1["negative_evidence_count"],
            "literature_papers_count": w1["literature_papers_count"],
            "opportunities_count": w1["opportunities_count"],
            "summary_plain": (
                "Wave 1 mapped 3,341 job postings across 6 core areas and 36 startups. "
                "It built 48 patent checks and 36 research summaries."
            ),
            "summary_technical": (
                "Wave 1 core partition across D1-D6 (T01-T15 overflow-mapped): 3,341 postings, 389 companies, "
                "36 R2 dossiers, 48 R3 patent checks (37 verified / 11 negative), and 36 R4 anchor papers."
            ),
        },
        {
            "wave": "wave-2",
            "snapshot_date": w2["snapshot_date"],
            "domains_count": w2["domains_count"],
            "total_postings": w2["total_postings"],
            "total_companies": w2["total_companies"],
            "dossiers_count": w2["dossiers_count"],
            "patent_entries_count": w2["patent_entries_count"],
            "verified_patents_count": w2["verified_patents_count"],
            "negative_evidence_count": w2["negative_evidence_count"],
            "literature_papers_count": w2["literature_papers_count"],
            "opportunities_count": w2["opportunities_count"],
            "summary_plain": (
                "Wave 2 split out 5 physical, chip, energy, voice, and defense areas into 11 total areas. "
                "It added ranked white-space scores across 22 opportunities."
            ),
            "summary_technical": (
                "Wave 2 expanded D1-D11 without double-counting: 66 dossiers, 88 patent entries (71 verified / 17 negative), "
                "66 anchor papers, and 22 ranked synthesis pockets under the 0.30/0.30/0.25/0.15 rubric."
            ),
        },
        {
            "wave": "wave-3",
            "snapshot_date": w3["snapshot_date"],
            "domains_count": w3["domains_count"],
            "total_postings": w3["total_postings"],
            "total_companies": w3["total_companies"],
            "dossiers_count": w3["dossiers_count"],
            "patent_entries_count": w3["patent_entries_count"],
            "verified_patents_count": w3["verified_patents_count"],
            "negative_evidence_count": w3["negative_evidence_count"],
            "literature_papers_count": w3["literature_papers_count"],
            "opportunities_count": w3["opportunities_count"],
            "summary_plain": (
                "Wave 3 added finance, legal, education, and farm areas for 15 total areas. "
                "Coverage reached 90 startups, 120 patent checks, and 30 ranked opportunities."
            ),
            "summary_technical": (
                "Wave 3 completed D1-D15 disjoint partition (3,341 postings, 389 companies): 90 R2 dossiers, "
                f"120 R3 patent entries ({w3['verified_patents_count']} verified / {w3['negative_evidence_count']} negative), "
                "90 R4 papers, 30 ranked synthesis pockets, and T08/T04 supply-chain deltas."
            ),
        },
        {
            "wave": "wave-4",
            "snapshot_date": w4["snapshot_date"],
            "domains_count": w4["domains_count"],
            "total_postings": w4["total_postings"],
            "total_companies": w4["total_companies"],
            "dossiers_count": w4["dossiers_count"],
            "patent_entries_count": w4["patent_entries_count"],
            "verified_patents_count": w4["verified_patents_count"],
            "negative_evidence_count": w4["negative_evidence_count"],
            "literature_papers_count": w4["literature_papers_count"],
            "opportunities_count": w4["opportunities_count"],
            "summary_plain": (
                "Wave 4 added coding, biotech, frontier, kernel, and field-ops areas for 20 total areas. "
                "Coverage reached 120 startups, 160 patent checks, and 40 ranked opportunities."
            ),
            "summary_technical": (
                "Wave 4 completed D1-D20 disjoint partition (3,341 postings, 389 companies): 120 R2 dossiers, "
                f"160 R3 patent entries ({w4['verified_patents_count']} verified / {w4['negative_evidence_count']} negative), "
                "120 R4 papers, 40 ranked synthesis pockets, 12x20 role matrix, and 670/670 startup universe."
            ),
        },
        {
            "wave": "wave-5",
            "snapshot_date": today_date,
            "domains_count": len(crosswalk["domains"]),
            "total_postings": crosswalk["totals"]["unique_postings"],
            "total_companies": crosswalk["totals"]["unique_companies"],
            "dossiers_count": len(dossiers_doc["dossiers"]),
            "patent_entries_count": len(pat_entries),
            "verified_patents_count": w5_verified,
            "negative_evidence_count": w5_negative,
            "literature_papers_count": len(literature_doc["papers"]),
            "opportunities_count": len(synthesis["opportunities"]),
            "summary_plain": (
                "Wave 5 added live hiring board checks, patent re-checks, paper citation speeds, and 20 more startup profiles. "
                "Coverage reached 140 dossiers, 180 patent checks, and 31 verified tool receipts."
            ),
            "summary_technical": (
                f"Wave 5 unifies live telemetry across D1-D20 (3,341 baseline postings / 389 companies): "
                f"{len(dossiers_doc['dossiers'])} R2 dossiers, {len(pat_entries)} R3 patent entries "
                f"({w5_verified} verified / {w5_negative} negative), {len(literature_doc['papers'])} papers with citation velocity, "
                f"{ats_doc['poll_summary']['boards_succeeded']}/{ats_doc['poll_summary']['boards_attempted']} live ATS boards "
                f"({ats_doc['poll_summary']['net_delta']:+d} net), and {len(telemetry_doc['flagship_repos'])} flagship receipts."
            ),
        },
    ]

    # Domain deltas (D1..D20)
    cw_by_id = {d["domain_id"]: d for d in crosswalk["domains"]}
    ats_by_id = {d["domain_id"]: d for d in ats_doc["domain_deltas"]}
    w2_domains = w2["domains"]
    w3_domains = w3["domains"]
    w4_domains = w4["domains"]
    w1_postings = w1["postings_by_domain"]

    domain_deltas: list[dict[str, Any]] = []
    for ds in synthesis["domain_scores"]:
        did = ds["domain_id"]
        cw_dom = cw_by_id[did]
        ats_dom = ats_by_id[did]
        p_w1 = int(w1_postings.get(did, 0))
        w2_dom = w2_domains.get(did)
        w3_dom = w3_domains.get(did)
        w4_dom = w4_domains[did]
        p_w2 = int(w2_dom["postings_w2"]) if w2_dom else 0
        p_w3 = int(w3_dom["postings_w3"]) if w3_dom else 0
        p_w4 = int(w4_dom["postings_w4"])
        p_w5 = int(cw_dom["primary_postings_count"])
        live_ats_net_w5 = int(ats_dom["net_delta"])
        live_ats_churn_w5 = float(ats_dom["churn_rate_pct"])
        dos_w5 = int(dossiers_by_dom[did])

        pat_w2 = int(w2_dom["verified_patents_w2"]) if w2_dom else 0
        pat_w3 = int(w3_dom["verified_patents_w3"]) if w3_dom else 0
        pat_w4 = int(w4_dom["verified_patents_w4"])
        pat_w5 = int(ds["verified_patents_count"])
        neg_w2 = int(w2_dom["negative_evidence_w2"]) if w2_dom else 0
        neg_w3 = int(w3_dom["negative_evidence_w3"]) if w3_dom else 0
        neg_w4 = int(w4_dom["negative_evidence_w4"])
        neg_w5 = int(ds["negative_evidence_count"])

        score_w2 = float(w2_dom["composite_score_w2"]) if w2_dom else None
        score_w3 = float(w3_dom["composite_score_w3"]) if w3_dom else None
        score_w4 = float(w4_dom["composite_score_w4"])
        score_w5 = float(ds["composite_score"])
        score_delta_w2_w3 = (
            round(score_w3 - score_w2, 2) if (score_w2 is not None and score_w3 is not None) else None
        )
        score_delta_w3_w4 = round(score_w4 - score_w3, 2) if score_w3 is not None else None
        score_delta_w4_w5 = round(score_w5 - score_w4, 2)

        domain_deltas.append(
            {
                "domain_id": did,
                "wave": ds["wave"],
                "domain_name": ds["domain_name"],
                "domain_plain_name": ds["domain_plain_name"],
                "postings_w1": p_w1,
                "postings_w2": p_w2,
                "postings_w3": p_w3,
                "postings_w4": p_w4,
                "postings_w5": p_w5,
                "live_ats_net_delta_w5": live_ats_net_w5,
                "live_ats_churn_pct_w5": live_ats_churn_w5,
                "posting_delta_w1_w2": p_w2 - p_w1,
                "posting_delta_w2_w3": p_w3 - p_w2,
                "posting_delta_w3_w4": p_w4 - p_w3,
                "dossiers_w5": dos_w5,
                "verified_patents_w2": pat_w2,
                "verified_patents_w3": pat_w3,
                "verified_patents_w4": pat_w4,
                "verified_patents_w5": pat_w5,
                "patent_delta_w2_w3": pat_w3 - pat_w2,
                "patent_delta_w3_w4": pat_w4 - pat_w3,
                "negative_evidence_w2": neg_w2,
                "negative_evidence_w3": neg_w3,
                "negative_evidence_w4": neg_w4,
                "negative_evidence_w5": neg_w5,
                "composite_score_w2": score_w2,
                "composite_score_w3": score_w3,
                "composite_score_w4": score_w4,
                "composite_score_w5": score_w5,
                "score_delta_w2_w3": score_delta_w2_w3,
                "score_delta_w3_w4": score_delta_w3_w4,
                "score_delta_w4_w5": score_delta_w4_w5,
                "delta_note_plain": build_domain_delta_note_plain(
                    post_w5=p_w5,
                    live_ats_net_w5=live_ats_net_w5,
                    dossiers_w5=dos_w5,
                    pat_w4=pat_w4,
                    pat_w5=pat_w5,
                    score_w4=score_w4,
                    score_w5=score_w5,
                ),
                "delta_note_technical": build_domain_delta_note_technical(
                    dom_id=did,
                    wave=ds["wave"],
                    post_w1=p_w1,
                    post_w2=p_w2,
                    post_w3=p_w3,
                    post_w4=p_w4,
                    post_w5=p_w5,
                    live_ats_net_w5=live_ats_net_w5,
                    live_ats_churn_w5=live_ats_churn_w5,
                    delta_w1_w2=p_w2 - p_w1,
                    delta_w2_w3=p_w3 - p_w2,
                    delta_w3_w4=p_w4 - p_w3,
                    pat_w2=pat_w2,
                    pat_w3=pat_w3,
                    pat_w4=pat_w4,
                    pat_w5=pat_w5,
                    score_w3=score_w3,
                    score_w4=score_w4,
                    score_w5=score_w5,
                ),
            }
        )

    # Opportunity deltas (40 opportunities in Wave 5 rank order)
    w2_opp_by_id = {o["opportunity_id"]: o for o in w2["opportunities"]}
    w3_opp_by_id = {o["opportunity_id"]: o for o in w3["opportunities"]}
    w4_opp_by_id = {o["opportunity_id"]: o for o in w4["opportunities"]}
    opportunity_deltas: list[dict[str, Any]] = []
    for o in synthesis["opportunities"]:
        oid = o["opportunity_id"]
        prev_w2 = w2_opp_by_id.get(oid)
        prev_w3 = w3_opp_by_id.get(oid)
        prev_w4 = w4_opp_by_id[oid]
        rank_w2 = int(prev_w2["rank_w2"]) if prev_w2 else None
        rank_w3 = int(prev_w3["rank_w3"]) if prev_w3 else None
        rank_w4 = int(prev_w4["rank_w4"])
        rank_w5 = int(o["rank"])
        score_w2 = float(prev_w2["score_w2"]) if prev_w2 else None
        score_w3 = float(prev_w3["score_w3"]) if prev_w3 else None
        score_w4 = float(prev_w4["score_w4"])
        score_w5 = float(o["composite_score"])
        opportunity_deltas.append(
            {
                "opportunity_id": oid,
                "domain_id": o["domain_id"],
                "wave": o["wave"],
                "title_plain": o["title_plain"],
                "title_technical": o["title_technical"],
                "rank_w2": rank_w2,
                "rank_w3": rank_w3,
                "rank_w4": rank_w4,
                "rank_w5": rank_w5,
                "rank_delta_w2_w3": (
                    (rank_w2 - rank_w3) if (rank_w2 is not None and rank_w3 is not None) else None
                ),
                "rank_delta_w3_w4": (rank_w3 - rank_w4) if rank_w3 is not None else None,
                "rank_delta_w4_w5": rank_w4 - rank_w5,
                "score_w2": score_w2,
                "score_w3": score_w3,
                "score_w4": score_w4,
                "score_w5": score_w5,
                "score_delta_w2_w3": (
                    round(score_w3 - score_w2, 2)
                    if (score_w2 is not None and score_w3 is not None)
                    else None
                ),
                "score_delta_w3_w4": round(score_w4 - score_w3, 2) if score_w3 is not None else None,
                "score_delta_w4_w5": round(score_w5 - score_w4, 2),
            }
        )

    # Supply chain signals (T08 + T04 from read-only SQLite)
    sc_rows = query_supply_chain_rows(db_path)
    t08_rows = [r for r in sc_rows if r["theme_id"] == "T08"]
    t04_rows = [r for r in sc_rows if r["theme_id"] == "T04"]

    first_seen_min = min(r["first_seen_date"] for r in sc_rows if r["first_seen_date"])
    last_seen_max = max(r["last_seen_date"] for r in sc_rows if r["last_seen_date"])
    multi_cycle_postings = sum(1 for r in sc_rows if len(r["cycles"]) > 1)

    chokepoint_counts: list[dict[str, Any]] = []
    for cp_id, lbl_plain, lbl_tech, pattern, hook in CHOKEPOINT_SPECS:
        rx = re.compile(pattern, re.I)
        matched = [
            r
            for r in sc_rows
            if rx.search(f"{r['title']} {r['evidence_spans_json']} {r['raw_subthemes_json']}")
        ]
        chokepoint_counts.append(
            {
                "chokepoint_id": cp_id,
                "label_plain": lbl_plain,
                "label_technical": lbl_tech,
                "posting_mentions": len(matched),
                "company_count": len({r["company"] for r in matched}),
                "flagship_hook": hook,
            }
        )

    regional_footprints: list[dict[str, Any]] = []
    for reg_id, lbl_plain, lbl_tech, pattern in REGION_SPECS:
        rx = re.compile(pattern, re.I)
        matched = [
            r
            for r in sc_rows
            if rx.search(f"{r['title']} {r['source_url']} {r['evidence_spans_json']}")
        ]
        comp_counts = Counter(r["company"] for r in matched)
        examples = [comp for comp, _ in sorted(comp_counts.items(), key=lambda kv: (-kv[1], kv[0]))[:6]]
        regional_footprints.append(
            {
                "region_id": reg_id,
                "label_plain": lbl_plain,
                "label_technical": lbl_tech,
                "posting_mentions": len(matched),
                "example_companies": examples,
            }
        )

    jur_counts = Counter(
        p["jurisdiction"] for p in pat_entries if p["status"] == "verified_filing"
    )
    patent_jurisdiction_mix = {
        "USPTO": int(jur_counts.get("USPTO", 0)),
        "EPO": int(jur_counts.get("EPO", 0)),
        "WIPO": int(jur_counts.get("WIPO", 0)),
        "Google_Patents": int(jur_counts.get("Google Patents", 0)),
    }

    supply_chain_signals: dict[str, Any] = {
        "target_themes": ["T08", "T04"],
        "total_postings": len(sc_rows),
        "t08_postings": len(t08_rows),
        "t08_companies": len({r["company"] for r in t08_rows}),
        "t04_postings": len(t04_rows),
        "t04_companies": len({r["company"] for r in t04_rows}),
        "capture_window": {
            "first_seen_min": first_seen_min,
            "last_seen_max": last_seen_max,
            "multi_cycle_postings": multi_cycle_postings,
        },
        "chokepoint_counts": chokepoint_counts,
        "regional_footprints": regional_footprints,
        "patent_jurisdiction_mix": patent_jurisdiction_mix,
        "supply_chain_summary_plain": (
            f"Hardware and model serving roles cover {len(sc_rows)} job postings with {multi_cycle_postings} repeating across cycles. "
            "Hiring concentrates on chip packaging checks, optical links, rack cooling, and fast memory walls."
        ),
        "supply_chain_summary_technical": (
            f"T08 (348 postings / 35 companies) and T04 (325 postings / 75 companies) form a 673-posting compute supply-chain pool "
            f"across {first_seen_min}..{last_seen_max} ({multi_cycle_postings} multi-cycle postings). "
            "Chokepoints concentrate in fab/packaging bring-up, photonics fabrics, power/cooling, sovereign cross-border buildouts, and HBM limits."
        ),
    }

    longitudinal: dict[str, Any] = {
        "schema_version": "1.0.0",
        "generated_at": now_iso,
        "wave": "wave-5",
        "hook_id": "w5-flagship-ci-benchmarks",
        "sqlite_sha256": EXPECTED_SQLITE_SHA256,
        "snapshot_summaries": snapshot_summaries,
        "domain_deltas": domain_deltas,
        "opportunity_deltas": opportunity_deltas,
        "supply_chain_signals": supply_chain_signals,
        "what_this_does_not_show": (
            "Deltas track how our fixed job database was grouped across Wave 1 through Wave 5 alongside live public hiring board checks. "
            "They do not measure private headcount, foundry wafer counts, or unannounced regional fabs."
        ),
    }

    schema = load_json(SCHEMA_PATH)
    Draft202012Validator.check_schema(schema)
    validator = Draft202012Validator(schema, format_checker=FormatChecker())
    schema_errs = list(validator.iter_errors(longitudinal))
    if schema_errs:
        details = "; ".join(f"{list(e.absolute_path)}: {e.message}" for e in schema_errs[:5])
        raise ValueError(f"longitudinal.json failed schema validation: {details}")

    post_sha = compute_sha256(db_path)
    if post_sha != EXPECTED_SQLITE_SHA256:
        raise RuntimeError(f"Post-check SQLite SHA-256 mismatch: {post_sha} != {EXPECTED_SQLITE_SHA256}")

    # Double-check all domain_deltas postings sum cleanly across W1..W5
    assert sum(d["postings_w1"] for d in domain_deltas) == 3341
    assert sum(d["postings_w2"] for d in domain_deltas) == 3341
    assert sum(d["postings_w3"] for d in domain_deltas) == 3341
    assert sum(d["postings_w4"] for d in domain_deltas) == 3341
    assert sum(d["postings_w5"] for d in domain_deltas) == 3341
    assert sum(patent_jurisdiction_mix.values()) == w5_verified

    return longitudinal


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Build Wave 1->5 longitudinal deltas and T08/T04 supply-chain ledger (data/longitudinal.json)"
    )
    parser.add_argument("--db-path", type=Path, default=DEFAULT_DB_PATH)
    args = parser.parse_args()

    doc = build_longitudinal(db_path=args.db_path)
    OUTPUT_PATH.write_text(json.dumps(doc, indent=2) + "\n", encoding="utf-8")
    sc = doc["supply_chain_signals"]
    print(
        f"Wrote {OUTPUT_PATH} | snapshots={len(doc['snapshot_summaries'])} "
        f"| domain_deltas={len(doc['domain_deltas'])} "
        f"| opportunity_deltas={len(doc['opportunity_deltas'])} "
        f"| supply_chain={sc['total_postings']} (multi_cycle={sc['capture_window']['multi_cycle_postings']}) "
        f"| sqlite_sha256={doc['sqlite_sha256']}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
