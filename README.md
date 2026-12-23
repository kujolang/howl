# Howl

[![Version](https://img.shields.io/badge/version-1.2.1-black)](https://github.com/kujolang/howl)
[![License](https://img.shields.io/badge/license-MIT-lightgrey)](LICENSE)
[![built with Kujo](https://img.shields.io/badge/built%20with-Kujo-white.svg)](https://github.com/kujolang/kujo)

> Turn small Kujo examples into reviewable showcase artifacts.

Howl reads a manifest of *showcase cards* plus the real example files they
reference, and renders each card to **SVG**, **Markdown**, and **HTML**, along
with a static **gallery** (`index.html`). The output is usable in X.com drafts,
launch announcements, README sections, landing pages, blog posts, docs, GitHub
discussions, release notes, demo galleries, and agent-handoff examples.

Howl is **fully offline and deterministic** — the same inputs produce stable
outputs, so artifacts are safe to commit, diff, and review.

For contributor and agent sweeps, prioritize copyable examples over tests:
examples should model the most token-efficient idioms we want agents to
imitate.

| | |
| --- | --- |
| **Status** | v1.2.1 — stable |
| **Runtime** | The [Kujo](https://github.com/kujolang/kujo) interpreter (Howl is written in Kujo) |
| **Dependencies** | None. No network, no package registry, no external services |
| **Tests** | 106 assertions plus deterministic release regression, `./tests/run.sh` |
| **License** | MIT |

---

## Table of contents

- [Why Howl](#why-howl)
- [Readiness](#readiness)
- [What Howl does not do](#what-howl-does-not-do)
- [Install](#install)
- [Quick start](#quick-start)
- [Command reference](#command-reference)
- [Manifest reference](#manifest-reference-howljson)
- [Example file handling](#example-file-handling)
- [Caption generation](#caption-generation)
- [Output artifacts](#output-artifacts)
- [Exit codes](#exit-codes)
- [Use in CI](#use-in-ci)
- [Security & privacy](#security--privacy)
- [Architecture](#architecture)
- [Kujo ethos](#kujo-ethos)
- [Limitations](#limitations)
- [Development](#development)
- [Contributing](#contributing)
- [License](#license)

---

## Why Howl

Good examples sell a language. But turning a working snippet into something
shareable usually means hand-building cards in a design tool, copy-pasting code,
and re-doing it every time the example changes. That work is tedious, drifts out
of sync with the source, and quietly invites embellished claims.

Howl makes the example the source of truth. You keep real `.kujo` files in your
repo, describe them once in a manifest, and regenerate every artifact with one
command. Because rendering is deterministic and claim-free, what ships is
exactly what your code does — nothing invented, nothing stale.

## Readiness

Howl is release-ready for its intended local scope: an offline, deterministic CLI
that turns trusted project examples and manifest metadata into reviewable,
committable showcase artifacts. It is suitable for local workflows, CI gates,
release prep, documentation pipelines, and language-marketing repositories that
want stable output with no network or service dependency.

That does not make Howl an enterprise platform in the broad sense. It is not a
multi-tenant service, scheduler, CMS, poster, analytics product, package
manager, or semantic Kujo verifier. Its strength is narrower and sharper: small
inputs, clear validation, safe output escaping, portable static artifacts, and
behavior covered by tests.

## What Howl does **not** do

These are deliberate, permanent boundaries:

- It does **not** post to social media or schedule anything.
- It does **not** call AI/LLM or any network APIs — it never opens a socket.
- It does **not** invent claims: only fields present in your manifest are
  rendered. No benchmarks, adoption numbers, or comparisons are ever fabricated.
- It does **not** validate Kujo *semantics* — it renders your files as text.
- It does **not** replace Trail, Scout, PatchBrief, RunLedger, ChangeBudget,
  SignalCheck, Eval, Spec, ShipCheck, or Concord.

## Install

Howl requires Kujo 1.3.1 or newer with `write_file_atomic`, `read_file_beneath`,
and `read_binary_file_beneath`. Set `KUJO` to the qualified binary.

After registry enrollment, install the global command with Kennel 1.1.0 or newer.

```bash
kennel tool install howl@1.2.1
howl version
```

Use `kennel add howl@1.2.1` for a project dependency. To run from source:

```bash
git clone --branch v1.2.1 https://github.com/kujolang/howl.git howl
cd howl

# Run via the bundled launcher:
./bin/howl help

# …or invoke the entrypoint directly:
kujo run howl.kujo -- help
```

To use `howl` from anywhere, symlink the launcher onto your `PATH`:

```bash
ln -s "$PWD/bin/howl" /usr/local/bin/howl
```

> The launcher preserves your working directory, so `howl` always resolves
> `howl.json` and output paths relative to where you invoke it.

## Quick start

```bash
howl init        # scaffold howl.json + examples/ (never overwrites)
howl validate    # check the manifest and that referenced files exist
howl list        # list the cards
howl render      # write dist/howl/*.{svg,md,html} + index.html
```

Open `dist/howl/index.html` in any browser — no server, no network, no build
step.

### Canonical examples

The root `examples/*.kujo` files are the canonical, copyable examples rendered
by `howl.json`. Their expected outputs are:

| Example | Expected output |
| --- | --- |
| `examples/clear-intent.kujo` | `Ready, agent` |
| `examples/safe-refactor.kujo` | `10` |
| `examples/agent-handoff.kujo` | `review` |

`tests/` contains fixtures and output contracts, not style examples to copy.
`dist/howl/` is generated render output and is ignored; regenerate it with
`howl render` instead of editing it by hand.

## Command reference

| Command | Description |
| --- | --- |
| `howl init` | Scaffold `howl.json` and `examples/` with one starter card. Skips existing files unless `--force`. |
| `howl validate` | Validate the manifest and that every referenced file exists. |
| `howl list` | List cards: id, title, file, concepts. |
| `howl show <id>` | Print one card's metadata and a code preview. |
| `howl caption <id>` | Print a deterministic share caption (`--platform x` for an X.com-bounded variant). |
| `howl render` | Render all cards to the output directory. |
| `howl help` | Show usage. |
| `howl version` | Show the version. |

Use `--` before a card ID beginning with `--`, for example
`howl show -- --format` or `howl caption --platform x -- --format`.
Put options before the separator; tokens after it are literal arguments.

### Options

| Option | Applies to | Default | Meaning |
| --- | --- | --- | --- |
| `--manifest PATH` | all | `howl.json` | Manifest file to read. |
| `--out DIR` | `render` | `dist/howl` | Output directory. |
| `--format FMT` | `render` | `all` | One of `all`, `svg`, `html`, `markdown`. |
| `--platform x` | `caption` | – | X.com-friendly caption, trimmed to 280 chars on a word boundary. |
| `--max-code-lines N` | `render`, `show` | `40` | Code lines per card before truncation. |
| `--max-output-lines N` | `render`, `show` | `20` | Expected-output lines per card before truncation. |
| `--force` | `init` | off | Allow `init` to overwrite existing files. |

```bash
# Render only SVGs for a specific manifest into a custom directory:
howl render --manifest ./showcase/howl.json --out ./public/cards --format svg
```

## Manifest reference (`howl.json`)

```json
{
  "project": {
    "name": "Kujo",
    "tagline": "Programming language for AI-native software",
    "url": ""
  },
  "theme": { "name": "minimal", "mode": "light" },
  "cards": [
    {
      "id": "clear-intent",
      "title": "Clear intent over boilerplate",
      "tagline": "Kujo favors code that humans and agents can continue safely.",
      "file": "examples/clear-intent.kujo",
      "language": "kujo",
      "concepts": ["clear intent", "agent-readable code", "low-noise syntax"],
      "expected_output": "Ready, agent",
      "caption": "AI-native software needs code that explains intent without burying it in ceremony.",
      "cta": "Kujo: programming language for AI-native software."
    }
  ]
}
```

**Required card fields:** `id`, `title`, `file`.

**Optional card fields:** `tagline`, `language`, `concepts`, `expected_output`,
`caption`, `cta`, `notes`, `url`, `variant`, `label`, `background_image`,
`font_file`, `alt`, `show_border`, `show_url`, `transparent`.

**Validation rules:**

- The manifest must be a regular file containing a JSON object, and `cards`
  must be an array. Symlinks to regular manifest files are supported; directories,
  named pipes and devices are rejected before reading.
- `id` must be unique across cards and use 1–196 characters from `a-z`,
  `0-9`, `-`, and `_`. The limit leaves room for the filename extension
  and atomic write suffix. `index` is reserved for the gallery.
- Required fields must be strings; `title` must not be empty.
- Optional string fields must be strings when present; `concepts` must be an
  array of strings when present.
- The referenced `file`, `background_image`, and `font_file` paths must exist
  and name regular files within the manifest directory tree, including symlink
  targets. In-tree symlinks remain supported. Each input file and generated
  artifact is subject to Kujo’s 8 MiB file I/O limit. Embedded assets expand
  during Base64 encoding, so the resulting SVG can reach that limit first.
- Missing optional fields never fail rendering.
- Invalid manifests produce a clear, itemized list of every problem at once.

Manifest `file` paths are resolved relative to the manifest's own directory and
cannot escape that directory tree, so a manifest is portable as long as its
examples travel with it.

### Branded social cards

Set `variant` to `social` to render a 1200×630 SVG intended for link-preview
images. The page, tool, or post `title` is rendered in the supplied local mono
font over the supplied local background image. Both assets are embedded as data
URLs, so the generated SVG remains self-contained and offline-safe.

```json
{
  "id": "shipcheck",
  "title": "ShipCheck",
  "tagline": "Release readiness, made explicit.",
  "file": "examples/social-card.txt",
  "variant": "social",
  "label": "ecosystem tool",
  "url": "kujolang.ai/ecosystem/shipcheck/",
  "background_image": "assets/images/shipcheck.webp",
  "font_file": "assets/fonts/DepartureMono-Regular.woff2",
  "alt": "ShipCheck social preview: Release readiness, made explicit."
}
```

Social cards show the thin inset border and destination URL by default. Set
`show_border` or `show_url` to `false` per card when the publishing surface
already supplies enough framing or overlays the destination URL itself. Set
`transparent` to `true` for an overlay-only SVG with no embedded background,
fallback fill, wash, or grain. When `alt` is present, the SVG includes escaped
`title`/`desc` metadata and an accessible `role="img"` label relationship.

Howl emits SVG by design. If a social network requires PNG or JPEG, rasterize
the generated 1200×630 SVG with the image tooling already used by your site or
publishing pipeline.

## Example file handling

Howl reads `.kujo`, `.md`, `.txt`, and any other text file a card references. It
preserves indentation, escapes content safely for rendered markup, adapts
Markdown code fences when examples contain backticks, and truncates oversized
examples with an honest on-card notice rather than silently dumping them:

| Limit | Default | Override |
| --- | --- | --- |
| Code lines per card | 40 | `--max-code-lines N` |
| Code characters per card | 4000 | — |
| Expected-output lines | 20 | `--max-output-lines N` |

## Caption generation

Captions are deterministic — the same card always produces the same text. No AI,
no randomness, no invented claims.

1. If a card has an explicit `caption`, Howl uses it verbatim.
2. Otherwise it builds one from `title` + `tagline`.
3. A call-to-action is appended from the card's `cta`, falling back to the
   project name + tagline.

`--platform x` trims captions longer than 280 characters on a word boundary.
Existing line breaks are preserved. **Howl only formats text; it never posts.**

```text
Clear intent over boilerplate.

Kujo favors code that humans and agents can continue safely.

Kujo: programming language for AI-native software.
```

## Output artifacts

`howl render` writes to `dist/howl/` (or `--out`):

| File | Purpose |
| --- | --- |
| `<id>.md` | Portable Markdown for READMEs, blogs, and discussions. |
| `<id>.html` | Standalone page with embedded CSS and no remote assets. |
| `<id>.svg` | 1600×900 showcase card, or 1200×630 for `variant: "social"`; no external assets. |
| `index.html` | Static gallery linking every card's three artifacts. |

Every artifact is self-contained, works with no network access, and has all
card-derived text escaped before output.

## Exit codes

| Code | Meaning |
| --- | --- |
| `0` | Success. |
| `1` | A usage error, an invalid manifest, or an unknown command. |

This makes `howl validate` and `howl render` safe to gate a build on.

## Use in CI

Because Howl is offline and deterministic, it drops cleanly into a pipeline —
validate on every change, and optionally fail if regenerated artifacts drift
from what's committed:

```bash
#!/usr/bin/env bash
set -euo pipefail

howl validate                       # fail the build on a broken manifest
howl render --out dist/howl         # regenerate artifacts

# Optional: ensure committed artifacts are up to date.
git diff --exit-code dist/howl
```

## Security & privacy

- **No network.** Howl never opens a connection; artifacts reference no remote
  fonts, scripts, or stylesheets.
- **Output is escaped.** All untrusted card content (titles, code, concepts,
  project name) is escaped before it reaches HTML/SVG, and manifest prose is
  escaped in Markdown. Example text containing `<script>`, `&`, quotes, or code
  fences cannot break out of the intended artifact structure.
- **Manifest paths are contained.** Example files stay within the manifest
  directory tree; traversal and escaping symlink targets are rejected. Reads use
  descriptor-relative, no-follow access after resolving in-tree symlinks.
- **Output paths are guarded.** Render output rejects blank, root, current
  directory, traversal, and ambiguous paths before writing.
- **Writes preserve old files on failure.** Changed artifacts use atomic file
  replacement; identical files keep their mtimes. Existing artifact symlinks
  (including dangling links) and non-files are rejected before rendering. `init` uses atomic no-overwrite creation unless
  `--force` is supplied. Both init destinations are checked before either file
  is replaced, so an invalid manifest destination preserves the existing example.
  The output directory and its ancestors must be trusted;
  a render is atomic per file, not a transaction across the whole gallery.
- **Launcher imports are isolated.** `bin/howl` loads Howl modules from its own
  repository before restoring the caller's working directory. Prefer the
  launcher when working in another repository; direct `kujo run` retains the
  runtime's module search rules.
- **Options fail clearly.** Missing option values, invalid formats, invalid
  caption platforms, unknown flags, and non-positive line limits stop with
  friendly `howl:` errors.
- **No telemetry.** Howl collects nothing and phones home to no one.

## Architecture

```
howl.kujo              entrypoint: main(args()) -> exit(code)
bin/howl               bash launcher (uses `kujo` by default, preserves cwd)
src/
  util.kujo            escaping, ids, line-shaping, errors (pure, no I/O)
  manifest.kujo        load + validate + build the card data model
  caption.kujo         deterministic captions (+ X.com bounded variant)
  render_md.kujo       Markdown renderer
  render_html.kujo     standalone HTML renderer (embedded CSS)
  render_svg.kujo      1600x900 showcase + 1200x630 social SVG renderer
  gallery.kujo         static index.html
  cli.kujo             argv parsing, command dispatch, file output
tests/                 filesystem-isolated test harness + runner
examples/              example .kujo files for the starter manifest
```

The manifest is parsed and validated into one flat dict per card — metadata plus
the example's (already-truncated) code. The three renderers are pure functions
`(card, project) -> string` with no I/O, which keeps them small and trivially
testable. `cli.kujo` owns argv, stdout, and artifact writes; `manifest.kujo` owns input
reads. List/caption commands validate every reference without loading example
or asset contents; show loads only the selected example. Render processes one
full card at a time and retains only metadata for the gallery. SVG rendering
loads fonts only for social cards, and backgrounds only for opaque social
cards. Unused asset references still undergo path/existence validation.
Direct `build_card`/`build_cards` callers continue to receive all embedded assets.

## Kujo ethos

Howl is built to showcase — and to embody — the Kujo ethos:

> Kujo is an AI-native programming language focused on clear intent, low-noise
> code, and safe agent collaboration. Prefer semantic clarity over mechanical
> repetition. Keep code explicit, testable, and easy to diff. Favor small,
> obvious primitives over clever abstractions. The best Kujo code should be
> durable, inspectable, token-efficient, and easy for the next developer or
> agent to continue.

The renderers are small and pure, the data model is one flat dict per card, and
every artifact is plain text you can read and diff.

## Limitations

- SVG layouts are fixed-size; text is wrapped and clipped to fit (it is not a
  full text-layout engine).
- Theming is intentionally minimal — one light showcase theme plus the
  background-backed `social` variant.
- Howl renders `.kujo` files as text; it does not run or type-check them.
- Inputs are local project files: each referenced file is limited to 8 MiB,
  matching the qualified runtime. Metadata and the manifest remain buffered;
  there is no promise of constant memory for arbitrarily large manifests.
- Local asset contents are embedded, not decoded or semantically validated.

## Development

Run the complete offline gate with `KUJO=/path/to/kujo ./tests/verify.sh`.
CI builds a pinned Kujo commit with locked Cargo inputs and runs that gate.
To update the runtime pin, verify the replacement locally before editing
`.github/workflows/verify.yml`. Intentional renderer changes require inspecting
artifact diffs before updating `tests/golden/` with `--update-golden`.

`python3 tests/benchmark.py` is an opt-in eight-card workload with five samples
per command; add `--workload unused-svg` to measure standard and transparent
SVG cards with unused assets, or `--workload long-svg` for long title/tagline
wrapping. It reports raw times, medians, and stdout bytes; it has no flaky
wall-clock CI threshold. See [the hardening audit](docs/audits/repository-hardening.md)
for measured results and compatibility details.


```bash
# Run the test suite (filesystem-isolated, no network):
./tests/run.sh      # 106 assertions

# Verify golden snapshots, escaping, fuzz cases, contrast, and no-op rebuilds:
python3 tests/release_regression.py

# Lint every module:
for f in src/*.kujo howl.kujo tests/howl_test.kujo; do
  kujo check "$f" || exit 1
done
```

See [AGENTS.md](AGENTS.md) for a contributor/agent orientation guide and
[docs/session-notes.md](docs/session-notes.md) for build notes and decisions.

## Contributing

Howl is intentionally small. Before adding a feature, check it against
[What Howl does not do](#what-howl-does-not-do) — scope creep toward a poster,
a docs-site generator, or a network client will be declined. Bug fixes,
escaping hardening, renderer polish, and documentation are all welcome.

All changes must keep `kujo check` clean and `./tests/run.sh` green.

## License

MIT — see [LICENSE](LICENSE).
