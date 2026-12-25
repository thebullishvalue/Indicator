"""NSE's own lists of listed shares and exchange-traded funds, as the search reads them (ui/static/bridge/symbols.json),
and the lot sizes of its futures, as the Plan reads them (engine/lots.json).

    python terminal/scripts/update_symbols.py

GitHub runs it every Saturday (.github/workflows/symbols.yml). A share listed since is still found, through Yahoo's
search, only not as you type."""
import csv
import io
import json
import re
from pathlib import Path

import requests

BASE = "https://nsearchives.nseindia.com/content/equities/"
OUT = Path(__file__).resolve().parents[1] / "ui" / "static" / "bridge" / "symbols.json"

LOTS = Path(__file__).resolve().parents[1] / "engine" / "lots.json"


def lots() -> dict[str, int]:
    """{symbol: units in one futures contract}, the nearest expiry's."""
    r = requests.get("https://nsearchives.nseindia.com/content/fo/fo_mktlots.csv", headers={"User-Agent": "Mozilla/5.0"}, timeout=30)
    r.raise_for_status()
    out = {}
    for x in csv.reader(io.StringIO(r.content.decode("utf-8", "replace"))):
        size = next((c.strip() for c in x[2:] if c.strip().isdigit()), None)
        if len(x) > 2 and size and int(size) > 0:
            out[x[1].strip().upper()] = int(size)
    return out


def rows(name: str, sym: str, desc: str, kind: str, enc: str = "utf-8") -> list[list[str]]:
    r = requests.get(BASE + name, headers={"User-Agent": "Mozilla/5.0"}, timeout=30)
    r.raise_for_status()
    out = []
    for x in csv.DictReader(io.StringIO(r.content.decode(enc, "replace"))):
        x = {(k or "").strip(): (v or "").strip() for k, v in x.items()}
        if x.get(sym):
            out.append([x[sym].upper(), re.sub(r"\s+(Limited|Ltd\.?)$", "", re.sub(r"\s+", " ", x[desc])), kind])
    return out


if __name__ == "__main__":
    shares = rows("EQUITY_L.csv", "SYMBOL", "NAME OF COMPANY", "S")
    funds = rows("eq_etfseclist.csv", "Symbol", "Underlying Asset", "F", "cp1252")
    if len(shares) < 1500 or len(funds) < 100:
        raise SystemExit(f"too few names ({len(shares)} shares, {len(funds)} funds): the list on disk is kept")
    contracts = lots()
    if len(contracts) < 100 or "NIFTY" not in contracts:
        raise SystemExit(f"only {len(contracts)} futures lots: the lists on disk are kept")
    # the best known first where several names match: 0 in the Nifty 50, 1 in the Nifty 500, 2 the rest
    tier = {}
    for k, name in ((1, "ind_nifty500list.csv"), (0, "ind_nifty50list.csv")):
        got = rows("../indices/" + name, "Symbol", "Company Name", "S")
        if len(got) < (450 if k else 45):
            raise SystemExit(f"{name}: only {len(got)} names; the list on disk is kept")
        tier.update({r[0]: k for r in got})
    seen, out = set(), []
    for r in shares + funds:
        if r[0] not in seen:
            seen.add(r[0])
            out.append(r + [tier.get(r[0], 2)])
    old = {r[0] for r in json.loads(OUT.read_text(encoding="utf-8"))} if OUT.exists() else set()
    gone, new = sorted(old - seen), sorted(seen - old)
    if len(gone) > 0.05 * len(old):
        raise SystemExit(f"{len(gone)} of {len(old)} names would go, which is a broken list, not delistings: the list on disk is kept")
    print("new:", ", ".join(new) or "none", "| gone:", ", ".join(gone) or "none")
    LOTS.write_text(json.dumps(dict(sorted(contracts.items())), separators=(",", ":")) + "\n", encoding="utf-8")
    OUT.write_text(json.dumps(sorted(out), ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print(f"{len(shares)} shares and {len(funds)} funds, {len(contracts)} futures lots -> {OUT} ({OUT.stat().st_size // 1024} KB)")
