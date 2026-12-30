"""Synthetic workbook outputs only; no source option rows are checked into tests."""

import os
from datetime import UTC, datetime, timedelta
from xml.sax.saxutils import escape
from zipfile import ZipFile

import pytest
from fastapi.testclient import TestClient

import regimeshift.main as main
import regimeshift.services.chart_context as context
from regimeshift.config import Settings, get_settings
from regimeshift.services.workbook_gex import read_workbook_gex

NOW = datetime(2026, 10, 9, 21, tzinfo=UTC)


def fixture(path, *, spot=100, invalid=None, date1904=False):
    serial = (
        datetime(2026, 10, 8) - datetime(1904, 1, 1)
        if date1904
        else datetime(2026, 10, 8) - datetime(1899, 12, 30)
    ).days
    cfg = {
        "F4": serial,
        "F5": serial,
        "F6": 80,
        "F7": 120,
        "F8": 10,
        "F9": "Complete",
        "F10": spot,
        "F11": 90,
        "F12": 110,
        "F13": 110,
        "F14": 110,
        "F15": 90,
    }
    rows = [
        (90, 100, -200, -100, 1, 4, 50),
        (100, 200, -100, 100, 2, 2, 80),
        (110, 500, -100, 400, 5, 1, 150),
    ]
    gamma = dict(
        zip(
            (c + "1" for c in "ABCDEF"),
            ("Strike", "Call GEX ($)", "Put GEX ($)", "Net GEX ($)", "Call OI", "Put OI"),
            strict=True,
        )
    )
    oi = dict(
        zip(
            (c + "1" for c in "ABCDEFG"),
            (
                "Strike",
                "Call OI",
                "Put OI",
                "Net OI (C-P)",
                "Call Delta Exp",
                "Put Delta Exp",
                "Net Delta Exp",
            ),
            strict=True,
        )
    )
    for i, (strike, cg, pg, net, co, po, delta) in enumerate(rows, 2):
        gamma.update(
            {f"{c}{i}": v for c, v in zip("ABCDEF", (strike, cg, pg, net, co, po), strict=True)}
        )
        oi.update(
            {
                f"{c}{i}": v
                for c, v in zip("ABCDEFG", (strike, co, -po, co - po, delta, 0, delta), strict=True)
            }
        )
    if invalid == "level":
        cfg["F13"] = 100
    if invalid == "pending":
        cfg["F9"] = "Processing"
    if invalid == "sign":
        gamma["C2"] = 200
    if invalid == "bounds":
        cfg["F8"] = 7
    if invalid == "net":
        gamma["D2"] = 999
    if invalid == "mixed":
        oi["B2"] = 999
    if invalid == "nan":
        gamma["B2"] = "NaN"
    ns = "http://schemas.openxmlformats.org/spreadsheetml/2006/main"
    with ZipFile(path, "w") as z:
        sheets = (
            "<sheets>"
            + "".join(
                f'<sheet name="{n}" sheetId="{i}" r:id="rId{i}"/>'
                for i, n in enumerate(("Config", "Gamma by Strike", "OI Profile"), 1)
            )
            + "</sheets>"
        )
        z.writestr(
            "xl/workbook.xml",
            f'<workbook xmlns="{ns}" '
            'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships">'
            f'<workbookPr date1904="{int(date1904)}"/>{sheets}</workbook>',
        )
        z.writestr(
            "xl/_rels/workbook.xml.rels",
            "<Relationships>"
            + "".join(
                f'<Relationship Id="rId{i}" Target="worksheets/sheet{i}.xml"/>' for i in range(1, 4)
            )
            + "</Relationships>",
        )
        for i, cells in enumerate((cfg, gamma, oi), 1):
            contents = ""
            for key, v in cells.items():
                contents += f'<c r="{key}"' + (
                    f' t="inlineStr"><is><t>{escape(v)}</t></is></c>'
                    if isinstance(v, str)
                    else f"><v>{v}</v></c>"
                )
            z.writestr(
                f"xl/worksheets/sheet{i}.xml",
                f'<worksheet xmlns="{ns}"><sheetData><row>{contents}</row></sheetData></worksheet>',
            )
    epoch = (NOW - timedelta(minutes=1)).timestamp()
    os.utime(path, (epoch, epoch))


@pytest.mark.parametrize("date1904", [False, True])
def test_saved_outputs_have_real_bucket_bounds_and_conservative_time(tmp_path, date1904):
    path = tmp_path / "research.xlsm"
    fixture(path, date1904=date1904)
    data = read_workbook_gex(str(path), NOW)
    assert str(data.window_end) == "2026-10-08"
    assert data.symbol == "SPX" and data.bucket_count == 3 and data.net_gex == 400
    assert [(z.title, z.price) for z in data.zones] == [
        ("Put wall", 90),
        ("Call wall", 110),
        ("Key gamma", 110),
        ("Key delta", 110),
        ("Hedge wall", 90),
    ]
    assert all((z.lower, z.upper) == (z.price - 5, z.price + 5) for z in data.zones)
    assert data.available_from == data.saved_at == NOW - timedelta(minutes=1)
    assert "publication" in " ".join(data.notes)


@pytest.mark.parametrize("invalid", ["level", "pending", "sign", "bounds", "net", "mixed", "nan"])
def test_invalid_or_incomplete_workbook_outputs_are_rejected(tmp_path, invalid):
    path = tmp_path / "research.xlsm"
    fixture(path, invalid=invalid)
    with pytest.raises((ValueError, KeyError)):
        read_workbook_gex(str(path), NOW)


def test_save_invalidates_cache_and_bad_save_does_not_retain_prior_map(tmp_path, monkeypatch):
    path = tmp_path / "research.xlsm"
    fixture(path)
    cfg = Settings(_env_file=None, professor_gex_workbook=str(path), market_data_mode="demo", index_data_mode="off")
    context._cache.clear()
    monkeypatch.setattr(
        context, "build_market_data_provider", lambda *_: pytest.fail("No fabricated SPX bars")
    )
    first = context.get_chart_context(cfg, "SPX")
    assert first.workbook_gex.average_source_spot == 100
    fixture(path, spot=100.1)
    os.utime(path, ((NOW - timedelta(seconds=30)).timestamp(),) * 2)
    second = context.get_chart_context(cfg, "SPX")
    assert second.workbook_gex.average_source_spot == 100.1
    assert second.workbook_gex.snapshot_id != first.workbook_gex.snapshot_id
    fixture(path, invalid="pending")
    os.utime(path, ((NOW - timedelta(seconds=20)).timestamp(),) * 2)
    assert context.get_chart_context(cfg, "SPX").workbook_gex is None
    context._cache.clear()


def test_spx_research_routes_never_call_council_orders_or_stock_feed(tmp_path, monkeypatch):
    path = tmp_path / "research.xlsm"
    fixture(path)
    cfg = Settings(_env_file=None, professor_gex_workbook=str(path), market_data_mode="demo", index_data_mode="off")

    def forbidden(*_):
        pytest.fail("SPX read-only routes must not execute or invent candles")

    monkeypatch.setattr(main, "DecisionPipeline", forbidden)
    monkeypatch.setattr(main, "build_market_data_provider", forbidden)
    monkeypatch.setattr(context, "build_market_data_provider", forbidden)
    main.app.dependency_overrides[get_settings] = lambda: cfg
    try:
        client = TestClient(main.app)
        for route in ("chart", "live-tape"):
            response = client.get(f"/api/v1/{route}?symbol=SPX")
            assert response.status_code == 503
            assert "index" in response.json()["detail"]
        response = client.get("/api/v1/chart-context?symbol=SPX")
        data = response.json()
        assert response.status_code == 200 and data["read_only"] is True
        assert data["workbook_gex"]["symbol"] == "SPX"
        assert data["options_microstructure"] is None
        assert data["overnight"]["status"] == "unavailable"
        assert "risk" not in data and "orders" not in data
    finally:
        main.app.dependency_overrides.clear()
        context._cache.clear()


def test_source_availability_is_not_future_or_fabricated(tmp_path):
    path = tmp_path / "research.xlsm"
    fixture(path)
    future = (NOW + timedelta(minutes=5)).timestamp()
    os.utime(path, (future, future))
    with pytest.raises(ValueError, match="future"):
        read_workbook_gex(str(path), NOW)


@pytest.mark.parametrize("symbol", ["SPX", "SPXW", "VIX"])
def test_unconnected_indexes_never_receive_synthetic_data(tmp_path, monkeypatch, symbol):
    cfg = Settings(_env_file=None, professor_gex_workbook="", market_data_mode="demo", index_data_mode="off")
    monkeypatch.setattr(
        context, "build_market_data_provider", lambda *_: pytest.fail("No synthetic index tape")
    )
    data = context.get_chart_context(cfg, symbol)
    assert data.symbol == ("SPX" if symbol == "SPXW" else symbol)
    assert data.status == "unavailable"
    assert data.underlying_price is None and data.workbook_gex is None
    assert data.overnight.high is None
    context._cache.clear()
