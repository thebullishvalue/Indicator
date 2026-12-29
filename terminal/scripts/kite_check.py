"""Does Kite work with this terminal on this computer? Reads prices only, prints what it finds, changes nothing.

    python scripts/kite_check.py              (from the terminal folder)
"""
from __future__ import annotations

import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from engine import data as D, kite as KT  # noqa: E402


def main() -> int:
    exe = KT.program()
    if not exe:
        print("Kite CLI is not on this computer. Install it from https://github.com/zerodha/kite-cli, then run: kite auth login")
        return 1
    print(f"Kite CLI          {exe}")
    t = time.time()
    if not KT.on(wait=240):
        print(f"Not connected     {KT.LINK.why or 'no answer'}\nRun: kite auth login   (each morning: Zerodha ends the sign-in about 06:00)")
        return 1
    print(f"Signed in         {len(KT.LINK.insts):,} instruments in {time.time() - t:.1f} s")
    bad = 0
    for tk, tfk in (("^NSEI", "D"), ("RELIANCE.NS", "5m"), ("MCX:GOLD1!", "1m"), ("MCX:CRUDEOIL1!", "D"), ("NFO:NIFTY1!", "15m")):
        t = time.time()
        try:
            df, meta = KT.bars(tk, tfk)
            print(f"{tk:<17} {tfk:<4}{len(df):>6,} bars, {df.index[0]:%d %b %Y} to {df.index[-1]:%d %b %Y %H:%M}, last {df.close.iloc[-1]:,.2f}, {time.time() - t:.1f} s")
        except Exception as e:  # noqa: BLE001 - this is what the script is for
            bad += 1
            print(f"{tk:<17} {tfk:<4}failed: {e}")
    want = {x["token"]: t for t in (w[1] for w in D.watchlist()) if (x := KT.instrument(t))}
    print(f"Quotes            {len(KT.quotes(list(want.values())))} of the {len(want)} symbols Kite has in the watchlist")
    n: dict = {}
    KT.FEED.hands.append(lambda token, q: n.__setitem__(token, n.get(token, 0) + 1))
    KT.FEED.watch(set(want))
    time.sleep(12)
    KT.FEED.stop()
    print(f"Ticks             {sum(n.values()):,} in 12 s, from {len(n)} symbols" + ("" if n else ": none (the markets may be closed: NSE 09:15 to 15:30, its futures to 15:45, MCX 09:00 to 23:30 or 23:55)"))
    print("All good: run the terminal here with  streamlit run app.py" if not bad else f"{bad} of 5 charts failed, as above.")
    return 1 if bad else 0


if __name__ == "__main__":
    raise SystemExit(main())
