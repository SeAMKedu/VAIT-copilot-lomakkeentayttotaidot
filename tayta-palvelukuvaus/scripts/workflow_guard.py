#!/usr/bin/env python3
"""Validate whole-document coverage, source evidence and the final result."""
from __future__ import annotations
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import sys

import docx_form_engine as eng

VERSION = "1.0.0"


def read(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def norm(text):
    return " ".join(text.split())


def unique(items, key, label):
    result = {}
    for item in items:
        ident = item.get(key)
        if not isinstance(ident, str) or not ident or ident in result:
            raise eng.EngineError("Missing/duplicate " + label)
        result[ident] = item
    return result


def validate_map(inv, mapping):
    errors, warnings = [], []
    original = Path(inv.get("document_path", ""))
    if not original.is_file():
        errors.append("Inventory document_path is missing")
    else:
        current = eng.inspect(eng.Package(original))
        if any(inv.get(k) != current.get(k) for k in ("sha256", "fields", "review_units")):
            errors.append("Inventory coverage was altered or is stale; regenerate with prepare")
    if mapping.get("template_sha256") != inv["sha256"]:
        errors.append("Field map does not match inventory SHA-256")
    units = unique(inv["review_units"], "unit_uid", "inventory unit")
    entries = unique(mapping.get("units", []), "unit_uid", "map unit")
    answers = unique(mapping.get("answers", []), "id", "answer id")
    if not answers:
        errors.append("No answer areas identified in service description")
    fs = unique(inv["fields"], "uid", "inventory field")
    if set(entries) != set(units):
        errors.append("Every inventory review unit must appear exactly once in map")
    assigned = []
    for uid, entry in entries.items():
        if uid not in units:
            continue
        state = entry.get("classification")
        if state not in ("answers", "fixed", "unclear") or not entry.get("reason", "").strip():
            errors.append("Unreviewed classification/reason: " + uid)
        ids = entry.get("answer_ids", [])
        if not isinstance(ids, list):
            errors.append("answer_ids must be a list: " + uid)
            continue
        if state == "answers" and not ids:
            errors.append("Answer-bearing unit has no answers: " + uid)
        if state == "fixed" and ids:
            errors.append("Fixed unit cannot have answers: " + uid)
        if state == "unclear":
            warnings.append("Unclear document unit: " + uid)
        for ident in ids:
            assigned.append(ident)
            answer = answers.get(ident)
            if answer is None or answer.get("unit_uid") != uid:
                errors.append("Answer/unit relation mismatch: " + str(ident))
    if sorted(assigned) != sorted(answers):
        errors.append("Every answer must be assigned to exactly one review unit")
    targets = {}
    for ident, answer in answers.items():
        uid, unit = answer.get("target_uid"), answer.get("unit_uid")
        if not answer.get("question", "").strip():
            errors.append("Missing question: " + ident)
        if uid not in fs or unit not in units or uid not in units[unit]["field_uids"]:
            errors.append("Answer target is not in its current document unit: " + ident)
        if uid in targets:
            errors.append("Duplicate technical answer area; combine its subquestions: " + ident)
        targets[uid] = ident
    fixed = unique(mapping.get("fixed_targets", []), "target_uid", "fixed target")
    for uid, item in fixed.items():
        if uid not in fs or not item.get("reason", "").strip() or uid in targets:
            errors.append("Invalid fixed technical field: " + uid)
    # Native controls and recognizable checkbox glyphs cannot disappear from coverage.
    for uid, field in fs.items():
        kind = field["kind"]
        if kind.startswith(("sdt_", "legacy_")) or kind in ("text_checkbox", "symbol_checkbox"):
            if uid not in targets and uid not in fixed:
                errors.append("Unaccounted technical control: " + uid)
    return errors, warnings


def validate_sources(sources):
    files = unique(sources.get("files", []), "id", "source id")
    passages = {}
    errors, warnings = [], []
    if not any(f.get("role") == "contract" for f in files.values()):
        errors.append("At least one contract source is required")
    for ident, item in files.items():
        if item.get("role") not in ("contract", "attachment", "user_confirmation"):
            errors.append("Invalid source role: " + ident)
        if item.get("coverage") not in ("complete", "partial"):
            errors.append("Missing extraction coverage: " + ident)
        if item.get("coverage") == "partial":
            if not item.get("limitations"):
                errors.append("Partial source needs limitations: " + ident)
            warnings.append("Source was only partly readable: " + ident)
        path = Path(item.get("text_path", ""))
        if not path.is_file() or digest(path) != item.get("text_sha256"):
            errors.append("Missing/changed extracted source text: " + ident)
            continue
        if item.get("role") != "user_confirmation":
            raw = Path(item.get("file_path", ""))
            if not raw.is_file() or digest(raw) != item.get("sha256"):
                errors.append("Missing/changed original source file: " + ident)
        text = norm(path.read_text(encoding="utf-8"))
        try:
            per_source = unique(item.get("passages", []), "id", "passage id")
        except eng.EngineError as e:
            errors.append(ident + ": " + str(e))
            continue
        for pid, passage in per_source.items():
            quote = passage.get("quote", "")
            if not isinstance(quote, str) or not quote.strip() or norm(quote) not in text:
                errors.append("Quote is absent from extracted source: " + ident + "/" + pid)
            if not passage.get("location", "").strip():
                errors.append("Missing passage location: " + ident + "/" + pid)
            passages[(ident, pid)] = passage
    return errors, warnings, passages


def build_plan(inv, mapping, worklist, sources):
    errors, warnings = validate_map(inv, mapping)
    se, sw, passages = validate_sources(sources)
    errors.extend(se)
    warnings.extend(sw)
    if worklist.get("template_sha256") != inv["sha256"]:
        errors.append("Worklist does not match inventory SHA-256")
    answers = unique(mapping.get("answers", []), "id", "answer id")
    items = unique(worklist.get("items", []), "id", "worklist id")
    fields = unique(inv["fields"], "uid", "field uid")
    path = Path(inv.get("document_path", ""))
    actual_fields = {}
    if not path.is_file() or digest(path) != inv["sha256"]:
        errors.append("Inventory starting document is missing or changed")
    else:
        actual_fields = unique(eng.fields(eng.Package(path)), "uid", "actual field uid")
    if set(items) != set(answers):
        errors.append("Worklist must cover every mapped answer exactly once")
    changes = []
    for ident, item in items.items():
        answer = answers.get(ident)
        if answer is None or answer.get("target_uid") not in fields:
            continue
        field = actual_fields.get(answer["target_uid"], fields[answer["target_uid"]])
        decision, mode = item.get("decision"), item.get("mode")
        if decision not in ("confirmed", "missing", "conflict", "not_applicable", "blocked"):
            errors.append("Invalid decision: " + ident)
        if mode not in ("change", "keep", "clear", "blocked"):
            errors.append("Invalid write mode: " + ident)
        if not item.get("reason", "").strip():
            errors.append("Missing decision reason: " + ident)
        evidence = item.get("evidence", [])
        if not isinstance(evidence, list):
            errors.append("Evidence must be a list: " + ident)
            evidence = []
        if decision in ("confirmed", "not_applicable") and not evidence:
            errors.append("Source-confirmed answer has no evidence: " + ident)
        if decision == "conflict" and len(evidence) < 2:
            errors.append("Conflict needs at least two source passages: " + ident)
        for link in evidence:
            if not isinstance(link, dict) or (link.get("source_id"), link.get("passage_id")) not in passages:
                errors.append("Invalid evidence reference: " + ident)
        if decision in ("missing", "conflict", "blocked"):
            warnings.append("Unresolved answer: " + ident + " (" + decision + ")")
            if mode not in ("clear", "blocked"):
                errors.append("Unresolved answer must be neutralized or blocked: " + ident)
        if mode == "blocked":
            warnings.append("Answer could not be written: " + ident)
            continue
        action = item.get("action")
        change = {"key": ident,
                  "selector": {"part": field["part"], "uid": field["uid"]},
                  "action": action, "value": item.get("value"),
                  "expected_text": field["current_text"]}
        if action == "replace_text":
            change["old_text"] = item.get("old_text")
        if mode == "clear":
            if decision == "confirmed":
                errors.append("A confirmed answer must be written or kept, not neutralized: " + ident)
            value = item.get("value")
            if action == "set_text" and value != "":
                errors.append("Text neutralization must write an empty string: " + ident)
            elif action == "replace_text" and value != "":
                errors.append("Partial text neutralization must write an empty string: " + ident)
            elif action == "select":
                allowed = {o["display"] for o in field.get("options", [])}
                if value not in allowed or value not in ("", "Valitse kohde.", "Ei valintaa", "Valitse"):
                    errors.append("Unknown dropdown neutral state; report blocked instead: " + ident)
            elif action == "set_checkbox":
                errors.append("An unknown fact cannot be represented by a checkbox false; use blocked: " + ident)
        if mode == "change" and decision not in ("confirmed", "not_applicable"):
            errors.append("Only source-confirmed facts may be written as answers: " + ident)
        try:
            eng.validate_manifest({"schema_version": "1.0",
                "document": {"template_sha256": inv["sha256"]}, "changes": [change]})
            eng.expected_state(field, change)
        except (eng.EngineError, KeyError, TypeError) as e:
            errors.append("Invalid answer operation " + ident + ": " + str(e))
            continue
        if mode == "keep":
            expected, _ = eng.expected_state(field, change)
            if field["current_text"] != expected:
                errors.append("Keep mode does not match existing value: " + ident)
            if decision not in ("confirmed", "not_applicable"):
                errors.append("Existing content must have evidence before keeping it: " + ident)
            if field.get("node") is not None:
                try:
                    eng.verify_change(eng.Package(path), field, change)
                except eng.EngineError as e:
                    errors.append("Keep mode must verify technical state; use change to normalize: " + ident + ": " + str(e))
        else:
            if not field["supported"]:
                errors.append("Unsupported target must be explicitly blocked: " + ident)
            changes.append(change)
    # Reuse editor preflight for ancestor/descendant overlap checks before any write.
    nodes = {f["uid"]: f for f in inv["fields"]}
    for i, a in enumerate(changes):
        fa = nodes[a["selector"]["uid"]]
        for b in changes[i + 1:]:
            fb = nodes[b["selector"]["uid"]]
            pa, pb = fa["xpath"], fb["xpath"]
            if fa["part"] == fb["part"] and (
                pa == pb or pa.startswith(pb + "/") or pb.startswith(pa + "/")):
                errors.append("Overlapping changes: " + a["key"] + "/" + b["key"])
    manifest = {"schema_version": "1.0", "document": {"template_sha256": inv["sha256"]},
                "defaults": {"font_color": "00B050"}, "changes": changes}
    return errors, warnings, manifest


def result_check(inv, mapping, worklist, sources, manifest, output, semantic):
    errors, warnings, expected_manifest = build_plan(inv, mapping, worklist, sources)
    if manifest != expected_manifest:
        errors.append("Manifest was altered or changes were dropped after plan validation")
    pkg = eng.Package(output)
    verified = eng.verify(pkg, manifest)
    for entry in verified["results"]:
        if entry["status"] != "ok":
            errors.append("Written value did not verify: " + entry["key"])
    actual = eng.fields(pkg)
    items = unique(worklist.get("items", []), "id", "worklist id")
    answers = unique(mapping.get("answers", []), "id", "answer id")
    fields = unique(inv["fields"], "uid", "field uid")
    for ident, item in items.items():
        if item.get("mode") != "keep" or ident not in answers:
            continue
        orig = fields[answers[ident]["target_uid"]]
        try:
            f = eng.resolve(actual, {"part": orig["part"], "uid": orig["uid"]}, after=True)
            change = {"key": ident, "action": item["action"], "value": item.get("value"),
                      "expected_text": orig["current_text"]}
            if item["action"] == "replace_text":
                change["old_text"] = item.get("old_text")
            eng.verify_change(pkg, f, change)
        except eng.EngineError as e:
            errors.append(str(e))
    if semantic.get("output_sha256") != pkg.sha256 or semantic.get("template_sha256") != inv["sha256"]:
        errors.append("Semantic review does not describe the current input/output files")
    reviews = unique(semantic.get("answers", []), "id", "review id")
    if set(reviews) != set(answers):
        errors.append("Final semantic review must cover every mapped answer")
    for ident, review in reviews.items():
        if not review.get("reason", "").strip():
            errors.append("Missing final review reason: " + ident)
        if review.get("result") not in ("passed", "failed", "unresolved"):
            errors.append("Invalid semantic review result: " + ident)
        if review.get("result") == "failed":
            errors.append("Semantic review failed: " + ident)
        elif review.get("result") == "unresolved":
            warnings.append("Semantic review unresolved: " + ident)
        elif not all(review.get(k) is True for k in (
                "question_checked", "evidence_checked", "location_checked")):
            errors.append("Incomplete source/question/location review: " + ident)
        if ident in items and items[ident].get("decision") in ("missing", "conflict", "blocked") \
                and review.get("result") == "passed":
            errors.append("Unresolved answer falsely marked passed: " + ident)
    checks = semantic.get("consistency", [])
    topics = {c.get("topic") for c in checks}
    if topics != {"dates", "responsibilities", "systems", "repeated_facts"} or len(checks) != 4:
        errors.append("Review dates, responsibilities, systems and repeated_facts exactly once")
    for check in checks:
        if not check.get("reason", "").strip() or check.get("result") not in (
                "passed", "failed", "unresolved", "not_applicable"):
            errors.append("Invalid consistency review")
        if check.get("result") == "failed":
            errors.append("Internal contradiction: " + str(check.get("topic")))
        elif check.get("result") == "unresolved":
            warnings.append("Unresolved consistency review: " + str(check.get("topic")))
        if any(i not in answers for i in check.get("answer_ids", [])):
            errors.append("Consistency check references unknown answer")
    for check in ("visual", "word"):
        status = semantic.get("checks", {}).get(check, {})
        if status.get("status") not in ("done", "unavailable", "partial") or not status.get("note", "").strip():
            errors.append("Record whether " + check + " inspection was performed")
        if check == "visual" and status.get("status") != "done":
            warnings.append("Full visual inspection was not performed")
    return errors, warnings, verified


def report(errors, warnings, **extra):
    return {"guard_version": VERSION, "status": "blocked" if errors else
            "partial" if warnings else "ok", "can_write": not errors,
            "errors": errors, "warnings": warnings, **extra}


def prepare(template, workdir):
    workdir = Path(workdir)
    if workdir.exists():
        raise eng.EngineError("Use a new work directory; previous files must not be deleted")
    eng.Package(template)  # validate before creating a work directory
    workdir.mkdir(parents=True)
    source = workdir / "template.docx"
    shutil.copy2(template, source)
    pkg = eng.Package(source)
    inventory = eng.inspect(pkg)
    skeleton = {"template_sha256": inventory["sha256"],
        "units": [{"unit_uid": u["unit_uid"], "classification": "unreviewed",
                   "reason": "", "answer_ids": []} for u in inventory["review_units"]],
        "answers": [], "fixed_targets": []}
    eng.write_json(workdir / "inventory.json", inventory)
    eng.write_json(workdir / "fieldmap.json", skeleton)
    eng.write_json(workdir / "run_context.json", {
        "release": "v4", "engine_version": eng.VERSION, "guard_version": VERSION,
        "engine_path": str(Path(eng.__file__).resolve()),
        "guard_path": str(Path(__file__).resolve()), "python": sys.executable,
        "workdir": str(workdir.resolve()), "template_sha256": pkg.sha256})
    return report([], [], review_units=len(inventory["review_units"]),
                  message="Review every unit and create sources/worklist before writing")


def cli(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(dest="command", required=True)
    a = sub.add_parser("prepare")
    a.add_argument("--template", required=True)
    a.add_argument("--workdir", required=True)
    a.add_argument("--report", required=True)
    for command in ("check-map", "plan", "check-result"):
        a = sub.add_parser(command)
        for name in ("inventory", "map", "report"):
            a.add_argument("--" + name, required=True)
        if command != "check-map":
            a.add_argument("--worklist", required=True)
            a.add_argument("--sources", required=True)
            a.add_argument("--manifest", required=True)
        if command == "check-result":
            a.add_argument("--output", required=True)
            a.add_argument("--semantic-review", required=True)
    args = p.parse_args(argv)
    try:
        protected = [v for k, v in vars(args).items()
                     if k not in ("command", "report", "workdir") and isinstance(v, str)]
        if Path(args.report).resolve() in [Path(v).resolve() for v in protected]:
            raise eng.EngineError("Report must not overwrite input/output")
        if args.command == "prepare":
            result = prepare(args.template, args.workdir)
        else:
            inv, mapping = read(args.inventory), read(args.map)
            if args.command == "check-map":
                errors, warnings = validate_map(inv, mapping)
                result = report(errors, warnings, mapped_answers=len(mapping.get("answers", [])))
            else:
                worklist, sources = read(args.worklist), read(args.sources)
                if args.command == "plan":
                    errors, warnings, manifest = build_plan(inv, mapping, worklist, sources)
                    if not errors:
                        target = Path(args.manifest).resolve()
                        inputs = [Path(getattr(args, n)).resolve() for n in ("inventory", "map", "worklist", "sources")]
                        if target in inputs:
                            raise eng.EngineError("Manifest output must not overwrite a planning input")
                        eng.write_json(args.manifest, manifest)
                    result = report(errors, warnings, planned_changes=len(manifest["changes"]))
                else:
                    errors, warnings, verified = result_check(inv, mapping, worklist, sources,
                        read(args.manifest), args.output, read(args.semantic_review))
                    result = report(errors, warnings, technical_verify=verified,
                                    output_sha256=digest(args.output))
        eng.write_json(args.report, result)
        print(json.dumps({"status": result["status"], "report": args.report}))
        return 1 if result["errors"] else 2 if result["warnings"] else 0
    except (eng.EngineError, OSError, ValueError, KeyError, TypeError) as e:
        result = report([str(e)], [])
        if Path(args.report).resolve() not in [Path(v).resolve() for v in protected]:
            eng.write_json(args.report, result)
        print(json.dumps(result, ensure_ascii=False), file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(cli())

