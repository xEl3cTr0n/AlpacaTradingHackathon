from datetime import UTC, datetime, timedelta
from types import SimpleNamespace

from regimeshift.config import Settings
from regimeshift.domain.microstructure import assess_microstructure
from regimeshift.domain.models import GammaRegime
from regimeshift.orchestration.pipeline import DecisionPipeline
from regimeshift.services.market_data import DemoMarketDataProvider
from regimeshift.services.options_data import AlpacaOptionsProvider


def test_gex_and_concentration_follow_published_formulas() -> None:
    rows = []
    for index in range(30):
        rows.append(
            {
                "option_type": "call",
                "strike": 100 + (index % 3),
                "gamma": 0.02,
                "open_interest": 100,
                "delta": 0.5,
                "vega": 0.2,
                "volume": 10,
            }
        )
    for index in range(10):
        rows.append(
            {
                "option_type": "put",
                "strike": 90 + index,
                "gamma": 0.01,
                "open_interest": 100,
                "delta": -0.4,
                "vega": 0.3,
                "volume": 10,
            }
        )

    result = assess_microstructure("TEST", 100, rows, source="fixture")

    assert result.status == "unverified"
    assert result.gamma_regime == GammaRegime.STABILIZING
    assert result.net_gex == 500_000
    assert result.gamma_concentration is not None
    assert result.gamma_concentration > 0.8
    assert result.call_wall == 101
    assert result.key_gamma_strike == 100
    assert result.hedge_wall == 100
    assert sum(row.net_gex for row in result.gex_by_strike) == result.net_gex
    assert sum(row.call_gex - row.put_gex for row in result.gex_by_strike) == result.gross_gex
    assert all(row.call_gex >= 0 and row.put_gex <= 0 for row in result.gex_by_strike)


def test_sparse_chain_abstains_instead_of_inventing_data() -> None:
    result = assess_microstructure("TEST", 100, [], source="fixture")
    assert result.status == "unavailable"
    assert result.data_quality == 0
    assert result.gamma_regime == GammaRegime.UNAVAILABLE
    assert result.gex_by_strike == []


def test_nguyen_profile_exposes_directional_strike_levels() -> None:
    rows = []
    for strike in (90, 95, 105, 110):
        rows.extend(
            [
                {
                    "option_type": "call",
                    "strike": strike,
                    "gamma": 0.01 if strike != 105 else 0.05,
                    "open_interest": 50 if strike != 105 else 400,
                    "delta": 0.5,
                    "vega": 0.2,
                    "volume": 1,
                },
                {
                    "option_type": "put",
                    "strike": strike,
                    "gamma": 0.04 if strike == 95 else 0.005,
                    "open_interest": 500 if strike == 95 else 25,
                    "delta": -0.5,
                    "vega": 0.2,
                    "volume": 1,
                },
            ]
            * 3
        )
    result = assess_microstructure("TEST", 100, rows, source="fixture")
    assert result.put_wall == 95
    assert result.put_directional_bias == 95
    assert result.call_wall == 105
    assert result.call_directional_bias == 105
    assert result.key_gamma_strike == 105
    assert result.hedge_wall == 95


def test_strike_liquidity_and_iv_matrix_populated() -> None:
    rows = [
        {
            "option_type": "call",
            "strike": 100,
            "gamma": 0.05,
            "open_interest": 200,
            "delta": 0.5,
            "vega": 0.2,
            "volume": 50,
            "implied_volatility": 0.25,
        },
        {
            "option_type": "put",
            "strike": 100,
            "gamma": 0.05,
            "open_interest": 300,
            "delta": -0.5,
            "vega": 0.2,
            "volume": 80,
            "implied_volatility": 0.27,
        },
    ] * 12
    result = assess_microstructure("TEST", 100, rows, source="fixture")
    assert len(result.gex_by_strike) == 1
    strike_row = result.gex_by_strike[0]
    assert strike_row.strike == 100
    assert strike_row.call_oi == 200 * 12
    assert strike_row.put_oi == 300 * 12
    assert strike_row.total_oi == 500 * 12
    assert strike_row.call_volume == 50 * 12
    assert strike_row.put_volume == 80 * 12
    assert strike_row.total_volume == 130 * 12
    assert strike_row.call_iv == 0.25
    assert strike_row.put_iv == 0.27
    assert strike_row.average_iv == 0.26


def test_quote_age_and_missing_volume_do_not_grant_live_gex():
    now = datetime.now(UTC)
    rows = [
        dict(
            option_type=side,
            strike=100,
            gamma=0.01,
            open_interest=100,
            volume=0,
            quote_at=now,
            open_interest_date=now.date() - timedelta(days=1),
        )
        for side in ["put", "call"] * 20
    ]
    rows[0]["volume"] = None
    rows[1]["volume"] = 2
    result = assess_microstructure("TEST", 100, rows, source="fixture")
    assert result.status == "unverified" and result.quote_count == result.contract_count
    assert result.gex_by_strike[0].call_volume == 2
    assert result.gex_by_strike[0].put_volume is None
    assert result.gex_by_strike[0].total_volume is result.nope_options is None
    rows[0]["quote_at"] = now - timedelta(minutes=10)
    rows[1]["open_interest_date"] = None
    stale = assess_microstructure("TEST", 100, rows, source="fixture")
    assert stale.status == "stale" and stale.oldest_quote_at == rows[0]["quote_at"]
    assert stale.oi_date_count == 39 and stale.newest_quote_at == now


def test_chain_adapter_preserves_age_bounds_and_rejects_repeated_pages():
    provider = AlpacaOptionsProvider.__new__(AlpacaOptionsProvider)
    now = datetime.now(UTC)
    expiry = now.date() + timedelta(days=20)
    contracts = [
        SimpleNamespace(
            symbol=str(n),
            type="call",
            open_interest=42,
            open_interest_date=now.date() - timedelta(days=1),
            expiration_date=expiry,
            strike_price=n,
        )
        for n in range(90, 111)
    ]
    page = SimpleNamespace(option_contracts=contracts, next_page_token=None)
    snapshot = SimpleNamespace(
        greeks=SimpleNamespace(gamma=0.01, delta=0.3, vega=0.2),
        implied_volatility=0.3,
        latest_quote=SimpleNamespace(timestamp=now),
    )
    provider.trading_client = SimpleNamespace(get_option_contracts=lambda _: page)
    provider.option_client = SimpleNamespace(
        get_option_chain=lambda _: {c.symbol: snapshot for c in contracts}
    )
    result = provider.get_assessment("SPY", 100)
    assert result.status == "unverified" and result.quote_count == 21
    assert result.oldest_oi_date == contracts[0].open_interest_date
    assert result.first_expiration == expiry
    page.next_page_token = "again"
    assert provider.get_assessment("SPY", 100).status == "unavailable"


def test_populated_unverified_gex_abstains_and_blocks_production():
    rows = [dict(option_type="put", strike=100, gamma=0.02, open_interest=100)] * 100
    assessment = assess_microstructure("AAPL", 100, rows, source="fixture")
    assert assessment.data_quality == 1 and assessment.gamma_regime == GammaRegime.AMPLIFYING
    pipeline = DecisionPipeline(Settings(market_data_mode="demo"), DemoMarketDataProvider())
    pipeline.options_provider = SimpleNamespace(get_assessment=lambda *_: assessment)
    pipeline.settings.market_data_mode = "alpaca"
    result = pipeline.analyze("AAPL")
    assert not result.risk.approved
    assert any("Live GEX evidence" in reason for reason in result.risk.reasons)
    assert result.market_layers.mood_vibe.status == "insufficient_inputs"
    assert next(a.stance for a in result.agents if a.agent == "Microstructure") == "neutral"
