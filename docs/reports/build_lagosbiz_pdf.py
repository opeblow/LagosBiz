"""Build an illustrated, 15-page-maximum project and ML report with ReportLab.

Run with: python docs/reports/build_lagosbiz_pdf.py
Requires ReportLab and pypdf in the Python environment used to run this script.
"""

# ruff: noqa: E501 -- report prose and embedded PDF text intentionally use long lines.

from __future__ import annotations

import csv
import json
from pathlib import Path

from pypdf import PdfReader
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (
    Image,
    PageBreak,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

ROOT = Path(__file__).resolve().parents[2]
RUN = ROOT / "artifacts/experiments/20261207T200854Z"
FIGURES = ROOT / "docs/figures"
SHOTS = ROOT / "docs/screenshots"
PDF = ROOT / "docs/reports/LagosBiz_Atlas_Research_and_Product_Report.pdf"
PAGE_W, PAGE_H = A4
NAVY = colors.HexColor("#17324D")
TEAL = colors.HexColor("#087E8B")
PALE = colors.HexColor("#EAF2F6")
TEXT = colors.HexColor("#25384A")
MUTED = colors.HexColor("#5B6E7E")


def load_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def read_metrics(path: Path) -> list[dict[str, str]]:
    with path.open(encoding="utf-8", newline="") as stream:
        return list(csv.DictReader(stream))


def setup_fonts() -> None:
    regular = Path("C:/Windows/Fonts/arial.ttf")
    bold = Path("C:/Windows/Fonts/arialbd.ttf")
    italic = Path("C:/Windows/Fonts/ariali.ttf")
    if regular.exists() and bold.exists():
        pdfmetrics.registerFont(TTFont("Atlas", str(regular)))
        pdfmetrics.registerFont(TTFont("Atlas-Bold", str(bold)))
        if italic.exists():
            pdfmetrics.registerFont(TTFont("Atlas-Italic", str(italic)))


def make_styles() -> dict[str, ParagraphStyle]:
    styles = getSampleStyleSheet()
    font = "Atlas" if "Atlas" in pdfmetrics.getRegisteredFontNames() else "Helvetica"
    bold = "Atlas-Bold" if "Atlas-Bold" in pdfmetrics.getRegisteredFontNames() else "Helvetica-Bold"
    italic = "Atlas-Italic" if "Atlas-Italic" in pdfmetrics.getRegisteredFontNames() else "Helvetica-Oblique"
    return {
        "title": ParagraphStyle(
            "AtlasTitle", parent=styles["Title"], fontName=bold,
            fontSize=27, leading=32, textColor=NAVY, alignment=TA_LEFT, spaceAfter=10,
        ),
        "h1": ParagraphStyle(
            "AtlasH1", parent=styles["Heading1"], fontName=bold,
            fontSize=19, leading=23, textColor=NAVY, spaceAfter=8,
        ),
        "h2": ParagraphStyle(
            "AtlasH2", parent=styles["Heading2"], fontName=bold,
            fontSize=12.5, leading=16, textColor=TEAL, spaceBefore=7, spaceAfter=4,
        ),
        "body": ParagraphStyle(
            "AtlasBody", parent=styles["BodyText"], fontName=font,
            fontSize=9.4, leading=13.2, textColor=TEXT, spaceAfter=6,
        ),
        "small": ParagraphStyle(
            "AtlasSmall", parent=styles["BodyText"], fontName=font,
            fontSize=7.8, leading=10.2, textColor=MUTED, spaceAfter=3,
        ),
        "caption": ParagraphStyle(
            "AtlasCaption", parent=styles["BodyText"], fontName=italic,
            fontSize=7.6, leading=9.2, textColor=MUTED, alignment=TA_CENTER,
        ),
        "cell": ParagraphStyle(
            "AtlasCell", parent=styles["BodyText"], fontName=font,
            fontSize=7.6, leading=9.4, textColor=TEXT,
        ),
        "cellhead": ParagraphStyle(
            "AtlasCellHead", parent=styles["BodyText"], fontName=bold,
            fontSize=7.7, leading=9.4, textColor=colors.white,
        ),
        "toc": ParagraphStyle(
            "AtlasTOC", parent=styles["BodyText"], fontName=font,
            fontSize=9.2, leading=13.4, textColor=TEXT,
        ),
        "code": ParagraphStyle(
            "AtlasCode", parent=styles["Code"], fontName="Courier",
            fontSize=7.7, leading=10, textColor=TEXT,
            backColor=PALE, borderPadding=7, spaceBefore=3, spaceAfter=4,
        ),
    }


def p(text: str, style: ParagraphStyle) -> Paragraph:
    return Paragraph(text, style)


def heading(text: str, styles: dict[str, ParagraphStyle]) -> list:
    return [p(text, styles["h1"]), Spacer(1, 3)]


def scaled_image(path: Path, max_w: float, max_h: float) -> Image:
    image = Image(str(path))
    ratio = min(max_w / image.imageWidth, max_h / image.imageHeight)
    image.drawWidth = image.imageWidth * ratio
    image.drawHeight = image.imageHeight * ratio
    return image


def make_table(rows: list[list[object]], widths: list[float], font_size: float = 8) -> Table:
    table = Table(rows, colWidths=widths, repeatRows=1, hAlign="LEFT")
    table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), NAVY),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("FONTNAME", (0, 0), (-1, 0), "Atlas-Bold" if "Atlas-Bold" in pdfmetrics.getRegisteredFontNames() else "Helvetica-Bold"),
                ("FONTNAME", (0, 1), (-1, -1), "Atlas" if "Atlas" in pdfmetrics.getRegisteredFontNames() else "Helvetica"),
                ("FONTSIZE", (0, 0), (-1, -1), font_size),
                ("LEADING", (0, 0), (-1, -1), font_size + 2),
                ("GRID", (0, 0), (-1, -1), 0.35, colors.HexColor("#D7E0E8")),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, PALE]),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("LEFTPADDING", (0, 0), (-1, -1), 6),
                ("RIGHTPADDING", (0, 0), (-1, -1), 6),
                ("TOPPADDING", (0, 0), (-1, -1), 4),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
            ]
        )
    )
    return table


def screen_cell(path: Path, number: int, title: str, styles: dict[str, ParagraphStyle], width: float) -> Table:
    picture = scaled_image(path, width - 12, 2.1 * inch)
    content = [
        picture,
        Spacer(1, 3),
        p(f"<b>{number:02d} · {title}</b>", styles["small"]),
    ]
    table = Table([[content]], colWidths=[width], hAlign="CENTER")
    table.setStyle(
        TableStyle(
            [
                ("BOX", (0, 0), (-1, -1), 0.5, colors.HexColor("#CDD8E1")),
                ("BACKGROUND", (0, 0), (-1, -1), colors.white),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("LEFTPADDING", (0, 0), (-1, -1), 5),
                ("RIGHTPADDING", (0, 0), (-1, -1), 5),
                ("TOPPADDING", (0, 0), (-1, -1), 5),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
            ]
        )
    )
    return table


def page_decorator(canvas, doc) -> None:
    canvas.saveState()
    if doc.page > 1:
        canvas.setStrokeColor(colors.HexColor("#D7E0E8"))
        canvas.line(0.62 * inch, 0.48 * inch, PAGE_W - 0.62 * inch, 0.48 * inch)
        canvas.setFont("Atlas" if "Atlas" in pdfmetrics.getRegisteredFontNames() else "Helvetica", 7.5)
        canvas.setFillColor(MUTED)
        canvas.drawString(0.62 * inch, 0.3 * inch, "LagosBiz Atlas · Product and ML report")
        canvas.drawRightString(PAGE_W - 0.62 * inch, 0.3 * inch, f"Page {doc.page}")
    canvas.restoreState()


def build_story(styles: dict[str, ParagraphStyle]) -> list:
    quality = load_json(RUN / "data_quality.json")
    model = load_json(RUN / "kmeans.json")
    acquisition = load_json(ROOT / "data/raw/osm_businesses_5b2386663207.json")
    boundary = load_json(ROOT / "data/raw/lagos_boundary_provenance.json")
    metrics = read_metrics(ROOT / "artifacts/metrics/evaluation_20261207T200311Z.csv")
    story: list = []

    # Page 1: cover and contents.
    story += [Spacer(1, 0.55 * inch)]
    story += [p("LagosBiz Atlas", styles["title"])]
    story += [p("PRODUCT, MACHINE-LEARNING & RESEARCH REPORT", styles["h2"])]
    story += [Spacer(1, 0.12 * inch)]
    story += [p("A reproducible geospatial workflow for exploring mapped business locations in Lagos State, Nigeria.", styles["body"])]
    story += [p("Research title: <i>Application of K-Means Clustering in Identifying Spatial Patterns of Business Locations in Lagos State, Nigeria.</i>", styles["body"])]
    story += [p("Real OSM run: 7 December 2026 UTC · 748 mapped features · K=3 preliminary interpretive run", styles["body"])]
    story += [Spacer(1, 0.12 * inch)]
    story += [scaled_image(FIGURES / "lagosbiz_atlas_architecture.png", 7.0 * inch, 2.35 * inch)]
    story += [Spacer(1, 0.08 * inch), p("Contents · 15 pages maximum", styles["h2"])]
    toc = [
        ("01", "Cover and contents"), ("02", "Product, problem, scope, and build"),
        ("03", "System architecture"), ("04", "Data source, processing, and quality"),
        ("05", "Machine-learning method"), ("06", "Candidate-K metrics"),
        ("07", "K choice, stability, and baseline"), ("08", "Final K-Means clusters"),
        ("09–10", "Category maps"),
        ("11", "Mapped-feature density"), ("12", "Reproduction, artifacts, and verification"),
        ("13–15", "Fifteen workflow screenshots, grouped five per page"),
    ]
    toc_rows = [[p(f"<b>{n}</b>", styles["toc"]), p(label, styles["toc"])] for n, label in toc]
    toc_table = Table(toc_rows, colWidths=[0.6 * inch, 6.15 * inch], hAlign="LEFT")
    toc_table.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "TOP"), ("BOTTOMPADDING", (0, 0), (-1, -1), 3)]))
    story += [toc_table, PageBreak()]

    # Page 2: product and implementation overview.
    story += heading("Product overview", styles)
    story += [p("The problem", styles["h2"])]
    story += [p("Lagos has a varied business geography, but public map coverage is incomplete and uneven. Researchers need a repeatable way to inspect spatial concentrations and category patterns without confusing map coverage with the real business population.", styles["body"])]
    story += [p("What the product does", styles["h2"])]
    story += [p("LagosBiz Atlas turns the analysis into a local, CPU-first Python CLI: acquire or import data; validate and clean it; project coordinates to metres; compare candidate K values; fit and record K-Means; and export category maps, density grids, GIS layers, metrics, and reports.", styles["body"])]
    story += [p("How it was built", styles["h2"])]
    build_rows = [
        ["Layer", "Tools and responsibility"],
        ["Data", "OSMnx / Overpass, GeoPandas, Shapely, PyProj"],
        ["Model", "scikit-learn K-Means and DBSCAN; NumPy / pandas metrics"],
        ["Maps and GIS", "Matplotlib, GeoPackage, optional Folium HTML"],
        ["Engineering", "Python 3.11+, uv, YAML configuration, pytest, Ruff, mypy, GitHub Actions"],
    ]
    story += [make_table([[p(str(v), styles["cellhead"] if i == 0 else styles["cell"]) for i, v in enumerate(row)] for row in build_rows], [1.2 * inch, 5.55 * inch])]
    story += [p("The model is unsupervised and uses location coordinates only. It is an exploratory spatial partition, not a business-success or demand prediction model.", styles["body"]), PageBreak()]

    # Page 3: architecture figure.
    story += heading("System architecture", styles)
    story += [scaled_image(FIGURES / "lagosbiz_atlas_architecture.png", 7.05 * inch, 6.5 * inch)]
    story += [Spacer(1, 8), p("Figure 1. Data sources flow through acquisition and provenance, preprocessing and CRS checks, spatial modeling and complementary analysis, and into recorded outputs. Configuration is controlled through YAML.", styles["caption"]), PageBreak()]

    # Page 4: data sourcing.
    story += heading("Data source and acquisition", styles)
    story += [p("Source and study area", styles["h2"])]
    story += [p(f"Business points came from OpenStreetMap through OSMnx / Overpass. The documented extract contains {acquisition['features']} features, retrieved {acquisition['retrieved_utc']} from the Africa mirror ({acquisition['overpass_endpoint']}/interpreter). The study boundary is the community-mapped Lagos level-4 administrative relation (OSM relation 3718182), retrieved {boundary['retrieved_utc']}. It is not an official legal survey boundary.", styles["body"])]
    story += [p(f"The configured tag taxonomy covers amenity, shop, and tourism values for banks/ATMs, restaurants, supermarkets, pharmacies, hotels, and selected other commercial features. SHA-256 for the raw extract: <font name='Courier'>{acquisition['sha256_geojson']}</font>.", styles["body"])]
    story += [p("Provenance and licensing", styles["h2"])]
    story += [p("The acquisition endpoint, retrieval timestamp, query parameters, and file fingerprints are preserved with the local raw data. OSM attribution is © OpenStreetMap contributors; OSM data is subject to the ODbL independently of the project’s MIT software license. Raw research files are local and gitignored.", styles["body"])]
    story += [p("Data categories in the extract", styles["h2"])]
    cat_rows = [[p("Category", styles["cellhead"]), p("Mapped features", styles["cellhead"])]]
    for category, count in quality.get("category_counts", {}).items():
        cat_rows.append([p(str(category).replace("_", " ").title(), styles["cell"]), p(str(count), styles["cell"])])
    story += [make_table(cat_rows, [4.3 * inch, 2.45 * inch])]

    # Continue the data page with processing and QC.
    story += [p("Processing and quality checks", styles["h2"])]
    story += [p("The pipeline reads GeoJSON, GeoPackage, or coordinate-based CSV; validates locations and geometries; normalizes categories; deterministically removes duplicate OSM IDs and exact duplicate geometry; filters outside-boundary points; and records all decisions. Valid unnamed features remain in the analysis.", styles["body"])]
    story += [p("The source uses WGS84 (EPSG:4326). Distance-based steps use UTM Zone 31N (EPSG:32631), which expresses the Lagos study area in metres. Original WGS84 longitude and latitude fields are retained for traceability.", styles["body"])]
    q_keys = [
        ("raw_count", "Raw records"), ("valid_count", "Retained records"),
        ("removed_count", "Removed records"), ("duplicate_osm_id_count", "Duplicate OSM IDs"),
        ("duplicate_geometry_count", "Duplicate geometries"),
        ("missing_or_nonfinite_coordinate_count", "Missing / non-finite coordinates"),
        ("invalid_coordinate_count", "Out-of-range coordinates"),
        ("invalid_geometry_count", "Invalid geometries"),
        ("outside_boundary_count", "Outside boundary"), ("missing_name_count", "Unnamed retained"),
    ]
    q_rows = [[p("Quality check", styles["cellhead"]), p("Count", styles["cellhead"])]]
    q_rows.extend([p(label, styles["cell"]), p(str(quality.get(key, "n/a")), styles["cell"])] for key, label in q_keys)
    story += [make_table(q_rows, [5.2 * inch, 1.55 * inch])]
    story += [p("All 748 records passed the listed checks in this dated extract; 60 unnamed valid locations were retained. This describes the supplied extract, not completeness of OSM coverage.", styles["small"]), PageBreak()]

    # Page 6: ML method.
    story += heading("Machine-learning methodology", styles)
    story += [p("K-Means groups projected point coordinates by minimizing the within-cluster sum of squared Euclidean distances (the sum of each point’s squared distance to its nearest cluster centre). Model settings for the recorded run are k-means++, Lloyd algorithm, 20 initializations, random seed 42, maximum 300 iterations, and tolerance 0.0001.", styles["body"])]
    metric_rows = [
        ["Diagnostic", "Interpretation"],
        ["Inertia", "Within-cluster squared distance; lower, but generally decreases as K grows."],
        ["Silhouette", "Cohesion and separation; higher is better; range −1 to 1."],
        ["Davies–Bouldin", "Average cluster similarity; lower is better."],
        ["Calinski–Harabasz", "Between- vs within-cluster dispersion; higher is better."],
    ]
    story += [make_table([[p(str(v), styles["cellhead"] if i == 0 else styles["cell"]) for i, v in enumerate(row)] for row in metric_rows], [1.5 * inch, 5.25 * inch])]
    story += [p("K candidates 2–10 were evaluated. Silhouette is seeded and capped by the configured sample size; this run evaluated all 748 observations. Scores are internal geometry summaries, not predictive accuracy or external validation. Human review of cluster sizes, maps, category patterns, and stability is required.", styles["body"])]
    story += [p("Stability compares five random initializations and five seeded 80% resamples. Each subsample model predicts all observed points before pairwise adjusted Rand comparisons. DBSCAN is a limited density-based baseline with eps=1,000 m and min_samples=10.", styles["body"]), PageBreak()]

    # Page 7: full K metrics.
    story += heading("Candidate K evaluation", styles)
    story += [p("The table and plot below use the real 748-feature extract. K is not selected by one score alone.", styles["body"])]
    metrics_rows = [[p(x, styles["cellhead"]) for x in ["K", "Inertia (B m²)", "Silhouette", "Davies–Bouldin", "Calinski–Harabasz"]]]
    for row in metrics:
        metrics_rows.append(
            [
                p(str(row["k"]), styles["cell"]),
                p(f"{float(row['inertia']) / 1e9:.3f}", styles["cell"]),
                p(f"{float(row['silhouette']):.3f}", styles["cell"]),
                p(f"{float(row['davies_bouldin']):.3f}", styles["cell"]),
                p(f"{float(row['calinski_harabasz']):,.1f}", styles["cell"]),
            ]
        )
    story += [p("Inertia is shown in billions of m².", styles["small"])]
    story += [make_table(metrics_rows, [0.35 * inch, 1.65 * inch, 1.1 * inch, 1.45 * inch, 1.8 * inch], 7.2)]
    story += [Spacer(1, 8), scaled_image(FIGURES / "k_evaluation_20261207.png", 6.95 * inch, 3.5 * inch)]
    story += [p("Figure 2. Candidate-K inertia and internal cluster diagnostics. Higher silhouette and Calinski–Harabasz and lower Davies–Bouldin are generally preferred, subject to interpretation.", styles["caption"]), PageBreak()]

    # Page 8: choice/stability/baseline.
    story += heading("Selected K, sensitivity, and baseline", styles)
    story += [p("K=3 is the preliminary interpretive choice in the recorded run. Its cluster sizes are 396, 281, and 71. K=7 has better silhouette and Davies–Bouldin scores, but it fragments the data into very small groups (including a three-feature cluster). K=3 trades some internal score for fewer small groups; it is not a metric-determined scientific optimum.", styles["body"])]
    stability_rows = [
        ["Sensitivity check", "Runs", "Mean pairwise ARI", "SD"],
        ["Random initializations", "5", f"{model['initialization_stability']['pairwise_adjusted_rand_mean']:.3f}", f"{model['initialization_stability']['pairwise_adjusted_rand_std']:.3f}"],
        ["80% resamples, labels predicted on all points", "5", f"{model['resampling_stability']['pairwise_adjusted_rand_mean']:.3f}", f"{model['resampling_stability']['pairwise_adjusted_rand_std']:.3f}"],
    ]
    story += [make_table([[p(str(v), styles["cellhead"] if i == 0 else styles["cell"]) for i, v in enumerate(row)] for row in stability_rows], [2.8 * inch, 0.65 * inch, 1.75 * inch, 1.0 * inch])]
    story += [p("Initialization stability was ARI 1.000 (SD 0.000); resampling stability was ARI 0.827 (SD 0.095). These show consistency under the tested perturbations, not validation against ground truth.", styles["body"])]
    story += [p("DBSCAN (`eps=1,000 m`, `min_samples=10`) marked 212 features as noise and found nine non-noise groups. Its density-connected clusters answer a different question from K-Means and are reported only as a baseline.", styles["body"])]
    story += [p("ML acceptance scope", styles["h2"])]
    story += [p("The delivered ML workflow includes metric-CRS guards, reproducible fitting, K-range evaluation, cluster and centroid export, model save/load and predict, stability checks, DBSCAN comparison, CLI orchestration, and synthetic end-to-end tests. Independent business ground truth is unavailable; external validity claims are outside this completed computational scope.", styles["body"]), PageBreak()]

    # Page 9: clusters.
    story += heading("Final spatial clusters", styles)
    story += [scaled_image(FIGURES / "lagos_kmeans_clusters_20261207.png", 7.0 * inch, 6.6 * inch)]
    story += [Spacer(1, 7), p("Figure 3. Preliminary K=3 cluster assignments and projected centroids over the OSM administrative boundary. The mapped locations are not verified business districts.", styles["caption"]), PageBreak()]

    # Pages 9–10: larger category maps, three per page.
    category_names = ["bank", "restaurant", "supermarket", "pharmacy", "hotel", "other_commercial"]
    for start in (0, 3):
        title = "Business-category patterns" if start == 0 else "Business-category patterns - continued"
        story += heading(title, styles)
        if start == 0:
            story += [p("These maps use the same overall K-Means assignments to show where tagged feature classes occur. OSM category completeness differs, so mapped counts do not equal the true distribution of each business type.", styles["body"])]
        for name in category_names[start : start + 3]:
            path = RUN / "category_maps" / f"{name}.png"
            story += [scaled_image(path, 6.75 * inch, 2.52 * inch)]
            story += [p(f"{name.replace('_', ' ').title()} mapped-feature locations by overall K-Means assignment.", styles["caption"]), Spacer(1, 3)]
        if start == 0:
            story.append(PageBreak())

    # Page 11: density.
    story += heading("Mapped-feature density", styles)
    story += [scaled_image(FIGURES / "lagos_mapped_density_20261207.png", 7.0 * inch, 5.6 * inch)]
    story += [Spacer(1, 8), p("Figure 4. OSM feature counts per square kilometre on a 1 km grid clipped to the study boundary.", styles["caption"])]
    story += [p("The grid contains 2,862 clipped cells; 200 cells are non-empty. The highest cell rate is 53 mapped features/km². Density is computed separately from K-Means. A low mapped count is described as low mapped representation only.", styles["body"]), PageBreak()]

    # Page 12: reproducibility and software verification.
    story += heading("Reproduction and verification", styles)
    story += [p("Install", styles["h2"]), p("uv sync --extra dev --extra osm --extra maps\nuv run lagos-spatial check-environment", styles["code"])]
    story += [p("Acquire and analyze", styles["h2"]), p("uv run lagos-spatial download-data\nuv run lagos-spatial evaluate --input data/raw/&lt;downloaded-file&gt;.geojson\nuv run lagos-spatial train --input data/raw/&lt;downloaded-file&gt;.geojson --k 3 --justification \"Explain metric and map tradeoffs.\"", styles["code"])]
    story += [p("Inspect an experiment", styles["h2"]), p("uv run lagos-spatial report --experiment artifacts/experiments/&lt;run-id&gt;\nuv run lagos-spatial generate-maps --input artifacts/experiments/&lt;run-id&gt;/clustered.gpkg --boundary artifacts/experiments/&lt;run-id&gt;/boundary.gpkg", styles["code"])]
    story += [p("Verification at report time", styles["h2"]), p("Ruff lint, mypy, and 9 pytest tests passed in the Windows development environment. The end-to-end test exercises validation, evaluation, model fitting, report generation, and map/GIS output with synthetic fixtures. The package source distribution and wheel built successfully. No live Overpass request is made by CI.", styles["body"])]
    story += [p("A run records the input and boundary fingerprints, analysis CRS, configuration, K choice and justification, estimator, labels, centroids, metrics, quality report, and generated figures. Source data and full experiments are gitignored; the README figures and this report are shareable project documentation.", styles["body"]), PageBreak()]

    # Pages 13–15: all 15 actual workflow screenshots.
    names = [
        "Repository architecture", "Environment verification", "Data acquisition",
        "Initial raw data", "Data cleaning", "Geographic validation",
        "Exploratory analysis", "K-Means training", "Candidate K selection",
        "Evaluation results", "Final spatial clusters", "Business-density analysis",
        "GIS exports", "Test execution", "Final report",
    ]
    for start in range(0, 15, 5):
        story += heading(f"Workflow screenshots · {start + 1:02d}–{start + 5:02d}", styles)
        story += [p("Browser captures of the evidence gallery populated with actual project outputs. The environment and test screenshots show command output from capture time.", styles["small"]), Spacer(1, 4)]
        cells = []
        for idx in range(start, start + 5):
            shot = SHOTS / f"{idx + 1:02d}-{'-'.join(names[idx].lower().split())}.png"
            if not shot.exists():
                # Match the hand-maintained descriptive names in the evidence folder.
                shot = SHOTS / sorted(SHOTS.glob(f"{idx + 1:02d}-*.png"))[0].name
            cells.append(screen_cell(shot, idx + 1, names[idx], styles, 3.3 * inch))
        rows = [[cells[i], cells[i + 1] if i + 1 < len(cells) else ""] for i in range(0, len(cells), 2)]
        gallery = Table(rows, colWidths=[3.38 * inch, 3.38 * inch], hAlign="CENTER")
        gallery.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "TOP"), ("ALIGN", (0, 0), (-1, -1), "CENTER"), ("LEFTPADDING", (0, 0), (-1, -1), 2), ("RIGHTPADDING", (0, 0), (-1, -1), 2), ("TOPPADDING", (0, 0), (-1, -1), 3), ("BOTTOMPADDING", (0, 0), (-1, -1), 3)]))
        story += [gallery]
        if start < 10:
            story.append(PageBreak())

    return story


def main() -> None:
    setup_fonts()
    styles = make_styles()
    PDF.parent.mkdir(parents=True, exist_ok=True)
    doc = SimpleDocTemplate(
        str(PDF), pagesize=A4,
        rightMargin=0.62 * inch, leftMargin=0.62 * inch,
        topMargin=0.55 * inch, bottomMargin=0.62 * inch,
        title="LagosBiz Atlas: Product and Machine-Learning Report",
        author="LagosBiz Atlas contributors",
    )
    doc.build(build_story(styles), onFirstPage=page_decorator, onLaterPages=page_decorator)
    page_count = len(PdfReader(str(PDF)).pages)
    if page_count > 15:
        raise RuntimeError(f"PDF has {page_count} pages; limit is 15")
    print(f"Created {PDF} ({page_count} pages, {PDF.stat().st_size:,} bytes)")


if __name__ == "__main__":
    main()
