"""Keep one derived IV per symbol per observed session. No raw quotes or identifiers."""

import sqlite3
from contextlib import closing
from datetime import date, datetime
from pathlib import Path

from regimeshift.config import ROOT_ENV
from regimeshift.domain.opportunities import VolatilityLens
from regimeshift.domain.volatility_lens import NY, apply_history


def record_iv(
    result: VolatilityLens,
    symbol: str,
    now: datetime,
    path: Path = ROOT_ENV.parent / ".research" / "indicative-iv8.sqlite",
):
    local = now.astimezone(NY)
    day = local.date().isoformat()
    sample = local.weekday() < 5 and 570 <= local.hour * 60 + local.minute < 960
    if not sample:
        result.note += " · outside sampling hours"
    if not (sample and result.iv_8d) and not path.exists():
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    with closing(sqlite3.connect(path, timeout=1)) as db, db:
        db.execute("""CREATE TABLE IF NOT EXISTS history (
            ticker TEXT, day TEXT, observed REAL, iv REAL, PRIMARY KEY(ticker,day))""")
        if sample and result.iv_8d:
            db.execute(
                """INSERT INTO history VALUES (?,?,?,?)
                ON CONFLICT(ticker,day) DO UPDATE SET iv=excluded.iv, observed=excluded.observed
                WHERE excluded.observed >= history.observed""",
                (symbol, day, now.timestamp(), result.iv_8d),
            )
        rows = db.execute(
            "SELECT day,iv FROM history WHERE ticker=? AND day<=? AND observed<=? ORDER BY day DESC LIMIT 252",
            (symbol, day, now.timestamp()),
        ).fetchall()
    if rows:
        result.history_start = date.fromisoformat(rows[-1][0])
        result.history_end = date.fromisoformat(rows[0][0])
    if sample and result.iv_8d and rows and rows[0][0] == day:
        apply_history(result, [r[1] for r in reversed(rows[1:])])
    else:
        result.history_days = len(rows)
