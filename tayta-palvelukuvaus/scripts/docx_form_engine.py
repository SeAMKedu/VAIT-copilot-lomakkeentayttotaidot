#!/usr/bin/env python3
"""Deterministic DOCX form editor. See ../references/engine.md. Python 3.10+."""
from __future__ import annotations

import argparse
import copy
import hashlib
import json
import os
from pathlib import Path
import posixpath
import re
import sys
import tempfile
import zipfile

try:
    from lxml import etree as ET
except ImportError:
    sys.exit("Missing dependency: install with python -m pip install -r requirements.txt")

VERSION = "1.1.0"
NS = {
    "w": "http://schemas.openxmlformats.org/wordprocessingml/2006/main",
    "w14": "http://schemas.microsoft.com/office/word/2010/wordml",
    "ds": "http://schemas.openxmlformats.org/officeDocument/2006/customXml",
    "r": "http://schemas.openxmlformats.org/package/2006/relationships",
}
XMLSPACE = "{http://www.w3.org/XML/1998/namespace}space"
STORY = re.compile(r"word/(document|header\d+|footer\d+|footnotes|endnotes|comments)\.xml$")
ACTIONS = {"set_text", "replace_text", "select", "set_checkbox"}
IDENTIFIERS = {"uid", "tag", "title", "id", "legacy_name"}
MAX_ZIP = 256 * 1024 * 1024


class EngineError(Exception):
    pass


def q(name):
    prefix, local = name.split(":")
    return "{" + NS[prefix] + "}" + local


def xp(node, expression):
    return node.xpath(expression, namespaces=NS)


def attr(node, name, default=None):
    return node.get(q(name), default) if node is not None else default


def first(nodes):
    return nodes[0] if nodes else None


def on(node, default=False):
    if node is None:
        return default
    return attr(node, "w:val", attr(node, "w14:val", "1")) in ("1", "true", "on")


def visible(node):
    """Stable logical text; preserve paragraph boundaries, tabs and breaks."""
    out = []
    for el in node.iter():
        if el.tag == q("w:t"):
            out.append(el.text or "")
        elif el.tag == q("w:tab"):
            out.append("\t")
        elif el.tag in (q("w:br"), q("w:cr")):
            out.append("\n")
        elif el.tag == q("w:p") and out and any(
                (n.text or "") if n.tag == q("w:t") else n.tag in
                (q("w:tab"), q("w:br"), q("w:cr")) for n in el.iter()):
            out.append("\n")
    return "".join(out)


def text_nodes(nodes):
    return "".join(visible(n) for n in nodes)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def parse_xml(data):
    parser = ET.XMLParser(resolve_entities=False, no_network=True,
                          remove_blank_text=False, huge_tree=False)
    root = ET.fromstring(data, parser)
    if root.getroottree().docinfo.doctype:
        raise EngineError("DTD/entity declarations are not supported")
    return root


def write_json(path, obj):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = None
    try:
        with tempfile.NamedTemporaryFile("w", encoding="utf-8", dir=path.parent,
                                         delete=False) as f:
            temp = f.name
            json.dump(obj, f, ensure_ascii=False, indent=2)
            f.write("\n")
        os.replace(temp, path)
    finally:
        if temp and os.path.exists(temp):
            os.unlink(temp)


def plain_reason(node):
    """Only simple text containers may be replaced. Never flatten rich objects."""
    allowed = {q("w:tc"), q("w:p"), q("w:r"), q("w:t"), q("w:tab"),
               q("w:br"), q("w:cr"), q("w:pPr"), q("w:rPr"), q("w:tcPr"),
               q("w:bookmarkStart"), q("w:bookmarkEnd"), q("w:proofErr")}
    props = {q("w:pPr"), q("w:rPr"), q("w:tcPr")}
    for el in node.iter():
        if any(a.tag in props for a in el.iterancestors()):
            continue
        if el.tag not in allowed:
            return "Complex content: " + ET.QName(el).localname
    if xp(node, ".//w:tcPr/w:vMerge[not(@w:val) or @w:val='continue']"):
        return "Vertical merge continuation"
    return None


class Package:
    def __init__(self, path):
        self.path = Path(path)
        self.original = self.path.read_bytes()
        self.sha256 = sha(self.original)
        with zipfile.ZipFile(self.path) as z:
            infos = z.infolist()
            if len({i.filename for i in infos}) != len(infos):
                raise EngineError("Duplicate ZIP members")
            if sum(i.file_size for i in infos) > MAX_ZIP:
                raise EngineError("Uncompressed package exceeds 256 MiB limit")
            for i in infos:
                if i.filename.startswith("/") or ".." in Path(i.filename).parts:
                    raise EngineError("Unsafe ZIP member name")
            self.infos = infos
            self.comment = z.comment
            self.data = {i.filename: z.read(i) for i in infos}
        if "word/document.xml" not in self.data or "[Content_Types].xml" not in self.data:
            raise EngineError("Not a supported DOCX package")
        self.roots = {}
        for name, data in self.data.items():
            if name.endswith((".xml", ".rels")):
                self.roots[name] = parse_xml(data)
        if self.roots["word/document.xml"].tag != q("w:document"):
            raise EngineError("Only Transitional WordprocessingML is supported")
        self.dirty = set()

    def guard_edit(self):
        if any(n.startswith("_xmlsignatures/") for n in self.data):
            raise EngineError("Digitally signed package: editing would invalidate signature")
        root = self.roots.get("word/settings.xml")
        if root is not None:
            p = first(xp(root, ".//w:documentProtection"))
            if p is not None and attr(p, "w:enforcement", "0") in ("1", "true", "on"):
                raise EngineError("Document protection is enabled; remove protection in Word first")

    def save(self, path):
        path = Path(path)
        if path.resolve() == self.path.resolve():
            raise EngineError("Output must not overwrite input")
        path.parent.mkdir(parents=True, exist_ok=True)
        temp = None
        try:
            with tempfile.NamedTemporaryFile(dir=path.parent, suffix=".docx",
                                             delete=False) as f:
                temp = f.name
            with zipfile.ZipFile(temp, "w") as z:
                z.comment = self.comment
                for info in self.infos:
                    data = self.data[info.filename]
                    if info.filename in self.dirty:
                        data = ET.tostring(self.roots[info.filename],
                                           encoding="UTF-8", xml_declaration=True,
                                           standalone=True)
                    z.writestr(info, data)
            Package(temp)  # reopen before publishing output
            os.replace(temp, path)
        finally:
            if temp and os.path.exists(temp):
                os.unlink(temp)

    def binding(self, field):
        el = field["node"]
        db = first(xp(el, "./w:sdtPr/w:dataBinding"))
        if db is None:
            return None
        store_id = attr(db, "w:storeItemID", "").lower()
        candidates = []
        for name, root in self.roots.items():
            if not name.startswith("customXml/") or not name.endswith(".xml"):
                continue
            relname = posixpath.join(posixpath.dirname(name), "_rels",
                                    posixpath.basename(name) + ".rels")
            relroot = self.roots.get(relname)
            if relroot is None:
                continue
            for rel in relroot:
                if not rel.get("Type", "").endswith("/customXmlProps"):
                    continue
                if rel.get("TargetMode") == "External":
                    raise EngineError("External custom XML properties are unsupported")
                props_name = posixpath.normpath(posixpath.join(
                    posixpath.dirname(name), rel.get("Target", "")))
                props = self.roots.get(props_name)
                if props is not None and props.get(q("ds:itemID"), "").lower() == store_id:
                    candidates.append(name)
        if len(candidates) != 1:
            raise EngineError("XML binding store is missing or ambiguous")
        name = candidates[0]
        mappings = attr(db, "w:prefixMappings", "")
        ns = {}
        for prefix, quote, uri in re.findall(
                r"xmlns:([A-Za-z_][\w.-]*)\s*=\s*(['\"])(.*?)\2", mappings):
            ns[prefix] = uri
        expression = attr(db, "w:xpath", "")
        try:
            result = self.roots[name].xpath(expression, namespaces=ns)
        except ET.XPathError as e:
            raise EngineError("Unsupported binding XPath: " + str(e))
        if not isinstance(result, list) or len(result) != 1:
            raise EngineError("Binding XPath must select exactly one node")
        target = result[0]
        if isinstance(target, ET._Element):
            if len(target):
                raise EngineError("Binding target must be a leaf element")
            owner = target
            mode = "element"
            local = None
            value = target.text or ""
        elif isinstance(target, ET._ElementUnicodeResult) and target.is_attribute:
            owner = target.getparent()
            mode, local, value = "attribute", target.attrname, str(target)
        elif isinstance(target, ET._ElementUnicodeResult) and target.is_text:
            owner = target.getparent()
            if len(owner):
                raise EngineError("Mixed-content XML binding is unsupported")
            mode, local, value = "text", None, str(target)
        else:
            raise EngineError("Unsupported binding node type")
        key = (name, owner.getroottree().getpath(owner),
               "attribute" if mode == "attribute" else "text", local)
        return {"part": name, "owner": owner, "mode": mode, "local": local,
                "value": value, "key": key}

    def set_binding(self, binding, value):
        if binding["mode"] == "attribute":
            binding["owner"].set(binding["local"], value)
        else:
            binding["owner"].text = value
        self.dirty.add(binding["part"])


def legacy_range(begin):
    run = begin.getparent()
    p = run.getparent() if run is not None else None
    if p is None or p.tag != q("w:p") or run.tag != q("w:r"):
        raise EngineError("Legacy field must be in one simple paragraph")
    enclosing = 0
    for marker in xp(begin.getroottree().getroot(), ".//w:fldChar"):
        if marker is begin:
            break
        typ = attr(marker, "w:fldCharType")
        if typ == "begin":
            enclosing += 1
        elif typ == "end":
            enclosing = max(0, enclosing - 1)
    if enclosing:
        raise EngineError("Legacy field is nested in another field")
    children = list(p)
    idx = children.index(run)
    depth = 1
    sep = None
    for j in range(idx + 1, len(children)):
        item = children[j]
        marks = xp(item, ".//w:fldChar")
        for marker in marks:
            typ = attr(marker, "w:fldCharType")
            if typ == "begin":
                raise EngineError("Nested legacy fields are unsupported")
            if typ == "separate" and depth == 1:
                if visible(item):
                    raise EngineError("Legacy separator run also contains visible text")
                sep = j
            if typ == "end":
                if sep is None:
                    raise EngineError("Legacy field has no separator")
                if item.tag != q("w:r"):
                    raise EngineError("Complex legacy field boundary")
                if visible(item):
                    raise EngineError("Legacy end run also contains visible text")
                results = children[sep + 1:j]
                if any(r.tag != q("w:r") or plain_reason(r) for r in results):
                    raise EngineError("Complex legacy result content")
                return p, children[sep], item, results
    raise EngineError("Legacy field end not found in same paragraph")


def field_kind(el):
    if xp(el, "./w:sdtPr/w14:checkbox"):
        return "sdt_checkbox"
    if xp(el, "./w:sdtPr/w:dropDownList"):
        return "sdt_dropdown"
    if xp(el, "./w:sdtPr/w:comboBox"):
        return "sdt_combo"
    unsupported = xp(el, "./w:sdtPr/*[self::w:date or self::w:picture or "
                     "self::w:docPartObj or self::w:docPartList or self::w:group "
                     "or local-name()='repeatingSection' or local-name()='repeatingSectionItem']")
    return "sdt_unsupported" if unsupported else "sdt_text"


def fields(pkg):
    result = []
    for part, root in pkg.roots.items():
        if not STORY.fullmatch(part):
            continue
        nodes = xp(root, ".//w:sdt | .//w:fldChar[w:ffData] | .//w:tc | .//w:p | .//w:sym")
        for el in nodes:
            path = el.getroottree().getpath(el)
            identity = path
            if el.tag == q("w:fldChar"):
                paragraph = first(xp(el, "ancestor::w:p[1]"))
                if paragraph is not None:
                    begins = xp(paragraph, ".//w:fldChar[w:ffData]")
                    identity = paragraph.getroottree().getpath(paragraph) + \
                        "::legacy[" + str(begins.index(el) + 1) + "]"
            uid = sha((part + "\n" + identity).encode())[:24]
            rec = {"part": part, "xpath": path, "uid": uid, "node": el,
                   "supported": True, "reason": None}
            if el.tag == q("w:sdt"):
                rec["kind"] = field_kind(el)
                for dest, tag in (("tag", "tag"), ("title", "alias"), ("id", "id")):
                    rec[dest] = attr(first(xp(el, "./w:sdtPr/w:" + tag)), "w:val")
                content = first(xp(el, "./w:sdtContent"))
                rec["content"] = content
                rec["current_text"] = visible(content) if content is not None else ""
                if content is None:
                    rec["reason"] = "Missing sdtContent"
                elif rec["kind"] == "sdt_unsupported":
                    rec["reason"] = "Unsupported content control type"
                else:
                    # simple run-level or block-level text content only
                    for child in content:
                        if child.tag not in (q("w:r"), q("w:p"), q("w:tc")) or plain_reason(child):
                            rec["reason"] = "Complex content control content"
                            break
                    if xp(content, "./w:tc") and (len(content) != 1 or len(xp(content, ".//w:tc")) != 1):
                        rec["reason"] = "Content control must wrap exactly one simple cell"
                if xp(el, "./w:sdtPr/w:lock[@w:val='contentLocked' or @w:val='sdtContentLocked']"):
                    rec["reason"] = "Content control is locked"
                rec["options"] = [
                    {"display": attr(li, "w:displayText", attr(li, "w:value", "")),
                     "value": attr(li, "w:value", "")}
                    for li in xp(el, "./w:sdtPr/w:dropDownList/w:listItem | "
                                     "./w:sdtPr/w:comboBox/w:listItem")]
                rec["bound"] = bool(xp(el, "./w:sdtPr/w:dataBinding"))
            elif el.tag == q("w:fldChar"):
                ff = first(xp(el, "./w:ffData"))
                rec["legacy_name"] = attr(first(xp(ff, "./w:name")), "w:val")
                if xp(ff, "./w:checkBox"):
                    rec["kind"] = "legacy_checkbox"
                elif xp(ff, "./w:ddList"):
                    rec["kind"] = "legacy_dropdown"
                elif xp(ff, "./w:textInput"):
                    rec["kind"] = "legacy_text"
                else:
                    rec["kind"] = "legacy_unsupported"
                    rec["reason"] = "Unknown legacy field type"
                try:
                    rec["legacy_range"] = legacy_range(el)
                    rec["current_text"] = text_nodes(rec["legacy_range"][3])
                except EngineError as e:
                    rec["reason"], rec["current_text"] = str(e), ""
                rec["options"] = [{"display": attr(n, "w:val", ""), "value": str(i)}
                    for i, n in enumerate(xp(ff, "./w:ddList/w:listEntry"))]
                # Text with numeric/date/automatic formatting must not be treated as free text.
                typ = first(xp(ff, "./w:textInput/w:type"))
                if rec["kind"] == "legacy_text" and attr(typ, "w:val", "regular") != "regular":
                    rec["reason"] = "Only regular legacy text input is supported"
            elif el.tag == q("w:sym"):
                font, code = attr(el, "w:font", ""), attr(el, "w:char", "").upper()
                if (font, code) == ("Wingdings 2", "F052"):
                    checked = True
                elif font == "Segoe UI Symbol" and code in ("2610", "2612"):
                    checked = code == "2612"
                else:
                    continue
                rec.update(kind="symbol_checkbox", checked=checked,
                           current_text="☒" if checked else "☐")
            else:
                rec["kind"] = "cell" if el.tag == q("w:tc") else "paragraph"
                rec["current_text"] = visible(el)
                rec["reason"] = plain_reason(el)
                if rec["kind"] == "paragraph" and rec["reason"] is None and \
                        rec["current_text"].strip() in ("☐", "☒", "☑"):
                    rec["kind"] = "text_checkbox"
                    rec["checked"] = rec["current_text"].strip() != "☐"
                if xp(el, "ancestor::w:sdt"):
                    rec["reason"] = "Inside content control; target that control"
                if el.tag == q("w:p") and xp(el, "ancestor::w:tc"):
                    # Both included; overlapping manifest changes are rejected.
                    rec["inside_cell"] = True
            if xp(el, "ancestor::w:del | ancestor::w:ins | ancestor::w:moveFrom | ancestor::w:moveTo"):
                rec["reason"] = "Target is inside tracked changes"
            if xp(el, "ancestor::w:sdt/w:sdtPr/w:lock[@w:val='contentLocked' or @w:val='sdtContentLocked']"):
                rec["reason"] = "Ancestor content control is locked"
            if xp(el, "ancestor::w:sdt/w:sdtPr/w:dataBinding"):
                rec["reason"] = "Ancestor content control has an XML binding"
            if rec["reason"]:
                rec["supported"] = False
            context = []
            for anc in el.iterancestors():
                if anc.tag == q("w:tr"):
                    context = [visible(tc) for tc in xp(anc, ".//w:tc")
                               if first(xp(tc, "ancestor::w:tr[1]")) is anc]
                    break
            rec["context"] = " | ".join(context)
            result.append(rec)
    return result


def public_field(f):
    return {k: v for k, v in f.items()
            if k not in {"node", "content", "legacy_range"}}


def inspect(pkg):
    structure = []
    for part, root in pkg.roots.items():
        if not STORY.fullmatch(part):
            continue
        for el in xp(root, ".//w:tbl | .//w:p"):
            structure.append({"part": part, "xpath": el.getroottree().getpath(el),
                              "kind": ET.QName(el).localname, "text": visible(el)})
    warnings = []
    for part, root in pkg.roots.items():
        if STORY.fullmatch(part):
            for tag in ("altChunk", "drawing", "pict", "object"):
                if xp(root, ".//w:" + tag):
                    warnings.append({"part": part, "type": tag,
                        "message": "Visual/embedded content may require separate reading or OCR"})
    all_fields = fields(pkg)
    review_units = []
    for part, root in pkg.roots.items():
        if not STORY.fullmatch(part):
            continue
        for node in xp(root, ".//w:tr | .//w:p[not(ancestor::w:tr)]"):
            path = node.getroottree().getpath(node)
            descendants = set(node.iter())
            related = [f for f in all_fields if f["part"] == part and
                       (f["node"] in descendants or
                        (f["kind"].startswith("sdt_") and node in set(f["node"].iter())))]
            review_units.append({"unit_uid": sha((part + "\nunit:" + path).encode())[:24],
                "part": part, "xpath": path, "kind": ET.QName(node).localname,
                "text": visible(node), "field_uids": [f["uid"] for f in related]})
    return {"engine_version": VERSION, "sha256": pkg.sha256,
            "document_path": str(pkg.path.resolve()), "fields":
            [public_field(f) for f in all_fields], "structure": structure,
            "review_units": review_units,
            "warnings": warnings, "semantic_coverage_verified": False}


def validate_manifest(m):
    """Strict validation of the bundled v1 contract; no extra dependency needed."""
    def obj(v, allowed, required, location):
        if not isinstance(v, dict) or set(v) - set(allowed) or set(required) - set(v):
            raise EngineError("Invalid object or keys at " + location)

    obj(m, {"schema_version", "document", "defaults", "changes"},
        {"schema_version", "document", "changes"}, "manifest")
    if m["schema_version"] != "1.0":
        raise EngineError("schema_version must be 1.0")
    obj(m["document"], {"template_sha256"}, {"template_sha256"}, "document")
    if not isinstance(m["document"]["template_sha256"], str) or not re.fullmatch(
            r"[0-9a-f]{64}", m["document"]["template_sha256"]):
        raise EngineError("template_sha256 must be 64 lowercase hex characters")
    obj(m.get("defaults", {}), {"font_color"}, set(), "defaults")
    color = m.get("defaults", {}).get("font_color", "00B050")
    if not isinstance(color, str) or not re.fullmatch("[0-9A-Fa-f]{6}", color):
        raise EngineError("font_color must be six hexadecimal characters")
    if not isinstance(m["changes"], list):
        raise EngineError("changes must be an array")
    keys = set()
    for c in m["changes"]:
        obj(c, {"key", "selector", "action", "value", "expected_text", "old_text"},
            {"key", "selector", "action", "value", "expected_text"}, "change")
        if not isinstance(c["key"], str) or not c["key"] or c["key"] in keys:
            raise EngineError("Change keys must be unique nonempty strings")
        keys.add(c["key"])
        s = c["selector"]
        obj(s, IDENTIFIERS | {"part", "context", "target_uid"}, {"part"}, "selector")
        if len(set(s) & IDENTIFIERS) != 1:
            raise EngineError("Selector needs exactly one identifier")
        if any(not isinstance(v, str) for v in s.values()) or not s["part"]:
            raise EngineError("Selector values must be strings and part nonempty")
        if any(not s[k] for k in set(s) & IDENTIFIERS):
            raise EngineError("Selector identifier must not be empty")
        if "context" in s and not s.get("target_uid"):
            raise EngineError("Context selectors require target_uid from inventory")
        if "target_uid" in s and not re.fullmatch("[0-9a-f]{24}", s["target_uid"]):
            raise EngineError("target_uid must be an inventory uid")
        if "uid" in s and "target_uid" in s and s["uid"] != s["target_uid"]:
            raise EngineError("uid and target_uid must identify the same target")
        if not isinstance(c["action"], str) or c["action"] not in ACTIONS or not isinstance(c["expected_text"], str):
            raise EngineError("Invalid action or expected_text")
        if c["action"] == "set_checkbox":
            if type(c["value"]) is not bool:
                raise EngineError("Checkbox value must be JSON true or false")
        elif not isinstance(c["value"], str):
            raise EngineError("Text/select value must be a string")
        if c["action"] == "replace_text":
            if not isinstance(c.get("old_text"), str) or not c["old_text"]:
                raise EngineError("replace_text requires nonempty old_text")
        elif "old_text" in c:
            raise EngineError("old_text is only permitted for replace_text")


def resolve(all_fields, selector, after=False):
    terms = {k: v for k, v in selector.items() if k != "target_uid"}
    if after:
        terms.pop("context", None)
    if "target_uid" in selector:
        terms["uid"] = selector["target_uid"]
    matches = [f for f in all_fields if all(f.get(k) == v for k, v in terms.items())]
    if len(matches) != 1:
        raise EngineError("Selector matched %d targets; exactly one required" % len(matches))
    return matches[0]


def run_color(run, color):
    props = run.find(q("w:rPr"))
    if props is None:
        props = ET.Element(q("w:rPr"))
        run.insert(0, props)
    el = props.find(q("w:color"))
    if el is None:
        el = ET.SubElement(props, q("w:color"))
    el.attrib.clear()
    el.set(q("w:val"), color)


def add_text(run, value):
    for part in re.split(r"(\n|\t)", value):
        if part == "\n":
            ET.SubElement(run, q("w:br"))
        elif part == "\t":
            ET.SubElement(run, q("w:tab"))
        elif part:
            t = ET.SubElement(run, q("w:t"))
            t.text = part
            t.set(XMLSPACE, "preserve")
    if not len(run) or all(c.tag == q("w:rPr") for c in run):
        ET.SubElement(run, q("w:t")).text = ""


def replace_container(container, value, color):
    """Preserve paragraph/run properties and structural nodes; never clear cells."""
    paragraphs = xp(container, "./w:p")
    if container.tag == q("w:p"):
        paragraphs = [container]
    if container.tag == q("w:tc") and not paragraphs:
        raise EngineError("Cell has no paragraph")
    owner = paragraphs[0] if paragraphs else first(xp(container, ".//w:p"))
    if owner is None:
        owner = container
    runs = xp(container, ".//w:r")
    # sdtContent may contain direct runs; legacy uses a temporary run container.
    if container.tag == q("w:r"):
        runs = [container]
    first_run = runs[0] if runs else ET.SubElement(owner, q("w:r"))
    for run in runs:
        for child in list(run):
            if child.tag in (q("w:t"), q("w:tab"), q("w:br"), q("w:cr")):
                run.remove(child)
    add_text(first_run, value)
    run_color(first_run, color)


def replacement(field, change, color):
    el = field["node"]
    # Safe substring replacement preserves text outside the selected substring,
    # including its run formatting. Disallow tabs/breaks for precise offsets.
    if field["kind"] not in ("paragraph", "sdt_text"):
        raise EngineError("replace_text supports simple paragraphs or text controls")
    container = field.get("content", el)
    if xp(container, ".//w:tab | .//w:br | .//w:cr"):
        raise EngineError("replace_text does not span tabs or breaks")
    if len(xp(container, ".//w:p")) > 1:
        raise EngineError("replace_text requires one paragraph")
    old = change["old_text"]
    original = field["current_text"]
    if original.count(old) != 1:
        raise EngineError("old_text must occur exactly once")
    start = original.index(old)
    end = start + len(old)
    pos = 0
    inserted = False
    for run in list(xp(container, ".//w:r")):
        text = visible(run)
        a, b = pos, pos + len(text)
        pos = b
        if b <= start or a >= end:
            continue
        left = max(0, start - a)
        right = min(len(text), end - a)
        before, after = text[:left], text[right:]
        props = run.find(q("w:rPr"))
        parent = run.getparent()
        index = parent.index(run)
        pieces = []
        def make_run(text, colored=False):
            new = ET.Element(q("w:r"))
            if props is not None:
                new.append(copy.deepcopy(props))
            add_text(new, text)
            if colored:
                run_color(new, color)
            return new
        if before:
            pieces.append(make_run(before))
        if not inserted:
            pieces.append(make_run(change["value"], True))
            inserted = True
        if after:
            pieces.append(make_run(after))
        parent.remove(run)
        for offset, piece in enumerate(pieces):
            parent.insert(index + offset, piece)
    if not inserted:
        raise EngineError("No replacement insertion point")


def expected_state(field, change):
    kind = field["kind"]
    action, value = change["action"], change["value"]
    if action == "select":
        if kind not in ("sdt_dropdown", "sdt_combo", "legacy_dropdown"):
            raise EngineError("select requires a dropdown or combo")
        opts = [o for o in field.get("options", []) if o["display"] == value]
        if len(opts) != 1:
            raise EngineError("Requested display option is missing or ambiguous")
        return value, opts[0]["value"]
    if action == "set_checkbox":
        if kind not in ("sdt_checkbox", "legacy_checkbox", "symbol_checkbox", "text_checkbox"):
            raise EngineError("set_checkbox requires a checkbox")
        if kind == "sdt_checkbox":
            state = "checkedState" if value else "uncheckedState"
            sym = first(xp(field["node"], "./w:sdtPr/w14:checkbox/w14:" + state))
            code = attr(sym, "w14:val", "2612" if value else "2610")
            try:
                char = chr(int(code, 16))
            except (ValueError, OverflowError):
                raise EngineError("Invalid checkbox symbol")
        elif kind == "legacy_checkbox":
            # Legacy FORMCHECKBOX is drawn by Word from ffData/checkBox.
            # A Unicode result glyph would create a second visible checkbox.
            char = ""
        else:
            char = "☒" if value else "☐"
        return char, "true" if value else "false"
    if action == "replace_text":
        old = change["old_text"]
        if change["expected_text"].count(old) != 1:
            raise EngineError("old_text must occur once in expected_text")
        return change["expected_text"].replace(old, value, 1), None
    if kind not in ("cell", "paragraph", "sdt_text", "legacy_text"):
        raise EngineError("set_text cannot write this field type")
    return value, None


def mutate(pkg, field, change, color):
    if not field["supported"]:
        raise EngineError(field["reason"])
    if field["current_text"] != change["expected_text"]:
        raise EngineError("Current text differs from expected_text")
    value, technical = expected_state(field, change)
    kind, el = field["kind"], field["node"]
    binding = pkg.binding(field) if field.get("bound") else None
    if binding and change["action"] == "replace_text":
        raise EngineError("Partial replacement of bound content is unsupported")
    if kind == "symbol_checkbox":
        el.set(q("w:font"), "Segoe UI Symbol")
        el.set(q("w:char"), "2612" if change["value"] else "2610")
        run_color(el.getparent(), color)
    elif change["action"] == "replace_text":
        replacement(field, change, color)
    elif kind.startswith("legacy_"):
        p, sep, end, results = field["legacy_range"]
        if results:
            holder = ET.Element("holder")
            # modify actual runs in place via a temporary copied container
            for r in results:
                holder.append(copy.deepcopy(r))
            replace_container(holder, value, color)
            for old, new in zip(results, list(holder)):
                p.replace(old, new)
        else:
            new = ET.Element(q("w:r"))
            add_text(new, value)
            run_color(new, color)
            end.addprevious(new)
        ff = first(xp(el, "./w:ffData"))
        if kind == "legacy_dropdown":
            dd = first(xp(ff, "./w:ddList"))
            result = dd.find(q("w:result"))
            if result is None:
                result = ET.Element(q("w:result"))
                dd.insert(0, result)
            result.set(q("w:val"), technical)
        elif kind == "legacy_checkbox":
            box = first(xp(ff, "./w:checkBox"))
            state = box.find(q("w:checked"))
            if state is None:
                state = ET.SubElement(box, q("w:checked"))
            state.set(q("w:val"), "1" if change["value"] else "0")
            run_color(el.getparent(), color)
    else:
        container = field.get("content", el)
        replace_container(container, value, color)
        if kind in ("sdt_dropdown", "sdt_combo"):
            dd = first(xp(el, "./w:sdtPr/w:dropDownList | ./w:sdtPr/w:comboBox"))
            dd.set(q("w:lastValue"), technical)
        elif kind == "sdt_checkbox":
            box = first(xp(el, "./w:sdtPr/w14:checkbox"))
            state = box.find(q("w14:checked"))
            if state is None:
                state = ET.Element(q("w14:checked"))
                box.insert(0, state)
            state.set(q("w14:val"), "1" if change["value"] else "0")
            symbol = first(xp(box, "./w14:" + ("checkedState" if change["value"] else "uncheckedState")))
            font = attr(symbol, "w14:font", "MS Gothic")
            run = first(xp(container, ".//w:r"))
            if run is not None:
                props = run.find(q("w:rPr"))
                fonts = props.find(q("w:rFonts"))
                if fonts is None:
                    fonts = ET.Element(q("w:rFonts"))
                    props.insert(0, fonts)
                for key in ("ascii", "hAnsi", "eastAsia"):
                    fonts.set(q("w:" + key), font)
        if kind.startswith("sdt_"):
            for placeholder in xp(el, "./w:sdtPr/w:showingPlcHdr"):
                placeholder.getparent().remove(placeholder)
    if binding:
        pkg.set_binding(binding, technical if technical is not None else value)
    pkg.dirty.add(field["part"])


def verify_change(pkg, field, change):
    text, technical = expected_state(field, change)
    if field["current_text"] != text:
        raise EngineError("Saved text mismatch: " + repr(field["current_text"]))
    kind, el = field["kind"], field["node"]
    if kind in ("sdt_dropdown", "sdt_combo"):
        dd = first(xp(el, "./w:sdtPr/w:dropDownList | ./w:sdtPr/w:comboBox"))
        if attr(dd, "w:lastValue") != technical:
            raise EngineError("Saved dropdown lastValue mismatch")
    elif kind == "legacy_dropdown":
        selected = first(xp(el, "./w:ffData/w:ddList/w:result"))
        if attr(selected, "w:val") != technical:
            raise EngineError("Saved legacy dropdown index mismatch")
    elif kind == "sdt_checkbox":
        checked = first(xp(el, "./w:sdtPr/w14:checkbox/w14:checked"))
        if checked is None or on(checked) != change["value"]:
            raise EngineError("Saved checkbox state mismatch")
    elif kind == "legacy_checkbox":
        checked = first(xp(el, "./w:ffData/w:checkBox/w:checked"))
        if checked is None or on(checked) != change["value"]:
            raise EngineError("Saved legacy checkbox state mismatch")
    if field.get("bound"):
        binding = pkg.binding(field)
        if binding["value"] != (technical if technical is not None else text):
            raise EngineError("Saved XML binding mismatch")
    return text


def verify(pkg, manifest):
    all_fields = fields(pkg)
    results = []
    for change in manifest["changes"]:
        entry = {"key": change["key"]}
        try:
            field = resolve(all_fields, change["selector"], after=True)
            entry["actual_text"] = verify_change(pkg, field, change)
            entry["status"] = "ok"
        except EngineError as e:
            entry.update(status="error", error=str(e))
        results.append(entry)
    return {"engine_version": VERSION, "command": "verify", "output_sha256": pkg.sha256,
            "status": "ok" if all(r["status"] == "ok" for r in results) else "partial",
            "results": results,
            "limitations": ["Checks manifest targets, not semantic completeness or source accuracy",
                            "No Microsoft Word interaction or visual inspection",
                            "ZIP/XML parsing is not full OOXML schema validation"]}


def apply(pkg, manifest, output):
    pkg.guard_edit()
    if pkg.sha256 != manifest["document"]["template_sha256"]:
        raise EngineError("Template SHA-256 mismatch; inspect current document again")
    all_fields = fields(pkg)
    blocked = {}
    resolved = {}
    # Preflight all selectors and protect overlapping edits.
    for c in manifest["changes"]:
        try:
            f = resolve(all_fields, c["selector"])
            if not f["supported"]:
                raise EngineError(f["reason"])
            expected_state(f, c)
            if f["current_text"] != c["expected_text"]:
                raise EngineError("Current text differs from expected_text")
            resolved[c["key"]] = f
        except EngineError as e:
            blocked[c["key"]] = str(e)
    pairs = list(resolved.items())
    for i, (ka, a) in enumerate(pairs):
        for kb, b in pairs[i+1:]:
            ea, eb = a["node"], b["node"]
            if ea is eb or ea in eb.iterancestors() or eb in ea.iterancestors():
                blocked[ka] = blocked[kb] = "Overlapping or duplicate targets"
    # A binding update can change other controls when Word opens the document.
    # Fail closed for shared bindings (including different XPath expressions selecting same node).
    binding_groups = {}
    binding_errors = {}
    for f in all_fields:
        if f.get("bound"):
            try:
                binding_groups.setdefault(pkg.binding(f)["key"], []).append(f["uid"])
            except EngineError as e:
                binding_errors[f["uid"]] = str(e)
    for key, f in resolved.items():
        if f.get("bound"):
            if f["uid"] in binding_errors:
                blocked[key] = binding_errors[f["uid"]]
            elif len(binding_groups[pkg.binding(f)["key"]]) > 1:
                blocked[key] = "Shared XML binding: automatic cross-control updates are unsupported"
    results = []
    color = manifest.get("defaults", {}).get("font_color", "00B050").upper()
    for change in manifest["changes"]:
        entry = {"key": change["key"]}
        if change["key"] in blocked:
            entry.update(status="error", error=blocked[change["key"]])
        else:
            # One failed change never leaves half-mutated XML behind.
            candidate = copy.deepcopy(pkg)
            try:
                # Full selector/context was checked against the original in preflight.
                # Earlier changes can legitimately modify row context.
                f = resolve(fields(candidate), change["selector"], after=True)
                mutate(candidate, f, change, color)
                f_after = resolve(fields(candidate), change["selector"], after=True)
                verify_change(candidate, f_after, change)
                pkg = candidate
                entry["status"] = "ok"
            except (EngineError, ValueError, ET.LxmlError) as e:
                entry.update(status="error", error=str(e))
        results.append(entry)
    pkg.save(output)
    reopened = Package(output)
    post = verify(reopened, manifest)
    unchanged = [n for n in pkg.data if n not in pkg.dirty]
    untouched_ok = all(reopened.data[n] == pkg.data[n] for n in unchanged)
    return {"engine_version": VERSION, "command": "apply",
            "template_sha256": pkg.sha256, "output_sha256": reopened.sha256,
            "status": "ok" if all(r["status"] == "ok" for r in results)
                      and post["status"] == "ok" and untouched_ok else "partial",
            "results": results, "reopened": True,
            "unchanged_package_parts_preserved": untouched_ok,
            "changed_parts": sorted(pkg.dirty), "post_verify": post}


def cli(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--version", action="version", version=VERSION)
    sub = p.add_subparsers(dest="command", required=True)
    for command in ("inspect", "apply", "verify"):
        s = sub.add_parser(command)
        s.add_argument("document")
        if command != "inspect":
            s.add_argument("manifest")
        if command == "apply":
            s.add_argument("output")
        s.add_argument("--report", required=True)
    args = p.parse_args(argv)
    try:
        # Never allow a report to overwrite any document or manifest.
        protected = [args.document]
        for name in ("manifest", "output"):
            if hasattr(args, name):
                protected.append(getattr(args, name))
        if Path(args.report).resolve() in [Path(x).resolve() for x in protected]:
            raise EngineError("Report path conflicts with an input/output file")
        if args.command == "apply" and Path(args.output).resolve() in [
                Path(args.document).resolve(), Path(args.manifest).resolve()]:
            raise EngineError("Output path conflicts with input")
        pkg = Package(args.document)
        if args.command == "inspect":
            report = inspect(pkg)
            report["status"] = "ok"
        else:
            with open(args.manifest, encoding="utf-8") as f:
                manifest = json.load(f)
            validate_manifest(manifest)
            if args.command == "apply":
                report = apply(pkg, manifest, args.output)
            else:
                report = verify(pkg, manifest)
        write_json(args.report, report)
        print(json.dumps({"status": report["status"], "report": args.report}))
        return 0 if report["status"] == "ok" else 2
    except (EngineError, OSError, ValueError, zipfile.BadZipFile, ET.LxmlError) as e:
        report = {"engine_version": VERSION, "command": args.command,
                  "status": "fatal", "error": str(e)}
        # Conflicting report paths must remain untouched even on failure.
        if Path(args.report).resolve() not in [
                Path(x).resolve() for x in protected]:
            try:
                write_json(args.report, report)
            except OSError:
                pass
        print(json.dumps(report, ensure_ascii=False), file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(cli())

