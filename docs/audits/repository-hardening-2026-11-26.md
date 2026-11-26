# Howl repository hardening

Baseline `caf57b3`. This pass reviewed the launcher, renderer, manifest and file handling, package metadata, and pinned verification workflow.

- Manifest reads resolve regular-file symlinks and use an 8 MiB descriptor-relative read. Existing artifact comparisons use the same bounded read without following the final path component. A destination observed as absent stays an atomic no-overwrite write.
- Card IDs leave space for the extension and Kujo’s atomic temporary filename on filesystems with a 255-byte component limit. A 197-character ID previously passed validation. The gate now checks that it fails validation and that a 196-character ID renders.
- Markdown prose escapes block and list markers. Fence detection scans runs of backticks and preserves established fence lengths. Code and expected-output previews avoid splitting the same input twice when truncating by line.
- On released Kujo 1.5.0 with macOS x86_64, median Markdown rendering for a 160,000-character Unicode fixture fell from 5,282 ms to 107 ms over three paired runs. A short fixture measured 105 ms and 106 ms over five pairs. The before and after output hashes matched for each fixture.
- The offline gate passed on released Kujo 1.3.1, 1.5.0, and 1.10.0. It covered 106 unit assertions, CLI/filesystem checks, 48 wrapping layouts, golden and no-op output, and 64 fuzz cases. A clean source archive validated and generated all ten artifacts.
