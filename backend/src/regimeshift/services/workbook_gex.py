"""Read cached outputs from the saved Mac repair; never run VBA or rewrite Excel.

This adapter is used exclusively by chart context. It is not an options provider,
risk input, signal generator, or order adapter.
"""

import hashlib
import math
import posixpath
import xml.etree.ElementTree as ET
from datetime import UTC, datetime, timedelta
from pathlib import Path
from zipfile import ZipFile

from regimeshift.domain.models import GexPriceZone, WorkbookGexSnapshot

NS = {"s": "http://schemas.openxmlformats.org/spreadsheetml/2006/main"}
REL = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"


def workbook_revision(filename: str) -> str:
    if not filename:
        return "disabled"
    try:
        stat = Path(filename).stat()
        return f"{stat.st_mtime_ns}:{stat.st_size}"
    except OSError:
        return "missing"


def _sheets(data: bytes) -> tuple[dict[str, dict[str, str]], datetime]:
    import io

    with ZipFile(io.BytesIO(data)) as archive:
        # Bound decompression and parse only required worksheet parts, not VBA.
        if any(p.file_size > 20_000_000 for p in archive.infolist()):
            raise ValueError("Workbook part exceeds the research import limit")
        root = ET.fromstring(archive.read("xl/workbook.xml"))
        epoch = datetime(1899, 12, 30)
        props = root.find("s:workbookPr", NS)
        if props is not None and props.get("date1904") in ("1", "true"):
            epoch = datetime(1904, 1, 1)
        rels = {
            p.get("Id"): p.get("Target", "")
            for p in ET.fromstring(archive.read("xl/_rels/workbook.xml.rels"))
        }
        strings = []
        if "xl/sharedStrings.xml" in archive.namelist():
            strings = [
                "".join(n.itertext())
                for n in ET.fromstring(archive.read("xl/sharedStrings.xml")).findall("s:si", NS)
            ]
        sheets = {}
        for sheet in root.findall("s:sheets/s:sheet", NS):
            name = sheet.get("name")
            if name not in ("Config", "Gamma by Strike", "OI Profile"):
                continue
            target = rels[sheet.get(f"{{{REL}}}id")]
            part = posixpath.normpath(
                target.lstrip("/") if target.startswith("/") else "xl/" + target
            )
            if not part.startswith("xl/") or ".." in part:
                raise ValueError("Invalid worksheet reference")
            cells = {}
            for cell in ET.fromstring(archive.read(part)).findall(".//s:sheetData/s:row/s:c", NS):
                value = cell.find("s:v", NS)
                text = value.text if value is not None else None
                if cell.get("t") == "s" and text is not None:
                    text = strings[int(text)]
                elif cell.get("t") == "inlineStr":
                    text = "".join(cell.find("s:is", NS).itertext())
                if text is not None:
                    cells[cell.get("r")] = text
            sheets[name] = cells
        return sheets, epoch


def read_workbook_gex(filename: str, now: datetime) -> WorkbookGexSnapshot:
    path = Path(filename)
    before = path.stat()
    if before.st_size > 30_000_000:
        raise ValueError("Workbook exceeds the research import limit")
    data = path.read_bytes()
    after = path.stat()
    if (before.st_mtime_ns, before.st_size) != (after.st_mtime_ns, after.st_size):
        raise ValueError("Workbook is being saved; retry after save completes")
    sheets, epoch = _sheets(data)
    config, gamma, oi = (sheets[n] for n in ("Config", "Gamma by Strike", "OI Profile"))

    def number(cells, key):
        value = float(cells[key])
        if not math.isfinite(value):
            raise ValueError("Nonfinite workbook output")
        return value

    def date_cell(key):
        value = config[key]
        try:
            return (epoch + timedelta(days=float(value))).date()
        except ValueError:
            return datetime.fromisoformat(value).date()

    if config.get("F9") != "Complete":
        raise ValueError("RunGammaProfile must complete before saving")
    start, end = date_cell("F4"), date_cell("F5")
    width, low, high, spot = [number(config, k) for k in ("F8", "F6", "F7", "F10")]
    if start > end or end > now.date() or not 0 < low < high or width <= 0 or spot <= 0:
        raise ValueError("Invalid profile configuration")
    if [gamma.get(f"{c}1") for c in "ABCDEF"] != [
        "Strike",
        "Call GEX ($)",
        "Put GEX ($)",
        "Net GEX ($)",
        "Call OI",
        "Put OI",
    ]:
        raise ValueError("Unsupported Gamma by Strike schema")
    if [oi.get(f"{c}1") for c in "ABCDEFG"] != [
        "Strike",
        "Call OI",
        "Put OI",
        "Net OI (C-P)",
        "Call Delta Exp",
        "Put Delta Exp",
        "Net Delta Exp",
    ]:
        raise ValueError("Unsupported OI Profile schema")
    rows = []
    row_numbers = sorted(int(k[1:]) for k in gamma if k.startswith("A") and k != "A1")
    for i in row_numbers:
        strike, cg, pg, net, co, po = [number(gamma, f"{c}{i}") for c in "ABCDEF"]
        if not low <= strike <= high or cg < 0 or pg > 0 or co < 0 or po < 0:
            raise ValueError("Invalid profile signs or bounds")
        if abs(cg + pg - net) > 1.500001:
            raise ValueError("Inconsistent cached GEX totals")
        if abs(strike / width - round(strike / width)) > 1e-6:
            raise ValueError("Strike does not match the configured bucket width")
        if [number(oi, f"{c}{i}") for c in "ABC"] != [strike, co, -po]:
            raise ValueError("Gamma and OI sheets disagree")
        rows.append((strike, cg, pg, net, co, po, number(oi, f"G{i}")))
    if not rows or len({r[0] for r in rows}) != len(rows):
        raise ValueError("Missing or duplicate profile buckets")
    nearby = [r for r in rows if 0.85 * spot <= r[0] <= 1.15 * spot]

    def best(candidates, score):
        return max(candidates, key=score)[0] if candidates else None

    # Check saved level outputs against the professor's scoring, allowing rounded ties.
    specs = [
        (
            "Put wall",
            "F11",
            [r for r in nearby if r[0] < spot and r[5] > r[4] > 0],
            lambda r: r[5] / r[4] * (r[4] + r[5]),
        ),
        (
            "Call wall",
            "F12",
            [r for r in nearby if r[0] > spot and r[4] > r[5] > 0],
            lambda r: r[4] / r[5] * (r[4] + r[5]),
        ),
        ("Key gamma", "F13", nearby, lambda r: abs(r[3])),
        ("Key delta", "F14", nearby, lambda r: abs(r[6])),
        ("Hedge wall", "F15", nearby, lambda r: abs(r[2])),
    ]
    zones = []
    for title, cell, candidates, score in specs:
        saved = number(config, cell) if config.get(cell) else 0
        selected = best(candidates, score)
        if selected is None:
            if saved != 0:
                raise ValueError("Unexpected saved level")
            continue
        row = next((r for r in candidates if r[0] == saved), None)
        if row is None or score(row) + 1.500001 < max(map(score, candidates)):
            raise ValueError("Cached levels disagree with the configured profile")
        zones.append(
            GexPriceZone(
                title=title,
                price=saved,
                lower=max(low, saved - width / 2),
                upper=min(high, saved + width / 2),
                construction="Nearest-strike aggregation bucket; clipped to profile bounds; "
                "upper endpoint excluded except at the configured high strike",
            )
        )
    saved_at = datetime.fromtimestamp(after.st_mtime, UTC)
    if saved_at > now + timedelta(seconds=60):
        raise ValueError("Workbook save timestamp is in the future")
    return WorkbookGexSnapshot(
        window_start=start,
        window_end=end,
        saved_at=saved_at,
        available_from=saved_at,
        snapshot_id=hashlib.sha256(data).hexdigest()[:16],
        average_source_spot=spot,
        bucket_width=width,
        bucket_count=len(rows),
        net_gex=sum(r[3] for r in rows),
        zones=zones,
        notes=[
            "Daily research output, not live quotes or observed dealer positions.",
            "Price shading is an aggregation bin, not a validated support/resistance range.",
            "Save time is a conservative local availability boundary, not source publication time.",
            "The site reads saved outputs only. RunGammaProfile, then Save; "
            "GetCharts only draws Excel charts.",
            "No overnight OHLC is present. GIV and CR(x) are not imported into execution.",
        ],
    )
