# Selective outcome verification — Stage 13T15 computational candidate

This directory preserves the later eight-dataset reproducibility package for research on sharp comparative interval-score bounds and selective outcome verification. It does not replace the earlier v6.0.0 software DOI or any historical GitHub release. No new release tag, DOI, journal submission, acceptance or publication is claimed.

## What's included

A losslessly encoded copy of the archived computational supplement, containing Python code, pinned dependencies, source retrieval instructions and checksums, split hashes, aggregate metric/path records, exact-arithmetic checks, manuscript-table data and audit results. Raw third-party datasets, the manuscript PDF, private author review and personal submission metadata are **not included**. One educational dataset (STAR98) was excluded from this candidate's refits because its reuse authorization had not been confirmed; the restriction itself was decided after earlier results were known. The eight retained tasks, seed indexing and model settings are unchanged. Source-specific notices are inside DATA_ATTRIBUTION.md. Confirm applicable rights and source conditions when retrieving data.

## Reconstruct and verify

Download or clone this repository, navigate to this directory, and run:

```sh
python reassemble.py
```

Windows users may use `py reassemble.py`. The script verifies every encoded and decoded segment, reconstructs the ZIP, verifies the final checksum and tests all 99 internal file hashes. Then extract the reconstructed ZIP and follow its README.

- Archive bytes: 2,731,461
- SHA-256: `edcc3ea5033a8ba8b122bfe49621b9925d31d932c91024b7159408fd255ddf17`
- [Reconstruction script](reassemble.py)
- [Segment checksum manifest](archive_manifest.json)
- Twelve Base64 text segments: [archive.part01.b64](archive.part01.b64) · [archive.part02.b64](archive.part02.b64) · [archive.part03.b64](archive.part03.b64) · [archive.part04.b64](archive.part04.b64) · [archive.part05.b64](archive.part05.b64) · [archive.part06.b64](archive.part06.b64) · [archive.part07.b64](archive.part07.b64) · [archive.part08.b64](archive.part08.b64) · [archive.part09.b64](archive.part09.b64) · [archive.part10.b64](archive.part10.b64) · [archive.part11.b64](archive.part11.b64) · [archive.part12.b64](archive.part12.b64)

All twelve uploaded encoded segments were read back from GitHub and matched the corresponding local segments exactly. A local reconstruction with the provided script matched the original ZIP byte for byte. This is an upload and reconstruction validation, not a fresh remote-source acquisition or independent scientific replication.

## Verified computational scope

| Quantity | Count |
|---|---:|
| Retained public regression tasks | 8 |
| Usable source observations | 46,162 |
| Matched missingness scenarios | 360 |
| Main, sensitivity and decision-challenge metric records | 49,800 |
| Acquisition paths | 9,960 |
| Reconciled manuscript table cells | 206 |
| Observed incorrect strict certificates | 0 |

At the primary setting (50% missingness, 25% verification), paired-gap ordering reduced mean identification width by 43.44% and certified a strict ranking in 11.67% of scenarios. Adaptive directional ordering required 60.74% of missing outcomes on average to first strict certification, compared with 64.77% for gap ordering. These are descriptive results under retrospective masking and valid support assumptions. They do not establish universal policy dominance, measured error rates in deployment, or independent replications across repeated masks/seeds.

Same-environment model refits used cached hash-verified source files and matched retained metric records within numerical tolerance. Categorical outputs matched exactly. See the internal stage15/results records and earlier mathematical audits for scope and limitations. No genuinely missing outcomes were recovered.

## Citation and anonymity

The historical version-specific DOI [10.5281/zenodo.25306332](https://doi.org/10.5281/zenodo.25306332) pertains to the earlier v6.0.0 software deposit, **not** this later snapshot. Do not cite that DOI as containing Stage 13T15.

This is an identified public repository; it must not be linked in a double-blind submission where author identity would be revealed. Use a separately prepared anonymous supplement in the review system. Original author-owned repository materials are subject to the repository's existing license; third-party source terms remain applicable. No further rights clearance is implied.
