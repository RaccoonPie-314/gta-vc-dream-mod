# Knowledge graph build handoff

## State

- Workspace: `vc-mod`
- Branch: `main`
- HEAD: `069bc17`
- Installed game build: unchanged; no build, install, or game launch was performed.
- Uncommitted: `graphify-out/` and this handoff.

## Delivered

- `graphify-out/graph.html`: aggregated interactive community view.
- `graphify-out/graph.json`: 36,586 nodes, 87,029 edges, 1,157 labeled communities.
- `graphify-out/GRAPH_REPORT.md`: audit report, god nodes, surprising connections, suggested questions, and integrity notes.
- `graphify-out/manifest.json`: incremental-update manifest.
- `graphify-out/cost.json`: extraction usage record.
- `graphify-out/.graphify_labels.json`: curated community labels.
- `graphify-out/.graphify_python` and `.graphify_root`: interpreter and scan-root state for later updates.

The full workspace scan covered 1,413 files. Structural extraction produced 32,698 nodes and 87,530 edges; semantic extraction covered all 369 document/image files and added 3,702 unique nodes and 4,997 edges. The final undirected build contains 36,586 nodes and 87,029 edges after deduplication and edge collapse.

## Verification and limits

- All 53 semantic chunks parsed successfully.
- Coverage entries exist for all 369 semantic files; every reported text file was read to its last line.
- `graph.json` parses and matches the reported node/edge counts.
- `graph.html` exists, contains a title, and was served successfully over local HTTP.
- Browser automation could not navigate to the preview, so interactive rendering was not verified in-browser.
- Graph health warning: 1,098 dangling-endpoint edges, 77 self-loop edges, 5,136 collapsed directed endpoint pairs, and 5,460 collapsed undirected endpoint pairs.
- AST parser warnings: 115 files had syntax errors and may be partially extracted; 102 code files yielded no symbols. `reVC/src/renderer/Font.cpp` required cp1252 decoding.
- Combined extraction usage was 152,276,260 tokens; the runtime exposed no input/output split.

## Next steps

1. Open `graphify-out/graph.html` and confirm the community view renders acceptably.
2. Use `/graphify query "<question>"` for codebase questions; the existing graph is reused rather than rebuilt.
3. After source changes, run `/graphify . --update`. Decide separately whether `graphify-out/` should be ignored or committed; it is currently untracked.

## Files not to touch

- Anything under `~/Games/VC/` or `~/Library/Application Support/reVC/`.
- `anim/cuts.img`, `anim/cuts.dir`, and `anim/ped.ifp` in the game install.
- Generated graph internals by hand; regenerate or update them through graphify.
