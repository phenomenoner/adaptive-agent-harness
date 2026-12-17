"""Render the public project site with Python 3.11+ and no network access."""

import argparse
import json
import re
import shutil
import xml.etree.ElementTree as ET
from html import escape
from pathlib import Path
from string import Template

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
BASE = "https://phenomenoner.github.io/adaptive-agent-harness/"
REPO = "https://github.com/phenomenoner/adaptive-agent-harness"
NAME = "Adaptive Agent Harness"
# Pin a published example. A version change on main need not be a release.
TAG = "v0.7.0a0"
REF = f"{REPO}/blob/{TAG}"
RELEASE = f"{REPO}/releases/tag/{TAG}"
LOGO = ROOT / "profiles/codex-public/adaptive-agent-workspace/assets/brand-source.svg"
IMAGE = ROOT / "docs/assets/long-context.jpg"
COMMANDS = (
    f"git clone --branch {TAG} --depth 1 {REPO}.git\n"
    "cd adaptive-agent-harness\n"
    "uv run --locked python examples/recall.py"
)

# Keep the README order, including region-specific language tags.
LANGUAGES = {
    "en": ("English", "en_US"),
    "zh-TW": ("繁體中文", "zh_TW"),
    "zh-CN": ("简体中文", "zh_CN"),
    "es": ("Español", "es_ES"),
    "pt-BR": ("Português", "pt_BR"),
    "fr": ("Français", "fr_FR"),
    "de": ("Deutsch", "de_DE"),
    "ja": ("日本語", "ja_JP"),
    "ko": ("한국어", "ko_KR"),
    "ru": ("Русский", "ru_RU"),
    "ar": ("العربية", "ar_SA"),
    "it": ("Italiano", "it_IT"),
    "vi": ("Tiếng Việt", "vi_VN"),
    "th": ("ไทย", "th_TH"),
    "cs": ("Čeština", "cs_CZ"),
    "fi": ("Suomi", "fi_FI"),
    "no": ("Norsk", "no_NO"),
    "lt": ("Lietuvių", "lt_LT"),
}

ICONS = {
    "arrow": "M4 12h16m-7-7 7 7-7 7",
    "down": "M12 4v16m-7-7 7 7 7-7",
    "external": "M5 19 19 5M6 5h13v13",
    "chevron": "m6 9 6 6 6-6",
    "globe": (
        "M21.5 12a9.5 9.5 0 1 1-19 0 9.5 9.5 0 0 1 19 0M2.5 12h19"
        "M12 2.5c5 4 5 15 0 19-5-4-5-15 0-19"
    ),
    "plus": "M4 12h16M12 4v16",
    "magnify": "M16.5 10a6.5 6.5 0 1 1-13 0 6.5 6.5 0 1 1 13 0M15 15l6 6",
    "clipboard": "M9 5h10v15H9zM5 15V2h10",
    "terminal": "m4 5 7 7-7 7m9 0h7",
    "database": ("M4 6a8 3 0 1 0 16 0 8 3 0 0 0-16 0v12a8 3 0 0 0 16 0V6M4 12a8 3 0 0 0 16 0"),
}


def path_for(lang: str) -> str:
    return "" if lang == "en" else f"{lang}/"


def readme_for(lang: str) -> str:
    return "README.md" if lang == "en" else f"docs/i18n/README.{lang}.md"


def load_copy(lang: str) -> dict[str, str]:
    return json.loads((HERE / "locales" / f"{lang}.json").read_text(encoding="utf-8"))


def render_icon(name: str) -> str:
    return (
        f'<svg class="icon {name}" viewBox="0 0 24 24" aria-hidden="true" '
        f'focusable="false"><path d="{ICONS[name]}"/></svg>'
    )


def language_links(current: str, prefix: str) -> str:
    links = []
    for lang, (label, _) in LANGUAGES.items():
        active = ' aria-current="page"' if current == lang else ""
        links.append(
            f'<a lang="{lang}" dir="auto" hreflang="{lang}" '
            f'href="{prefix}{path_for(lang)}"{active}>{label}</a>'
        )
    return "\n            ".join(links)


def alternates() -> str:
    variants = {lang: path_for(lang) for lang in LANGUAGES}
    variants["x-default"] = ""
    return "\n  ".join(
        f'<link rel="alternate" hreflang="{lang}" href="{BASE}{path}">'
        for lang, path in variants.items()
    )


def graph(lang: str, copy: dict[str, str]) -> str:
    url = BASE + path_for(lang)
    entities = [
        {
            "@type": "WebSite",
            "@id": f"{BASE}#website",
            "url": BASE,
            "name": NAME,
            "inLanguage": list(LANGUAGES),
        },
        {
            "@type": "WebPage",
            "@id": url,
            "url": url,
            "name": f"{NAME} · {copy['title']}",
            "description": copy["intro"],
            "inLanguage": lang,
            "isPartOf": {"@id": f"{BASE}#website"},
            "mainEntity": {"@id": f"{BASE}#software"},
            "image": f"{BASE}assets/long-context.jpg",
            "citation": [f"{REF}/examples/recall.py", f"{REF}/docs/LONG-CONTEXT.md", RELEASE],
        },
        {
            "@type": ["SoftwareApplication", "SoftwareSourceCode"],
            "@id": f"{BASE}#software",
            "name": NAME,
            "alternateName": "AAR",
            "url": BASE,
            "description": copy["intro"],
            "applicationCategory": "DeveloperApplication",
            "programmingLanguage": "Python",
            "runtimePlatform": "Python 3.11 to 3.14",
            "softwareVersion": TAG[1:],
            "codeRepository": REPO,
            "license": f"{REF}/LICENSE",
            "releaseNotes": RELEASE,
            "installUrl": f"{REF}/docs/CODEX-INSTALL.md",
            "author": {
                "@type": "Person",
                "name": "phenomenoner",
                "url": "https://github.com/phenomenoner",
            },
        },
    ]
    data = {"@context": "https://schema.org", "@graph": entities}
    return json.dumps(data, ensure_ascii=False, indent=2).replace("<", "\\u003c")


def render(template: Template, lang: str, copy: dict[str, str]) -> str:
    prefix = "./" if lang == "en" else "../"
    guide = "LONG-CONTEXT.zh-TW.md" if lang == "zh-TW" else "LONG-CONTEXT.md"
    readme = readme_for(lang)
    text = (ROOT / readme).read_text(encoding="utf-8")
    alt = re.search(r"!\[([^\]]+)\]\([^)]*long-context\.jpg\)", text)
    if not alt:
        raise ValueError(f"Missing archive image description in {readme}")
    # Use the original geometric paths on the header's own dark background.
    paths = "\n".join(re.findall(r"<path [^>]+/>", LOGO.read_text(encoding="utf-8")))
    brand = f'<svg viewBox="72 140 880 880" aria-hidden="true">{paths}</svg>'
    return template.substitute(
        **{key: escape(value) for key, value in copy.items()},
        **{key: render_icon(key) for key in ICONS},
        product=NAME,
        brand=brand,
        base=BASE,
        lang=lang,
        native=LANGUAGES[lang][0],
        og_lang=LANGUAGES[lang][1],
        direction="rtl" if lang == "ar" else "ltr",
        url=BASE + path_for(lang),
        alternates=alternates(),
        language_links=language_links(lang, prefix),
        graph=graph(lang, copy),
        alt=escape(alt[1]),
        assets=prefix + "assets/",
        repo=REPO,
        tag=TAG,
        ref=REF,
        release=RELEASE,
        readme=f"{REPO}/blob/main/{readme}",
        guide=f"{REF}/docs/{guide}",
        commands=escape(COMMANDS),
    )


def overview(copy: dict[str, str]) -> str:
    languages = "\n".join(
        f"- [{label}]({BASE}{path_for(code)})" for code, (label, _) in LANGUAGES.items()
    )
    return f"""# {NAME} (AAR)

> {copy["intro"]}

## How it works

- [IPython]({REF}/docs/LONG-CONTEXT.md) — {copy["live"]}
- [ContextStore]({REF}/src/aar/context.py) — {copy["saved"]}
- [Recursive Language Models]({REF}/tests/test_workbench_long_context.py) — {copy["model"]}

## Limits

{copy["retention"]}

{copy["safety"]}

## Reproduce the example

{copy["run"]} The synthetic log has 1,200,009 characters. The result is refund=42.
These are character counts for this example. No inference or speed measurements are involved.

- [Executable example]({REF}/examples/recall.py)
- [Codex installation]({REF}/docs/CODEX-INSTALL.md)
- [Host compatibility]({REF}/HOST-COMPATIBILITY.md)
- [Public alpha {TAG} and checksums]({RELEASE})
- [Source code]({REPO})
- [MIT license]({REF}/LICENSE)

## Languages

{languages}
"""


def build(output: Path) -> None:
    output.mkdir(exist_ok=True, parents=True)
    if any(output.iterdir()):
        raise ValueError("Select an empty output directory to avoid publishing unrelated files.")
    if {f.stem for f in (HERE / "locales").glob("*.json")} != set(LANGUAGES):
        raise ValueError("Locale files must match LANGUAGES")
    template = Template((HERE / "page.html").read_text(encoding="utf-8"))
    english = load_copy("en")
    sitemap = ET.Element("urlset", xmlns="http://www.sitemaps.org/schemas/sitemap/0.9")
    for lang in LANGUAGES:
        copy = load_copy(lang)
        if copy.keys() != english.keys() or not all(text.strip() for text in copy.values()):
            raise ValueError(f"Incomplete translation for {lang}")
        folder = output / path_for(lang)
        folder.mkdir(exist_ok=True)
        html = render(template, lang, copy)
        (folder / "index.html").write_text(html, encoding="utf-8", newline="\n")
        ET.SubElement(ET.SubElement(sitemap, "url"), "loc").text = BASE + path_for(lang)
    ET.indent(sitemap)
    ET.ElementTree(sitemap).write(output / "sitemap.xml", encoding="utf-8", xml_declaration=True)
    (output / "llms.txt").write_text(overview(english), encoding="utf-8", newline="\n")
    assets = output / "assets"
    fonts = assets / "fonts"
    fonts.mkdir(parents=True)
    for file in ("site.css", "site.js"):
        shutil.copyfile(HERE / "assets" / file, assets / file)
    for file in ("faces.css", "manrope-OFL.txt", "newsreader-OFL.txt"):
        shutil.copyfile(HERE / "assets/fonts" / file, fonts / file)
    for font in (HERE / "assets/fonts").glob("*.woff2"):
        shutil.copyfile(font, fonts / font.name)
    shutil.copyfile(IMAGE, assets / IMAGE.name)
    shutil.copyfile(LOGO, assets / "logo.svg")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path, help="New or empty public output directory")
    args = parser.parse_args()
    build(args.output)
    print(f"Built {len(LANGUAGES)} languages in {args.output}")
