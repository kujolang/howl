# Howl 1.2.1

This release bounds reads for manifests and existing artifacts, checks portable filename lengths, and creates output files atomically. The renderer escapes Markdown block markers, handles long code fences, and joins gallery fragments in one pass.

Run `KUJO=/path/to/kujo ./tests/verify.sh` from a checkout of the tag to reproduce the offline checks with Kujo 1.11.0.
