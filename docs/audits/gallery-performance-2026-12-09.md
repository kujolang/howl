# Gallery rendering performance

The gallery renderer builds each card fragment and joins the fragments once. Previously, appending each card copied the preceding gallery markup. Card order, escaping and format-specific links are unchanged.

Three alternating samples rendered 1,800 synthetic cards in memory under Kujo 1.10.0 on Intel macOS. Against baseline cb7d598004cf7d00cfe52b724b08c41945bc8bdd, median render time dropped from 1,936.88 ms to 807.27 ms, a 58.3% reduction. Every run produced 698,756 bytes with the same SHA-256. This measures the gallery renderer on a large input, excluding manifest, asset and filesystem work.

Both revisions passed `tests/verify.sh`, including 106 unit checks, CLI/filesystem regression checks, 48 SVG wrapping layouts, golden output, escaping, no-op rebuilds and 64 fuzz cases.
