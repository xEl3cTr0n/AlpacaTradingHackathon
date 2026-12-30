from copy import deepcopy
from datetime import UTC, datetime, timedelta

import pytest

from regimeshift.config import Settings
from regimeshift.services.alpaca_cli import AlpacaCliAdapter


def fixture():
    expiry = (datetime.now(UTC) + timedelta(days=30)).strftime("%y%m%d")
    symbols = [f"AAPL{expiry}C00200000", f"AAPL{expiry}C00205000"]
    entry = {
        "id": "test-entry",
        "client_order_id": "regimeshift-manual-test",
        "status": "filled",
        "order_class": "mleg",
        "filled_qty": "1",
        "filled_avg_price": "1.5",
        "legs": [
            {
                "symbol": symbols[0],
                "side": "buy",
                "position_intent": "buy_to_open",
                "ratio_qty": "1",
            },
            {
                "symbol": symbols[1],
                "side": "sell",
                "position_intent": "sell_to_open",
                "ratio_qty": "1",
            },
        ],
    }
    state = {
        "entries": [entry],
        "open_orders": [],
        "clock_open": True,
        "existing": None,
        "positions": [
            {
                "symbol": symbols[0],
                "asset_class": "us_option",
                "qty": "1",
                "qty_available": "1",
                "unrealized_pl": "-60",
            },
            {
                "symbol": symbols[1],
                "asset_class": "us_option",
                "qty": "-1",
                "qty_available": "1",
                "unrealized_pl": "-20",
            },
        ],
        "submitted": [],
    }
    cli = AlpacaCliAdapter.__new__(AlpacaCliAdapter)
    cli.settings = Settings(enable_paper_orders=True, alpaca_paper=True)

    def fake_list(args):
        if args[0] == "position":
            return state["positions"]
        return state["entries"] if "closed" in args else state["open_orders"]

    def fake_run(args):
        if args[0] == "clock":
            return {"timestamp": datetime.now(UTC).isoformat(), "is_open": state["clock_open"]}
        assert args[:2] == ["order", "submit"]
        state["submitted"].append(args)
        return {"status": "fake-accepted"}

    cli._run_list = fake_list
    cli._run = fake_run
    cli.existing_order = lambda client_id: state["existing"]
    return cli, state


def test_valid_exit_rechecks_broker_then_closes_only_verified_legs():
    cli, state = fixture()
    plan = cli.managed_exit_plans()[0]
    assert cli.submit_exit(plan, execute=True)["status"] == "submitted"
    command = state["submitted"][0]
    assert command[command.index("--order-class") + 1] == "mleg"
    assert command[command.index("--type") + 1] == "market"
    assert [leg["position_intent"] for leg in plan["legs"]] == ["sell_to_close", "buy_to_close"]


@pytest.mark.parametrize("omit_ratio", [True, False])
def test_nested_filled_orders_without_ratio_fields_can_close_verified_unit_spread(omit_ratio):
    cli, state = fixture()
    for leg in state["entries"][0]["legs"]:
        if omit_ratio:
            del leg["ratio_qty"]
        else:
            leg["ratio_qty"] = None
        leg.update(status="filled", filled_qty="1")
    plan = cli.managed_exit_plans()[0]
    assert plan["opening_ratio_evidence"] == ["verified_filled_quantities"] * 2
    assert all(leg["ratio_qty"] == "1" for leg in plan["legs"])
    assert cli.submit_exit(plan, execute=True)["status"] == "submitted"
    assert len(state["submitted"]) == 1


@pytest.mark.parametrize(
    "field,value",
    [
        ("filled_qty", None),
        ("filled_qty", "NaN"),
        ("filled_qty", True),
        ("filled_qty", "0.5"),
        ("filled_qty", "2"),
        ("status", None),
        ("status", "partially_filled"),
        ("ratio_qty", "2"),
        ("ratio_qty", "invalid"),
        ("ratio_qty", True),
    ],
)
def test_missing_ratio_requires_complete_consistent_fill_proof(field, value):
    cli, state = fixture()
    for leg in state["entries"][0]["legs"]:
        del leg["ratio_qty"]
        leg.update(status="filled", filled_qty="1")
    state["entries"][0]["legs"][0][field] = value
    result = cli.assess_managed_exits()
    assert not result["plans"]
    assert result["checks"][0]["status"] == "reconciliation_required"
    assert "verified 1:1 opening ratios" in result["checks"][0]["reasons"][0]
    assert not state["submitted"]


def test_explicit_unit_ratio_cannot_override_contradictory_filled_quantity():
    cli, state = fixture()
    state["entries"][0]["legs"][0].update(status="filled", filled_qty="2")
    result = cli.assess_managed_exits()
    assert not result["plans"]
    assert result["checks"][0]["status"] == "reconciliation_required"
    assert not state["submitted"]


@pytest.mark.parametrize(
    "change",
    [
        "missing_leg",
        "wrong_side",
        "pending",
        "no_longer_stopped",
        "closed",
        "duplicate",
        "forged_legs",
        "non_paper",
    ],
)
def test_plan_cannot_outlive_holdings_or_skip_final_exit_checks(change):
    cli, state = fixture()
    plan = cli.managed_exit_plans()[0]
    if change == "missing_leg":
        state["positions"].pop()
    elif change == "wrong_side":
        state["positions"][1]["qty"] = "1"
    elif change == "pending":
        state["open_orders"] = [
            {"symbol": plan["legs"][0]["symbol"], "position_intent": "sell_to_close"}
        ]
    elif change == "no_longer_stopped":
        for position in state["positions"]:
            position["unrealized_pl"] = "0"
    elif change == "closed":
        state["clock_open"] = False
    elif change == "duplicate":
        state["existing"] = {"status": "accepted"}
    elif change == "forged_legs":
        plan["legs"][0]["position_intent"] = "buy_to_open"
    else:
        cli.settings.alpaca_paper = False
    with pytest.raises(ValueError):
        cli.submit_exit(plan, execute=True)
    assert not state["submitted"]


def test_missing_intent_produces_reconciliation_receipt_instead_of_guess():
    cli, state = fixture()
    del state["entries"][0]["legs"][0]["position_intent"]
    result = cli.assess_managed_exits()
    assert not result["plans"]
    assert result["checks"][0]["status"] == "reconciliation_required"
    assert "cannot infer closing sides" in result["checks"][0]["reasons"][0]


def test_conflicting_opening_history_is_not_attributed_to_two_spreads():
    cli, state = fixture()
    other = deepcopy(state["entries"][0])
    other["id"] = "second-entry"
    state["entries"].append(other)
    result = cli.assess_managed_exits()
    assert not result["plans"]
    assert all(check["status"] == "reconciliation_required" for check in result["checks"])


@pytest.mark.parametrize("status", ["filled", "canceled", "rejected", "expired"])
def test_previous_exit_is_never_blindly_resubmitted(status):
    cli, state = fixture()
    state["entries"].append(
        {"client_order_id": cli.exit_client_order_id("test-entry"), "status": status}
    )
    result = cli.assess_managed_exits()
    assert not result["plans"]
    assert not state["submitted"]


def test_unmanaged_option_is_visible_but_not_closed():
    cli, state = fixture()
    state["entries"] = []
    result = cli.assess_managed_exits()
    assert not result["plans"] and result["checks"][0]["status"] == "unmanaged_positions"
    assert {c["symbols"][0] for c in result["checks"]} == {p["symbol"] for p in state["positions"]}
    assert all(c["underlying_symbol"] == "AAPL" for c in result["checks"])


def test_read_only_exit_review_exposes_no_plans_or_ids(monkeypatch):
    from regimeshift.main import paper_exit_review

    cli, state = fixture()
    monkeypatch.setattr("regimeshift.services.alpaca_cli.AlpacaCliAdapter", lambda _: cli)
    result = paper_exit_review(Settings(market_data_mode="alpaca", alpaca_paper=True))
    assert result.read_only and result.checks[0].status == "exit_ready"
    assert len(result.checks[0].symbols) == 2
    assert "plans" not in result.model_dump() and "test-entry" not in result.model_dump_json()
    assert not state["submitted"]


def test_closed_entry_circuit_breaker_does_not_block_risk_reducing_exit():
    cli, state = fixture()
    cli.verify_execution_capacity = lambda *args, **kwargs: pytest.fail(
        "Entry capacity must not gate exits"
    )
    cli.submit_exit(cli.managed_exit_plans()[0], execute=True)
    assert len(state["submitted"]) == 1
