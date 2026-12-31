# Flagship parity / 旗艦改版對齊

- Additive only: Primer+Linear day/night toggle (localStorage, follows system), six-language partial UI (zh/en/ja/ko/fr/de; untranslated text stays zh/en, not claimed full-site), AI status card with start/stop gate.
- AI: local-first for simple tasks, cloud only when complex/low confidence; confidential data never escalates; high risk requires human confirmation; no backend or no cloud key = `cannot_judge`, never presented as safe.
- Thermal/load guard: ≥85°C throttle to smaller model, ≥90°C defer inference and do not escalate to cloud.
- Evidence: observed/model/registry/cannot_judge must be labelled; PMTiles only where real geometry exists, otherwise `cannot_judge` (no empty files).
- Offline: static page works offline after load except live data/AI backend calls, which then report `cannot_judge`.
- Creator: HHHuang, MIT. AI output requires expert final judgement.
