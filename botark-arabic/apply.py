#!/usr/bin/env python3
"""Apply Arabic UI to BotArk Android source (I18n.kt + RTL in MainActivity.kt)."""
import json
import pathlib
import sys

HERE = pathlib.Path(__file__).resolve().parent
SRC = pathlib.Path(sys.argv[1]) if len(sys.argv) > 1 else pathlib.Path("botark-src")
BASE = SRC / "android/BotArk/app/src/main/java/com/qybaihe/botark"


def kotlin_str(s: str) -> str:
    return '"' + s.replace("\\", "\\\\").replace('"', '\\"') + '"'


def main() -> None:
    data = json.loads((HERE / "arabic.json").read_text(encoding="utf-8"))
    plain = data["plain"]
    rules = data["rules"]

    i18n_path = BASE / "I18n.kt"
    txt = i18n_path.read_text(encoding="utf-8")
    if "plainAr" in txt:
        print("Arabic already applied")
        return

    entries = ",\n".join(
        f"        {kotlin_str(k)} to {kotlin_str(v)}" for k, v in plain.items()
    )
    rule_entries = ",\n".join(
        f"        Regex({kotlin_str(p)}) to {kotlin_str(r)}" for p, r in rules
    )
    arabic_block = (
        "    // Arabic UI (added for Ahmed's build): always shown, regardless of device locale.\n"
        f"    private val plainAr: Map<String, String> = mapOf(\n{entries},\n    )\n\n"
        f"    private val rulesAr: List<Pair<Regex, String>> = listOf(\n{rule_entries},\n    )\n\n"
    )

    old_tr = "    fun tr(zh: String): String = tr(zh, isJapanese)"
    assert old_tr in txt, "tr() anchor not found in I18n.kt"
    new_tr = (
        arabic_block
        + "    fun tr(zh: String): String {\n"
        + "        plainAr[zh]?.let { return it }\n"
        + "        for ((re, replacement) in rulesAr) {\n"
        + "            if (re.containsMatchIn(zh)) return re.replace(zh, replacement)\n"
        + "        }\n"
        + "        return tr(zh, isJapanese)\n"
        + "    }"
    )
    txt = txt.replace(old_tr, new_tr, 1)
    i18n_path.write_text(txt, encoding="utf-8")
    print(f"I18n.kt patched: {len(plain)} strings, {len(rules)} rules")

    main_path = BASE / "MainActivity.kt"
    m = main_path.read_text(encoding="utf-8")
    if "LayoutDirection.Rtl" not in m:
        anchor = "import androidx.compose.runtime.Composable"
        assert anchor in m, "import anchor not found in MainActivity.kt"
        m = m.replace(
            anchor,
            anchor
            + "\nimport androidx.compose.runtime.CompositionLocalProvider"
            + "\nimport androidx.compose.ui.platform.LocalLayoutDirection"
            + "\nimport androidx.compose.ui.unit.LayoutDirection",
            1,
        )
        old_set = "        setContent {\n            BotArkTheme {"
        assert old_set in m, "setContent anchor not found in MainActivity.kt"
        m = m.replace(
            old_set,
            "        setContent {\n"
            "          CompositionLocalProvider(LocalLayoutDirection provides LayoutDirection.Rtl) {\n"
            "            BotArkTheme {",
            1,
        )
        # Close the extra CompositionLocalProvider: BotArkTheme block ends with
        # "            }\n        }\n    }\n\n    override fun onNewIntent"
        old_close = "            }\n        }\n    }\n\n    override fun onNewIntent"
        assert old_close in m, "setContent close anchor not found in MainActivity.kt"
        m = m.replace(
            old_close,
            "            }\n          }\n        }\n    }\n\n    override fun onNewIntent",
            1,
        )
        main_path.write_text(m, encoding="utf-8")
        print("MainActivity.kt patched: RTL layout direction")


if __name__ == "__main__":
    main()
