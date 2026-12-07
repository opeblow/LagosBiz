# Visual evidence

Fifteen stage screenshots cover repository architecture, environment verification, OSM
acquisition, raw data, cleaning, geographic validation, exploratory category analysis,
K-Means training, candidate-K selection, evaluation, final clusters, density, GIS exports,
test execution, and the final report. The README embeds each image with a short caption.

The captures are Chromium screenshots of [`workflow_evidence.html`](workflow_evidence.html),
which reads the real experiment files; environment and test panels contain output from
commands executed at capture time. They are not fabricated terminal images. The
three analytical PNG figures are in [`docs/figures`](../figures/). Complete GIS layers,
category maps, DBSCAN output, interactive map, and run record are under the gitignored
`artifacts/experiments/` and `artifacts/maps/` directories.

Regenerate the gallery and stage screenshots from the repository root with Python,
Playwright, and its Chromium browser installed:

```powershell
python docs/screenshots/capture_workflow_evidence.py
```

The tests use deterministic synthetic fixtures; the screenshots and research figures
use the dated 748-feature real OSM extract documented in the root README.
