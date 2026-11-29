"""Build the three-page, evidence-linked Elip memory review.

Install the adjacent requirements in an isolated environment. Report content is
editable in docs/reports/elip_memory_review.json. Fonts default to Windows Segoe
UI; set REPORT_FONT_DIR to a folder containing DejaVuSans*.ttf on Linux.
Render the resulting PDF with Poppler and visually inspect all three pages.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
import re
from collections import Counter
from datetime import UTC, datetime
from html import escape
from pathlib import Path

import pypdf
import reportlab
from pypdf import PdfReader
from reportlab.lib import colors
from reportlab.lib.enums import TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen import canvas
from reportlab.platypus import Paragraph

ROOT = Path(__file__).resolve().parents[2]
CONTENT = ROOT / "docs/reports/elip_memory_review.json"
OUTPUT = ROOT / "output/pdf/Elip_AI_Product_and_Memory_Review.pdf"
RECEIPT = OUTPUT.with_name("Elip_AI_Product_and_Memory_Review.verification.json")
EVIDENCE = ROOT / "docs/evidence/elip-deep-memory-2026-11-29"
SOURCE_FILES = [
    "PRODUCT_TEARDOWN.md",
    "OBSERVED_ARCHITECTURE.md",
    "ISSUE_REGISTER.md",
    "PROPOSED_ARCHITECTURE.md",
    "EVALUATION_REPORT.md",
    "docs/deep-audit-verification.json",
    "datasets/research/deep_memory_audit.json",
    "datasets/research/claim_scope_regression.json",
    "docs/evidence/elip-deep-memory-2026-11-29/screenshot-manifest.json",
]

WIDTH, HEIGHT = A4
LEFT = 40.0
RIGHT = WIDTH - LEFT
USABLE = RIGHT - LEFT
BOTTOM = 48.0
INK = colors.HexColor("#252724")
MUTED = colors.HexColor("#62665F")
GOLD = colors.HexColor("#8B651E")
LINE = colors.HexColor("#DADCD4")
IVORY = colors.HexColor("#F8F7F2")
PALE = colors.HexColor("#F0EBDD")
WHITE = colors.white
BOUNDS: list[dict] = []


def read_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def digest(path: Path) -> str:
    data = path.read_bytes()
    if path.suffix in {".md", ".json", ".py", ".txt"}:
        data = data.replace(b"\r\n", b"\n")
    return hashlib.sha256(data).hexdigest()


def validate_sources(content: dict) -> dict:
    ledger = read_json(ROOT / "datasets/research/deep_memory_audit.json")
    counts = dict(Counter(case["status"] for case in ledger["cases"]))
    expected = {"pass": 39, "fail": 4, "inconclusive": 10, "unsupported": 1}
    assert counts == expected, counts
    assert len(ledger["cases"]) == ledger["case_count"] == 54
    assert ledger["account_count"] == 1
    issue_ids = {
        i
        for case in ledger["cases"]
        if case["status"] == "fail"
        for i in case["issue_ids"]
    }
    assert issue_ids == {"CITY-01", "LOC-02", "CLAIM-03"}
    receipt = read_json(ROOT / "docs/deep-audit-verification.json")
    assert receipt["quality"]["conclusion"] == "success"
    assert receipt["pages"]["conclusion"] == "success"
    assert receipt["audit_checks"]["offline_tests_per_database_job"] == 12
    for field in ("compared_preference_fields_restored",):
        assert receipt["account_cleanup"][field] is True
    assert receipt["account_cleanup"]["resume_edits_approved"] == 0
    assert receipt["account_cleanup"]["employer_submissions"] == 0
    assert receipt["account_cleanup"]["qa_opportunity_retained_in"] == "Closed"
    for row in read_json(EVIDENCE / "screenshot-manifest.json"):
        assert digest(EVIDENCE / row["file"]) == row["published_sha256"]
    raw = json.dumps(content, ensure_ascii=False)
    assert all(char not in raw for char in "\u2010\u2011\u2012\u2013\u2014\ufffd")
    assert content["author"] == "DevChiniwala"
    return {
        "case_count": 54,
        "status_counts": counts,
        "failed_issue_clusters": sorted(issue_ids),
        "account_count": 1,
    }


def register_fonts() -> None:
    directory = Path(os.environ.get("REPORT_FONT_DIR", "C:/Windows/Fonts"))
    if (directory / "segoeui.ttf").exists():
        filenames = ("segoeui.ttf", "segoeuib.ttf", "segoeuii.ttf", "segoeuiz.ttf")
    else:
        filenames = (
            "DejaVuSans.ttf",
            "DejaVuSans-Bold.ttf",
            "DejaVuSans-Oblique.ttf",
            "DejaVuSans-BoldOblique.ttf",
        )
    for name, filename in zip(
        ("Review", "ReviewBold", "ReviewItalic", "ReviewBI"), filenames, strict=True
    ):
        font_path = directory / filename
        if not font_path.is_file():
            raise FileNotFoundError(f"Missing font: {font_path}")
        pdfmetrics.registerFont(TTFont(name, str(font_path)))
    pdfmetrics.registerFontFamily(
        "Review",
        normal="Review",
        bold="ReviewBold",
        italic="ReviewItalic",
        boldItalic="ReviewBI",
    )


STYLES = {
    "body": ParagraphStyle(
        "body",
        fontName="Review",
        fontSize=10.5,
        leading=14.0,
        textColor=INK,
        alignment=TA_LEFT,
    ),
    "lede": ParagraphStyle(
        "lede", fontName="Review", fontSize=11.6, leading=16.0, textColor=INK
    ),
    "small": ParagraphStyle(
        "small", fontName="Review", fontSize=8.7, leading=11.4, textColor=MUTED
    ),
    "card": ParagraphStyle(
        "card", fontName="Review", fontSize=10.2, leading=13.5, textColor=INK
    ),
    "cardtitle": ParagraphStyle(
        "cardtitle", fontName="ReviewBold", fontSize=12.0, leading=14.9, textColor=INK
    ),
    "heading": ParagraphStyle(
        "heading", fontName="ReviewBold", fontSize=11.6, leading=15.0, textColor=INK
    ),
    "caption": ParagraphStyle(
        "caption", fontName="Review", fontSize=8.2, leading=10.5, textColor=MUTED
    ),
    "refs": ParagraphStyle(
        "refs", fontName="Review", fontSize=8.0, leading=10.6, textColor=MUTED
    ),
}


def reference_urls(content: dict) -> dict[int, str]:
    base = (
        "https://github.com/DevChiniwala/elip-intelligence-lab/blob/"
        + content["source_commit"]
        + "/"
    )
    return {
        1: base + "EVALUATION_REPORT.md",
        2: base + "ISSUE_REGISTER.md",
        3: base + "OBSERVED_ARCHITECTURE.md",
        4: "https://wellfound.com/jobs/3020063-frontend-developer-intern",
        5: base + "datasets/research/claim_scope_regression.json",
        6: base + "PROPOSED_ARCHITECTURE.md",
        7: base + "docs/deep-audit-verification.json",
        8: base + "docs/evidence/elip-deep-memory-2026-11-29/README.md",
    }


class Page:
    def __init__(
        self, pdf: canvas.Canvas, number: int, label: str, references: dict[int, str]
    ) -> None:
        self.pdf = pdf
        self.number = number
        self.references = references
        self.y = HEIGHT - 76
        pdf.setFillColor(WHITE)
        pdf.rect(0, 0, WIDTH, HEIGHT, fill=1, stroke=0)
        pdf.setFillColor(GOLD)
        pdf.rect(LEFT, HEIGHT - 41, 23, 3, fill=1, stroke=0)
        self.line_text(
            "ELIP AI / INDEPENDENT REVIEW",
            LEFT + 31,
            HEIGHT - 41,
            size=8.4,
            font="ReviewBold",
            color=MUTED,
        )
        pdf.setFont("Review", 8.3)
        pdf.drawRightString(RIGHT, HEIGHT - 41, label.upper())
        pdf.setStrokeColor(LINE)
        pdf.setLineWidth(0.5)
        pdf.line(LEFT, 38, RIGHT, 38)
        self.line_text(
            "DevChiniwala  |  29 November 2026  |  No affiliation with Elip",
            LEFT,
            24,
            size=8.0,
            color=MUTED,
        )
        pdf.setFont("ReviewBold", 8.2)
        pdf.drawRightString(RIGHT, 24, f"{number} / 3")

    def linked(self, text: str) -> str:
        def replace(match: re.Match) -> str:
            ids = [int(i.strip()) for i in match[1].split(",")]
            return (
                "["
                + ", ".join(
                    f'<link href="{self.references[i]}" color="#8B651E">{i}</link>'
                    for i in ids
                )
                + "]"
            )

        return re.sub(r"\[(\d+(?:,\s*\d+)*)\]", replace, text)

    def line_text(
        self,
        text: str,
        x: float,
        y: float,
        *,
        size: float = 10,
        font: str = "Review",
        color=INK,
    ) -> None:
        self.pdf.setFont(font, size)
        self.pdf.setFillColor(color)
        self.pdf.drawString(x, y, text)

    def paragraph(
        self,
        text: str,
        *,
        style: str = "body",
        gap: float = 7,
        x: float | None = None,
        top: float | None = None,
        width: float | None = None,
        min_y: float = BOTTOM,
    ) -> float:
        px = LEFT if x is None else x
        py = self.y if top is None else top
        pw = USABLE if width is None else width
        paragraph = Paragraph(
            self.linked(text.replace("\n\n", "<br/><br/>")), STYLES[style]
        )
        _, height = paragraph.wrap(pw, HEIGHT)
        bottom = py - height
        if bottom < min_y - 0.01:
            raise ValueError(
                f"Page {self.number} overflow: {bottom:.1f} < {min_y:.1f}: {text[:70]}"
            )
        paragraph.drawOn(self.pdf, px, bottom)
        BOUNDS.append(
            {
                "page": self.number,
                "x": round(px, 2),
                "bottom": round(bottom, 2),
                "top": round(py, 2),
                "width": round(pw, 2),
                "text": re.sub("<[^>]+>", "", text),
            }
        )
        if top is None:
            self.y = bottom - gap
        return bottom

    def title(self, title: str, *, subtitle: str | None = None, large=False) -> None:
        font_size = 29 if large else 25
        self.line_text(
            title, LEFT, self.y - font_size, size=font_size, font="ReviewBold"
        )
        self.y -= font_size + 13
        if subtitle:
            self.paragraph(subtitle, style="small", gap=12)

    def section(self, title: str) -> None:
        self.paragraph(title, style="heading", gap=5)

    def refs(self, items: list[tuple[int, str]]) -> None:
        text = "Sources: " + "  |  ".join(
            f'<link href="{self.references[n]}" color="#8B651E">[{n}] {escape(label)}</link>'
            for n, label in items
        )
        self.paragraph(text, style="refs", gap=0)

    def finish(self) -> None:
        print(f"Page {self.number}: lowest flow baseline {self.y:.1f} pt")
        self.pdf.showPage()


def rounded_box(pdf, x, y, w, h, fill=IVORY) -> None:
    pdf.setStrokeColor(LINE)
    pdf.setFillColor(fill)
    pdf.setLineWidth(0.55)
    pdf.roundRect(x, y, w, h, 5, fill=1, stroke=1)


def arrow(pdf, x1, y1, x2, y2, dashed=False) -> None:
    pdf.saveState()
    pdf.setStrokeColor(MUTED)
    pdf.setLineWidth(0.65)
    if dashed:
        pdf.setDash(2, 2)
    pdf.line(x1, y1, x2, y2)
    pdf.setDash()
    direction = math.atan2(y2 - y1, x2 - x1)
    for angle in (-0.42, 0.42):
        pdf.line(
            x2,
            y2,
            x2 - 4 * math.cos(direction + angle),
            y2 - 4 * math.sin(direction + angle),
        )
    pdf.restoreState()


def memory_observation_diagram(page: Page) -> None:
    top = page.y
    page.paragraph(
        "OBSERVED BOUNDARIES / SERVER IMPLEMENTATION UNKNOWN", style="caption", gap=7
    )
    top = page.y
    gap = 11
    col = (USABLE - gap * 2) / 3
    for i, (label, sub) in enumerate(
        [
            ("Saved controls", "Save / reload / second tab"),
            ("Conversation intent", "Temporary scope + corrections"),
            ("Unconfirmed draft", "Separate from saved value"),
        ]
    ):
        x = LEFT + i * (col + gap)
        rounded_box(page.pdf, x, top - 35, col, 35)
        page.line_text(label, x + 9, top - 14, size=9.6, font="ReviewBold")
        page.line_text(sub, x + 9, top - 27, size=7.9, color=MUTED)
    box_y = top - 78
    rounded_box(page.pdf, LEFT, box_y, USABLE * 0.58, 28, fill=PALE)
    page.line_text(
        "Private personalization / persistence: unknown",
        LEFT + 9,
        box_y + 10,
        size=9.0,
        font="ReviewBold",
    )
    for i in range(3):
        x = LEFT + i * (col + gap) + col / 2
        arrow(page.pdf, x, top - 35, LEFT + USABLE * 0.29, box_y + 28, dashed=True)
    out_x = LEFT + USABLE * 0.65
    arrow(
        page.pdf, LEFT + USABLE * 0.58, box_y + 14, out_x - 6, box_y + 14, dashed=True
    )
    page.line_text(
        "Cards + explanations", out_x, box_y + 17, size=9.3, font="ReviewBold"
    )
    page.line_text(
        "Observed field disagreement", out_x, box_y + 4, size=8.0, color=MUTED
    )
    page.y = box_y - 10


def evidence_pair(page: Page) -> None:
    top = page.y
    figure_h = 100
    rounded_box(page.pdf, LEFT, top - figure_h, USABLE, figure_h)
    col = (USABLE - 34) / 2
    x1, x2 = LEFT + 10, LEFT + 24 + col
    page.line_text(
        "DETAIL HEADER", x1, top - 14, size=8.1, font="ReviewBold", color=GOLD
    )
    page.line_text(
        "CHAT FILTER ANSWER", x2, top - 14, size=8.1, font="ReviewBold", color=GOLD
    )
    left_image = EVIDENCE / "swift-job-location.png"
    right_image = EVIDENCE / "city-filter-false-unknown.png"
    left_h, right_h = col * 113 / 425, col * 77 / 446
    page.pdf.drawImage(
        str(left_image), x1, top - 22 - left_h, width=col, height=left_h, mask="auto"
    )
    page.pdf.drawImage(
        str(right_image), x2, top - 27 - right_h, width=col, height=right_h, mask="auto"
    )
    page.paragraph(
        'Same job: "Bengaluru" in the header; "office city isn\'t stated" in chat. [8]',
        style="caption",
        x=LEFT + 10,
        top=top - 84,
        width=USABLE - 20,
    )
    page.y = top - figure_h - 12


def proposed_diagram(page: Page) -> None:
    page.paragraph("PROPOSED MEMORY WRITE PATH", style="caption", gap=6)
    top = page.y
    gap = 10
    cell = (USABLE - gap * 4) / 5
    for i, (label, sub) in enumerate(
        [
            ("Statement", "scope + extraction"),
            ("Draft", "clarify conflicts"),
            ("Preview", "same snapshot"),
            ("Commit", "check revision"),
            ("Memory", "source + two clocks"),
        ]
    ):
        x = LEFT + i * (cell + gap)
        rounded_box(page.pdf, x, top - 36, cell, 36, fill=PALE if i == 4 else IVORY)
        page.line_text(label, x + 7, top - 14, size=9.8, font="ReviewBold")
        page.line_text(sub, x + 7, top - 27, size=7.6, color=MUTED)
        if i < 4:
            arrow(page.pdf, x + cell + 1, top - 18, x + cell + gap - 1, top - 18)
    page.y = top - 43
    page.paragraph(
        "Read + learning loop: memory &gt; constraints / hybrid matching &gt; application events "
        "&gt; confirmed suggestion &gt; preview. Search-only context enters matching separately.",
        style="caption",
        gap=9,
    )


def build(content: dict) -> None:
    register_fonts()
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    # Use the review's as-of date for deterministic, meaningful PDF metadata.
    report_date = datetime.strptime(content["date"], "%d %B %Y").replace(tzinfo=UTC)
    os.environ["SOURCE_DATE_EPOCH"] = str(int(report_date.timestamp()))
    pdf = canvas.Canvas(
        str(OUTPUT),
        pagesize=A4,
        pageCompression=1,
        initialFontName="Review",
        initialFontSize=10.5,
        invariant=1,
    )
    pdf.setTitle(content["title"])
    pdf.setAuthor(content["author"])
    pdf.setSubject(
        "Evidence-based Elip product review and original temporal memory architecture"
    )
    pdf.setCreator("DevChiniwala | evidence-linked ReportLab report")
    pdf.setKeywords(
        "Elip, career memory, product audit, bitemporal, match impact preview"
    )
    urls = reference_urls(content)

    page = Page(pdf, 1, "Product judgment + memory", urls)
    page.title("Elip AI", large=True)
    page.line_text(
        "Memory, trust and match quality",
        LEFT,
        page.y - 19,
        size=20.5,
        font="ReviewBold",
    )
    page.y -= 32
    page.paragraph(
        content["subtitle"] + "  |  " + content["author"], style="small", gap=13
    )
    first = content["page_one"]
    page.paragraph(first["verdict"], style="lede", gap=12)
    stat_top = page.y
    rounded_box(pdf, LEFT, stat_top - 47, USABLE, 47)
    for i, (value, label) in enumerate(
        [
            ("54", "Assessed cases"),
            ("39", "Pass"),
            ("4", "Fail"),
            ("10", "Inconclusive"),
            ("1", "Unsupported"),
        ]
    ):
        x = LEFT + 12 + i * (USABLE / 5)
        page.line_text(value, x, stat_top - 22, size=20, font="ReviewBold")
        page.line_text(label, x, stat_top - 37, size=8.1, color=MUTED)
    page.y = stat_top - 55
    page.paragraph(first["case_note"], style="small", gap=10)
    page.section("What I like")
    page.paragraph(first["favorite"], gap=9)
    page.section("How memory behaves from the outside")
    for text in first["memory"]:
        page.paragraph(text, gap=6)
    memory_observation_diagram(page)
    page.paragraph(first["limits"], style="small", gap=7)
    page.paragraph(content["page_three"]["cleanup"], style="small", gap=7)
    page.refs(
        [(1, "Audit + limits"), (2, "Issue evidence"), (3, "Observed architecture")]
    )
    page.finish()

    page = Page(pdf, 2, "Evidence + failure analysis", urls)
    page.title("Where trust breaks")
    second = content["page_two"]
    page.paragraph(second["intro"], gap=10)
    evidence_pair(page)
    card_gap = 14
    col_width = (USABLE - card_gap) / 2
    row_top = page.y
    row_bottoms = []
    for index, issue in enumerate(second["issues"]):
        column = index % 2
        if index == 2:
            row_top = min(row_bottoms) - 15
            row_bottoms = []
        x = LEFT + column * (col_width + card_gap)
        page.line_text(
            issue["id"] + "  /  " + issue["priority"],
            x,
            row_top - 9,
            size=8.5,
            font="ReviewBold",
            color=GOLD,
        )
        y = (
            page.paragraph(
                issue["title"],
                style="cardtitle",
                x=x,
                top=row_top - 19,
                width=col_width,
            )
            - 7
        )
        bottom = page.paragraph(
            issue["body"], style="card", x=x, top=y, width=col_width
        )
        row_bottoms.append(bottom)
    page.y = min(row_bottoms) - 12
    page.paragraph(second["limits"], style="small", gap=7)
    page.refs(
        [
            (2, "Full issue register"),
            (4, "Primary job source, accessed 29 Nov"),
            (5, "Synthetic claim fixture"),
            (8, "Screenshot provenance"),
        ]
    )
    page.finish()

    page = Page(pdf, 3, "Original system design", urls)
    page.title("Designing reliable career memory")
    third = content["page_three"]
    page.paragraph(third["intro"], gap=9)
    proposed_diagram(page)
    for section in third["sections"]:
        page.section(section["title"])
        page.paragraph(section["body"], gap=8)
    page.paragraph(third["validation"], style="small", gap=6)
    page.refs([(6, "Architecture + trade-offs"), (7, "Executed verification receipts")])
    page.finish()
    pdf.save()


def check_pdf(content: dict, facts: dict) -> dict:
    reader = PdfReader(OUTPUT)
    assert len(reader.pages) == 3, len(reader.pages)
    assert reader.metadata.author == content["author"]
    assert reader.metadata.title == content["title"]
    extracted = [page.extract_text() or "" for page in reader.pages]
    for index, text in enumerate(extracted, 1):
        assert len(text) > 1200, (index, len(text))
        assert f"{index} / 3" in text
        assert "\ufffd" not in text and "\u25a0" not in text
    whole = "\n".join(extracted)
    for expected in (
        "CITY-01",
        "LOC-02",
        "CLAIM-03",
        "EXPORT-04",
        "transaction time",
        "Valid time",
        "same corpus/profile snapshot",
        "14.7 minutes",
        "94.61% / 94.37%",
        "85 backend tests",
    ):
        assert expected in whole, expected
    for forbidden in (
        "100% accurate",
        "Elip uses PostgreSQL",
        "zero bugs",
        "all tests possible",
        "guaranteed hiring",
        "@gmail.com",
    ):
        assert forbidden not in whole
    links = []
    embedded_fonts = set()
    for page in reader.pages:
        assert abs(float(page.mediabox.width) - WIDTH) < 0.1
        assert abs(float(page.mediabox.height) - HEIGHT) < 0.1
        for annotation in page.get("/Annots", []):
            uri = annotation.get_object().get("/A", {}).get("/URI")
            if uri:
                assert str(uri).startswith("https://")
                links.append(str(uri))
        for font in page["/Resources"]["/Font"].get_object().values():
            item = font.get_object()
            descriptor = item.get("/FontDescriptor")
            if descriptor:
                descriptor = descriptor.get_object()
                assert "/FontFile2" in descriptor or "/FontFile3" in descriptor
                embedded_fonts.add(str(item["/BaseFont"]))
    assert len(set(links)) == 8, len(set(links))
    assert len(embedded_fonts) >= 2, embedded_fonts
    assert all(record["bottom"] >= BOTTOM for record in BOUNDS)
    source_hashes = {name: digest(ROOT / name) for name in SOURCE_FILES}
    source_hashes[CONTENT.relative_to(ROOT).as_posix()] = digest(CONTENT)
    return {
        "pdf": OUTPUT.relative_to(ROOT).as_posix(),
        "sha256": digest(OUTPUT),
        "author": reader.metadata.author,
        "page_count": 3,
        "page_size": "A4",
        "words_per_page": [len(text.split()) for text in extracted],
        "embedded_fonts": sorted(embedded_fonts),
        "distinct_https_citation_targets": len(set(links)),
        "source_commit": content["source_commit"],
        "source_facts_checked": facts,
        "source_sha256": source_hashes,
        "source_hash_policy": "LF-normalized text; byte-exact PDF and images",
        "reportlab_version": reportlab.Version,
        "pypdf_version": pypdf.__version__,
        "checks": [
            "three pages",
            "searchable text",
            "embedded fonts",
            "HTTPS citations",
            "author metadata",
            "source fact assertions",
        ],
        "render_review_required": "Render with Poppler; visually inspect all three pages before delivery.",
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--check",
        action="store_true",
        help="Validate the existing PDF without rebuilding",
    )
    args = parser.parse_args()
    content = read_json(CONTENT)
    facts = validate_sources(content)
    if not args.check:
        build(content)
    verification = check_pdf(content, facts)
    if not args.check:
        RECEIPT.write_text(json.dumps(verification, indent=2) + "\n", encoding="utf-8")
    print(
        json.dumps(
            {
                key: verification[key]
                for key in (
                    "pdf",
                    "page_count",
                    "words_per_page",
                    "distinct_https_citation_targets",
                )
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
