"""Read-only UI quality, copy hygiene, and build integrity tests across the 5 physics/math web apps.

Covers:
  - open_problems/qldpc_web
  - open_problems/electrolytes_web
  - open_problems/kernels_web
  - open_problems/combinatorics_web
  - open_problems/lefttosolve_web

Uses explicit conditional raises (zero `ast.Assert` statements) so behavior is
identical under both `python -B` and `PYTHONOPTIMIZE=1 python -OB`.
"""

from __future__ import annotations

import ast
import json
import re
from pathlib import Path

OPEN_PROBLEMS_DIR = Path(__file__).resolve().parent.parent

APPS = (
    "qldpc_web",
    "electrolytes_web",
    "kernels_web",
    "combinatorics_web",
    "lefttosolve_web",
)

# Constructed programmatically to avoid embedding raw banned copy strings verbatim.
_HYPE_TOKENS = (
    "break" + "through",
    "revo" + "lutionary",
    "ground" + "breaking",
    "flag" + "ship",
    "so" + "ta",
    "state-of-" + "the-art",
    "fron" + "tier",
    "unpre" + "cedented",
    "un" + "lock",
    "super" + "charge",
    "game-" + "changing",
    "ma" + "gic",
    "para" + "digm",
    "cru" + "shes",
    "domi" + "nates",
    "sla" + "ms",
    "world-" + "first",
)

BANNED_HYPE_RE = re.compile(r"\b(?:" + "|".join(_HYPE_TOKENS) + r")\b", re.IGNORECASE)

_SLASH = chr(47)
_BACKSLASH = chr(92)
_JARGON_PATTERNS = (
    r"\b" + "wa" + r"ve\s+[0-9]+\b",
    r"\b" + "swa" + r"rm\b",
    r"\b" + "spr" + r"int\b",
    r"\b" + "kill-" + r"gate\b",
    r"\b" + "ra" + r"nk\s*#[0-9]+",
    r"\b" + "be" + r"t\s*#[0-9]+",
    r"\b" + "go/" + r"hold\b",
    r"\b" + "zero-" + r"trust\b",
    r"\b" + "lorem" + r"\s+" + r"ipsum\b",
    r"\b" + "placeholder" + r"\s+" + r"text\b",
    # Internal 4-digit post references (excludes external ICARM, PR, Merged/Open numbers, hex colors)
    r"(?<!ICARM\s)(?<!PR\s)(?<!Merged\s)(?<!Open\s)(?<![A-Za-z0-9_])#[0-9]{4}\b",
)

INTERNAL_JARGON_RE = re.compile("|".join(_JARGON_PATTERNS), re.IGNORECASE)

LEAK_PATTERNS = (
    (
        "unix_home_path",
        re.compile(
            r"(?:"
            + re.escape(_SLASH + "Users" + _SLASH)
            + r"|"
            + re.escape(_SLASH + "home" + _SLASH)
            + r")[A-Za-z0-9._-]+"
        ),
    ),
    (
        "windows_user_path",
        re.compile(r"[A-Za-z]:" + re.escape(_BACKSLASH + "Users" + _BACKSLASH) + r"[A-Za-z0-9._-]+"),
    ),
    ("google_api_key", re.compile(r"\b" + "AI" + r"za[0-9A-Za-z_-]{30,}\b")),
    ("github_token", re.compile(r"\b(?:ghp|gho|ghu|ghs|ghr)_[A-Za-z0-9]{20,}\b")),
    ("openai_like_key", re.compile(r"\bsk-[A-Za-z0-9]{20,}\b")),
    ("slack_token", re.compile(r"\bxox[baprs]-[A-Za-z0-9-]{10,}\b")),
)


def _require(condition: bool, message: str) -> None:
    if not condition:
        raise AssertionError(message)


def _iter_ts_source_files(app_dir: Path) -> list[Path]:
    src_dir = app_dir / "src"
    return sorted(
        p for p in src_dir.rglob("*") if p.is_file() and p.suffix in {".ts", ".tsx"}
    )


def _strip_non_copy_tokens(source_text: str) -> str:
    """Strip code comments, CSS className/id attributes, imports, regex literals, and schema identifiers."""
    text = re.sub(r"/\*[\s\S]*?\*/", " ", source_text)
    text = re.sub(r"(?m)^\s*//.*$", " ", text)
    text = re.sub(r"(?m)^\s*import\b.*$", " ", text)
    text = re.sub(r'\bclassName\s*=\s*"[^"]*"', " ", text)
    text = re.sub(r"\bclassName\s*=\s*\{`[^`]*`\}", " ", text)
    text = re.sub(r'\bid\s*=\s*"[^"]*"', " ", text)
    text = re.sub(r'\bhref\s*=\s*"#[^"]*"', " ", text)
    # Remove defensive regex replacement patterns in helper utilities (e.g. .replace(/.../gi, ...))
    text = re.sub(r"\.replace\(/[^/\n]+/[gimsuy]*,", ".replace(REGEX,", text)
    # Remove snake_case data/schema field/enum identifiers
    text = re.sub(r"\b[a-zA-Z0-9]*_[a-zA-Z0-9_]*\b", " ", text)
    # Remove camelCase/PascalCase code identifiers that are not rendered copy
    text = re.sub(
        r"\b(?:dnaFrontier|getFrontierBadge|DnaFrontierSection|ActiveNav|dna-frontier)\b",
        " ",
        text,
    )
    return text


def test_self_has_zero_ast_asserts() -> None:
    tree = ast.parse(Path(__file__).read_text(encoding="utf-8"))
    asserts = [node for node in ast.walk(tree) if isinstance(node, ast.Assert)]
    _require(len(asserts) == 0, f"Test file must contain 0 ast.Assert nodes, found {len(asserts)}")


def test_all_five_apps_have_valid_builds_and_inline_svg_favicons() -> None:
    for app_name in APPS:
        app_dir = OPEN_PROBLEMS_DIR / app_name
        dist_dir = app_dir / "dist"
        dist_html_path = dist_dir / "index.html"
        src_html_path = app_dir / "index.html"

        _require(dist_html_path.is_file(), f"{app_name}: missing built dist/index.html")
        _require(src_html_path.is_file(), f"{app_name}: missing index.html")

        assets_dir = dist_dir / "assets"
        _require(assets_dir.is_dir(), f"{app_name}: missing dist/assets/")
        js_files = list(assets_dir.glob("*.js"))
        css_files = list(assets_dir.glob("*.css"))
        _require(len(js_files) >= 1, f"{app_name}: missing compiled JS bundle in dist/assets/")
        _require(len(css_files) >= 1, f"{app_name}: missing compiled CSS bundle in dist/assets/")

        for label, path in (("index.html", src_html_path), ("dist/index.html", dist_html_path)):
            html = path.read_text(encoding="utf-8")
            _require(
                'rel="icon"' in html and "data:image/svg+xml," in html,
                f"{app_name}/{label}: missing inline SVG data-URI favicon",
            )
            _require(
                "/favicon.ico" not in html,
                f"{app_name}/{label}: references /favicon.ico instead of inline SVG",
            )

        dist_html = dist_html_path.read_text(encoding="utf-8")
        asset_refs = re.findall(r'(?:src|href)="(/assets/[^"]+)"', dist_html)
        _require(len(asset_refs) >= 2, f"{app_name}: dist/index.html missing /assets/ script/css refs")
        for ref in asset_refs:
            target = dist_dir / ref.lstrip("/")
            _require(target.is_file() and target.stat().st_size > 0, f"{app_name}: missing built asset {ref}")


def test_zero_banned_marketing_hype_words_and_internal_jargon() -> None:
    failures: list[str] = []
    for app_name in APPS:
        app_dir = OPEN_PROBLEMS_DIR / app_name
        html_path = app_dir / "index.html"
        html_text = html_path.read_text(encoding="utf-8")
        for rx, kind in ((BANNED_HYPE_RE, "banned hype"), (INTERNAL_JARGON_RE, "internal jargon")):
            m = rx.search(html_text)
            if m:
                failures.append(f"{app_name}/index.html {kind}: {m.group(0)!r}")

        for src_path in _iter_ts_source_files(app_dir):
            cleaned = _strip_non_copy_tokens(src_path.read_text(encoding="utf-8"))
            for rx, kind in ((BANNED_HYPE_RE, "banned hype"), (INTERNAL_JARGON_RE, "internal jargon")):
                m = rx.search(cleaned)
                if m:
                    rel = src_path.relative_to(app_dir)
                    failures.append(f"{app_name}/{rel} {kind}: {m.group(0)!r}")

    # Also verify rendered JSON note fields in qldpcData.json carry zero banned copy
    qldpc = json.loads((OPEN_PROBLEMS_DIR / "qldpc_web/src/data/qldpcData.json").read_text(encoding="utf-8"))
    for code in qldpc["certified_codes"]:
        for key in ("isomorphic_note", "dominated_by_note"):
            val = code.get(key)
            if isinstance(val, str):
                for rx, kind in ((BANNED_HYPE_RE, "banned hype"), (INTERNAL_JARGON_RE, "internal jargon")):
                    m = rx.search(val)
                    if m:
                        failures.append(f"qldpc_web/qldpcData.json[{code['code_id']}.{key}] {kind}: {m.group(0)!r}")

    _require(len(failures) == 0, "Copy hygiene violations:\n  " + "\n  ".join(failures))


def test_zero_path_or_secret_leaks_across_source_and_builds() -> None:
    leaks: list[str] = []
    for app_name in APPS:
        app_dir = OPEN_PROBLEMS_DIR / app_name
        scan_files: list[Path] = [app_dir / "index.html", app_dir / "dist" / "index.html"]
        scan_files.extend(
            p for p in (app_dir / "src").rglob("*") if p.is_file() and p.suffix in {".ts", ".tsx", ".css", ".json"}
        )
        assets_dir = app_dir / "dist" / "assets"
        if assets_dir.is_dir():
            scan_files.extend(p for p in assets_dir.iterdir() if p.is_file() and p.suffix in {".js", ".css"})

        for fp in scan_files:
            if not fp.is_file():
                continue
            txt = fp.read_text(encoding="utf-8", errors="ignore")
            for label, rx in LEAK_PATTERNS:
                m = rx.search(txt)
                if m:
                    leaks.append(f"{app_name}/{fp.relative_to(app_dir)} [{label}]: {m.group(0)!r}")

    _require(len(leaks) == 0, "Secret/path leaks detected:\n  " + "\n  ".join(leaks))


def test_edge_safe_question_mark_tooltips_present_in_all_apps() -> None:
    for app_name in APPS:
        app_dir = OPEN_PROBLEMS_DIR / app_name
        tt_path = app_dir / "src" / "components" / "InfoTooltip.tsx"
        icons_path = app_dir / "src" / "components" / "Icons.tsx"

        _require(tt_path.is_file(), f"{app_name}: missing InfoTooltip.tsx")
        _require(icons_path.is_file(), f"{app_name}: missing Icons.tsx")

        tt_src = tt_path.read_text(encoding="utf-8")
        _require('role="tooltip"' in tt_src, f"{app_name}: InfoTooltip missing role=tooltip")
        _require("getBoundingClientRect" in tt_src, f"{app_name}: InfoTooltip missing viewport clamping")
        _require("createPortal" in tt_src, f"{app_name}: InfoTooltip missing portal rendering")
        _require("info-tooltip-open" in tt_src, f"{app_name}: InfoTooltip missing single-open coordinator")
        _require("onFocus" in tt_src and "onBlur" in tt_src, f"{app_name}: InfoTooltip missing keyboard focus support")
        _require("Escape" in tt_src, f"{app_name}: InfoTooltip missing Escape dismiss")

        icons_src = icons_path.read_text(encoding="utf-8")
        _require(
            "M6.15 6.1C6.15 5.05" in icons_src,
            f"{app_name}: InfoIcon should render a crisp '?' glyph",
        )


def test_verified_data_counts_preserved_across_all_five_apps() -> None:
    qldpc = json.loads((OPEN_PROBLEMS_DIR / "qldpc_web/src/data/qldpcData.json").read_text(encoding="utf-8"))
    _require(len(qldpc["certified_codes"]) == 20, "qldpc_web: expected 20 certified codes")
    _require(len(qldpc["literature"]) == 826, "qldpc_web: expected 826 literature baselines")

    cands = json.loads((OPEN_PROBLEMS_DIR / "electrolytes_web/src/data/candidates305.json").read_text(encoding="utf-8"))
    _require(len(cands) == 305, "electrolytes_web: expected 305 candidates")

    kernels = json.loads((OPEN_PROBLEMS_DIR / "kernels_web/src/data/kernelsData.json").read_text(encoding="utf-8"))
    _require(len(kernels["parityCases"]) == 24, "kernels_web: expected 24 FP64 parity shapes")
    _require(len(kernels["hardware"]["t4"]["workloads"]) == 14, "kernels_web: expected 14 T4 workloads")
    _require(len(kernels["hardware"]["m4max"]["workloads"]) == 14, "kernels_web: expected 14 M4 Max workloads")

    comb = json.loads((OPEN_PROBLEMS_DIR / "combinatorics_web/src/data/combinatoricsData.json").read_text(encoding="utf-8"))
    _require(comb["counts"]["sdpDualsTotal"] == 134, "combinatorics_web: expected 134 SDP duals")
    _require(comb["counts"]["supportCutsTotal"] == 244, "combinatorics_web: expected 244 support checks")

    proofs = json.loads((OPEN_PROBLEMS_DIR / "lefttosolve_web/src/data/proofsData.json").read_text(encoding="utf-8"))
    _require(proofs["meta"]["totalProofs"] == 16, "lefttosolve_web: expected 16 proofs")
    _require(proofs["meta"]["totalPoints"] == 924, "lefttosolve_web: expected 924 benchmark points")


CANONICAL_HUB_URL = "https://denalex-computational-science.pages.dev/"
CANONICAL_SITE_URLS = (
    CANONICAL_HUB_URL,
    "https://denalex-efficient-learning.pages.dev",
    "https://thermoab.dev",
    "https://thermorna.com",
    "https://thermoidp.com",
    "https://openadmet-physics.pages.dev",
    "https://bbb-kpuu.pages.dev",
    "https://huntington-kinetics.pages.dev",
    "https://qldpc-codes.pages.dev",
    "https://solid-electrolytes.pages.dev",
    "https://exact-decode-kernels.pages.dev",
    "https://combinatorial-certificates.pages.dev",
    "https://open-math-agents.pages.dev",
    "https://denalex-computational-science.pages.dev/#history-scripts",
)

CANONICAL_GROUP_LABELS = (
    "Overall Hub",
    "Efficient AI",
    "Proteins & RNA",
    "Drug Safety & Brain",
    "Quantum, Materials & Hardware",
    "Math & History",
)

APP_NAV_SPECS = (
    (
        "qldpc_web",
        "qldpc",
        "src/components/GlossaryAndFooter.tsx",
        "@media (max-width: 960px)",
        ("Huntington's DNA Kinetics", "https://huntington-kinetics.pages.dev"),
        ("Solid Battery Crystals", "https://solid-electrolytes.pages.dev"),
    ),
    (
        "electrolytes_web",
        "electrolytes",
        "src/components/ReferenceDrawersAndFooter.tsx",
        "@media (max-width: 960px)",
        ("Quantum Error Codes", "https://qldpc-codes.pages.dev"),
        ("GPU Serving Kernels", "https://exact-decode-kernels.pages.dev"),
    ),
    (
        "kernels_web",
        "kernels",
        "src/components/VerifyAndFooter.tsx",
        "@media (max-width: 920px)",
        ("Solid Battery Crystals", "https://solid-electrolytes.pages.dev"),
        ("DNA Storage Bounds", "https://combinatorial-certificates.pages.dev"),
    ),
    (
        "combinatorics_web",
        "combinatorics",
        "src/components/VerifyAndFooterSection.tsx",
        "@media (max-width: 980px)",
        ("GPU Serving Kernels", "https://exact-decode-kernels.pages.dev"),
        ("LeftToSolve Math Proofs", "https://open-math-agents.pages.dev"),
    ),
    (
        "lefttosolve_web",
        "lefttosolve",
        "src/components/VerifyAndFooter.tsx",
        "@media (max-width: 920px)",
        ("DNA Storage Bounds", "https://combinatorial-certificates.pages.dev"),
        ("Efficient Learning Lab", "https://denalex-efficient-learning.pages.dev"),
    ),
)


def test_unified_cross_project_navigation_across_all_five_apps() -> None:
    for app_name, project_id, footer_rel, expected_bp, prev_spec, next_spec in APP_NAV_SPECS:
        app_dir = OPEN_PROBLEMS_DIR / app_name
        switcher_path = app_dir / "src" / "components" / "ProjectSwitcher.tsx"
        app_tsx_path = app_dir / "src" / "App.tsx"
        footer_path = app_dir / footer_rel
        css_path = app_dir / "src" / "styles.css"

        _require(switcher_path.is_file(), f"{app_name}: missing ProjectSwitcher.tsx")
        switcher_src = switcher_path.read_text(encoding="utf-8")
        _require("createPortal" in switcher_src, f"{app_name}: ProjectSwitcher must render via createPortal")
        _require('aria-haspopup="menu"' in switcher_src, f"{app_name}: ProjectSwitcher missing aria-haspopup=menu")
        _require('role="menu"' in switcher_src and 'role="menuitem"' in switcher_src, f"{app_name}: ProjectSwitcher missing menu roles")
        _require("aria-current" in switcher_src, f"{app_name}: ProjectSwitcher missing aria-current highlight")
        _require("Escape" in switcher_src, f"{app_name}: ProjectSwitcher missing Escape dismiss")
        _require("FooterSuiteNav" in switcher_src, f"{app_name}: ProjectSwitcher missing FooterSuiteNav export")
        _require('target="_blank"' not in switcher_src, f"{app_name}: suite navigation links must open in same tab")

        for url in CANONICAL_SITE_URLS:
            _require(url in switcher_src, f"{app_name}: ProjectSwitcher missing canonical URL {url}")
        for label in CANONICAL_GROUP_LABELS:
            _require(label in switcher_src, f"{app_name}: ProjectSwitcher missing group label {label!r}")

        app_src = app_tsx_path.read_text(encoding="utf-8")
        _require("← All Research" in app_src, f"{app_name}: App.tsx missing desktop '← All Research' hub link")
        _require("← Hub" in app_src, f"{app_name}: App.tsx missing mobile '← Hub' link")
        _require(
            f'<ProjectSwitcher currentId="{project_id}" />' in app_src,
            f"{app_name}: App.tsx missing desktop ProjectSwitcher for {project_id}",
        )
        _require(
            f'<ProjectSwitcher currentId="{project_id}" compact />' in app_src,
            f"{app_name}: App.tsx missing compact mobile ProjectSwitcher for {project_id}",
        )

        footer_src = footer_path.read_text(encoding="utf-8")
        _require(
            f'<FooterSuiteNav currentId="{project_id}" />' in footer_src,
            f"{app_name}: {footer_rel} missing FooterSuiteNav for {project_id}",
        )

        css_src = css_path.read_text(encoding="utf-8")
        _require(expected_bp in css_src, f"{app_name}: styles.css missing raised header breakpoint {expected_bp}")
        _require(".project-switcher-menu" in css_src, f"{app_name}: styles.css missing .project-switcher-menu")
        _require(".footer-suite-nav" in css_src, f"{app_name}: styles.css missing .footer-suite-nav")

        dist_assets = app_dir / "dist" / "assets"
        js_bundle = "\n".join(p.read_text(encoding="utf-8") for p in sorted(dist_assets.glob("*.js")))
        css_bundle = "\n".join(p.read_text(encoding="utf-8") for p in sorted(dist_assets.glob("*.css")))

        _require("← All Research" in js_bundle, f"{app_name}: built JS missing '← All Research'")
        _require("← Hub" in js_bundle, f"{app_name}: built JS missing '← Hub'")
        _require("All Research Hub" in js_bundle, f"{app_name}: built JS missing 'All Research Hub'")
        _require("project-switcher-btn" in js_bundle, f"{app_name}: built JS missing project-switcher-btn")
        _require("footer-suite-nav" in js_bundle, f"{app_name}: built JS missing footer-suite-nav")
        _require(".project-switcher-menu" in css_bundle, f"{app_name}: built CSS missing .project-switcher-menu")
        _require(".footer-suite-nav" in css_bundle, f"{app_name}: built CSS missing .footer-suite-nav")

        for url in CANONICAL_SITE_URLS:
            _require(url in js_bundle, f"{app_name}: built JS missing canonical site URL {url}")

        prev_title, prev_url = prev_spec
        next_title, next_url = next_spec
        _require(prev_title in js_bundle and prev_url in js_bundle, f"{app_name}: built JS missing prev link {prev_title}")
        _require(next_title in js_bundle and next_url in js_bundle, f"{app_name}: built JS missing next link {next_title}")


_PDF_SIZE_BADGE_RE = re.compile(
    r"\b(?:PDF|Paper)\s*(?:·|\||\(|\s)\s*\d+(?:\.\d+)?\s*(?:KB|MB|KiB|MiB|pp\.?|pages?)\b",
    re.IGNORECASE,
)
_NUMBERED_PREFIX_RE = re.compile(
    r">\s*(?:0[1-9]\s+[A-Z]|[1-9]\.\s+[A-Z])",
)
_FORBIDDEN_KPI_CLASSES = (
    'className="stat-strip"',
    'className="kpi-strip"',
    'className="stat-row-4"',
    'className="scorecard-plate',
    'className="frontier-summary-grid"',
    'className="kpi-grid"',
)

_REQUIRED_VISUALIZER_MARKERS: dict[str, tuple[str, ...]] = {
    "qldpc_web": ("ParetoWorkbench", "TannerInspector", "renderParetoSvg", "renderTannerGraphSvg"),
    "electrolytes_web": ("AtlasScatterPlot", "CrystalPercolationInspector", "OodBenchmarkSection"),
    "kernels_web": ("BandwidthChart", "LogRooflineChart", "FusionTrafficSection", "ParityMatrixSection"),
    "combinatorics_web": ("CollisionLabSection", "DnaFrontierSection", "CertificateLedgerSection", "venn-svg"),
    "lefttosolve_web": ("ProofWorkbench", "DomainBreakdownSection", "breakdown-svg", "size-svg"),
}


def test_clean_ui_no_kpi_grids_no_pdf_sizes_no_numbered_tabs_and_captions_off() -> None:
    for app_name in APPS:
        app_dir = OPEN_PROBLEMS_DIR / app_name
        combined_src = ""
        for src_path in _iter_ts_source_files(app_dir):
            src_text = src_path.read_text(encoding="utf-8")
            combined_src += "\n" + src_text
            rel = src_path.relative_to(app_dir)

            _require(
                _PDF_SIZE_BADGE_RE.search(src_text) is None,
                f"{app_name}/{rel}: found PDF/Paper file-size or page-count badge",
            )
            _require(
                _NUMBERED_PREFIX_RE.search(src_text) is None,
                f"{app_name}/{rel}: found numbered item prefix in JSX",
            )
            for forbidden_cls in _FORBIDDEN_KPI_CLASSES:
                _require(
                    forbidden_cls not in src_text,
                    f"{app_name}/{rel}: marketing KPI scoreboard container {forbidden_cls!r} must be removed",
                )

        # VideoExplainer must disable captions by default via programmatic webvttCaptions.ts and omit crossOrigin
        ve_src = (app_dir / "src" / "components" / "VideoExplainer.tsx").read_text(encoding="utf-8")
        wc_path = app_dir / "src" / "components" / "webvttCaptions.ts"
        _require(wc_path.is_file(), f"{app_name}: missing src/components/webvttCaptions.ts")
        wc_src = wc_path.read_text(encoding="utf-8")
        _require(
            "<track" not in ve_src,
            f"{app_name}/VideoExplainer.tsx: must contain 0 <track> tags (use programmatic webvttCaptions.ts)",
        )
        _require(
            "prepareSafeWebVttCaptions" in ve_src
            and "addTextTrack" in wc_src
            and "mode = 'disabled'" in wc_src,
            f"{app_name}: must attach captions programmatically with mode = 'disabled' in webvttCaptions.ts",
        )
        _require(
            "playsInline" in ve_src and ("webkit-playsinline" in ve_src or "webkit-playsinline" in wc_src),
            f"{app_name}/VideoExplainer.tsx: must enforce playsInline and webkit-playsinline",
        )

        # All genuine interactive visualizers remain wired
        for marker in _REQUIRED_VISUALIZER_MARKERS[app_name]:
            _require(
                marker in combined_src,
                f"{app_name}: expected interactive visualizer marker {marker!r} missing",
            )

        # Built JS bundle must also carry zero PDF size badges and zero removed KPI strips
        dist_assets = app_dir / "dist" / "assets"
        js_bundle = "\n".join(p.read_text(encoding="utf-8") for p in sorted(dist_assets.glob("*.js")))
        _require(
            _PDF_SIZE_BADGE_RE.search(js_bundle) is None,
            f"{app_name}: built JS contains PDF/Paper size metadata",
        )
        for cls_name in ("stat-strip", "kpi-strip", "stat-row-4", "scorecard-plate", "frontier-summary-grid", "kpi-grid"):
            _require(
                f'"{cls_name}"' not in js_bundle,
                f"{app_name}: built JS still references removed KPI class {cls_name!r}",
            )


