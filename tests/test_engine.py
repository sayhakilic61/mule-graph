"""MULE-GRAPH birim + senaryo testleri (saf, hızlı, deterministik)."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from api.graph_engine import (  # noqa: E402
    score_accounts, detect_rings, graph_payload,
    BAND_CLEAN, BAND_WATCH, BAND_MULE, Account, Transfer,
)
from api.scenarios import SCENARIOS, get_scenario  # noqa: E402
from api.federated import run_federated, anon  # noqa: E402


def _s(sid):
    s = get_scenario(sid)
    return s["accounts"], s["transfers"]


def test_normal_has_no_mules():
    acc, tr = _s("normal")
    scores = score_accounts(acc, tr)
    assert all(s.band != BAND_MULE for s in scores.values())


def test_ring_collector_flagged_mule():
    acc, tr = _s("ring")
    scores = score_accounts(acc, tr)
    # Toplayıcı M0: yüksek fan-in + fan-out + pass-through -> KATIR
    assert scores["M0"].band == BAND_MULE, scores["M0"].score
    assert any(sig.code == "PASS_THROUGH" for sig in scores["M0"].signals)
    assert any(sig.code in ("FAN_IN", "FAN_OUT") for sig in scores["M0"].signals)


def test_ring_detected_as_connected_cluster():
    acc, tr = _s("ring")
    rings = detect_rings(acc, tr)
    assert rings, "halka bulunamadı"
    assert "M0" in rings[0]


def test_cycle_members_flagged():
    acc, tr = _s("cycle")
    scores = score_accounts(acc, tr)
    for n in ("C1", "C2", "C3"):
        assert any(sig.code == "CYCLE" for sig in scores[n].signals), n


def test_known_mule_forces_band():
    acc = [Account("x", known_mule=True), Account("y")]
    tr = [Transfer("y", "x", 100)]
    scores = score_accounts(acc, tr)
    assert scores["x"].band == BAND_MULE
    # komşu y, bilinen katıra bağlantıdan sinyal alır
    assert any(sig.code == "MULE_LINK" for sig in scores["y"].signals)


def test_score_bounds_and_bands():
    acc, tr = _s("ring")
    scores = score_accounts(acc, tr)
    for s in scores.values():
        assert 0 <= s.score <= 100
        assert s.band in (BAND_CLEAN, BAND_WATCH, BAND_MULE)


def test_federated_catches_cross_bank_leg():
    acc, tr = _s("xbank")
    fed = run_federated(acc, tr)
    # Y1 (BANK-B) tek başına TEMİZ ama federasyonla yakalanmalı
    catches = {c["account"] for c in fed["federated_only_catches"]}
    assert "Y1" in catches, fed["federated_only_catches"]
    # Federasyon açıkken Y1'de FEDERATED_HIT sinyali olmalı
    y1 = fed["banks"]["BANK-B"]["scores_with_federation"]["Y1"]
    assert any(sig["code"] == "FEDERATED_HIT" for sig in y1["signals"])


def test_federated_without_sharing_misses_y1():
    acc, tr = _s("xbank")
    fed = run_federated(acc, tr)
    without = set(fed["banks"]["BANK-B"]["flagged_without_federation"])
    assert "Y1" not in without   # federasyonsuz kör


def test_anon_is_stable_and_not_raw():
    assert anon("Y1") == anon("Y1")
    assert anon("Y1") != "Y1"
    assert len(anon("Y1")) == 12


def test_graph_payload_shape():
    acc, tr = _s("ring")
    p = graph_payload(acc, tr)
    assert p["nodes"] and p["edges"]
    for n in p["nodes"]:
        assert 0.0 <= n["x"] <= 1.0 and 0.0 <= n["y"] <= 1.0
        assert "band" in n and "score" in n
