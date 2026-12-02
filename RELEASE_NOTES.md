# 1.11.0

Added compare --against-baseline for two saved baselines of one required expected dataset label. Source metadata is added only in this new mode; previous single-baseline JSON retains deterministic output across equivalent independent exports. Each side is independently validated; reports preserve source schemas, labels, shard IDs and truncation metadata without resampling or merging. Legacy missing truncation metadata is shown as unknown. Presence changes, path filters and exit gates reuse the existing comparison algorithm. Exit codes are 0/1/2.

Python 3.11+, standard library only, MIT licensed. Independent fresh-session diff review required before publication. See VALIDATION.md for this candidate's current checks.
