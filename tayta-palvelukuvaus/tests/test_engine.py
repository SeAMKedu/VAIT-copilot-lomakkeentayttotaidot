"""Self-contained regression tests. Fixtures contain synthetic data only."""
import copy
import importlib.util
import json
from pathlib import Path
import sys
import tempfile
import unittest
import zipfile

from lxml import etree as E

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "docx_form_engine.py"
spec = importlib.util.spec_from_file_location("engine", SCRIPT)
eng = importlib.util.module_from_spec(spec)
spec.loader.exec_module(eng)
W = eng.NS["w"]
NS = eng.NS


def el(name, text=None, **attrs):
    node = E.Element(eng.q(name))
    for key, value in attrs.items():
        node.set(eng.q(key.replace("_", ":")), str(value))
    node.text = text
    return node


def run(text):
    r = el("w:r")
    r.append(el("w:t", text))
    r[0].set(eng.XMLSPACE, 'preserve')
    return r


def paragraph(text=""):
    p = el("w:p")
    p.append(run(text))
    return p


def sdt(tag, kind="text", value="", binding=None):
    node = el("w:sdt")
    props = el("w:sdtPr")
    props.extend([el("w:tag", w_val=tag), el("w:alias", w_val=tag),
                  el("w:id", w_val=str(100 + sum(map(ord, tag))))])
    if kind == "text":
        props.append(el("w:text"))
    elif kind in ("dropdown", "combo"):
        dd = el("w:dropDownList" if kind == "dropdown" else "w:comboBox")
        for display, val in [("Valitse", ""), ("Asiakas", "client"),
                             ("Palveluntarjoaja", "provider")]:
            dd.append(el("w:listItem", w_displayText=display, w_value=val))
        props.append(dd)
    elif kind == "checkbox":
        box = el("w14:checkbox")
        box.extend([el("w14:checked", w14_val="0"),
                    el("w14:checkedState", w14_val="2612", w14_font="DejaVu Sans"),
                    el("w14:uncheckedState", w14_val="2610", w14_font="DejaVu Sans")])
        props.append(box)
    if binding:
        props.append(el("w:dataBinding", w_storeItemID="{TEST}", w_xpath=binding))
    content = el("w:sdtContent")
    content.append(run(value))
    node.extend([props, content])
    return node


def legacy(name, kind, value=""):
    p = paragraph(name + ": ")
    begin = el("w:fldChar", w_fldCharType="begin")
    ff = el("w:ffData")
    ff.append(el("w:name", w_val=name))
    if kind == "text":
        ff.append(el("w:textInput"))
    elif kind == "dropdown":
        dd = el("w:ddList")
        dd.extend([el("w:result", w_val="0"), el("w:listEntry", w_val="Valitse"),
                   el("w:listEntry", w_val="Asiakas"),
                   el("w:listEntry", w_val="Palveluntarjoaja")])
        ff.append(dd)
    else:
        box = el("w:checkBox")
        box.append(el("w:checked", w_val="0"))
        ff.append(box)
    begin.append(ff)
    r = el("w:r")
    r.append(begin)
    p.append(r)
    r = el("w:r")
    r.append(el("w:instrText", {"text": " FORMTEXT ", "dropdown": " FORMDROPDOWN ",
                                "checkbox": " FORMCHECKBOX "}[kind]))
    p.append(r)
    r = el("w:r")
    r.append(el("w:fldChar", w_fldCharType="separate"))
    p.append(r)
    p.append(run(value))
    r = el("w:r")
    r.append(el("w:fldChar", w_fldCharType="end"))
    p.append(r)
    p.append(run(" kiinteä loppu"))
    return p


def fixture(path, reorder=False, binding=None):
    doc = E.Element(eng.q("w:document"), nsmap={k: NS[k] for k in ("w", "w14")})
    body = el("w:body")
    doc.append(body)
    body.append(paragraph("Palvelukuvaus – synteettinen testilomake"))
    table = el("w:tbl")
    table_props = el("w:tblPr")
    borders = el("w:tblBorders")
    for side in ("top", "left", "bottom", "right", "insideH", "insideV"):
        borders.append(el("w:" + side, w_val="single", w_sz="4", w_color="D9D9D9"))
    table_props.append(borders)
    table.append(table_props)
    labels = ["Yrityksen nimi", "Henkilöstömäärä", "Toiminnan kuvaus"]
    if reorder:
        labels = ["Uusi kysymys", "Toiminnan kuvaus", "Yrityksen nimi", "Henkilöstömäärä"]
    for label in labels:
        row = el("w:tr")
        for text in (label, ""):
            cell = el("w:tc")
            cell.append(paragraph(text))
            row.append(cell)
        table.append(row)
    body.append(table)
    body.append(paragraph("Yhteyshenkilö: ____; vakioehto säilyy."))
    for tag, kind, value in [("nimi", "text", "Anna nimi"),
                             ("vastuu", "dropdown", "Valitse"),
                             ("combo", "combo", "Valitse"),
                             ("alv", "checkbox", "☐")]:
        p = paragraph(tag + ": ")
        p.append(sdt(tag, kind, value, binding if tag == "nimi" else None))
        body.append(p)
    for name, kind, value in [("legacy_name", "text", "Vanha"),
                              ("legacy_role", "dropdown", "Valitse"),
                              ("legacy_check", "checkbox", "☐")]:
        body.append(legacy(name, kind, value))
    sect = el("w:sectPr")
    sect.extend([el("w:pgSz", w_w="11906", w_h="16838"),
                 el("w:pgMar", w_top="1000", w_right="1000", w_bottom="1000", w_left="1000")])
    body.append(sect)
    types = b'''<?xml version="1.0"?><Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">
<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>
<Default Extension="xml" ContentType="application/xml"/>
<Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/>
</Types>'''
    rels = b'''<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">
<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/>
</Relationships>'''
    data = {"[Content_Types].xml": types, "_rels/.rels": rels,
            "word/document.xml": E.tostring(doc, xml_declaration=True, encoding="UTF-8"),
            "unchanged.bin": b"UNTOUCHED\x00\xff"}
    if binding:
        data["customXml/item1.xml"] = b'<root><name code="OLD">Anna nimi</name></root>'
        data["customXml/itemProps1.xml"] = (
            '<ds:datastoreItem xmlns:ds="' + NS["ds"] + '" ds:itemID="{TEST}"/>').encode()
        data["customXml/_rels/item1.xml.rels"] = (
            '<Relationships xmlns="' + NS["r"] + '"><Relationship Id="p1" '
            'Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/customXmlProps" '
            'Target="itemProps1.xml"/></Relationships>').encode()
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
        for name, value in data.items():
            z.writestr(name, value)
    return path


class EngineTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.template = fixture(self.root / "template.docx")
        self.output = self.root / "output.docx"
        self.pkg = eng.Package(self.template)

    def tearDown(self):
        self.tmp.cleanup()

    def choose(self, **selector):
        return eng.resolve(eng.fields(self.pkg), selector)

    def change(self, field, action, value, **extra):
        return dict(key=field["uid"], selector={"part": field["part"], "uid": field["uid"]},
                    action=action, value=value, expected_text=field["current_text"], **extra)

    def manifest(self, changes):
        return {"schema_version": "1.0", "document": {"template_sha256": self.pkg.sha256},
                "defaults": {"font_color": "00B050"}, "changes": changes}

    def apply(self, changes):
        m = self.manifest(changes)
        eng.validate_manifest(m)
        report = eng.apply(self.pkg, m, self.output)
        return report, eng.Package(self.output), m

    def test_inventory_includes_first_table_and_full_structure(self):
        inv = eng.inspect(self.pkg)
        self.assertEqual(len([f for f in inv["fields"] if f["kind"] == "cell"]), 6)
        self.assertIn("Yrityksen nimi", str(inv["structure"]))
        self.assertFalse(inv["semantic_coverage_verified"])

    def test_plain_first_table_cell_and_package_preservation(self):
        f = self.choose(kind="cell", context="Yrityksen nimi | ", current_text="")
        report, result, m = self.apply([self.change(f, "set_text", "Testiasiakas Oy")])
        self.assertEqual(report["status"], "ok")
        self.assertEqual(result.data["unchanged.bin"], self.pkg.data["unchanged.bin"])
        self.assertEqual(eng.verify(result, m)["status"], "ok")
        self.assertEqual(self.template.read_bytes(), self.pkg.original)
        self.assertIn("Yrityksen nimi", eng.visible(result.roots["word/document.xml"]))

    def test_reordered_and_added_rows_are_found_from_current_inventory(self):
        fixture(self.template, reorder=True)
        self.pkg = eng.Package(self.template)
        f = self.choose(kind="cell", context="Yrityksen nimi | ", current_text="")
        r, result, m = self.apply([self.change(f, "set_text", "Uusi Oy")])
        self.assertEqual(r["status"], "ok")
        self.assertIn("Uusi kysymys", eng.visible(result.roots["word/document.xml"]))

    def test_template_sha_mismatch_is_fatal(self):
        m = self.manifest([])
        m["document"]["template_sha256"] = "0" * 64
        with self.assertRaises(eng.EngineError):
            eng.apply(self.pkg, m, self.output)
        self.assertFalse(self.output.exists())

    def test_text_sdt_and_green_font(self):
        f = self.choose(tag="nimi")
        r, result, m = self.apply([self.change(f, "set_text", "Uusi nimi")])
        self.assertEqual(r["status"], "ok")
        f = eng.resolve(eng.fields(result), {"tag": "nimi"})
        self.assertEqual(eng.xp(f["node"], ".//w:color/@w:val"), ["00B050"])

    def test_dropdown_and_combo_display_and_technical_values(self):
        for tag in ("vastuu", "combo"):
            with self.subTest(tag=tag):
                f = self.choose(tag=tag)
                r, result, m = self.apply([self.change(f, "select", "Palveluntarjoaja")])
                self.assertEqual(r["status"], "ok")
                f = eng.resolve(eng.fields(result), {"tag": tag})
                self.assertEqual(f["current_text"], "Palveluntarjoaja")
                self.assertEqual(eng.xp(f["node"], "./w:sdtPr/*/@w:lastValue"), ["provider"])

    def test_invalid_option_preserves_field_and_other_change_succeeds(self):
        a, b = self.choose(tag="vastuu"), self.choose(tag="nimi")
        r, result, m = self.apply([self.change(a, "select", "Tuntematon"),
                                   self.change(b, "set_text", "Oikein")])
        self.assertEqual(r["status"], "partial")
        self.assertEqual(eng.resolve(eng.fields(result), {"tag": "vastuu"})["current_text"], "Valitse")
        self.assertEqual(eng.resolve(eng.fields(result), {"tag": "nimi"})["current_text"], "Oikein")

    def test_modern_checkbox_true_and_false(self):
        f = self.choose(tag="alv")
        for value in (True, False):
            r, result, m = self.apply([self.change(f, "set_checkbox", value)])
            self.assertEqual(r["status"], "ok")
            box = eng.resolve(eng.fields(result), {"tag": "alv"})
            self.assertEqual(eng.xp(box["node"], ".//w14:checked/@w14:val"), ["1" if value else "0"])

    def test_legacy_checkbox_has_no_duplicate_cached_glyph(self):
        f = self.choose(legacy_name='legacy_check')
        r, result, m = self.apply([self.change(f, 'set_checkbox', True)])
        self.assertEqual(r['status'], 'ok')
        f = eng.resolve(eng.fields(result), {'legacy_name':'legacy_check'})
        self.assertEqual(f['current_text'], '')
        self.assertEqual(eng.xp(f['node'], './w:ffData/w:checkBox/w:checked/@w:val'), ['1'])

    def test_legacy_text_dropdown_checkbox_and_surrounding_text(self):
        for name, action, value in [("legacy_name", "set_text", "Uusi"),
                                    ("legacy_role", "select", "Palveluntarjoaja"),
                                    ("legacy_check", "set_checkbox", True)]:
            with self.subTest(name=name):
                f = self.choose(legacy_name=name)
                r, result, m = self.apply([self.change(f, action, value)])
                self.assertEqual(r["status"], "ok")
                self.assertEqual(eng.verify(result, m)["status"], "ok")
                self.assertIn("kiinteä loppu", eng.visible(result.roots["word/document.xml"]))

    def test_substring_replacement_preserves_label_suffix_and_original_color(self):
        f = self.choose(kind="paragraph", current_text="Yhteyshenkilö: ____; vakioehto säilyy.")
        r, result, m = self.apply([self.change(f, "replace_text", "Maija", old_text="____")])
        self.assertEqual(r["status"], "ok")
        self.assertIn("Yhteyshenkilö: Maija; vakioehto säilyy.", eng.visible(result.roots["word/document.xml"]))

    def test_substring_across_runs(self):
        f = self.choose(kind="paragraph", current_text="Yhteyshenkilö: ____; vakioehto säilyy.")
        node = f["node"]
        for child in list(node):
            node.remove(child)
        node.extend([run("Yhteyshenkilö: __"), run("__; vakioehto säilyy.")])
        f = self.choose(uid=f["uid"])
        r, result, m = self.apply([self.change(f, "replace_text", "Maija", old_text="____")])
        self.assertEqual(r["status"], "ok")

    def test_substring_with_multiple_text_nodes_in_one_run(self):
        f = self.choose(kind="paragraph", current_text="Yhteyshenkilö: ____; vakioehto säilyy.")
        node = f["node"]
        r = node[0]
        r[0].text = "Yhteyshenkilö: __"
        r.append(el("w:t", "__; vakioehto säilyy."))
        f = self.choose(uid=f["uid"])
        report, _, _ = self.apply([self.change(f, "replace_text", "Maija", old_text="____")])
        self.assertEqual(report["status"], "ok")

    def test_stale_expected_text_is_field_error(self):
        f = self.choose(tag="nimi")
        c = self.change(f, "set_text", "Uusi")
        c["expected_text"] = "WRONG"
        r, result, m = self.apply([c])
        self.assertEqual(r["status"], "partial")
        self.assertEqual(result.data["word/document.xml"], self.pkg.data["word/document.xml"])

    def test_duplicate_tag_is_rejected(self):
        original = self.choose(tag="nimi")["node"]
        original.getparent().append(copy.deepcopy(original))
        c = self.change(self.choose(tag="vastuu"), "set_text", "Uusi")
        c["selector"] = {"part": "word/document.xml", "tag": "nimi"}
        r, _, _ = self.apply([c])
        self.assertEqual(r["status"], "partial")
        self.assertIn("2 targets", r["results"][0]["error"])

    def test_context_selector_uses_target_uid_after_write(self):
        f = self.choose(kind="cell", context="Yrityksen nimi | ", current_text="")
        c = self.change(f, "set_text", "Uusi")
        c["selector"]["context"] = f["context"]
        c["selector"]["target_uid"] = f["uid"]
        r, result, m = self.apply([c])
        self.assertEqual(r["status"], "ok")
        self.assertEqual(eng.verify(result, m)["status"], "ok")

    def test_overlapping_cell_and_paragraph_rejected(self):
        f = self.choose(kind="cell", context="Yrityksen nimi | ", current_text="")
        p = self.choose(kind="paragraph", context="Yrityksen nimi | ", current_text="")
        r, result, m = self.apply([self.change(f, "set_text", "A"), self.change(p, "set_text", "B")])
        self.assertEqual(r["status"], "partial")
        self.assertTrue(all("Overlapping" in a["error"] for a in r["results"]))

    def test_xml_binding_element_attribute_and_text(self):
        for path in ("/root/name", "/root/name/@code", "/root/name/text()"):
            with self.subTest(xpath=path):
                fixture(self.template, binding=path)
                self.pkg = eng.Package(self.template)
                f = self.choose(tag="nimi")
                r, result, m = self.apply([self.change(f, "set_text", "Sidottu")])
                self.assertEqual(r["status"], "ok")
                self.assertEqual(result.roots["customXml/item1.xml"].xpath(path)[0]
                                 if "@" in path or "text()" in path else
                                 result.roots["customXml/item1.xml"].xpath(path)[0].text, "Sidottu")

    def test_bound_dropdown_updates_xml_technical_value(self):
        fixture(self.template, binding="/root/name")
        self.pkg = eng.Package(self.template)
        f = self.choose(tag="nimi")
        node = f["node"]
        props = node.find(eng.q("w:sdtPr"))
        props.remove(props.find(eng.q("w:text")))
        dd = copy.deepcopy(self.choose(tag="vastuu")["node"].find(eng.q("w:sdtPr")).find(eng.q("w:dropDownList")))
        props.append(dd)
        f = self.choose(tag="nimi")
        r, result, m = self.apply([self.change(f, "select", "Asiakas")])
        self.assertEqual(r["status"], "ok")
        self.assertEqual(result.roots["customXml/item1.xml"][0].text, "client")

    def test_shared_binding_different_xpath_forms_is_rejected(self):
        fixture(self.template, binding="/root/name")
        self.pkg = eng.Package(self.template)
        node = self.choose(tag="nimi")["node"]
        other = sdt("other", value="Anna nimi", binding="/root/name/text()")
        node.getparent().append(other)
        f = self.choose(tag="nimi")
        r, _, _ = self.apply([self.change(f, "set_text", "Uusi")])
        self.assertEqual(r["status"], "partial")
        self.assertIn("Shared XML", r["results"][0]["error"])

    def test_locked_control_is_rejected(self):
        node = self.choose(tag="nimi")["node"]
        node.find(eng.q("w:sdtPr")).append(el("w:lock", w_val="contentLocked"))
        f = self.choose(tag="nimi")
        self.assertFalse(f["supported"])
        r, _, _ = self.apply([self.change(f, "set_text", "Uusi")])
        self.assertEqual(r["status"], "partial")

    def test_legacy_inside_locked_ancestor_rejected(self):
        f = self.choose(legacy_name="legacy_name")
        p = f["node"].getparent().getparent()
        parent = p.getparent()
        at = parent.index(p)
        parent.remove(p)
        wrapper = sdt("locked", value="")
        wrapper.find(eng.q("w:sdtPr")).append(el("w:lock", w_val="contentLocked"))
        content = wrapper.find(eng.q("w:sdtContent"))
        content.clear()
        content.append(p)
        parent.insert(at, wrapper)
        f = self.choose(legacy_name="legacy_name")
        self.assertFalse(f["supported"])

    def test_legacy_separator_with_visible_text_is_unsupported(self):
        f = self.choose(legacy_name="legacy_name")
        p, sep, end, results = f["legacy_range"]
        sep.append(el("w:t", "OLD"))
        f = self.choose(legacy_name="legacy_name")
        self.assertFalse(f["supported"])
        self.assertIn("separator", f["reason"])

    def test_complex_cell_is_not_flattened(self):
        f = self.choose(kind="cell", context="Yrityksen nimi | ", current_text="")
        f["node"].append(el("w:tbl"))
        f = self.choose(uid=f["uid"])
        self.assertFalse(f["supported"])
        r, _, _ = self.apply([self.change(f, "set_text", "Uusi")])
        self.assertEqual(r["status"], "partial")

    def test_multiple_paragraphs_preserved(self):
        f = self.choose(kind="cell", context="Yrityksen nimi | ", current_text="")
        f["node"].append(paragraph("Toinen"))
        f = self.choose(uid=f["uid"])
        r, result, m = self.apply([self.change(f, "set_text", "Uusi")])
        self.assertEqual(r["status"], "ok")
        after = eng.resolve(eng.fields(result), {"uid": f["uid"]})
        self.assertEqual(len(eng.xp(after["node"], "./w:p")), 2)

    def test_verify_detects_tampered_text_and_checkbox_state(self):
        f = self.choose(tag="alv")
        r, result, m = self.apply([self.change(f, "set_checkbox", True)])
        field = eng.resolve(eng.fields(result), {"tag": "alv"})
        eng.xp(field["node"], ".//w14:checked")[0].set(eng.q("w14:val"), "0")
        self.assertEqual(eng.verify(result, m)["status"], "partial")

    def test_manifest_rejects_unknown_keys_wrong_types_and_duplicates(self):
        c = self.change(self.choose(tag="alv"), "set_checkbox", True)
        for mutate in (
            lambda m: m.update(unknown=1),
            lambda m: m["changes"][0].update(value="true"),
            lambda m: m["changes"][0].update(action=[]),
            lambda m: m["changes"].append(copy.deepcopy(m["changes"][0])),
            lambda m: m["changes"][0]["selector"].update(tag="alv"),
            lambda m: m["changes"][0]["selector"].update(context="no target_uid"),
        ):
            m = self.manifest([copy.deepcopy(c)])
            mutate(m)
            with self.assertRaises(eng.EngineError):
                eng.validate_manifest(m)

    def test_output_cannot_overwrite_source(self):
        with self.assertRaises(eng.EngineError):
            eng.apply(self.pkg, self.manifest([]), self.template)

    def test_cli_inspect_apply_verify_and_error_report(self):
        inv, report = self.root / "inventory.json", self.root / "report.json"
        self.assertEqual(eng.cli(["inspect", str(self.template), "--report", str(inv)]), 0)
        c = self.change(self.choose(tag="nimi"), "set_text", "CLI nimi")
        mpath = self.root / "manifest.json"
        mpath.write_text(json.dumps(self.manifest([c])))
        self.assertEqual(eng.cli(["apply", str(self.template), str(mpath), str(self.output),
                                  "--report", str(report)]), 0)
        self.assertEqual(eng.cli(["verify", str(self.output), str(mpath),
                                  "--report", str(report)]), 0)
        mpath.write_text("{}")
        self.assertEqual(eng.cli(["apply", str(self.template), str(mpath), str(self.output),
                                  "--report", str(report)]), 1)
        self.assertEqual(json.loads(report.read_text())["status"], "fatal")

    def test_cli_report_cannot_overwrite_source(self):
        before = self.template.read_bytes()
        self.assertEqual(eng.cli(["inspect", str(self.template), "--report", str(self.template)]), 1)
        self.assertEqual(before, self.template.read_bytes())

    def test_two_legacy_uids_stable_when_first_result_run_is_inserted(self):
        a = legacy('first', 'text', '')
        b = legacy('second', 'text', 'OLD')
        result_run = a[-3]
        a.remove(result_run)
        for child in list(b):
            a.append(child)
        body = self.pkg.roots['word/document.xml'].find(eng.q('w:body'))
        body.insert(0, a)
        ca = self.change(self.choose(legacy_name='first'), 'set_text', 'ONE')
        cb = self.change(self.choose(legacy_name='second'), 'set_text', 'TWO')
        report, result, m = self.apply([ca, cb])
        self.assertEqual(report['status'], 'ok')
        self.assertEqual(eng.verify(result, m)['status'], 'ok')

    def test_nested_legacy_is_unsupported(self):
        p = self.choose(legacy_name='legacy_name')['node'].getparent().getparent()
        outer = el('w:r')
        outer.append(el('w:fldChar', w_fldCharType='begin'))
        p.insert(0, outer)
        end = el('w:r')
        end.append(el('w:fldChar', w_fldCharType='end'))
        p.append(end)
        f = self.choose(legacy_name='legacy_name')
        self.assertFalse(f['supported'])
        self.assertIn('nested', f['reason'])

    def test_additional_story_parts_are_inventoried_and_written(self):
        for part, rootname in [('word/header1.xml','hdr'), ('word/footer1.xml','ftr'),
                               ('word/footnotes.xml','footnotes'), ('word/endnotes.xml','endnotes'),
                               ('word/comments.xml','comments')]:
            with self.subTest(part=part):
                r = el('w:' + rootname)
                r.append(paragraph('OLD'))
                raw = E.tostring(r)
                self.pkg.data[part] = raw
                self.pkg.roots[part] = r
                self.pkg.infos.append(zipfile.ZipInfo(part))
                f = self.choose(part=part, kind='paragraph')
                report, result, m = self.apply([self.change(f, 'set_text', 'NEW')])
                self.assertEqual(report['status'], 'ok')

    def test_protection_and_signature_stop_edit(self):
        settings = el('w:settings')
        settings.append(el('w:documentProtection', w_enforcement='1', w_edit='forms'))
        self.pkg.roots['word/settings.xml'] = settings
        with self.assertRaises(eng.EngineError):
            eng.apply(self.pkg, self.manifest([]), self.output)
        del self.pkg.roots['word/settings.xml']
        self.pkg.data['_xmlsignatures/sig1.xml'] = b'signature'
        with self.assertRaises(eng.EngineError):
            eng.apply(self.pkg, self.manifest([]), self.output)

    def test_cell_wrapped_dropdown_and_text_are_editable(self):
        for tag, action, value in [('nimi','set_text','Cell text'),('vastuu','select','Asiakas')]:
            with self.subTest(tag=tag):
                node = self.choose(tag=tag)['node']
                content = node.find(eng.q('w:sdtContent'))
                runs = list(content)
                content.clear()
                cell = el('w:tc')
                props = el('w:tcPr')
                props.append(el('w:gridSpan',w_val='2'))
                cell.append(props)
                p = el('w:p')
                p.extend(runs)
                cell.append(p)
                content.append(cell)
                f = self.choose(tag=tag)
                self.assertTrue(f['supported'])
                before = E.tostring(props)
                report, result, m = self.apply([self.change(f,action,value)])
                self.assertEqual(report['status'],'ok')
                new = eng.resolve(eng.fields(result),{'tag':tag})
                self.assertEqual(E.tostring(eng.xp(new['node'],'.//w:tcPr')[0]),before)

    def test_symbol_and_text_checkboxes(self):
        body = self.pkg.roots['word/document.xml'].find(eng.q('w:body'))
        p = el('w:p');r=el('w:r')
        r.append(el('w:sym',w_font='Wingdings 2',w_char='F052'));p.append(r)
        body.insert(0,p)
        body.insert(1,paragraph('☐'))
        for kind,value in [('symbol_checkbox',False),('text_checkbox',True)]:
            f=self.choose(kind=kind)
            report,result,m=self.apply([self.change(f,'set_checkbox',value)])
            self.assertEqual(report['status'],'ok')
            self.assertEqual(eng.resolve(eng.fields(result),{'uid':f['uid']})['checked'],value)


if __name__ == "__main__":
    unittest.main()

