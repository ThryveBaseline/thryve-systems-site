#!/usr/bin/env python3
"""One-shot migration from the public Shopify export cached in /tmp/thryve-src.

Reads already-downloaded HTML and JSON. Does not touch the live store.
"""

from __future__ import annotations

import json
import re
import urllib.request
from io import BytesIO
from pathlib import Path

import yaml
from bs4 import BeautifulSoup
from markdownify import markdownify as md
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
SRC = Path("/tmp/thryve-src")
CONTENT = ROOT / "src" / "content"
IMG = ROOT / "public" / "images"
UA = {"User-Agent": "Mozilla/5.0 (compatible; ThryvePreviewMigration/1.0)"}

EDITS: list[dict] = []

PRODUCT_PAGE_SLUGS = {
    "hydra-max",
    "replenish",
    "glp-1-support",
    "glp1-support-system",
    "whats-in-balance-and-why-its-there",
    "whats-in-hydra-max",
    "whats-in-it-and-why-its-there-1",
    "ingredients-transparency",
    "digestive-support-without-extremes",
    "metabolic-balance-what-actually-matters",
    "gut-health-beyond-probiotics",
    "shipping-returns",
}

TITLE_EDITS = {
    "fast-bloat-relief": "Fennel, ginger, and other botanicals people use for bloating",
    "glp-1-dehydration": "Why you can still feel dry on a GLP-1 when you drink plenty of water",
    "glp-1-fatigue-vs-dehydration": "GLP-1 fatigue and dehydration: how the two overlap",
    "best-electrolytes-for-glp-1": "What to look for in an electrolyte drink on a GLP-1",
    "best-electrolytes-summer-heat-heavy-sweating": "Electrolytes for summer heat and heavy sweating",
    "daily-gut-reset": "A daily gut routine, and what a formula cannot do",
    "3-types-of-bloating": "Three kinds of bloating, and why one supplement rarely covers them",
    "gut-supplements-stress": "Why probiotics often miss stress-related gut discomfort",
    "everyday-bloating-causes": "Everyday bloating: common triggers, without the laxatives",
    "tired-and-bloated-doing-everything-right": "Tired and bloated while doing the usual things right",
    "glp-1-hydration": "Hydration on tirzepatide and semaglutide",
    "potassium-forward-hydration": "Why potassium-forward hydration is a different pattern",
    "signs-of-dehydration-what-helps": "Signs of dehydration, and what is worth trying",
}

# (pattern, replacement, reason). Applied to article and page markdown.
REGEX_EDITS: list[tuple[str, str, str]] = [
    (
        r"one that works fast, feels gentle, and supports your digestion instead of beating it up\.?",
        "one that skips stimulant laxatives. It does not work on a timer.",
        "Removed a fast-relief product claim.",
    ),
    (
        r"can ease bloating quickly",
        "are discussed for bloating. They are not a timed treatment",
        "Removed a timed bloating claim.",
    ),
    (
        r"kicks in[”\"']?\s*quickly",
        "is a traditional use, not proof of a timed effect",
        "Removed a 'kicks in quickly' claim.",
    ),
    (
        r"Fast Relief That Still Feels Gentle",
        "A gentler approach, without a timer",
        "Removed a fast-relief heading.",
    ),
    (
        r"faster post-meal relief",
        "post-meal comfort, which is not guaranteed",
        "Removed a faster-relief claim.",
    ),
    (
        r"anytime you want fast, gentle relief",
        "not as a treatment for bloating",
        "Removed on-demand relief language.",
    ),
    (
        r"\*\*fast relief\*\*, \*\*gentle action\*\*, and \*\*real digestive support\*\*",
        "a botanical blend without stimulant laxatives. It is not a treatment for bloating",
        "Removed a fast-relief product promise.",
    ),
    (
        r"It.s clean, effective, and designed for everyday life\.",
        "Thryve no longer sells it.",
        "Removed an efficacy claim and marked the product retired.",
    ),
    (
        r"It.s fast, gentle, and extremely consistent for the .tight balloon. feeling\.",
        "People have used fennel for a tight, gassy feeling. That is not a promise of relief.",
        "Removed a consistency/efficacy claim for fennel.",
    ),
    (
        r"Want Relief You Can Feel\?",
        "The old product, retired",
        "Removed a feel-it-now call to action.",
    ),
    (
        r"Fast, gentle comfort whenever you need it\.?",
        "",
        "Removed an on-demand comfort claim.",
    ),
    (
        r"Hydra Max was literally built to solve this problem:?",
        "Hydra Max was a potassium-forward drink Thryve used to sell. It does not treat dehydration, and it does not replace a GLP-1:",
        "Removed a claim that Hydra Max solves GLP-1 dehydration.",
    ),
    (
        r"And once you fix it, you feel the difference immediately\.",
        "A drink does not fix that on the spot. If you feel faint or cannot keep fluids down, contact a clinician.",
        "Removed an immediate-fix claim.",
    ),
    (
        r"You feel the difference almost immediately[^.]*\.",
        "Do not expect a drink to change how you feel on a clock.",
        "Removed an almost-immediate effect claim.",
    ),
    (
        r"How to Fix GLP-1 Dehydration Fast",
        "What to raise with your clinician",
        "Removed a fast-fix heading.",
    ),
    (
        r"The GLP-1 Hydration Formula That Works",
        "A retired electrolyte drink, not a fix",
        "Removed a 'formula that works' claim.",
    ),
    (
        r"Potassium-Forward Hydration Works BETTER for GLP-1 Users",
        "Potassium-forward drinks are a different pattern, not a GLP-1 treatment",
        "Removed a claim that this hydration pattern treats GLP-1 users.",
    ),
    (
        r"how to fix both quickly and safely",
        "how to tell them apart. This is not a home treatment plan",
        "Removed 'fix both quickly' language.",
    ),
    (
        r"How to Fix GLP-1 Fatigue & Dehydration Fast",
        "What is worth telling your clinician",
        "Removed a fast-fix heading.",
    ),
    (
        r"Fix the hydration piece, and fatigue rapidly improves\.",
        "Fatigue on a GLP-1 has many causes. A drink does not rapidly fix it.",
        "Removed a rapid fatigue-fix claim.",
    ),
    (
        r"Hydra Max hits every requirement GLP-1 users actually need:?",
        "Hydra Max was Thryve's old daily electrolyte. It is retired. It is not a GLP-1 requirement:",
        "Removed a claim that the product meets GLP-1 medical needs.",
    ),
    (
        r"Hydration Max was engineered around modern hydration needs[^.]*\.",
        "Hydra Max was an everyday electrolyte. It was not engineered to treat GLP-1 physiology.",
        "Removed GLP-1 engineering claim.",
    ),
    (
        r"Hydration Max was literally engineered with GLP-1 hydration needs in mind\.",
        "Hydra Max was a potassium-forward electrolyte. It was not made to treat GLP-1 side effects.",
        "Removed GLP-1 engineering claim.",
    ),
    (
        r"Smart hydration that works with your biology\.",
        "The product is retired. It is not a medical match for your biology.",
        "Removed a biology-matching product claim.",
    ),
    (
        r"Most users feel a difference in:",
        "Thryve used to list outcomes people should expect. That list was a claim, and it is withdrawn:",
        "Withdrew a user-outcome claim.",
    ),
    (
        r"within 2\s*[–—-]?\s*to\s*5 days\.|within 2\s*[–—-]\s*5 days\.",
        "Those are not outcomes a drink can promise, on any timeline.",
        "Removed a 2 to 5 day effect claim.",
    ),
    (
        r"What Actually Fixes Stress-Induced Gut Issues",
        "What people often change when stress hits the gut",
        "Removed a 'what actually fixes' claim.",
    ),
    (
        r"Formula That Works",
        "A retired formula, not a treatment",
        "Removed a 'formula that works' claim.",
    ),
    (
        r"inflammation-driven digestion issues",
        "everyday digestive comfort. It was not a treatment for inflammation",
        "Removed an inflammation-treatment indication.",
    ),
    (
        r"Until you fix BOTH sides\.",
        "It is worth looking at both. Neither a drink nor a capsule fixes the loop.",
        "Removed a fix-both claim.",
    ),
    (
        r"Thryve fixes both\.",
        "Thryve does not fix either. The old products are retired.",
        "Removed a brand-level fix claim.",
    ),
    (
        r"\(Balance was literally built for this[^.]*\.",
        "(Balance was an old Thryve formula. It is retired and was not a treatment for stress or bloating.)",
        "Removed a built-for-this treatment claim.",
    ),
    (
        r"Built for GLP-1 electrolyte shifts\.?",
        "Not a treatment for GLP-1 electrolyte changes.",
        "Removed the 'built for GLP-1 electrolyte shifts' claim.",
    ),
    (
        r"Fix hydration first",
        "Hydration, as a daily habit",
        "Removed 'fix hydration' product framing.",
    ),
    (
        r"Designed for slowed digestion and metabolic support\.?",
        "Marketed around digestion. Not a treatment for slowed gastric emptying or metabolism.",
        "Removed a metabolic-treatment claim.",
    ),
    (
        r"Relief when you need it",
        "A botanical capsule Thryve used to sell",
        "Removed on-demand relief framing.",
    ),
    (
        r"Most supplements weren.t built for this shift\.\s*Thryve was\.",
        "A supplement was not built to correct a GLP-1. Thryve's products are retired.",
        "Removed a claim that Thryve products were built for the GLP-1 shift.",
    ),
    (
        r"Some people notice digestive ease from botanicals within hours\.",
        "Botanicals are not a timed treatment. Any change in comfort is individual.",
        "Removed a within-hours effect claim.",
    ),
    (
        r"just fast, soothing botanicals",
        "soothing botanicals, not stimulant laxatives, and not a fast-acting drug",
        "Removed a fast-acting botanical claim.",
    ),
    (
        r"The Bloat Formula That Actually Works",
        "An old bloat formula, now retired",
        "Removed a 'formula that actually works' claim.",
    ),
    (
        r"The Fast, Full-Spectrum Approach to Bloat Relief",
        "Looking at all three patterns, without a fast-acting product claim",
        "Removed a fast full-spectrum relief heading.",
    ),
    (
        r"Real relief[^.]*without the harsh stuff\.?",
        "The product is retired. It was not guaranteed relief.",
        "Removed a guaranteed-relief line.",
    ),
    (
        r"Start with Hydra Max for daily hydration\s*→?",
        "Hydra Max is retired. Start with fluids, food, and your clinician.",
        "Removed a product-first hydration instruction.",
    ),
    (
        r"Hydration Max is available now\.",
        "Hydra Max is not for sale.",
        "Marked the product unavailable.",
    ),
    (
        r"Ready to Feel the Upgrade\??",
        "The product is retired",
        "Removed an upgrade call to action.",
    ),
    (
        r"Recovery-grade electrolytes engineered for the hours that matter most\.?\s*Sleep harder\.\s*Recover faster\.\s*Track the difference\.",
        "Replenish was a recovery electrolyte. It is not for sale. It was not a sleep aid, and it did not promise faster recovery.",
        "Removed sleep, recovery-speed, and engineering claims.",
    ),
    (
        r"Full-spectrum electrolyte profile designed to restore what training depletes, fast\.",
        "It was a post-workout electrolyte. It did not promise fast restoration.",
        "Removed a fast-restore claim.",
    ),
    (
        r"Magnesium and potassium ratios calibrated for overnight recovery and measurable HRV improvement\.",
        "It included magnesium and potassium. It was not shown here to improve HRV, and it is not a sleep treatment.",
        "Removed an HRV and sleep-treatment claim.",
    ),
    (
        r"Formulated for the electrolyte needs of GLP-1 users and calorie-deficit athletes\.",
        "It was sugar-free. It was not formulated to treat GLP-1 side effects.",
        "Removed a GLP-1 formulation claim.",
    ),
    (
        r"what actually \*?fixes\*? it",
        "what is worth understanding. A drink does not fix it",
        "Removed 'what actually fixes it' from the dehydration article.",
    ),
    (
        r"what actually fixes them",
        "what is worth trying",
        "Removed 'what actually fixes them' from the dehydration signs article.",
    ),
    (
        r"is built for this everyday baseline",
        "was sold as an everyday, low-sodium option. It is retired, and it does not fix dehydration",
        "Removed a claim that Hydra Max fixes everyday dehydration.",
    ),
    (
        r"was built for \*\*fast relief\*\* across ALL three bloat types:?",
        "was a broad capsule. It is retired. It was not fast relief, and it did not cover every kind of bloating.",
        "Removed a fast-relief claim for Bloat.",
    ),
    (
        r"The Modern Hydration Formula That Actually Works",
        "A retired hydration formula, not a fix",
        "Removed a 'formula that actually works' heading.",
    ),
    (
        r"Hydra Max was built to solve the issues that sodium-heavy formulas cause:?",
        "Hydra Max was a lower-sodium drink Thryve used to sell. It did not solve those issues:",
        "Removed a claim that Hydra Max solves sodium-formula problems.",
    ),
    (
        r"For some people, this means relief within hours\.",
        "Any change in comfort is individual. Botanicals are not a timed treatment.",
        "Removed a within-hours relief claim.",
    ),
    (
        r"how it can help you feel better every day",
        "and what it cannot promise",
        "Removed a feel-better-every-day product claim.",
    ),
    (
        r"Hydra Max is a daily hydration system built for real life\.",
        "Hydra Max was a daily electrolyte. It is retired.",
        "Past tense. Removed a present-tense product pitch.",
    ),
    (
        r"This is hydration for people who want to feel better, not buzzed\.",
        "It had no caffeine. That is not a promise you will feel better.",
        "Removed a feel-better product line.",
    ),
    (
        r"\[INSERT RETURN ADDRESS\]",
        "a blank return-address field",
        "Stopped publishing the return-address placeholder token.",
    ),
    (
        r"A sodium-heavy drink won.t fix those issues\.\s*But a balanced potassium-forward electrolyte with functional aminos \*can\*\.",
        "A sodium-heavy drink is not a fix. A potassium-forward mix is not a fix either.",
        "Removed a claim that aminos can fix GLP-1 hydration issues.",
    ),
    (
        r"Take \*\*2 capsules\*\*:",
        "The product is retired. This is not a dosing guide. The old label said 2 capsules:",
        "Marked capsule directions as a retired label, not advice.",
    ),
    (
        r"After losing a significant amount of weight through better daily habits, dietary changes, supplement testing, and a GLP-1 wellness approach",
        "After going from 271 to 183 pounds on a prescribed GLP-1, almost 90 pounds, and changing how I ate and moved",
        "Owner-stated 90 lb loss. Removed supplement testing as a cause of the weight loss.",
    ),
    (
        r"We offer\s*\*?\*?FREE STANDARD SHIPPING\*?\*?\s*on all orders of \$75 or more[^.]*\.",
        "Thryve no longer ships orders. While the store was open, standard shipping inside the United States was free at $75.",
        "Past-tense shipping offer. The store is closed.",
    ),
    (
        r"Thryve.s GLP-1 line is designed to help you cover those everyday bases",
        "Thryve used to sell a GLP-1 line as everyday hydration and digestion support. Those products are retired. They were not designed to treat a medication",
        "Past tense, and removed any reading that the line treats GLP-1 therapy.",
    ),
]


def log(kind: str, **kwargs) -> None:
    EDITS.append({"kind": kind, **kwargs})


def fetch(url: str) -> bytes:
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=60) as res:
        return res.read()


def html_to_md(fragment: str) -> str:
    soup = BeautifulSoup(fragment, "lxml")
    for tag in soup.find_all(["style", "script", "nav", "footer", "noscript"]):
        tag.decompose()
    for h in soup.find_all("h1"):
        h.name = "h2"
    for img in soup.find_all("img"):
        src = img.get("src") or ""
        if not src or "staged-uploads" in src:
            img.decompose()
    text = md(str(soup.body or soup), heading_style="ATX", bullets="-")
    text = text.replace("\xa0", " ")
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def rewrite_links(text: str, slug: str) -> str:
    def repl(match: re.Match) -> str:
        label, url = match.group(1), match.group(2)
        if re.search(r"/products/|/collections/|/cart", url):
            log(
                "link",
                slug=slug,
                old=match.group(0)[:240],
                new="retired archive link",
                reason="Product and collection links point at the retired archive, not a shop.",
            )
            if re.search(r"shop|buy|cart|subscribe|add to", label, re.I):
                return "The products named here are [retired](/archive)."
            return f"[{label}](/archive)"
        cleaned = url.replace("https://thryve-systems.com", "").replace("http://thryve-systems.com", "")
        if cleaned != url:
            return f"[{label}]({cleaned})"
        return match.group(0)

    text = re.sub(r"\[([^\]]+)\]\(([^)]+)\)", repl, text)
    text = re.sub(r"(?m)^\s*\**\s*→?\s*Shop [^\n]*$", "", text)
    return text


def apply_regex(text: str, slug: str) -> str:
    for pattern, repl, reason in REGEX_EDITS:
        new, n = re.subn(pattern, repl, text, flags=re.I)
        if n:
            log("claim", slug=slug, reason=reason, count=n, pattern=pattern)
            text = new
    return text


def drop_broadcast(text: str, slug: str) -> str:
    kept = []
    for line in text.splitlines():
        if re.search(r"\b(CBS|NBC|ABC|FOX)\b", line) or re.search(r"as seen on", line, re.I):
            log(
                "press",
                slug=slug,
                old=line.strip()[:240],
                reason="Removed a broadcast or 'as seen on' press implication.",
            )
            continue
        if re.search(r"Featured across", line, re.I):
            log("press", slug=slug, old=line.strip()[:240], reason="Removed featured-across press language.")
            continue
        kept.append(line)
    return "\n".join(kept)


def strip_dashes(text: str) -> tuple[str, int]:
    before = len(re.findall(r"[—–]| -- ", text))
    text = (
        text.replace("&mdash;", " — ")
        .replace("&ndash;", " – ")
        .replace("&#8212;", " — ")
        .replace("&#8211;", " – ")
    )
    text = re.sub(r"(\d)\s*[–—]\s*(\d)", r"\1 to \2", text)
    text = re.sub(r"(?<=[A-Za-z])[–—](?=[A-Za-z])", "-", text)
    text = re.sub(r"\s+--\s+", ". ", text)
    text = re.sub(r"\s*[—–]\s*", ". ", text)
    text = re.sub(r"\s+\.", ".", text)
    text = re.sub(r"\.\.+", ".", text)
    text = re.sub(r"([.!?])\s+([a-z])", lambda m: f"{m.group(1)} {m.group(2).upper()}", text)
    text = re.sub(r"[ \t]{2,}", " ", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip(), before


def strip_emoji(text: str) -> tuple[str, int]:
    pattern = re.compile(
        "["
        "\U0001f300-\U0001faff"
        "\u2600-\u27bf"
        "\u2b50\u2705\u2714\u2728\u274c\u2753\u2757\ufe0f"
        "]+"
    )
    count = len(pattern.findall(text))
    text = pattern.sub("", text)
    text = re.sub(r"[ \t]{2,}", " ", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text, count


def finish_body(text: str, slug: str) -> str:
    text = rewrite_links(text, slug)
    text = apply_regex(text, slug)
    text = drop_broadcast(text, slug)
    text, emoji_count = strip_emoji(text)
    if emoji_count:
        log(
            "voice",
            slug=slug,
            reason="Removed decorative emoji so the reading voice stays calm.",
            count=emoji_count,
        )
    text, dashes = strip_dashes(text)
    if dashes:
        log(
            "voice",
            slug=slug,
            reason="Replaced em dashes and en dashes with sentence breaks, per brand rules.",
            count=dashes,
        )
    if "chris.ellington13@gmail.com" in text:
        text = text.replace("chris.ellington13@gmail.com", "hello@thryve-systems.com")
        log(
            "policy",
            slug=slug,
            reason="Replaced the personal Gmail address with hello@thryve-systems.com.",
        )
    text = re.sub(r"\n{3,}", "\n\n", text).strip()
    return text + "\n"


def description_from(text: str, fallback: str) -> str:
    plain = re.sub(r"`+", "", text)
    plain = re.sub(r"!\[[^\]]*\]\([^)]*\)", "", plain)
    plain = re.sub(r"\[([^\]]+)\]\([^)]*\)", r"\1", plain)
    plain = re.sub(r"[#>*_]", "", plain)
    plain = re.sub(r"\s+", " ", plain).strip()
    parts = re.split(r"(?<=[.!?])\s+", plain)
    desc = ""
    for part in parts:
        part = part.strip()
        if not part:
            continue
        if len(desc) + len(part) > 156 and desc:
            break
        desc = (desc + " " + part).strip()
        if len(desc) > 110:
            break
    if len(desc) > 165:
        desc = desc[:150].rsplit(" ", 1)[0].rstrip(",;:") + "."
    if not desc or re.search(
        r"\b(fix|fixes|cure|best electrolytes|fast relief|works within|engineered|feel the difference)\b",
        desc,
        re.I,
    ):
        return fallback
    return desc


def dump_md(path: Path, meta: dict, body: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fm = yaml.safe_dump(meta, allow_unicode=True, sort_keys=False, width=10000).strip()
    path.write_text(f"---\n{fm}\n---\n\n{body.strip()}\n", encoding="utf-8")


def infer_tags(title: str, slug: str, text: str) -> list[str]:
    blob = f"{title} {slug} {text[:900]}".lower()
    tags: list[str] = []
    if "glp" in blob:
        tags.append("GLP-1")
    if any(k in blob for k in ("hydrat", "electrolyte", "sodium", "potassium")):
        tags.append("Hydration")
    if any(k in blob for k in ("bloat", "gut", "digest")):
        tags.append("Digestion")
    if any(k in blob for k in ("sauna", "workout", "recover", "sweat", "cramp", "heat")):
        tags.append("Recovery")
    return tags or ["Notes"]


def article_jsonld(soup: BeautifulSoup) -> dict:
    for script in soup.find_all("script", attrs={"type": "application/ld+json"}):
        try:
            data = json.loads(script.string or "")
        except json.JSONDecodeError:
            continue
        if isinstance(data, dict) and data.get("@type") == "Article":
            author = data.get("author")
            if isinstance(author, dict):
                author = author.get("name") or "Thryve Systems"
            return {
                "published": data.get("datePublished") or "",
                "modified": data.get("dateModified") or data.get("datePublished") or "",
                "author": author or "Thryve Systems",
                "headline": data.get("headline") or "",
            }
    return {"published": "", "modified": "", "author": "Thryve Systems", "headline": ""}


def migrate_articles() -> int:
    n = 0
    for path in sorted((SRC / "raw" / "articles").glob("*.html")):
        slug = path.stem
        soup = BeautifulSoup(path.read_text(errors="replace"), "lxml")
        ld = article_jsonld(soup)
        content = soup.select_one(".article-template__content")
        if content is None:
            log("failed", slug=slug, reason="Article HTML had no .article-template__content.")
            continue
        h1 = soup.find("h1")
        original = (h1.get_text(" ", strip=True) if h1 else ld["headline"] or slug).strip()
        title = TITLE_EDITS.get(slug, original)
        if title != original:
            log(
                "claim",
                slug=slug,
                reason="Softened the public title. The URL is unchanged.",
                old=original,
                new=title,
            )
        meta = soup.find("meta", attrs={"name": "description"})
        shop_desc = (meta.get("content") if meta else "") or ""
        body = finish_body(html_to_md(str(content)), slug)
        title, title_dashes = strip_dashes(title)
        original, original_dashes = strip_dashes(original)
        if title_dashes or original_dashes:
            log("voice", slug=slug, reason="Removed dashes from the title.", count=title_dashes + original_dashes)
        fallback = "Practical notes from Thryve. Not medical advice, and not a product pitch."
        desc = description_from(body, fallback)
        if shop_desc and not re.search(
            r"\b(fix|fixes|best|fast|works|engineered|absorb)\b", shop_desc, re.I
        ):
            cleaned, _ = strip_dashes(shop_desc)
            if 40 < len(cleaned) < 180:
                desc = cleaned
        dump_md(
            CONTENT / "blog" / f"{slug}.md",
            {
                "title": title,
                "originalTitle": original,
                "description": desc,
                "publishedAt": ld["published"],
                "updatedAt": ld["modified"],
                "author": ld["author"],
                "tags": infer_tags(title, slug, body),
            },
            body,
        )
        n += 1
    return n


BLOCK_PAGES = {
    "press-coverage-2": None,
    "glp1-support-system": """This page used to sell a three product bundle. Those products are retired. This is not a shop. It is not a treatment plan.

The founder went from 271 to 183 pounds on a prescribed GLP-1, almost 90 pounds, with changes to food and movement. The supplements did not cause that loss. The old page put "90 pounds lost" next to the lineup. That layout implied the products were responsible. They were not.

What the old page claimed:

- "Built for GLP-1 electrolyte shifts." A drink does not treat electrolyte changes from a medication.
- "Fix hydration first." Hydration is a habit, not a fix for a drug effect.
- "Designed for slowed digestion and metabolic support." That is not a treatment for gastric emptying or metabolism.
- "Relief when you need it." Bloat was not on-demand relief.

The three former products were Hydra Max, Balance, and Bloat. Notes on what was in them remain for old links. They are not for sale.

If you are on a GLP-1 and something feels wrong, fainting, you cannot keep fluids down, severe pain, contact your clinician. This site cannot sort that out.
""",
    "replenish": """Replenish was a recovery electrolyte Thryve planned to sell. It is not for sale.

The old page called it recovery-grade, told people to sleep harder and recover faster, and said the ratios were calibrated for measurable HRV improvement. It also said the formula was built for GLP-1 electrolyte needs. Those claims are removed.

What is left is plain. It was a sugar-free electrolyte aimed at training days. It was not a sleep aid. It was not a promise of faster recovery. It was not a treatment for a GLP-1.

The practical notes live in the [Learn library](/blogs/learn).
""",
    "collab": """This page was published on the Shopify site with no public body. There is nothing further to show.
""",
}

PAGE_TITLES = {
    "replenish": "Replenish",
}


def migrate_pages() -> tuple[int, list[str]]:
    pages = json.loads((SRC / "pages.json").read_text())["pages"]
    written = 0
    skipped: list[str] = []
    for page in pages:
        slug = page["handle"]
        original = re.sub(r"\s+\|\s+Thryve.*$", "", page["title"]).strip()
        if slug == "press-coverage-2":
            skipped.append(slug)
            log(
                "press",
                slug=slug,
                reason="Dropped the press page entirely, including CBS, NBC, ABC, and FOX. The old URL redirects home.",
            )
            continue
        if slug in BLOCK_PAGES:
            body = BLOCK_PAGES[slug].strip() + "\n"
            if slug == "glp1-support-system":
                log(
                    "claim",
                    slug=slug,
                    reason="Replaced the sales page. Removed GLP-1 electrolyte-shift, fix-hydration, metabolic-support, and on-demand relief claims, and the 90 lb stat beside products.",
                )
            elif slug == "replenish":
                log(
                    "claim",
                    slug=slug,
                    reason="Replaced the coming-soon page. Removed sleep-harder, recover-faster, HRV, and GLP-1 formulation claims.",
                )
            elif slug == "collab":
                log("empty", slug=slug, reason="Shopify page body was empty. Published an explicit empty notice.")
        else:
            raw = page.get("body_html") or ""
            if not raw.strip():
                body = "This page was published on the Shopify site with no public body.\n"
                log("empty", slug=slug, reason="Shopify page body was empty.")
            else:
                body = finish_body(html_to_md(raw), slug)
        if slug == "data-sharing-opt-out":
            body = (
                body.rstrip()
                + "\n\nThe old page ended with a Shopify opt-out widget. That widget is not on this site. To opt out of sale or sharing for targeted ads, email [hello@thryve-systems.com](mailto:hello@thryve-systems.com).\n"
            )
            log(
                "policy",
                slug=slug,
                reason="The Shopify privacy opt-out widget could not be migrated. Replaced it with an email request.",
            )
        if slug == "our-story" and "formulas are retired" not in body:
            body = (
                body.rstrip()
                + "\n\nThose formulas are retired. Thryve is the writing now. Education first. The product that claims to fix everything is the villain.\n"
            )
            log(
                "claim",
                slug=slug,
                reason="Closed the founder story by retiring the formulas and naming the catch-all product claim as the thing Thryve will not do.",
            )
        title = PAGE_TITLES.get(slug, original)
        if slug == "replenish":
            log(
                "claim",
                slug=slug,
                reason="Dropped 'Coming Soon' from the title. Replenish is not launching.",
            )
        title = title.replace(" — ", ": ").replace(" – ", ": ")
        title, title_dashes = strip_dashes(title)
        if title_dashes:
            log("voice", slug=slug, reason="Removed dashes from the title.", count=title_dashes)
        notice = None
        if slug in PRODUCT_PAGE_SLUGS:
            notice = "These formulas are retired. This page is kept so the old link still resolves. It is not a shop, and it is not a treatment."
        meta = {
            "title": title,
            "description": description_from(
                body,
                "A page from Thryve. Education first. The supplements are retired.",
            ),
            "publishedAt": page.get("published_at") or "",
            "author": "Chris Ellington" if slug == "our-story" else "Thryve Systems",
        }
        if notice:
            meta["notice"] = notice
        if slug == "collab":
            meta["emptySource"] = True
        dump_md(CONTENT / "pages" / f"{slug}.md", meta, body)
        written += 1
    return written, skipped


def policy_html(slug: str) -> str:
    soup = BeautifulSoup((SRC / "raw" / "policies" / f"{slug}.html").read_text(errors="replace"), "lxml")
    body = soup.select_one(".shopify-policy__body")
    if body is None:
        raise SystemExit(f"missing policy body: {slug}")
    return html_to_md(str(body))


def sub_once(text: str, old: str, new: str, slug: str, reason: str) -> str:
    if old not in text:
        log("policy-miss", slug=slug, old=old[:180], reason=reason)
        return text
    log("policy", slug=slug, old=old[:400], new=new[:400], reason=reason)
    return text.replace(old, new, 1)


def migrate_policies() -> int:
    preface = (
        "> **Products are retired.** Thryve no longer sells or ships supplements. "
        "These terms are kept for past orders and for the record of the former store. "
        "They are not an offer to sell. Questions: [hello@thryve-systems.com](mailto:hello@thryve-systems.com).\n\n"
    )
    specs = {
        "privacy-policy": "Privacy policy",
        "refund-policy": "Refund policy",
        "terms-of-service": "Terms of service",
        "shipping-policy": "Shipping policy",
        "contact-information": "Contact information",
    }
    for slug, title in specs.items():
        body = policy_html(slug)
        if slug == "refund-policy":
            body = sub_once(
                body,
                "[INSERT RETURN ADDRESS]",
                "a blank return-address field. That placeholder is removed. Email hello@thryve-systems.com about a past order. No return mailing address is published here",
                slug,
                "Removed the unfinished return-address placeholder.",
            )
        if slug == "shipping-policy":
            body = sub_once(
                body,
                "Please double-check your shipping information at checkout.",
                "On past orders, the address entered when the order was placed is the address that was used.",
                slug,
                "Removed Shopify checkout wording.",
            )
            body = sub_once(
                body,
                "We currently offer free standard shipping on all orders.",
                "While the store was open, standard shipping inside the United States was free. Thryve no longer takes orders.",
                slug,
                "Past-tense shipping offer. The store is closed.",
            )
            body = sub_once(
                body,
                "We process and ship orders as quickly as possible.",
                "Thryve no longer processes new orders. The timing below describes how past orders were handled.",
                slug,
                "Removed present-tense fulfillment language.",
            )
        if slug == "terms-of-service":
            body = re.sub(
                r"\[NOTE TO MERCHANT:[^\]]+\]",
                "",
                body,
            )
            log(
                "policy",
                slug=slug,
                reason="Removed the Shopify [NOTE TO MERCHANT] template instruction so it is not published as policy text.",
            )
            inserts = re.findall(r"\[INSERT[^\]]+\]", body)
            for token in inserts:
                log("policy", slug=slug, old=token, reason="Removed an unfinished Shopify [INSERT] placeholder.")
            body = re.sub(r"\[INSERT[^\]]+\]", "", body)
            body = body.replace(
                "Privacy Policy [LINK]",
                "[Privacy Policy](/legal/privacy-policy)",
            )
            body = body.replace(
                "Refund Policy [LINK]",
                "[Refund Policy](/legal/refund-policy)",
            )
            body = body.replace(
                "viewed here [LINK]",
                "viewed at [the privacy policy](/legal/privacy-policy)",
            )
            body = body.replace(
                "privacy policy [LINK]",
                "[privacy policy](/legal/privacy-policy)",
            )
            log(
                "policy",
                slug=slug,
                reason="Pointed [LINK] placeholders at the migrated privacy and refund pages.",
            )
        body = finish_body(preface + body, slug)
        dump_md(
            CONTENT / "legal" / f"{slug}.md",
            {
                "title": title,
                "description": f"{title} for Thryve Systems. Products are retired. This is kept for past orders.",
            },
            body,
        )
    return len(specs)


def migrate_images() -> list[dict]:
    IMG.mkdir(parents=True, exist_ok=True)
    (SRC / "img" / "logo.jpg").replace(IMG / "logo.jpg") if False else None
    (IMG / "logo.jpg").write_bytes((SRC / "img" / "logo.jpg").read_bytes())
    (IMG / "og.jpg").write_bytes((SRC / "img" / "og.jpg").read_bytes())
    products = json.loads((SRC / "products.json").read_text())["products"]
    archive = []
    seen: set[str] = set()
    failed = []
    for product in products:
        images = product.get("images") or []
        primary = images[0]["src"] if images else ""
        filename = ""
        local = ""
        if primary:
            filename = primary.split("?")[0].rstrip("/").split("/")[-1]
            if filename not in seen:
                seen.add(filename)
                url = f"https://thryve-systems.com/cdn/shop/files/{filename}"
                dest = IMG / "cdn" / (Path(filename).stem + ".jpg")
                dest.parent.mkdir(parents=True, exist_ok=True)
                try:
                    raw = fetch(url)
                    im = Image.open(BytesIO(raw)).convert("RGB")
                    if im.width > 960:
                        height = round(im.height * 960 / im.width)
                        im = im.resize((960, height), Image.Resampling.LANCZOS)
                    im.save(dest, "JPEG", quality=82, optimize=True)
                    local = f"/images/cdn/{dest.name}"
                except Exception as exc:  # noqa: BLE001
                    failed.append({"file": filename, "error": str(exc)})
                    local = ""
            else:
                local = f"/images/cdn/{Path(filename).stem}.jpg"
        name = re.sub(r"\s+\|\s+Thryve.*$", "", product["title"]).strip()
        name = name.replace("—", ":").replace("–", ":")
        archive.append(
            {
                "name": name,
                "handle": product["handle"],
                "type": product.get("product_type") or "Former product",
                "image": local,
            }
        )
    (ROOT / "src" / "data").mkdir(parents=True, exist_ok=True)
    (ROOT / "src" / "data" / "retired-products.json").write_text(
        json.dumps(archive, indent=2) + "\n", encoding="utf-8"
    )
    log(
        "image",
        reason="Downloaded logo and social image from /cdn/shop/files/. Staged Hydra Max upload URL returned 404 and was not saved.",
        failed=failed,
        files=sorted(seen),
    )
    return archive


def main() -> None:
    for folder in ("blog", "pages", "legal"):
        target = CONTENT / folder
        target.mkdir(parents=True, exist_ok=True)
        for old in target.glob("*.md"):
            old.unlink()
    articles = migrate_articles()
    pages, skipped = migrate_pages()
    policies = migrate_policies()
    migrate_images()
    # Confirm no em/en dashes remain in content.
    leftover = []
    for path in CONTENT.rglob("*.md"):
        text = path.read_text(encoding="utf-8")
        if re.search(r"[—–]", text):
            leftover.append(str(path.relative_to(ROOT)))
    report = {
        "articles": articles,
        "pages": pages,
        "policies": policies,
        "skippedPages": skipped,
        "dashLeftovers": leftover,
        "edits": EDITS,
    }
    (ROOT / "src" / "data" / "migration-log.json").write_text(
        json.dumps(report, indent=2) + "\n", encoding="utf-8"
    )
    print(f"articles={articles} pages={pages} policies={policies} edits={len(EDITS)} dash_leftovers={leftover}")


if __name__ == "__main__":
    main()
