#!/usr/bin/env python3
"""Android-only PT-BR display translation; exact lookup, English fallback."""
import argparse
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "android/app/src/main/java/io/github/artcraftandroid/procraft"
CATALOG = ROOT / "localization/pt-BR.json"
HELPER = SRC / "ui/PtBr.kt"
LITERAL = re.compile(r'(?P<prefix>(?<![\w.])Text\(\s*(?:text\s*=\s*)?|\bcontentDescription\s*=\s*)(?P<value>"(?:\\.|[^"\\\n])*")(?=\s*[,)\n])')
# Restrict dynamic wrapping to reviewed UI-only labels, not arbitrary user names.
DYNAMIC = {
    "ActionsPanel.kt": [
        "title", "heading.label", "label", "plugin.name", "plugin.description",
        "switch.label", "feature.description", "panel.title", "row.text", "row.label",
        'row.options.getOrElse(row.chosen.toInt()) { "" }', "file.label", "folder.label",
        "slider.label", "pluginSliderShown(slider, slider.value)", "row.value",
    ],
    "BrushStudio.kt": ["row.label", "label", "title"],
    "AdjustmentsUi.kt": ["label", "title"],
    "SelectionUi.kt": ["label"],
    "TransformUi.kt": ["label"],
    "AnimationUi.kt": ["label"],
    "GestureControlsUi.kt": ["label", "title"],
}
def kstr(s):
    return json.dumps(s, ensure_ascii=False).replace("$", r"\$")

def build_helper(catalog):
    pairs = "\n".join("    " + kstr(k) + " to " + kstr(v) + "," for k, v in sorted(catalog.items()))
    return (
        "package io.github.artcraftandroid.procraft.ui\n\n"
        "// Generated from localization/pt-BR.json. Use only for UI text, not identifiers or user data.\n"
        "private val ptBrVocabulary: Map<String, String> = mapOf(\n" + pairs + "\n)\n\n"
        "/** Exact UI vocabulary lookup. Unknown or unreviewed labels retain the upstream text. */\n"
        "internal fun ptBr(source: String): String = ptBrVocabulary[source] ?: source\n"
    )

def plugin_strings(catalog):
    fields = {"name", "label", "description", "title", "at_least", "at_most", "text", "hint"}
    lists = {"names", "choices", "options"}
    seen = set()
    def walk(value):
        if isinstance(value, list):
            for item in value:
                walk(item)
        elif isinstance(value, dict):
            for key, item in value.items():
                if key in fields and isinstance(item, str):
                    seen.add(item)
                elif key in lists and isinstance(item, list):
                    for entry in item:
                        if isinstance(entry, str):
                            seen.add(entry)
                        else:
                            walk(entry)
                else:
                    walk(item)
    for path in sorted((ROOT / "plugins").glob("*/craft-extension.json")):
        walk(json.loads(path.read_text(encoding="utf-8")))
    return sorted(seen), sorted(seen - set(catalog))

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--audit-only", action="store_true")
    args = parser.parse_args()
    catalog = json.loads(CATALOG.read_text(encoding="utf-8"))
    if not isinstance(catalog, dict) or any(not isinstance(k, str) or not isinstance(v, str) or not v for k, v in catalog.items()):
        raise SystemExit("Invalid PT-BR catalog")
    candidates, unknown = set(), set()
    changed_files, literal_count, dynamic_count = 0, 0, 0
    for path in sorted(SRC.rglob("*.kt")):
        if path == HELPER:
            continue
        original = path.read_text(encoding="utf-8")
        if "import androidx.compose.material3.Text\n" not in original:
            continue
        def replace(match):
            nonlocal literal_count
            raw = match.group("value")
            if "$" in raw:
                return match.group(0)
            try:
                label = json.loads(raw)
            except json.JSONDecodeError:
                return match.group(0)
            if not label.strip():
                return match.group(0)
            candidates.add(label)
            if label not in catalog:
                unknown.add(label)
                return match.group(0)
            literal_count += 1
            return match.group("prefix") + "ptBr(" + raw + ")"
        updated = LITERAL.sub(replace, original)
        for expr in DYNAMIC.get(path.name, []):
            pattern = re.compile(r'(?<![\w.])Text\(\s*(?:text\s*=\s*)?' + re.escape(expr) + r'(?=\s*[,)\n])')
            updated, n = pattern.subn(lambda m: m.group(0)[:-len(expr)] + "ptBr(" + expr + ")", updated)
            dynamic_count += n
        if path.name == "ActionsPanel.kt":
            updated = updated.replace("row.value?.let { Text(it,", "row.value?.let { Text(ptBr(it),")
            updated = updated.replace("text = { Text(text, modifier = Modifier.heightIn", "text = { Text(ptBr(text), modifier = Modifier.heightIn")
        if updated != original:
            if path.parent != SRC / "ui":
                pkg = re.search(r"(?m)^package [^\n]+\n", updated)
                if pkg is None:
                    raise SystemExit("Missing Kotlin package: " + str(path))
                if "import io.github.artcraftandroid.procraft.ui.ptBr" not in updated:
                    updated = updated[:pkg.end()] + "\nimport io.github.artcraftandroid.procraft.ui.ptBr\n" + updated[pkg.end():]
            changed_files += 1
            if not args.audit_only:
                path.write_text(updated, encoding="utf-8")
    plugin_all, plugin_missing = plugin_strings(catalog)
    report = {
        "catalog_entries": len(catalog),
        "recognized_static_ui_strings": len(candidates),
        "missing_static_ui_candidates": sorted(unknown),
        "plugin_manifest_text_entries": len(plugin_all),
        "missing_plugin_manifest_entries": plugin_missing,
        "files_changed": changed_files,
        "static_display_calls_wrapped": literal_count,
        "dynamic_display_calls_wrapped": dynamic_count,
        "limitations": "Candidate scan only; dynamic messages, plugin-generated text and custom renderers need review."
    }
    if not args.audit_only:
        HELPER.write_text(build_helper(catalog), encoding="utf-8")
    print(json.dumps(report, ensure_ascii=False, indent=2))

if __name__ == "__main__":
    main()
