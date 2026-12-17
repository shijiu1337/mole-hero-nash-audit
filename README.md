# What Changes the Move? — Public Verification Artifacts

[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.25314913.svg)](https://doi.org/10.5281/zenodo.25314913)
[![ORCID](https://img.shields.io/badge/ORCID-0009--0007--1587--3807-A6CE39?logo=orcid&logoColor=white)](https://orcid.org/0009-0007-1587-3807)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)

Standalone, zero-dependency numerical verification artifacts accompanying the preprint:

> **What Changes the Move? Auditing Two-Ply Nash Search in a Simultaneous-Move RPG**  
> Ziming Liu · Guangxi Normal University · December 17, 2026  
> **Zenodo Preprint (PDF + Archived Artifacts):** https://doi.org/10.5281/zenodo.25314913  
> **Concept DOI (All Versions):** https://doi.org/10.5281/zenodo.25314912

## Scope Statement

All files in this repository concern strictly offline numerical verification of published experimental audit records. **No copyrighted game assets, client software, simulator binaries, model weights, or private match archives are included.**

## Repository Contents

| File | Description |
| :--- | :--- |
| `verify_audit.py` | Zero-dependency Python 3.10+ standard-library script implementing exact rational (`fractions.Fraction`) Bland-rule Simplex LP equilibrium solving to independently verify all four Opening 32, Turn 18 counterfactual controls and all `Phase B` latency summary statistics. |
| `opening32_audit_data.json` | Anonymized `6×6×3` continuation branch payoff tensors, `6×6` root mean payoff matrices, and reconstructed fixed sampling draw `u = 0.9680880735061471` for all six Opening 32, Turn 18 conditions across both Point and Oracle arms, plus 108 continuation seed-group SHA-256 receipts per arm (18 unique groups) for the two remapped-seed restoration runs. |
| `phase_b_latencies.json` | Exact un-thinned `6,950` wall-clock decision latencies in seconds (`3,475` decisions per arm) used to compute `Phase B` latency summaries and plot Fig. 2. |
| `LICENSE` | MIT License for these standalone verification artifacts. |

## Quick Verification

Requires **Python 3.10+** (standard library only; no third-party packages required):

```bash
python verify_audit.py
```

Expected exit code: `0`, ending with:

```text
ALL VERIFICATION CHECKS PASSED.
```

## Key Verified Results

- **Opening 32, Turn 18 — Pre-score column swap (index-bound CRN):** shifts `36/36` affected continuation branches and `12/36` aligned root payoffs by up to `max|ΔM| = 0.0322862`, flipping both arms' sampled choices under `u = 0.9680880735061471`.
- **Opening 32, Turn 18 — Remapped-seed restoration:** mapping continuation seeds back to each action's original column restores exact matrices (`0/36` differences, `max|ΔM| = 0`), Nash mixtures (`0.00 pp` shift), game values, and picks across both arms.
- **Opening 32, Turn 18 — Cross-arm aligned comparison (Point vs. Oracle):** aligns column order and RNG so only hidden pet stats differ, yielding `max|ΔM| = 0.0009305` (`34.7×` smaller, confined to `0%`-weight summon columns) with identical strategies.
- **`Phase B` CPU Latency (`n = 6,950`):** median decision time drops `29.2%` (`2.337 s → 1.654 s`), p95 drops `3.123 s → 2.213 s`, with `0` timeouts under the `18 s` search cutoff.

## Acknowledgment & AI-Assistance Disclosure

This independent study and its verification artifacts were produced by human author **Ziming Liu** (who takes full responsibility for the work) with substantial technical and writing assistance from AI models:

- **OpenAI Codex / GPT** — software implementation, experimental and audit scripts (`verify_audit.py` and data pipelines), receipt and literature verification, title and research-question refinement, and pre-submission technical review (including abstract condensation and adopted phrasing revisions).
- **Google Gemini** — drafting and revising the manuscript text and tables, bibliography organization, plotting scripts for Figs. 1–3, and workflow assistance.
- **Anthropic Claude** — earlier system design review, experimental protocol review, and technical feedback.

## Citation

```bibtex
@misc{liu2026whatchangesthemove,
  author       = {Liu, Ziming},
  title        = {What Changes the Move? Auditing Two-Ply Nash Search in a Simultaneous-Move RPG},
  month        = dec,
  year         = 2026,
  publisher    = {Zenodo},
  version      = {v1.0},
  doi          = {10.5281/zenodo.25314913},
  url          = {https://doi.org/10.5281/zenodo.25314913}
}
```
