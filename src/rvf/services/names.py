from __future__ import annotations

import json
from pathlib import Path
from typing import Dict, Iterable, Optional

from thefuzz import process


class TeamAliasResolver:
    def __init__(self, alias_file: Optional[Path] = None):
        self.alias_to_canonical: Dict[str, str] = {}
        if alias_file and alias_file.exists():
            self._load_aliases(alias_file)

    def _load_aliases(self, path: Path) -> None:
        with path.open("r", encoding="utf-8") as f:
            data = json.load(f)
        for canonical, aliases in data.items():
            for alias in aliases + [canonical]:
                self.alias_to_canonical[alias.lower()] = canonical

    def normalize(self, name: str, candidates: Optional[Iterable[str]] = None) -> str:
        lower = name.lower().strip()
        if lower in self.alias_to_canonical:
            return self.alias_to_canonical[lower]
        if candidates:
            best = process.extractOne(
                name,
                list(candidates),
                score_cutoff=90,
            )
            if best:
                return best[0]
        return name