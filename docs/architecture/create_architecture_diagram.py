"""Create the project architecture illustration used in the README and report."""

from pathlib import Path

import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch

ROOT = Path(__file__).resolve().parents[2]
OUTPUT = ROOT / "docs" / "figures" / "lagosbiz_atlas_architecture.png"


def main() -> None:
    fig, ax = plt.subplots(figsize=(14, 8), dpi=180)
    fig.patch.set_facecolor("#f3f7fa")
    ax.set_facecolor("#f3f7fa")
    ax.set_xlim(0, 14)
    ax.set_ylim(0, 8)
    ax.axis("off")

    navy = "#17324d"
    teal = "#087e8b"
    white = "#ffffff"
    muted = "#52677a"

    ax.text(0.55, 7.46, "LagosBiz Atlas", fontsize=25, weight="bold", color=navy)
    ax.text(
        0.58,
        7.05,
        "Reproducible geospatial machine-learning workflow",
        fontsize=12,
        color=muted,
    )

    def box(x: float, y: float, w: float, h: float, title: str, detail: str, color: str) -> None:
        patch = FancyBboxPatch(
            (x, y), w, h,
            boxstyle="round,pad=0.03,rounding_size=0.16",
            facecolor=white,
            edgecolor=color,
            linewidth=2,
        )
        ax.add_patch(patch)
        ax.text(x + 0.2, y + h - 0.38, title, fontsize=12, weight="bold", color=color, va="top")
        ax.text(
            x + 0.2,
            y + h - 0.82,
            detail,
            fontsize=9.3,
            color=muted,
            va="top",
            linespacing=1.45,
        )

    def arrow(
        start: tuple[float, float], end: tuple[float, float], label: str | None = None
    ) -> None:
        ax.add_patch(
            FancyArrowPatch(
                start,
                end,
                arrowstyle="-|>",
                mutation_scale=17,
                linewidth=1.8,
                color=teal,
                connectionstyle="arc3,rad=0.0",
            )
        )
        if label:
            midx = (start[0] + end[0]) / 2
            midy = (start[1] + end[1]) / 2 + 0.18
            ax.text(midx, midy, label, fontsize=8, ha="center", color=muted)

    box(
        0.55, 4.75, 2.55, 1.55, "DATA SOURCES",
        "OSM / Overpass\nGeoJSON · GeoPackage · CSV", navy
    )
    box(
        3.65, 4.75, 2.55, 1.55, "ACQUIRE & TRACE",
        "Boundary resolution\nRaw snapshot · query · hashes", teal
    )
    box(
        6.75, 4.75, 2.55, 1.55, "PREPROCESS & QA",
        "Quality checks\nDeduplicate · clip boundary\nProject to UTM 31N metres", teal
    )
    box(
        5.1, 2.7, 3.65, 1.5, "SPATIAL K-MEANS",
        "Candidate K · four internal metrics\nChosen K · stability · centroids", navy
    )
    box(
        9.25, 2.7, 4.15, 1.5, "COMPLEMENTARY ANALYSIS",
        "Category maps · DBSCAN baseline\n1 km mapped-feature density grid", navy
    )

    arrow((3.1, 5.55), (3.65, 5.55))
    arrow((6.2, 5.55), (6.75, 5.55))
    arrow((8.1, 4.75), (7.2, 4.2))
    arrow((8.3, 4.75), (11.1, 4.2))

    box(
        3.25, 0.95, 9.5, 1.25, "REPRODUCIBLE OUTPUTS",
        "Run metadata · quality and evaluation reports\n"
        "PNG/HTML maps · serialized model · GeoPackage GIS layers", teal
    )
    arrow((7.0, 2.7), (7.0, 2.2))
    arrow((11.2, 2.7), (11.2, 2.2))

    ax.text(
        0.58,
        0.35,
        "YAML configuration controls CRS, tags, random seed, candidate K range, "
        "and spatial-analysis settings.",
        fontsize=9.5,
        color=muted,
    )
    ax.text(
        0.58,
        0.08,
        "Mapped OSM representation is analyzed; it is not interpreted as a complete "
        "business census.",
        fontsize=8.6,
        color=muted,
    )
    fig.savefig(OUTPUT, bbox_inches="tight", facecolor=fig.get_facecolor())
    plt.close(fig)
    print(OUTPUT)


if __name__ == "__main__":
    main()
