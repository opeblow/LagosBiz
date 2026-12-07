# Research methodology

## Target and unit

The unit is one mapped OSM point or point representation of a mapped commercial
feature. OSM coverage reflects mapping activity and tagging practices as well as
business presence. Unnamed features are retained when geometry and location validate.

## Preparation and CRS

Input CRS must be declared. CSV coordinates are longitude/latitude in EPSG:4326.
Invalid coordinates, empty geometry, exact duplicate point geometry, repeated OSM
IDs, and points outside the study boundary are handled deterministically and reported.
Non-point features use representative points and that decision is recorded. Original
coordinates remain recoverable from the raw input. Coordinates are projected to
EPSG:32631 before distance-based methods. At Lagos longitudes, UTM 31N is within its
normal zone; local scale distortion remains possible and results should be understood
as approximate regional metric distances.

## K-Means and evaluation

For coordinates xᵢ in projected metres, K-Means minimizes
`Σᵢ minⱼ ||xᵢ − μⱼ||²`. It uses k-means++ initialization, 20 restarts, a recorded
random seed, and Lloyd's algorithm. K is an input choice rather than an automatically
declared scientific truth. Evaluate a candidate range with inertia (elbow), silhouette
(higher is better), Davies–Bouldin (lower is better), and Calinski–Harabasz (higher is
better). Silhouette is seeded and sampled for memory control. These are internal
geometric indices; they are not classification accuracy or independent validation.
Inspect cluster size imbalance, category patterns, maps, repeat seeds, and resampling
before making a substantive K choice.

The training record also compares partitions across independent random initializations
and across seeded 80% subsamples. For the latter, each subsample-fitted model predicts
all observations and pairwise adjusted Rand scores compare those full-data partitions.
These are sensitivity diagnostics for the observed dataset, not independent external
validation.

DBSCAN is a limited contrast: it finds density-connected groups and noise, unlike
K-Means' fixed number of centroid regions. Its epsilon and minimum points are
distance-dependent and must be reported; it is not a replacement primary model.

## Density

Counts on aligned square metric cells describe mapped-feature concentration, and
counts divided by cell area permit area-normalized comparison. Density differs from
K-Means partitioning. Low mapped representation must not be called underserved.

