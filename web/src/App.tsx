import {
  Activity,
  ArrowDownRight,
  ArrowRight,
  ArrowUpRight,
  Building2,
  Check,
  ChevronDown,
  Compass,
  Database,
  ExternalLink,
  Info,
  Layers,
  MapPin,
  Menu,
  Minus,
  MousePointer2,
  Plus,
  ShieldCheck,
  X,
} from "lucide-react";
import { useMemo, useState } from "react";
import { Link, NavLink, Route, Routes, useSearchParams } from "react-router-dom";
import { useApi } from "./api";
import { explainAssignment } from "./model";
import type {
  BoundaryCollection,
  BusinessLocation,
  Category,
  Cluster,
  DensityCollection,
  LocationPage,
  PatternResponse,
  Summary,
} from "./types";

const SNAPSHOT_LABEL = "7 DEC 2026";
const CATEGORY_COLORS: Record<string, string> = {
  bank: "#d66a42",
  restaurant: "#e9b11c",
  supermarket: "#218276",
  pharmacy: "#67835d",
  hotel: "#55708c",
  other_commercial: "#98775a",
};
const CLUSTER_COLORS = ["#dfaa1b", "#217e73", "#d56543", "#56718c", "#98775a"];

function Logo() {
  return (
    <Link className="brand" to="/" aria-label="LagosBiz Atlas home">
      <span className="brand-mark" aria-hidden="true">
        <MapPin size={24} strokeWidth={2.5} />
        <i />
      </span>
      <span className="brand-word">lagos<span>biz</span></span>
      <span className="brand-divider" />
      <span className="brand-product">ATLAS</span>
    </Link>
  );
}

function Header() {
  const [open, setOpen] = useState(false);
  const navItems = [
    ["Explore", "/explore"],
    ["Patterns", "/patterns"],
    ["Method", "/method"],
  ];
  return (
    <header className="site-header">
      <div className="header-inner">
        <Logo />
        <nav className={open ? "main-nav is-open" : "main-nav"} aria-label="Main navigation">
          {navItems.map(([label, to]) => (
            <NavLink key={to} to={to} onClick={() => setOpen(false)}>
              {label}
            </NavLink>
          ))}
          <a className="nav-data" href="https://www.openstreetmap.org/copyright" target="_blank" rel="noreferrer">
            Data & notes <ExternalLink size={14} />
          </a>
        </nav>
        <Link className="header-cta" to="/explore">
          Open the atlas <ArrowUpRight size={16} />
        </Link>
        <button
          className="menu-toggle"
          type="button"
          aria-label={open ? "Close navigation" : "Open navigation"}
          aria-expanded={open}
          onClick={() => setOpen(!open)}
        >
          {open ? <X size={22} /> : <Menu size={22} />}
        </button>
      </div>
    </header>
  );
}

function Footer() {
  return (
    <footer className="site-footer">
      <div className="footer-main">
        <Logo />
        <p>Places tell a story.<br />We make the pattern easier to see.</p>
        <div className="footer-links">
          <Link to="/explore">Explore</Link>
          <Link to="/patterns">Patterns</Link>
          <Link to="/method">Method</Link>
          <a href="https://www.openstreetmap.org/copyright" target="_blank" rel="noreferrer">OSM attribution</a>
        </div>
      </div>
      <div className="footer-bottom">
        <span>© {new Date().getFullYear()} LagosBiz Atlas</span>
        <span>Mapped with OpenStreetMap · Shared under ODbL</span>
        <span>Built for Lagos, with care.</span>
      </div>
    </footer>
  );
}

function App() {
  return (
    <div className="app-shell">
      <Header />
      <Routes>
        <Route path="/" element={<LandingPage />} />
        <Route path="/explore" element={<ExplorePage />} />
        <Route path="/patterns" element={<PatternsPage />} />
        <Route path="/method" element={<MethodPage />} />
        <Route path="*" element={<LandingPage />} />
      </Routes>
      <Footer />
    </div>
  );
}

function LandingPage() {
  const summary = useApi<Summary>("/api/summary");
  const pointPath = "/api/locations?limit=500";
  const locations = useApi<LocationPage>(pointPath);
  const boundary = useApi<BoundaryCollection>("/data/lagos-boundary.geojson");
  const data = summary.data;
  return (
    <main>
      <section className="landing-hero page-width">
        <div className="hero-copy">
          <div className="eyebrow"><span className="eyebrow-dot" /> A NEW VIEW OF LAGOS COMMERCE</div>
          <h1>Business has a <em>shape.</em><br />Let’s find it.</h1>
          <p className="hero-lede">
            LagosBiz Atlas turns mapped business locations into a clearer picture of where commerce gathers, how it differs, and what the map can—and can’t—tell us.
          </p>
          <div className="hero-actions">
            <Link className="button button-ink" to="/explore">Explore the map <ArrowRight size={18} /></Link>
            <Link className="text-link" to="/method">See how it works <ArrowDownRight size={17} /></Link>
          </div>
          <div className="hero-proof">
            <span className="proof-icon"><Database size={16} /></span>
            <span><b>{data ? formatNumber(data.snapshot.observations) : "—"} mapped places</b><small>OpenStreetMap snapshot · {data ? formatDate(data.snapshot.snapshot_date) : SNAPSHOT_LABEL}</small></span>
          </div>
        </div>
        <div className="hero-art-wrap">
          <div className="hero-stamp"><span>THE CITY,</span><br /><strong>IN POINTS.</strong></div>
          <div className="hero-art">
            <div className="hero-art-top"><span>01 / LAGOS STATE</span><span className="live-chip"><i /> RESEARCH SNAPSHOT</span></div>
            <div className="hero-map">
              <MapDrawing
                boundary={boundary.data}
                points={locations.data?.items ?? []}
                mode="clusters"
                compact
                selectedId={null}
                onSelect={() => undefined}
              />
              <div className="art-map-label art-label-lagos">LAGOS</div>
              <div className="art-map-label art-label-water">GULF OF GUINEA</div>
              <div className="map-scale"><span /> 20 km</div>
            </div>
            <div className="hero-art-bottom">
              <div><span>SPATIAL MODEL</span><b>K-MEANS / K=3</b></div>
              <div><span>COORDINATE SYSTEM</span><b>UTM 31N · METRES</b></div>
              <div className="north-mark">N <ArrowUpRight size={19} /></div>
            </div>
            <div className="hero-orbit orbit-one" />
            <div className="hero-orbit orbit-two" />
          </div>
          <div className="hero-note"><span className="note-line" /> A map of representation, not a census.</div>
        </div>
      </section>

      <section className="metric-strip page-width" aria-label="Research snapshot statistics">
        <div className="metric-intro"><span className="eyebrow">ONE SNAPSHOT</span><p>A useful place to begin.</p></div>
        <Metric value={data ? formatNumber(data.snapshot.observations) : "—"} label="mapped locations" note="Across six business groups" />
        <Metric value={data ? String(data.snapshot.k).padStart(2, "0") : "—"} label="spatial clusters" note="K-Means, seed 42" />
        <Metric value={data ? `${((data.snapshot.resampling_ari ?? 0) * 100).toFixed(0)}%` : "—"} label="resample agreement" note="Across repeated 80% samples" />
        <Link className="metric-link" to="/patterns" aria-label="View model patterns"><ArrowUpRight size={23} /></Link>
      </section>

      <section className="story-section page-width">
        <div className="section-heading">
          <div><div className="eyebrow">NOT JUST DOTS ON A MAP</div><h2>Three ways to<br /><em>read the city.</em></h2></div>
          <p>Good analysis starts with a better question. Atlas gives you a few honest ways to ask one.</p>
        </div>
        <div className="story-grid">
          <StoryCard number="01" icon={<MapPin size={22} />} title="Where are places mapped?" text="Move from a citywide view into the geography of individual shops, banks, pharmacies, and more." link="Explore locations" to="/explore" tone="saffron" />
          <StoryCard number="02" icon={<Layers size={22} />} title="What gathers together?" text="See how proximity-based K-Means groups locations, then inspect the size and shape of each group." link="Read the patterns" to="/patterns" tone="sage" />
          <StoryCard number="03" icon={<Activity size={22} />} title="Where is mapping denser?" text="Compare mapped counts per square kilometre. Lower map counts can mean less mapping—not fewer businesses." link="Explore density" to="/explore?layer=density" tone="clay" />
        </div>
      </section>

      <section className="black-panel page-width intelligence-panel">
        <div className="intelligence-copy">
          <div className="eyebrow eyebrow-light"><span className="eyebrow-dot" /> THE INTELLIGENCE, EXPLAINED</div>
          <h2>AI that shows<br />its <em>working.</em></h2>
          <p>K-Means is the machine-learning engine here. It compares distances between projected locations and groups nearby points around a shared centre. No mystery score. No invented demand forecast.</p>
          <Link className="button button-yellow" to="/method">See the model notes <ArrowRight size={17} /></Link>
        </div>
        <div className="intelligence-side">
          <div className="model-row"><span className="model-mark">K</span><div><small>PRIMARY MODEL</small><b>K-Means clustering</b></div><span className="model-check"><Check size={15} /></span></div>
          <div className="model-divider" />
          <div className="model-row"><span className="model-mark outline-mark"><Compass size={20} /></span><div><small>MEASURED IN</small><b>Projected metres · EPSG:32631</b></div></div>
          <div className="model-divider" />
          <div className="model-row"><span className="model-mark outline-mark"><ShieldCheck size={19} /></span><div><small>INTERPRETATION</small><b>Mapped pattern ≠ ground truth</b></div></div>
          <div className="model-footnote">Internal metrics describe geometry. They do not validate business activity in the field.</div>
        </div>
      </section>

      <section className="closing-cta page-width">
        <div className="closing-icon"><MapPin size={29} /></div>
        <div><div className="eyebrow">YOUR FIRST LOOK</div><h2>Get to know the<br /><em>places in the picture.</em></h2></div>
        <Link className="button button-ink" to="/explore">Open LagosBiz Atlas <ArrowUpRight size={17} /></Link>
      </section>
    </main>
  );
}

function Metric({ value, label, note }: { value: string; label: string; note: string }) {
  return <div className="metric"><div className="metric-value">{value}</div><b>{label}</b><small>{note}</small></div>;
}

function StoryCard({ number, icon, title, text, link, to, tone }: { number: string; icon: React.ReactNode; title: string; text: string; link: string; to: string; tone: string }) {
  return (
    <article className={`story-card ${tone}`}>
      <div className="story-card-top"><span className="story-icon">{icon}</span><span className="story-number">{number}</span></div>
      <h3>{title}</h3><p>{text}</p><Link to={to}>{link}<ArrowUpRight size={15} /></Link>
    </article>
  );
}

function ExplorePage() {
  const [searchParams, setSearchParams] = useSearchParams();
  const [category, setCategory] = useState("all");
  const [cluster, setCluster] = useState("all");
  const initialLayer = searchParams.get("layer");
  const [layer, setLayerState] = useState<"clusters" | "places" | "density">(
    initialLayer === "density" || initialLayer === "places" ? initialLayer : "clusters",
  );
  const [selected, setSelected] = useState<BusinessLocation | null>(null);
  const query = new URLSearchParams({ limit: "1000" });
  if (category !== "all") query.set("category", category);
  if (cluster !== "all") query.set("cluster", cluster);
  const locationPath = `/api/locations?${query.toString()}`;
  const locations = useApi<LocationPage>(locationPath);
  const summary = useApi<Summary>("/api/summary");
  const boundary = useApi<BoundaryCollection>("/data/lagos-boundary.geojson");
  const density = useApi<DensityCollection>("/api/density?limit=800");
  const categories = summary.data?.categories ?? [];
  const visibleCount = locations.data?.items.length ?? 0;
  const assignment = selected && summary.data
    ? explainAssignment(selected, summary.data.clusters)
    : null;
  const setLayer = (value: "clusters" | "places" | "density") => {
    setLayerState(value);
    if (value === "clusters") setSearchParams({});
    else setSearchParams({ layer: value });
  };

  return (
    <main className="page-main page-width explore-page">
      <PageIntro index="ATLAS / 01" title={<>The map is<br /><em>yours to read.</em></>} description="Filter the mapped places, switch the lens, and see how business locations fall across Lagos State." />
      <div className="explore-toolbar">
        <div className="filter-block">
          <span className="toolbar-label">SHOW ME</span>
          <label className="select-wrap"><Building2 size={17} /><select value={category} onChange={(event) => { setCategory(event.target.value); setSelected(null); }} aria-label="Filter by business category"><option value="all">All categories</option>{categories.map((item) => <option key={item.slug} value={item.slug}>{item.label}</option>)}</select><ChevronDown size={15} /></label>
          <label className="select-wrap"><Layers size={17} /><select value={cluster} onChange={(event) => { setCluster(event.target.value); setSelected(null); }} aria-label="Filter by cluster"><option value="all">Every cluster</option>{summary.data?.clusters.map((item) => <option key={item.cluster_id} value={item.cluster_id}>Cluster {item.cluster_id + 1}</option>)}</select><ChevronDown size={15} /></label>
        </div>
        <div className="layer-switch" role="group" aria-label="Map layer">
          {["clusters", "places", "density"].map((key) => <button key={key} className={layer === key ? "layer-button active" : "layer-button"} onClick={() => setLayer(key as typeof layer)} type="button"><span className={`layer-symbol ${key}`} />{key === "places" ? "Locations" : key === "clusters" ? "AI clusters" : "Density"}</button>)}
        </div>
      </div>
      <div className="explore-layout">
        <section className="map-card" aria-label="Interactive Lagos business map">
          <div className="map-card-head"><div><div className="eyebrow">LAGOS STATE · NIGERIA</div><h2>{layer === "density" ? "Mapped density" : layer === "places" ? "Mapped locations" : "Proximity clusters"}</h2></div><div className="map-record-count"><b>{formatNumber(visibleCount)}</b><span>places in view</span></div></div>
          {(locations.error || boundary.error || (layer === "density" && density.error)) && <ApiNotice message={locations.error ?? boundary.error ?? density.error ?? "Map data unavailable."} />}
          <MapDrawing
            boundary={boundary.data}
            points={locations.data?.items ?? []}
            density={density.data}
            mode={layer}
            selectedId={selected?.id ?? null}
            onSelect={setSelected}
          />
          <MapLegend mode={layer} categories={categories} />
          <div className="map-card-foot"><span><span className="foot-dot" /> {summary.data ? `Snapshot ${formatDate(summary.data.snapshot.snapshot_date)}` : `Snapshot ${SNAPSHOT_LABEL}`}</span><span>CRS · EPSG:4326 display / EPSG:32631 analysis</span><a href="https://www.openstreetmap.org/copyright" target="_blank" rel="noreferrer">© OpenStreetMap contributors</a></div>
        </section>
        <aside className="explore-rail">
          <div className="rail-heading"><span className="eyebrow">ON THIS MAP</span><span className="rail-status"><i /> DATA CONNECTED</span></div>
          {summary.data ? <>
            <div className="rail-stat"><span>Total mapped places</span><b>{formatNumber(summary.data.snapshot.observations)}</b></div>
            <div className="rail-stat"><span>Categories</span><b>{summary.data.categories.length}</b></div>
            <div className="rail-stat"><span>Model groups</span><b>{summary.data.clusters.length}</b></div>
            <div className="rail-rule" />
            <span className="eyebrow">BUSINESS MIX</span>
            <div className="category-bars">{categories.map((item) => <CategoryBar key={item.slug} category={item} total={summary.data!.snapshot.observations} onClick={() => setCategory(category === item.slug ? "all" : item.slug)} active={category === item.slug} />)}</div>
          </> : <LoadingOrError loading={summary.loading} error={summary.error} />}
          {selected && <div className="selected-place"><button aria-label="Close selected place" onClick={() => setSelected(null)}><X size={15} /></button><span className="eyebrow">SELECTED PLACE</span><b>{selected.business_name || "Unnamed mapped place"}</b><small>{labelCategory(categories, selected.category)} · Cluster {selected.cluster_id + 1}</small>{assignment && <div className="assignment-explain"><span>Why this group?</span><b>{assignment.assigned.toFixed(1)} km from its centre</b><small>Next closest centre: {assignment.next.toFixed(1)} km · Assigned to the nearest one.</small></div>}<a href={`https://www.openstreetmap.org/${selected.osm_id}`} target="_blank" rel="noreferrer">View OSM feature <ExternalLink size={13} /></a></div>}
          <div className="rail-caveat"><Info size={16} /><p>Counts describe mapped representation. They do not confirm a business is open or that an area lacks services.</p></div>
          {locations.loading && <div className="loading-inline">Refreshing map data…</div>}
        </aside>
      </div>
      <div className="below-map-note"><MousePointer2 size={16} /><span>Tip: select any dot to inspect its mapped name, category, cluster, and OpenStreetMap record.</span><Link to="/method">About the data <ArrowRight size={14} /></Link></div>
    </main>
  );
}

function CategoryBar({ category, total, onClick, active }: { category: Category; total: number; onClick: () => void; active: boolean }) {
  const share = total ? (category.feature_count / total) * 100 : 0;
  return (
    <button className={active ? "category-bar active" : "category-bar"} type="button" onClick={onClick}>
      <span className="category-bar-title"><i style={{ background: category.color }} />{category.label}<b>{formatNumber(category.feature_count)}</b></span>
      <span className="category-track"><i style={{ width: `${Math.max(share, 1.5)}%`, background: category.color }} /></span>
    </button>
  );
}

function MapDrawing({ boundary, points, density, mode, compact = false, selectedId, onSelect }: {
  boundary?: BoundaryCollection | null;
  points: BusinessLocation[];
  density?: DensityCollection | null;
  mode: "clusters" | "places" | "density";
  compact?: boolean;
  selectedId: number | null;
  onSelect: (point: BusinessLocation) => void;
}) {
  const [zoom, setZoom] = useState(1);
  const width = 1000;
  const height = compact ? 520 : 630;
  const bounds = { west: 2.65, east: 4.42, south: 6.31, north: 6.75 };
  const project = (lon: number, lat: number) => ({
    x: 60 + ((lon - bounds.west) / (bounds.east - bounds.west)) * 865,
    y: 48 + ((bounds.north - lat) / (bounds.north - bounds.south)) * 470,
  });
  const paths = (geometry: BoundaryCollection["features"][number]["geometry"]) => {
    const polygons: number[][][][] = geometry.type === "Polygon"
      ? [geometry.coordinates as number[][][]]
      : geometry.coordinates as number[][][][];
    return polygons.flatMap((polygon) => polygon.map((ring) => ring.map(([lon, lat], index) => {
      const point = project(lon, lat);
      return `${index === 0 ? "M" : "L"}${point.x.toFixed(2)},${point.y.toFixed(2)}`;
    }).join(" ") + " Z")).join(" ");
  };
  const densityPath = (geometry: DensityCollection["features"][number]["geometry"]) => {
    const polygons: number[][][][] = geometry.type === "Polygon"
      ? [geometry.coordinates as number[][][]]
      : geometry.coordinates as number[][][][];
    return polygons.flatMap((polygon) => polygon.map((ring) => ring.map(([lon, lat], index) => {
      const point = project(lon, lat);
      return `${index === 0 ? "M" : "L"}${point.x.toFixed(2)},${point.y.toFixed(2)}`;
    }).join(" ") + " Z")).join(" ");
  };
  const shown = compact ? points.slice(0, 260) : points;
  const ticks = [3.0, 3.4, 3.8, 4.2];
  return (
    <div className={compact ? "map-canvas compact-map" : "map-canvas"}>
      <svg viewBox={`0 0 ${width} ${height}`} role="img" aria-label="Map of business locations in Lagos State">
        <defs>
          <pattern id={compact ? "small-grid" : "atlas-grid"} width="34" height="34" patternUnits="userSpaceOnUse"><path d="M 34 0 L 0 0 0 34" fill="none" stroke="#b1b9a7" strokeOpacity=".28" strokeWidth=".7" /></pattern>
          <pattern id={compact ? "small-water" : "atlas-water"} width="17" height="17" patternUnits="userSpaceOnUse" patternTransform="rotate(30)"><path d="M 0 0 L 0 17" stroke="#8d9f96" strokeOpacity=".16" strokeWidth="1" /></pattern>
        </defs>
        <rect x="0" y="0" width={width} height={height} fill="#e8e8d9" />
        <rect x="0" y="0" width={width} height={height} fill={`url(#${compact ? "small-grid" : "atlas-grid"})`} />
        <path d="M0,526 C170,502 253,546 390,529 C535,511 695,561 1000,515 L1000,630 L0,630Z" fill="#d8dfd7" />
        <path d="M0,526 C170,502 253,546 390,529 C535,511 695,561 1000,515 L1000,630 L0,630Z" fill={`url(#${compact ? "small-water" : "atlas-water"})`} />
        <g transform={`translate(${430 * (1 - zoom)} ${330 * (1 - zoom)}) scale(${zoom})`}>
          {boundary?.features.map((feature, index) => <path key={`boundary-${index}`} d={paths(feature.geometry)} fill="#f5f1e7" fillRule="evenodd" stroke="#667b68" strokeWidth="2.2" vectorEffect="non-scaling-stroke" />)}
          {mode === "density" && density?.features.map((feature) => <path key={`density-${feature.id}`} d={densityPath(feature.geometry)} fill={densityColor(feature.properties.perKm2)} fillOpacity=".88" stroke="#f5f1e7" strokeWidth=".5" vectorEffect="non-scaling-stroke"><title>{feature.properties.featureCount} mapped places · {feature.properties.perKm2.toFixed(1)} per km²</title></path>)}
          {mode !== "density" && shown.map((point) => {
            const position = project(point.longitude, point.latitude);
            const fill = mode === "clusters" ? CLUSTER_COLORS[point.cluster_id % CLUSTER_COLORS.length] : CATEGORY_COLORS[point.category] ?? "#4b6556";
            const selectedPoint = selectedId === point.id;
            return <g key={point.id} className="map-point" onClick={() => onSelect(point)} role="button" tabIndex={0} aria-label={`${point.business_name || "Unnamed place"}, ${point.category}, cluster ${point.cluster_id + 1}`} onKeyDown={(event) => { if (event.key === "Enter" || event.key === " ") onSelect(point); }}>
              {selectedPoint && <circle cx={position.x} cy={position.y} r="8" fill="none" stroke="#191a16" strokeWidth="2" />}
              <circle cx={position.x} cy={position.y} r={compact ? 3.2 : 4.4} fill={fill} stroke="#fffdf7" strokeWidth="1.25"><title>{point.business_name || "Unnamed mapped place"} · {point.category} · Cluster {point.cluster_id + 1}</title></circle>
            </g>;
          })}
          <text x="472" y="592" className="water-label">GULF OF GUINEA</text>
          <text x="165" y="100" className="map-region-label">LAGOS STATE</text>
        </g>
        {zoom === 1 && ticks.map((tick) => <g key={tick}><line x1={project(tick, bounds.south).x} y1="524" x2={project(tick, bounds.south).x} y2="533" stroke="#465746" strokeWidth="1" /><text x={project(tick, bounds.south).x} y="550" className="axis-label" textAnchor="middle">{tick.toFixed(1)}°E</text></g>)}
        {!compact && <g className="north-arrow" transform="translate(914 68)"><text x="0" y="0">N</text><path d="M0 10 L-6 30 L0 25 L6 30 Z" /></g>}
        <g className="map-scale-svg" transform="translate(760 558)"><path d={`M0 0h${74 / zoom} M0 -4v8 M${74 / zoom} -4v8`} /><text x={37 / zoom} y="18" textAnchor="middle">{(20 / zoom).toFixed(0)} km</text></g>
      </svg>
      {!compact && <div className="map-zoom-controls" aria-label="Map zoom controls"><button type="button" aria-label="Zoom out" onClick={() => setZoom((value) => Math.max(1, value - 0.5))} disabled={zoom <= 1}><Minus size={15} /></button><span>{Math.round(zoom * 100)}%</span><button type="button" aria-label="Zoom in" onClick={() => setZoom((value) => Math.min(3, value + 0.5))} disabled={zoom >= 3}><Plus size={15} /></button><button className="zoom-reset" type="button" aria-label="Reset map zoom" onClick={() => setZoom(1)}>RESET</button></div>}
      {!boundary && <div className="map-loading">Loading the Lagos boundary…</div>}
      {mode === "clusters" && <div className="map-overlay-label"><i /> K-MEANS · K=3</div>}
      {mode === "density" && <div className="density-scale"><span>≤1</span><i /><i /><i /><i /><span>4+ places / km²</span></div>}
    </div>
  );
}

function densityColor(perKm2: number) {
  if (perKm2 <= 1) return "#eddb9c";
  if (perKm2 <= 2) return "#e6bc55";
  if (perKm2 <= 4) return "#d98848";
  return "#a9533b";
}

function MapLegend({ mode, categories }: { mode: string; categories: Category[] }) {
  if (mode === "density") return <div className="map-legend"><span className="legend-caption">1 KM GRID · MAPPED COUNT / CELL AREA</span><div className="legend-row">{[["#eddb9c", "≤ 1"], ["#e6bc55", "1–2"], ["#d98848", "2–4"], ["#a9533b", "4+"]].map(([color, label]) => <span key={label}><i style={{ background: color }} />{label}</span>)}</div></div>;
  if (mode === "clusters") return <div className="map-legend"><span className="legend-caption">K-MEANS CLUSTER</span><div className="legend-row">{CLUSTER_COLORS.slice(0, 3).map((color, index) => <span key={color}><i style={{ background: color }} />Cluster {index + 1}</span>)}</div></div>;
  return <div className="map-legend"><span className="legend-caption">BUSINESS CATEGORY</span><div className="legend-row category-legend">{categories.map((category) => <span key={category.slug}><i style={{ background: category.color }} />{category.label}</span>)}</div></div>;
}

function PatternsPage() {
  const patterns = useApi<PatternResponse>("/api/patterns");
  const locations = useApi<LocationPage>("/api/locations?limit=1000");
  const boundary = useApi<BoundaryCollection>("/data/lagos-boundary.geojson");
  const data = patterns.data;
  const topCluster = useMemo(() => data?.clusters.reduce((best, cluster) => cluster.member_count > best.member_count ? cluster : best, data.clusters[0]!) ?? null, [data]);
  return (
    <main className="page-main page-width patterns-page">
      <PageIntro index="ATLAS / 02" title={<>A few groups.<br /><em>One city.</em></>} description="K-Means looks for places that sit near one another. The clusters are useful lenses on this snapshot—not official districts or verdicts about a neighbourhood." />
      {data ? <>
        <section className="patterns-overview">
          <div className="patterns-visual">
            <div className="patterns-visual-head"><span className="eyebrow eyebrow-light">GEOGRAPHY / MODEL VIEW</span><span className="k-pill">K = {data.snapshot.k}</span></div>
            <MapDrawing boundary={boundary.data} points={locations.data?.items ?? []} mode="clusters" compact selectedId={null} onSelect={() => undefined} />
            <div className="patterns-visual-foot"><span>Distances measured in projected metres</span><span>{formatNumber(data.snapshot.observations)} observations</span></div>
          </div>
          <div className="patterns-score-card"><div className="eyebrow">THE MODEL, AT A GLANCE</div><div className="score-main">{data.snapshot.k}<span>groups</span></div><p>{data.snapshot.justification}</p><div className="score-detail"><span>Silhouette</span><b>{formatMetric(data.snapshot.silhouette)}</b></div><div className="score-detail"><span>Resample ARI</span><b>{formatMetric(data.snapshot.resampling_ari)}</b></div><Link className="text-link" to="/method">How to read these numbers <ArrowRight size={15} /></Link></div>
        </section>
        <section className="cluster-section">
          <div className="section-heading compact-heading"><div><div className="eyebrow">THE THREE CLUSTERS</div><h2>Each one has a<br /><em>different footprint.</em></h2></div><p>Dots share colour when K-Means assigns them to the same centroid. The shape comes from point locations alone.</p></div>
          <div className="cluster-grid">{data.clusters.map((item) => <ClusterCard key={item.cluster_id} cluster={item} total={data.snapshot.observations} index={item.cluster_id} topCluster={item.cluster_id === topCluster?.cluster_id} />)}</div>
        </section>
        <section className="honesty-panel"><span className="honesty-icon"><Info size={20} /></span><div><b>What the model does not know</b><p>It does not know whether a shop is open, how many people live nearby, what services residents need, or how complete OSM mapping is. Use the clusters to ask better questions; validate those questions with local evidence.</p></div><Link to="/method">Read limitations <ArrowUpRight size={15} /></Link></section>
      </> : <LoadingOrError loading={patterns.loading} error={patterns.error} />}
    </main>
  );
}

function ClusterCard({ cluster, total, index, topCluster }: { cluster: Cluster; total: number; index: number; topCluster: boolean }) {
  const percent = total ? (cluster.member_count / total) * 100 : 0;
  return (
    <article className="cluster-card">
      <div className="cluster-card-head"><span className="cluster-color" style={{ background: CLUSTER_COLORS[index % CLUSTER_COLORS.length] }} /><span>CLUSTER {String(index + 1).padStart(2, "0")}</span>{topCluster && <span className="largest-tag">LARGEST GROUP</span>}</div>
      <div className="cluster-count">{formatNumber(cluster.member_count)}<small>locations</small></div>
      <div className="cluster-share"><span>Share of mapped features</span><b>{percent.toFixed(1)}%</b></div>
      <div className="cluster-share-track"><i style={{ width: `${percent}%`, background: CLUSTER_COLORS[index % CLUSTER_COLORS.length] }} /></div>
      <div className="cluster-coordinates"><span>Centroid</span><b>{cluster.latitude.toFixed(3)}° N&nbsp; / &nbsp;{cluster.longitude.toFixed(3)}° E</b></div>
      {cluster.leadingCategories.length > 0 && <div className="cluster-tags">{cluster.leadingCategories.map((category) => <span key={category}>{category.replaceAll("_", " ")}</span>)}</div>}
    </article>
  );
}

function MethodPage() {
  const summary = useApi<Summary>("/api/summary");
  const data = summary.data;
  return (
    <main className="page-main page-width method-page">
      <PageIntro index="ATLAS / 03" title={<>Useful patterns.<br /><em>Clear boundaries.</em></>} description="An open workflow from OpenStreetMap features to a projected K-Means model. Every result is tied to a dated data snapshot and a documented set of assumptions." />
      <div className="method-banner"><div className="method-banner-mark"><span>HOW<br />IT<br /><i>WORKS</i></span></div><div><div className="eyebrow eyebrow-light">THE MACHINE-LEARNING PART</div><h2>From place<br />to <em>pattern.</em></h2><p>The system measures distance in metres, not raw latitude and longitude. It compares four internal scores, records a human K choice, and checks whether the grouping survives repeat runs.</p></div><div className="method-banner-k"><span>K</span><b>MEANS</b><small>UNSUPERVISED<br />CLUSTERING</small></div></div>
      <section className="method-flow">
        <div className="eyebrow">THE RESEARCH PATH</div>
        <div className="flow-steps">
          <FlowStep number="01" title="Collect" text="Tagged business locations and a community-mapped Lagos boundary from OSM." /><FlowStep number="02" title="Prepare" text="Check geometry, remove deterministic duplicates, keep valid unnamed places, and clip to Lagos." /><FlowStep number="03" title="Project" text="Transform WGS84 coordinates to UTM Zone 31N (EPSG:32631), in metres." /><FlowStep number="04" title="Compare" text="Inspect elbow, silhouette, Davies–Bouldin, Calinski–Harabasz, balance, and stability." /><FlowStep number="05" title="Interpret" text="Map cluster assignments alongside separate 1 km mapped-density cells." />
        </div>
      </section>
      <section className="method-detail-grid">
        <article className="method-detail"><div className="eyebrow">THE AI, WITHOUT THE FOG</div><h3>Distance in.<br /><em>Membership out.</em></h3><p>K-Means assigns each location to its closest centroid and updates the centroids to reduce within-group squared distance. We use k-means++ initialization, 20 starts, and a fixed random seed. The model is spatial and unsupervised: there are no target labels and no supervised prediction accuracy.</p><div className="formula">arg min Σᵢ minₖ ‖xᵢ − μₖ‖²</div></article>
        <article className="method-detail"><div className="eyebrow">FOUR CHECKS, ONE DECISION</div><h3>Scores help.<br /><em>They don’t decide.</em></h3><ul><li><b>Inertia</b><span>How tightly points sit around centroids; falls as K rises.</span></li><li><b>Silhouette</b><span>Within-group cohesion versus nearest other group.</span></li><li><b>Davies–Bouldin</b><span>Average similarity between each group and its closest rival.</span></li><li><b>Calinski–Harabasz</b><span>Between-group separation relative to within-group spread.</span></li></ul></article>
      </section>
      {data && <section className="snapshot-record"><div><div className="eyebrow">CURRENT SNAPSHOT</div><h2>A dated view,<br /><em>kept accountable.</em></h2><p>The model and metrics below belong to one retained OSM snapshot. A future download can produce different results as mapping changes.</p></div><div className="record-table"><RecordRow label="Retrieved" value={`${formatDate(data.snapshot.snapshot_date)} · OpenStreetMap`} /><RecordRow label="Observations" value={formatNumber(data.snapshot.observations)} /><RecordRow label="Categories" value={data.categories.map((item) => item.label).join(" · ")} /><RecordRow label="Projection" value={data.snapshot.analysis_crs} /><RecordRow label="Primary model" value={`K-Means · K=${data.snapshot.k} · seed 42`} /><RecordRow label="Silhouette" value={`${formatMetric(data.snapshot.silhouette)} · seeded sample`} /><RecordRow label="Resample agreement" value={`${formatMetric(data.snapshot.resampling_ari)} · five 80% samples`} /></div></section>}
      <section className="data-license"><div className="license-icon"><ShieldCheck size={22} /></div><div><b>Open data, with its obligations attached.</b><p>© OpenStreetMap contributors. The extracted locations and derived database are available under ODbL. Project source code has a separate MIT license. OSM coverage and tagging are uneven, so mapped counts are not a census.</p><a href="https://www.openstreetmap.org/copyright" target="_blank" rel="noreferrer">OpenStreetMap copyright & attribution <ExternalLink size={14} /></a></div></section>
    </main>
  );
}

function FlowStep({ number, title, text }: { number: string; title: string; text: string }) {
  return <article className="flow-step"><span className="flow-number">{number}</span><div><h3>{title}</h3><p>{text}</p></div></article>;
}

function RecordRow({ label, value }: { label: string; value: string }) {
  return <div className="record-row"><span>{label}</span><b>{value}</b></div>;
}

function PageIntro({ index, title, description }: { index: string; title: React.ReactNode; description: string }) {
  return <div className="page-intro"><div className="intro-label"><span className="eyebrow">{index}</span><span className="intro-rule" /></div><h1>{title}</h1><p>{description}</p></div>;
}

function ApiNotice({ message }: { message: string }) {
  return <div className="api-notice"><Info size={16} /><span>{message} Check that the local D1 migrations have been applied.</span></div>;
}

function LoadingOrError({ loading, error }: { loading: boolean; error: string | null }) {
  return <div className="loading-block">{loading ? <><span className="loading-mark" /><b>Reading the current snapshot</b><small>Connecting to the LagosBiz Atlas API</small></> : <><Info size={19} /><b>Analysis data could not be loaded</b><small>{error ?? "The API did not return a dataset."}</small></>}</div>;
}

function labelCategory(categories: Category[], slug: string) {
  return categories.find((category) => category.slug === slug)?.label ?? slug.replaceAll("_", " ");
}

function formatNumber(value: number) {
  return new Intl.NumberFormat("en-NG").format(value);
}

function formatMetric(value: number | null | undefined) {
  return value === null || value === undefined ? "—" : value.toFixed(3);
}

function formatDate(value: string) {
  const date = new Date(`${value.slice(0, 10)}T12:00:00Z`);
  return new Intl.DateTimeFormat("en-GB", { day: "2-digit", month: "short", year: "numeric", timeZone: "UTC" }).format(date).toUpperCase();
}

export default App;
