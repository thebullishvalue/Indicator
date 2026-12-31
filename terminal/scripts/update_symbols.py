"""The lists of NSE's shares, funds and futures lots kept in the repository (ui/static/bridge/symbols.json, engine/lots.json).

    python terminal/scripts/update_symbols.py

The running terminal asks the exchanges itself every day (engine/listed.py). These copies serve it until the first answer, and
where an exchange cannot be reached. GitHub runs this every Saturday (.github/workflows/symbols.yml)."""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from engine import listed as L  # noqa: E402

if __name__ == "__main__":
    try:
        (out, _), contracts = L.nse_now(), L.nse_lots_now()
    except ValueError as e:
        raise SystemExit(f"{e}: the lists on disk are kept") from None
    seen = {r[0] for r in out}
    old = {r[0] for r in json.loads(L.SEED.read_text(encoding="utf-8"))} if L.SEED.exists() else set()
    gone, new = sorted(old - seen), sorted(seen - old)
    if len(gone) > 0.05 * len(old):
        raise SystemExit(f"{len(gone)} of {len(old)} names would go, which is a broken list, not delistings: the list on disk is kept")
    print("new:", ", ".join(new) or "none", "| gone:", ", ".join(gone) or "none")
    L.SEED_LOTS.write_text(json.dumps(contracts, separators=(",", ":")) + "\n", encoding="utf-8")
    L.SEED.write_text(json.dumps(out, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print(f"{len(out)} names, {len(contracts)} futures lots -> {L.SEED} ({L.SEED.stat().st_size // 1024} KB)")
