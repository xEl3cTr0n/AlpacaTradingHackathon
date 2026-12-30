"""Build an independent Excel snapshot from one validated professor L3 pair."""

import argparse
import csv
import json
import math
import shutil
import subprocess
import tempfile
from collections import defaultdict
from dataclasses import dataclass
from datetime import date, datetime, time
from pathlib import Path
from urllib.parse import urlparse
from zoneinfo import ZoneInfo


NY = ZoneInfo("America/New_York")
LOW, HIGH, BUCKET = 6600, 8940, 10  # Matches the repaired workbook's profile.
FIELDS = {"OptionSymbol", "Type", "DataDate", "Expiration", "Strike",
          "UnderlyingPrice", "OpenInterest", "Volume", "Gamma", "IVMean"}


@dataclass
class Side:
    count: int = 0
    oi: int = 0
    volume: int = 0
    weighted_gamma: float = 0.0
    gex: float = 0.0

    @property
    def gamma(self):
        return self.weighted_gamma / self.oi if self.oi else None


def source_time(value):
    for fmt in ("%m/%d/%Y %H:%M", "%m/%d/%Y %H:%M:%S", "%Y-%m-%d %H:%M:%S", "%Y-%m-%d %H:%M"):
        try:
            return datetime.strptime(value, fmt)
        except ValueError:
            pass
    raise ValueError("Unsupported DataDate timestamp")


def expiry_date(value):
    if "/" in value:
        return datetime.strptime(value, "%m/%d/%Y").date()
    return date.fromisoformat(value)


def summarize(source_dir, source_date, now, urls=(None, None)):
    now = now.astimezone(NY)
    if source_date >= now.date() and (source_date != now.date() or now.time() < time(16)):
        raise ValueError("Only a completed session can be published")
    keys = set()
    strikes = defaultdict(lambda: (Side(), Side()))
    buckets = defaultdict(lambda: [0.0, 0.0])
    source_counts = []
    source_stamps = set()
    source_spots = []
    daily_exposure = [0.0, 0.0]
    daily_count = 0
    for root, url in zip(("SPX", "SPXW"), urls, strict=True):
        path = source_dir / f"L3_{root}_{source_date:%Y%m%d}.csv"
        if url:
            parts = urlparse(url)
            if parts.scheme != "https" or parts.netloc != "docs.google.com" or not parts.path.startswith("/spreadsheets/d/"):
                raise ValueError("Source link must identify a Google spreadsheet")
        count = 0
        profile_spot = None
        file_sides = set()
        with path.open(encoding="utf-8-sig", newline="") as stream:
            reader = csv.DictReader(stream, strict=True)
            columns = [name for name in (reader.fieldnames or []) if name]
            if not FIELDS.issubset(columns) or len(columns) != len(set(columns)):
                raise ValueError(f"{path.name}: required headers missing or duplicated")
            for row in reader:
                if not any(row.values()):
                    continue
                try:
                    if None in row:
                        raise ValueError("Too many columns")
                    stamp = source_time(row["DataDate"].strip())
                    expiry = expiry_date(row["Expiration"].strip())
                    option = row["OptionSymbol"].strip().upper()
                    if not option.startswith(root) or (root == "SPX" and option.startswith("SPXW")):
                        raise ValueError("Unexpected option root")
                    if option in keys or stamp.date() != source_date or expiry < source_date:
                        raise ValueError("Duplicate contract or wrong session/expiration")
                    if stamp.replace(tzinfo=NY) > now:
                        raise ValueError("Source timestamp is in the future")
                    right = {"call": 0, "put": 1}[row["Type"].strip().lower()]
                    strike, spot, gamma, iv = (float(row[k]) for k in ("Strike", "UnderlyingPrice", "Gamma", "IVMean"))
                    oi, volume = (int(row[k]) for k in ("OpenInterest", "Volume"))
                    if (not all(math.isfinite(x) for x in (strike, spot, gamma, iv)) or
                            min(gamma, iv, oi, volume) < 0 or strike <= 0 or spot < 100):
                        raise ValueError("Invalid numeric fields")
                    exposure = (1 if right == 0 else -1) * gamma * oi * 100 * spot
                    if not math.isfinite(exposure):
                        raise ValueError("Nonfinite exposure")
                except (AttributeError, KeyError, TypeError, ValueError) as exc:
                    raise ValueError(f"{path.name} row {reader.line_num}: invalid L3 record ({type(exc).__name__})") from exc
                keys.add(option)
                source_stamps.add(stamp)
                count += 1
                file_sides.add(right)
                if oi > 0 and iv > 0 and expiry > source_date:
                    daily_count += 1
                    daily_exposure[right] += exposure
                side = strikes[strike][right]
                side.count += 1
                side.oi += oi
                side.volume += volume
                side.weighted_gamma += gamma * oi
                side.gex += exposure
                if oi > 0 and LOW <= strike <= HIGH:
                    if profile_spot is None:
                        profile_spot = spot
                    bucket = LOW + math.floor((strike - LOW) / BUCKET + .5) * BUCKET
                    buckets[bucket][right] += exposure
        if file_sides != {0, 1} or profile_spot is None:
            raise ValueError(f"{path.name}: missing calls, puts or in-range open interest")
        source_spots.append(profile_spot)
        source_counts.append([root, count, url])
    if len(source_stamps) != 1 or daily_count == 0:
        raise ValueError("Files must share one source timestamp and contain valid daily exposure")
    spot = sum(source_spots) / len(source_spots)
    if not LOW <= spot <= HIGH:
        raise ValueError("Source spot is outside the configured profile range")
    eligible = [k for k in sorted(buckets) if .85 * spot <= k <= 1.15 * spot]
    if not eligible:
        raise ValueError("No eligible Gamma bucket")
    key_gamma = max(eligible, key=lambda k: abs(sum(buckets[k])))
    if sum(buckets[key_gamma]) == 0:
        key_gamma = None
    details = []
    for strike, (call, put) in sorted(strikes.items(), key=lambda entry: (abs(entry[0] - spot), entry[0])):
        details.append([strike, call.count, put.count, call.oi, put.oi, call.volume, put.volume,
                        call.gamma, put.gamma, call.gex, put.gex, call.gex + put.gex])
    return {"date": source_date.isoformat(), "stamp": source_stamps.pop().strftime("%H:%M"),
            "refreshed": now.strftime("%Y-%m-%d %H:%M ET"), "spot": spot, "key_gamma": key_gamma,
            "daily_gex_000s": round(sum(daily_exposure) / 1000), "daily_count": daily_count,
            "profile_low": LOW, "profile_high": HIGH, "bucket_width": BUCKET,
            "sources": source_counts, "strikes": details}


def main():
    root = Path(__file__).resolve().parent.parent
    workspace = root / ".research/gex-daily"
    runtime = Path.home() / ".cache/codex-runtimes/codex-primary-runtime/dependencies"
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source-dir", type=Path, default=workspace / "source")
    parser.add_argument("--source-date", type=date.fromisoformat, required=True)
    parser.add_argument("--spx-url")
    parser.add_argument("--spxw-url")
    parser.add_argument("--preview", action="store_true")
    args = parser.parse_args()
    latest = workspace / "latest-date.txt"
    if latest.exists() and args.source_date < date.fromisoformat(latest.read_text().strip()):
        parser.error("Source is older than the last published workbook")
    report = summarize(args.source_dir, args.source_date, datetime.now(NY), (args.spx_url, args.spxw_url))
    workspace.mkdir(parents=True, exist_ok=True)
    modules = workspace / "node_modules"
    if not modules.exists():
        modules.symlink_to(runtime / "node/node_modules", target_is_directory=True)
    with tempfile.TemporaryDirectory(prefix="build-", dir=workspace) as tmp:
        tmp = Path(tmp)
        shutil.copyfile(root / "scripts/render_daily_gex.mjs", tmp / "render.mjs")
        (tmp / "report.json").write_text(json.dumps(report, allow_nan=False), encoding="utf-8")
        subprocess.run([runtime / "node/bin/node", tmp / "render.mjs", tmp / "report.json", tmp / "report.xlsx",
                        *([workspace] if args.preview else [])], check=True)
        (tmp / "report.xlsx").replace(workspace / "Daily GEX.xlsx")
        (tmp / "latest-date.txt").write_text(report["date"] + "\n", encoding="utf-8")
        (tmp / "latest-date.txt").replace(latest)
    print(f"Published {report['date']}: {sum(s[1] for s in report['sources']):,} contracts; "
          f"{len(report['strikes']):,} strikes; key Gamma {report['key_gamma']}; "
          f"daily net GEX (000s) {report['daily_gex_000s']:,}.")


if __name__ == "__main__":
    main()
