"""Pure embed-building logic: side->color, field population, R:R."""
import pytest

from relay.config import get_config
from relay.discord_client import build_embed
from relay.models import Alert


@pytest.fixture
def cfg(monkeypatch):
    monkeypatch.setenv("SHARED_SECRET", "x")
    monkeypatch.setenv("DISCORD_WEBHOOK_URL", "https://x")
    return get_config()


def test_sell_is_red(cfg):
    a = Alert(secret="x", symbol="MNQ1!", side="SELL", entry=100, stop=112.5, t_2=80)
    embed = build_embed(a, cfg)["embeds"][0]
    assert embed["color"] == cfg.color_sell
    assert "SELL" in embed["title"]


def test_buy_is_green(cfg):
    a = Alert(secret="x", symbol="MNQ1!", side="BUY", entry=100, stop=87.5, t_2=120)
    embed = build_embed(a, cfg)["embeds"][0]
    assert embed["color"] == cfg.color_buy


def test_full_confluence_fields(cfg):
    a = Alert(
        secret="x", symbol="MNQ1!", side="SELL", stage="ENTRY", corr="CME_MINI:MES1!", tf="5",
        entry=19850.25, stop=19862.75, risk_pts=12.5,
        t_2=19788.0, t_25=19775.0, t_3=19762.0, t_325=19755.0, t_4=19736.0,
        ote_low=19845.0, ote_high=19858.0, ote_705=19851.5, in_ote=True,
        po3_bias="BEAR", po3_aligned=True,
    )
    embed = build_embed(a, cfg)["embeds"][0]
    names = [f["name"] for f in embed["fields"]]
    assert any("Entry" in n for n in names)
    assert any("Stop" in n for n in names)
    assert any("STD-dev" in n for n in names)
    assert any("OTE" in n for n in names)
    assert "MES1!" in embed["description"]
    assert "BEAR" in embed["description"]


def test_rr_to_minus2_target(cfg):
    # risk = |100-112.5| = 12.5 ; reward = |75-100| = 25 ; R:R = 2.0
    a = Alert(secret="x", symbol="MNQ1!", side="SELL", entry=100, stop=112.5, t_2=75)
    embed = build_embed(a, cfg)["embeds"][0]
    rr = [f for f in embed["fields"] if "R:R" in f["name"]]
    assert rr and rr[0]["value"].startswith("2")
