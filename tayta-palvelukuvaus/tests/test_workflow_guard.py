import copy
import hashlib
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import workflow_guard as guard
import test_engine as fixture


class GuardTests(fixture.EngineTests):
    # Inherit fixture setup only, not the engine test methods.
    pass


class WorkflowTests(unittest.TestCase):
    def setUp(self):
        self.env = fixture.EngineTests()
        self.env.setUp()
        self.root = self.env.root
        self.pkg = self.env.pkg
        self.inv = fixture.eng.inspect(self.pkg)
        target = next(f for f in self.inv["fields"] if f.get("tag") == "nimi")
        self.target = target
        unit = next(u for u in self.inv["review_units"] if target["uid"] in u["field_uids"])
        answer = {"id": "name", "question": "Asiakkaan nimi", "unit_uid": unit["unit_uid"],
                  "target_uid": target["uid"]}
        self.mapping = {"template_sha256": self.inv["sha256"],
            "units": [{"unit_uid": u["unit_uid"],
                       "classification": "answers" if u == unit else "fixed",
                       "reason": "Synthetic question" if u == unit else "Synthetic fixed content",
                       "answer_ids": ["name"] if u == unit else []} for u in self.inv["review_units"]],
            "answers": [answer],
            "fixed_targets": [{"target_uid": f["uid"], "reason": "Synthetic fixed control"}
                for f in self.inv["fields"] if f["uid"] != target["uid"] and
                (f["kind"].startswith(("sdt_", "legacy_")) or
                 f["kind"] in ("text_checkbox", "symbol_checkbox"))]}
        source = self.root / "contract.txt"
        source.write_text("Asiakkaan nimi on Testi Oy.", encoding="utf-8")
        h = guard.digest(source)
        self.sources = {"files": [{"id": "contract", "role": "contract", "coverage": "complete",
            "limitations": [], "file_path": str(source), "sha256": h,
            "text_path": str(source), "text_sha256": h,
            "passages": [{"id": "name", "location": "Section 1",
                          "quote": "Asiakkaan nimi on Testi Oy."}]}]}
        self.work = {"template_sha256": self.inv["sha256"], "items": [{
            "id": "name", "decision": "confirmed", "mode": "change", "action": "set_text",
            "value": "Testi Oy", "reason": "Exact name stated in contract",
            "evidence": [{"source_id": "contract", "passage_id": "name"}]}]}

    def tearDown(self):
        self.env.tearDown()

    def plan(self):
        return guard.build_plan(self.inv, self.mapping, self.work, self.sources)

    def result_args(self):
        e, w, m = self.plan()
        self.assertEqual(e, [])
        self.assertEqual(w, [])
        output = self.root / "output.docx"
        report = fixture.eng.apply(self.pkg, m, output)
        self.assertEqual(report["status"], "ok")
        semantic = {"template_sha256": self.inv["sha256"], "output_sha256": guard.digest(output),
            "answers": [{"id": "name", "question_checked": True, "evidence_checked": True,
                "location_checked": True, "result": "passed", "reason": "Synthetic reviewed fixture"}],
            "consistency": [{"topic": t, "result": "not_applicable",
                "answer_ids": ["name"], "reason": "No related pairs in synthetic fixture"}
                for t in ("dates", "responsibilities", "systems", "repeated_facts")],
            "checks": {"visual": {"status": "done", "note": "Test metadata only"},
                       "word": {"status": "unavailable", "note": "No Word in test runtime"}}}
        return m, output, semantic

    def test_valid_plan_and_result(self):
        m, output, s = self.result_args()
        e, w, _ = guard.result_check(self.inv, self.mapping, self.work, self.sources, m, output, s)
        self.assertEqual(e, [])
        self.assertEqual(w, [])

    def test_omitted_row_blocks_writing(self):
        self.mapping["units"].pop()
        self.assertTrue(self.plan()[0])

    def test_omitted_native_control_blocks_writing(self):
        self.mapping["fixed_targets"].pop()
        self.assertTrue(self.plan()[0])

    def test_map_created_only_from_selected_changes_is_rejected(self):
        self.mapping["units"] = [u for u in self.mapping["units"] if u["answer_ids"]]
        self.assertTrue(self.plan()[0])

    def test_unreviewed_unit_is_rejected(self):
        self.mapping["units"][-1]["classification"] = "unreviewed"
        self.assertTrue(self.plan()[0])

    def test_unclear_unit_causes_partial_not_fake_completion(self):
        self.mapping["units"][-1]["classification"] = "unclear"
        e, w, m = self.plan()
        self.assertEqual(e, [])
        self.assertTrue(w)

    def test_missing_source_evidence_rejected(self):
        self.work["items"][0]["evidence"] = []
        self.assertTrue(self.plan()[0])

    def test_invented_quote_rejected(self):
        self.sources["files"][0]["passages"][0]["quote"] = "Fabricated statement"
        self.assertTrue(self.plan()[0])

    def test_source_changed_after_reading_is_rejected(self):
        Path(self.sources["files"][0]["text_path"]).write_text("changed")
        self.assertTrue(self.plan()[0])

    def test_inventory_cannot_hide_a_question_by_removing_entries(self):
        self.inv['review_units'].pop()
        self.mapping['units'].pop()
        self.assertTrue(any('coverage was altered' in e for e in self.plan()[0]))

    def test_native_checkbox_plan_uses_actual_xml_state(self):
        target=next(f for f in self.inv['fields'] if f.get('tag')=='alv')
        old=self.mapping['answers'][0]['target_uid']
        unit=next(u for u in self.inv['review_units'] if target['uid'] in u['field_uids'])
        self.mapping['answers'][0].update(target_uid=target['uid'],unit_uid=unit['unit_uid'])
        for entry in self.mapping['units']:
            entry.update(classification='answers' if entry['unit_uid']==unit['unit_uid'] else 'fixed',
                         answer_ids=['name'] if entry['unit_uid']==unit['unit_uid'] else [])
        self.mapping['fixed_targets']=[f for f in self.mapping['fixed_targets'] if f['target_uid']!=target['uid']]
        self.mapping['fixed_targets'].append({'target_uid':old,'reason':'Synthetic fixed control'})
        self.work['items'][0].update(action='set_checkbox',value=True)
        self.assertEqual(self.plan()[0],[])

    def test_unknown_checkbox_cannot_be_cleared_to_false(self):
        self.test_native_checkbox_plan_uses_actual_xml_state()
        self.work['items'][0].update(decision='missing',mode='clear',value=False,evidence=[])
        self.assertTrue(any('unknown fact' in e for e in self.plan()[0]))

    def test_unknown_evidence_reference_rejected(self):
        self.work["items"][0]["evidence"][0]["passage_id"] = "absent"
        self.assertTrue(self.plan()[0])

    def test_every_answer_needs_a_worklist_item(self):
        self.work["items"] = []
        self.assertTrue(self.plan()[0])

    def test_stale_prefill_cannot_be_kept_without_source(self):
        item = self.work["items"][0]
        item.update(decision="missing", mode="keep", value=self.target["current_text"], evidence=[])
        self.assertTrue(self.plan()[0])

    def test_missing_text_can_be_cleared_but_remains_partial(self):
        item = self.work["items"][0]
        item.update(decision="missing", mode="clear", value="", evidence=[])
        e, w, m = self.plan()
        self.assertEqual(e, [])
        self.assertTrue(w)
        self.assertEqual(m["changes"][0]["value"], "")

    def test_confirmed_answer_cannot_be_erased_as_neutral(self):
        self.work["items"][0].update(mode="clear", value="")
        self.assertTrue(self.plan()[0])

    def test_dropped_manifest_change_is_detected(self):
        m, out, s = self.result_args()
        m["changes"] = []
        e, w, v = guard.result_check(self.inv, self.mapping, self.work, self.sources, m, out, s)
        self.assertTrue(any("dropped" in a for a in e))

    def test_final_review_must_cover_every_answer(self):
        m, out, s = self.result_args()
        s["answers"] = []
        self.assertTrue(guard.result_check(self.inv, self.mapping, self.work, self.sources, m, out, s)[0])

    def test_internal_contradiction_rejects_completion(self):
        m, out, s = self.result_args()
        s["consistency"][0]["result"] = "failed"
        self.assertTrue(guard.result_check(self.inv, self.mapping, self.work, self.sources, m, out, s)[0])

    def test_semantic_review_is_bound_to_saved_document(self):
        m, out, s = self.result_args()
        s["output_sha256"] = "0" * 64
        self.assertTrue(guard.result_check(self.inv, self.mapping, self.work, self.sources, m, out, s)[0])

    def test_prepare_never_deletes_existing_work(self):
        workdir = self.root / "work"
        guard.prepare(self.env.template, workdir)
        marker = workdir / "marker.txt"
        marker.write_text("keep")
        with self.assertRaises(guard.eng.EngineError):
            guard.prepare(self.env.template, workdir)
        self.assertEqual(marker.read_text(), "keep")


# Avoid rerunning the inherited engine cases.
del GuardTests


if __name__ == "__main__":
    unittest.main()

