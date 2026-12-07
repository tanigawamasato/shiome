# SHIOME (潮目)

[![DOI](https://zenodo.org/badge/github/1261926933.svg)](https://doi.org/10.5281/zenodo.24927058)

SHIOME is an agent-based model of phase transitions in the Indo-Pacific regional security complex under the revision of Article 9 of the Constitution of Japan. The name refers to 潮目, the line where two ocean currents meet, which in Japanese also denotes a turning point in a balance of forces.

## Architecture

SHIOME is built on the Fuzzy-Markov Agent Model (FMAM) architecture.

- Micro level. Each state agent is governed by a Mamdani fuzzy controller that maps observed indicators to strategic activity.
- Macro level. A controlled Markov chain over three phase regimes of the security complex (S1 stable balance, S2 cold confrontation, S3 cascading destabilisation). The transition matrix is recomputed at every step as a function of system tension τ aggregated from agent activity.
- Measurement layer. Indicators are composed from coded events and observations (engine/measurement).

## Data

Ten state agents, observation window 2001–2025, projections from 2026. Incident coding was performed independently by two LLM coders and the author, with agreement measured by weighted Cohen's kappa (data/coders.csv).

## Status

The computational core (engine/) and the data (data/) are complete. The interactive interface (app.py, ui/) is under development.

## Citation

See CITATION.cff or the Zenodo record.

## Author

Adil Kairolla (Tanigawa Masato), Ablaikhan University.

Scientific supervisor. Galymzhan Absattarov, Candidate of Political Sciences, Associate Professor, Ablaikhan University.

## History

Formerly released as FMAM (repository fmam-indo-pacific).

## License

Copyright (C) 2026 Adil Kairolla.
Released under the GNU General Public License v3.0.
