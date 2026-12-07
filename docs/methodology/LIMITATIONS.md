# Limitations and interpretation

- No empirical results are reported until a real boundary and business extract are processed.
- OSM business coverage, category tags, names, and geometries vary by neighborhood and
  mapper activity. Missing map features do not prove that businesses are absent.
- The default boundary is community-mapped OSM, not a legal administrative definition.
- K-Means assigns every record to a centroid and assumes Euclidean geometry; it can
  create misleading partitions for elongated, irregular, or strongly imbalanced data.
- Internal clustering scores do not establish a real-world business district or causal
  explanation. No independent labels currently provide external validation.
- OSM extractions are snapshots, not guaranteed complete inventories. API rate limits
  and completeness also vary over time.
- A business point dataset cannot support claims about service access, demand, or
  investment opportunity without independent population, transport, and field data.

