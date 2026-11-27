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
LITERAL = re.compile(r'(?P<prefix>(?<![\w.])(?:androidx\.compose\.material3\.)?Text\(\s*(?:text\s*=\s*)?|\bcontentDescription\s*=\s*)(?P<value>"(?:\\.|[^"\\\n])*")(?=\s*[,)\n])')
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
# Additional reviewed display boundaries; values used by callbacks stay in English.
DYNAMIC["ActionsPanel.kt"] += ["tab.label", "row.private.orEmpty()"]
DYNAMIC["GestureControlsUi.kt"] += ["p.title", "page.heading", "o.label", "o.detail"]
DYNAMIC["ColorPanel.kt"] = ["title", "label", "vm.harmonyKind.label", "kind.label", "colourName(rgb)", "colourModelLabel(vm.colourModel)", "colourModelLabel(model)"]
DYNAMIC["BrushLibrary.kt"] = ["label"]
DYNAMIC["ToolHeader.kt"] = ["title", "b.label"]
DYNAMIC["LayersPanel.kt"] = ["title", "label", "tag", "action.label"]
DYNAMIC["AdjustmentsUi.kt"] += ["vm.pluginFilter?.name ?: a.label", "kind.label", "control.control.label", "info.kind.label()", "kind.label()", "left", "right"]
DYNAMIC["TransformUi.kt"] += ["text"]
DYNAMIC["AnimationUi.kt"] += ["action.label"]
DYNAMIC["FloatingPanels.kt"] = ["tab.title", "title", "label", "pieceTitle(piece)"]
DYNAMIC["QuickMenuUi.kt"] = ["title", "row.label", "vm.quickSlotLabel(i)"]
DYNAMIC["AlertUi.kt"] = ["title(kept)", "title", "label"]
# Only a narrow whitelist of descriptive stock brush/palette names is displayed translated.
# Names in editors, persisted artwork, and IDs remain as authored; an identically named
# custom brush may show the translated alias in the list, but its stored name is untouched.
STOCK_NAMES = {
    "Brush library", "Brush Library", "Brush libraries", "Pencils", "Pens", "Inks", "Markers",
    "Pastels", "Oils", "Paints", "Gouache", "Watercolors", "Watercolours", "Charcoal",
    "Basics", "Lettering", "Drawing", "Sketching", "Inking", "Painting", "Airbrushing",
    "Calligraphy", "Artistic", "Abstract", "Elements", "Materials", "Industrial",
    "Organic", "Spraypaints", "Vintage", "Luminance", "Fills", "Graphite",
    "Soft Pencil", "Technical Pencil", "Lead Holder", "Coloured Pencil", "Colored Pencil",
    "Sketch Pen", "HB Pencil", "6B Pencil", "Graphite Stick", "Monoline", "Round Brush",
    "Flat Brush", "Hard Brush", "Soft Brush", "Soft Airbrush", "Hard Airbrush", "Dry Brush",
    "Wet Brush", "Chalk", "Crayon", "Ink", "Technical Pen", "Ballpoint", "Brush Pen",
    "Fountain Pen", "Fine Liner", "Fine Line", "Sketch", "Sketching Pencil",
    "Soft Pastel", "Oil Pastel", "Oil Paint", "Watercolor", "Watercolour", "Acrylic",
    "Smudge Brush", "Texture Brush", "Hard Round", "Soft Round", "Basic",
}
def extra_display_calls(updated, path):
    if path.name == "BrushLibrary.kt":
        updated = updated.replace("else vm.libraryName,", "else ptBrStockName(vm.libraryName),")
        updated = updated.replace("else -> vm.libraryName", "else -> ptBrStockName(vm.libraryName)")
        updated = re.sub(r'(?<![\w.])(?:androidx\.compose\.material3\.)?Text\(\s*(name|set\.name|b\.name|d\.name|library\.name)(?=\s*,)', lambda m: m.group(0)[:-len(m.group(1))] + "ptBrStockName(" + m.group(1) + ")", updated)
    if path.name == "ColorPanel.kt":
        updated = re.sub(r'(?<![\w.])(?:androidx\.compose\.material3\.)?Text\(\s*p\.name(?=\s*,)', lambda m: m.group(0)[:-6] + "ptBrStockName(p.name)", updated)
        updated = updated.replace('if (history) "History" else palette?.name.orEmpty(),', 'if (history) ptBr("History") else ptBrStockName(palette?.name.orEmpty()),')
    if path.name == "LayersPanel.kt":
        updated = updated.replace("Text(name, color = ink, fontSize = 17.sp, maxLines = 1, modifier = Modifier.weight(1f))", "Text(ptBr(name), color = ink, fontSize = 17.sp, maxLines = 1, modifier = Modifier.weight(1f))")
    if path.name == "AdjustmentsUi.kt":
        updated = updated.replace('Text(if (editing != null) "Gradient Map" else "Gradient Library",', 'Text(ptBr(if (editing != null) "Gradient Map" else "Gradient Library"),')
        updated = updated.replace('Text(if (vm.quickShapeEditing) "Editing" else info.kind.label(),', 'Text(ptBr(if (vm.quickShapeEditing) "Editing" else info.kind.label()),')
    if path.name == "AnimationUi.kt":
        updated = updated.replace('Text(if (a.pages) "Page options" else "Frame options",', 'Text(ptBr(if (a.pages) "Page options" else "Frame options"),')
    if path.name == "AlertUi.kt":
        updated = updated.replace("measurer.measure(title(kept),", "measurer.measure(ptBr(title(kept)),")
        updated = updated.replace("Text(it, color = AlertInk, fontSize = 16.sp,", "Text(ptBr(it), color = AlertInk, fontSize = 16.sp,")
    return updated

def kstr(s):
    return json.dumps(s, ensure_ascii=False).replace("$", r"\$")

def build_helper(catalog):
    pairs = "\n".join("    " + kstr(k) + " to " + kstr(v) + "," for k, v in sorted(catalog.items()))
    return (
        "package io.github.artcraftandroid.procraft.ui\n\n"
        "// Generated from localization/pt-BR.json. Use only for UI text, not identifiers or user data.\n"
        "private val ptBrVocabulary: Map<String, String> = mapOf(\n" + pairs + "\n)\n\n"
        "/** Exact UI vocabulary lookup. Unknown or unreviewed labels retain the upstream text. */\n"
        "internal fun ptBr(source: String): String = ptBrVocabulary[source] ?: source\n\n"
        "private val ptBrStockNames = setOf(" + ", ".join(kstr(k) for k in sorted(STOCK_NAMES)) + ")\n"
        "internal fun ptBrStockName(source: String): String = if (source in ptBrStockNames) ptBr(source) else source\n"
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
        if "import androidx.compose.material3.Text\n" not in original and "androidx.compose.material3.Text(" not in original:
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
            pattern = re.compile(r'(?<![\w.])(?:androidx\.compose\.material3\.)?Text\(\s*(?:text\s*=\s*)?' + re.escape(expr) + r'(?=\s*[,)\n])')
            updated, n = pattern.subn(lambda m: m.group(0)[:-len(expr)] + "ptBr(" + expr + ")", updated)
            dynamic_count += n
        if path.name == "ActionsPanel.kt":
            updated = updated.replace("row.value?.let { Text(it,", "row.value?.let { Text(ptBr(it),")
            updated = updated.replace("text = { Text(text, modifier = Modifier.heightIn", "text = { Text(ptBr(text), modifier = Modifier.heightIn")
        updated = extra_display_calls(updated, path)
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
