#!/usr/bin/env python3
"""Embed the two navigation models in a standalone Undertaking atlas."""

import argparse
import ast
import base64
import gzip
from hashlib import sha256
import json
from pathlib import Path


ATLAS = Path(__file__).resolve().parent


def load_model(path, role):
    data = path.read_bytes()
    model = json.loads(data)
    if not isinstance(model, dict) or model.get("schema") != "undertaking.menu-lts/v1":
        raise ValueError(f"{path}: expected schema undertaking.menu-lts/v1")
    if model.get("build") != role:
        raise ValueError(f"{path}: expected the {role} model")
    for key in ("inventory", "nodes", "edges", "checks", "findings", "inputs"):
        if not isinstance(model.get(key), list):
            raise ValueError(f"{path}: expected array for {key}")
    for key in ("nodes", "edges"):
        ids = [record["id"] for record in model[key]]
        if len(ids) != len(set(ids)):
            raise ValueError(f"{path}: duplicated IDs in {key}")
    return model, sha256(data).hexdigest()


def load_projections(path, model, digest):
    def require(condition, message):
        if not condition:
            raise ValueError(f"{path}: {message}")

    report = json.loads(path.read_bytes())
    require(report["model_sha256"] == digest, "replay report model SHA-256 differs from the candidate")
    inputs = {entry["id"]: entry for entry in model["inputs"]}
    for key in ("rom_sha256", "symbols_sha256"):
        expected = {entry.get(key) for entry in inputs.values()} - {None}
        require(expected == {report[key]} and bool(report[key]), f"replay report {key} differs from the candidate")

    warnings = [finding for finding in model["findings"]
                if (finding.get("code"), finding.get("severity"), finding.get("status")) ==
                ("forward-cycle", "warning", "projected")]
    edges = {edge["id"]: edge for edge in model["edges"]}
    expected_pairs = {}
    for warning in warnings:
        pair = [edges[edge] for edge in warning["edges"]]
        require(len(pair) == 2, f"warning {warning['id']} does not have two starts")
        first, second = pair
        require(first["id"] != second["id"] and first["input"] == second["input"]
                and first["source_signature"] == second["target_signature"]
                and first["target_signature"] == second["source_signature"]
                and {edge["source_signature"][0] for edge in pair} == {"PLANS", "ORDERS"}
                and first["source_signature"][1] == second["source_signature"][1],
                f"warning {warning['id']} does not describe a Plans and Orders pair")
        for edge in pair:
            require(edge["witnessed"] is True and edge["button"] == "a",
                    f"warning {warning['id']} does not have witnessed forward moves")
            expected_pairs[(warning["id"], edge["id"])] = edge

    runs = report["runs"]
    require(isinstance(runs, list) and runs and expected_pairs, "replay report has no warning runs")
    seen = set()
    all_reverse_choices_absent = True
    for run in runs:
        pair = (run["warning"], run["edge"])
        require(pair in expected_pairs and pair not in seen, f"invalid or duplicate warning and edge pair {pair}")
        seen.add(pair)
        edge = expected_pairs[pair]
        origin = inputs[edge["input"]]
        evidence_keys = (("checkpoint", "checkpoint"), ("journal", "journal"),
                         ("journal_sha256", "journal_sha256"), ("source_report", "path"),
                         ("source_report_sha256", "report_sha256"))
        require(all(run[key] == origin[source_key] for key, source_key in evidence_keys)
                and run["route"] == edge["route"] and run["precision"] == edge["route_precision"],
                f"replay input differs from the model for {pair}")
        for marker, signature in (("caller", "source_signature"), ("arrival", "target_signature")):
            pointer = run[marker]["pointer"]
            require([pointer["page"], pointer["ref"]] == edge[signature][:2],
                    f"replay {marker} differs from the model for {pair}")
        require(all(run["selected"].get(key) == value for key, value in edge["selection"].items()),
                f"replay selection differs from the model for {pair}")
        require(run["outcome"] in {"reverse-link-absent", "forward-round-trip"}
                and run["back_restored"] is True and run["back"] == run["caller"]
                and run["campaign_unchanged"] is True and run["tabs"] and run["inputs"],
                f"replay evidence is incomplete for {pair}")
        all_reverse_choices_absent &= run["outcome"] == "reverse-link-absent"
    require(seen == set(expected_pairs), "replay report must cover both starts of every projected Plans and Orders warning")
    require(report["passed"] is all_reverse_choices_absent, "replay report outcome conflicts with its runs")
    return report


def goal_titles():
    editorial = ATLAS.parents[1] / "journeys/review/editorial.py"
    if not editorial.is_file():
        return {}
    for entry in ast.parse(editorial.read_text(encoding="utf-8")).body:
        if isinstance(entry, ast.Assign) and any(
            isinstance(target, ast.Name) and target.id == "CHAPTERS" for target in entry.targets
        ):
            return {key: chapter[1] for key, chapter in ast.literal_eval(entry.value).items()}
    return {}


def build_atlas(signed, candidate, output, projections=None):
    candidate_model, candidate_digest = load_model(candidate, "candidate")
    payload = {"candidate": candidate_model, "goal_titles": goal_titles()}
    if projections is not None:
        payload["projections"] = load_projections(projections, candidate_model, candidate_digest)
    payload["signed"], _ = load_model(signed, "signed")
    payload = json.dumps(payload, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    data = base64.b64encode(gzip.compress(payload, mtime=0)).decode("ascii")
    template = (ATLAS / "index.template.html").read_text(encoding="utf-8")
    styles = (ATLAS / "atlas.css").read_text(encoding="utf-8")
    script = (ATLAS / "atlas.js").read_text(encoding="utf-8")
    html = (
        template.replace("/* ATLAS_STYLES */", styles, 1)
        .replace("/* ATLAS_SCRIPT */", script, 1)
        .replace("/* ATLAS_DATA */", data, 1)
    )
    output.write_text(html, encoding="utf-8")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--signed", type=Path, required=True, help="Build 001 model JSON")
    parser.add_argument("--candidate", type=Path, required=True, help="Build 002 model JSON")
    parser.add_argument("--projections", type=Path, help="Native replay report for projected candidate cycles")
    parser.add_argument("--output", type=Path, default=ATLAS / "index.html")
    args = parser.parse_args()
    try:
        build_atlas(args.signed, args.candidate, args.output, args.projections)
    except (OSError, ValueError, KeyError, TypeError) as error:
        parser.error(str(error))


if __name__ == "__main__":
    main()
