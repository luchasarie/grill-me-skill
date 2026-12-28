# Provenance

- Upstream repository: https://github.com/mattpocock/skills
- Upstream license: MIT — https://github.com/mattpocock/skills/blob/main/LICENSE
- Upstream entrypoint: https://github.com/mattpocock/skills/blob/main/skills/productivity/grill-me/SKILL.md
- Behavioral source: https://github.com/mattpocock/skills/blob/main/skills/productivity/grilling/SKILL.md
- Frontier-round change: https://github.com/mattpocock/skills/commit/a4b2009a1a3ac9575506c10b4c84f08f9bba7a38
- Retrieved and adapted: 2026-08-14

## Adaptation

Started as an adaptation of Matt Pocock's `grill-me` and `grilling` skills. What remains of them: the dependency-aware frontier (ask every decision that can be asked now, hold back the ones that depend on an open answer) and the boundary between facts the agent looks up and decisions the person takes.

2026-12-24: redesigned. A round is a page built by `scripts/render.py` from a YAML file and illustrated by a cheaper helper agent. The final confirmation gate went: a pick is the yes, and the agent starts.

Icons: Lucide (ISC, parts MIT from Feather), see `LICENSE-THIRD-PARTY`.
