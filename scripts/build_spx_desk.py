"""Build local-only daily snapshots and one TradingView study. Run with backend venv."""

import argparse
import json
from datetime import date
from pathlib import Path
from tempfile import NamedTemporaryFile

import spx_turns as turns
from regimeshift.domain.spx_desk import MapDay, Node
from spx_entry_levels import OUT, read_map

IND = turns.ROOT / "indicators"


def save(path: Path, data: str):
    with NamedTemporaryFile(mode="w", dir=path.parent, delete=False) as f:
        f.write(data)
    Path(f.name).replace(path)


def make(folder, source, session, reference):
    context, _ = turns.profile(folder, source, session, reference)
    chain = read_map(folder, source, session, reference)
    return MapDay(
        source=source,
        session=session,
        reference=reference,
        net_m=context["net_m"],
        nodes=[
            Node(
                strike=k,
                gex_m=row.top10_0_7d_net_m,
                call_oi=row.call_oi,
                put_oi=row.put_oi,
                call_iv=row.call_iv,
                put_iv=row.put_iv,
                high_oi=row.high_oi,
            )
            for k, row in chain[chain.node].iterrows()
        ],
    )


def render(days):
    base = (
        (IND / "ict_confluence.pine")
        .read_text()
        .replace("RegimeShift ICT Reversals v3", "RegimeShift • ICT + SPX Entry")
        .replace("max_bars_back = 500", "calc_bars_count = 1200, max_bars_back = 500", 1)
    )
    extra = (IND / "spx_desk.pine.in").read_text()
    cases = []
    for day in days:
        values = [
            float(v)
            for n in day.nodes
            for v in (
                n.strike,
                n.gex_m,
                n.call_oi,
                n.put_oi,
                n.call_iv,
                n.put_iv,
                n.high_oi,
            )
        ]
        cases.append(
            f"            {day.session:%Y%m%d} =>\n"
            f"                gxData := array.from({', '.join(map(str, values))})\n"
            f"                gxNet := {day.net_m}\n"
            f'                gxSource := "{day.source}"'
        )
    return base + "\n" + extra.replace("__DAYS__", "\n".join(cases))


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--history", action="store_true")
    p.add_argument(
        "--day", nargs=3, action="append", metavar=("SOURCE", "SESSION", "CLOSE")
    )
    args = p.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    work = {}
    if args.history:
        for s in json.loads((turns.WORK / "report.json").read_text())["sessions"]:
            c = s["context"]
            work[c["date"]] = (c["source"], c["spot"])
    for src, d, spot in args.day or []:
        work[d] = (src, float(spot))
    folders = turns.chain_dirs()
    for d, (src, spot) in sorted(work.items()):
        prior = date.fromisoformat(src)
        day = make(folders[prior], prior, date.fromisoformat(d), spot)
        save(OUT / f"{day.session}-desk.json", day.model_dump_json())
    days = []
    for path in sorted(OUT.glob("*-desk.json"))[-25:]:
        day = MapDay.model_validate_json(path.read_bytes())
        if path.name != f"{day.session}-desk.json":
            raise ValueError("Wrong session filename")
        days.append(day)
    if not days:
        p.error("No dated profiles. Supply --day SOURCE SESSION CLOSE")
    save(OUT / "combined.pine", render(days))
    print(len(days), "sessions", days[0].session, days[-1].session)


if __name__ == "__main__":
    main()
