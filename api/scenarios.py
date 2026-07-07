"""
Demo senaryoları — her biri gerçek bir katır tipolojisine karşılık gelir.
Küçük tutulmuştur (8-16 düğüm) ki grafik görselleştirmesi net okunsun.
"""

from __future__ import annotations

from .graph_engine import Account, Transfer


def _acc(ids, bank="BANK-A", age=365, mule=False):
    return [Account(i, bank=bank, account_age_days=age, known_mule=mule) for i in ids]


# --- 1) Normal ağ: katır örüntüsü yok ---------------------------------------
NORMAL_ACC = _acc(["maas_veren", "ayse", "market", "kira", "arkadas", "fatura"])
NORMAL_TR = [
    Transfer("maas_veren", "ayse", 25000, 1),
    Transfer("ayse", "market", 1500, 30),
    Transfer("ayse", "kira", 9000, 40),
    Transfer("ayse", "fatura", 1200, 50),
    Transfer("arkadas", "ayse", 500, 60),
]

# --- 2) Fan-in / fan-out katır halkası ---------------------------------------
# Kurbanlar -> toplayıcı M0 -> dağıtım M1..M4 (pass-through, yüksek fan)
RING_ACC = (
    _acc(["kurban1", "kurban2", "kurban3", "kurban4", "kurban5"])
    + _acc(["M0"], age=12)
    + _acc(["M1", "M2", "M3", "M4"], age=20)
)
RING_TR = [
    Transfer("kurban1", "M0", 8000, 1),
    Transfer("kurban2", "M0", 7500, 2),
    Transfer("kurban3", "M0", 9000, 3),
    Transfer("kurban4", "M0", 8200, 4),
    Transfer("kurban5", "M0", 7800, 5),
    Transfer("M0", "M1", 9000, 8),
    Transfer("M0", "M2", 9500, 9),
    Transfer("M0", "M3", 9000, 10),
    Transfer("M0", "M4", 9800, 11),
]

# --- 3) Dairesel akım (layering / money cycling) -----------------------------
CYCLE_ACC = _acc(["kaynak", "C1", "C2", "C3", "cikis"], age=25)
CYCLE_TR = [
    Transfer("kaynak", "C1", 20000, 1),
    Transfer("C1", "C2", 19000, 5),
    Transfer("C2", "C3", 18500, 9),
    Transfer("C3", "C1", 18000, 13),   # döngü
    Transfer("C3", "cikis", 17000, 15),
]

# --- 4) Bankalar-arası zincir (federated demo) -------------------------------
# BANK-A: kurbanlar -> M0 -> M1,M2 (Bank-A) + Y1 (BANK-B, alıcı bacak)
# Bank-B tek başına baktığında Y1 "temiz" görünür; federated sinyalle yakalanır.
XBANK_ACC = (
    _acc(["kurbanA", "kurbanB", "kurbanC", "kurbanD"], bank="BANK-A")
    + _acc(["M0"], bank="BANK-A", age=10)
    + _acc(["M1", "M2", "M3"], bank="BANK-A", age=18)
    + _acc(["Y1"], bank="BANK-B", age=40)      # Bank-B'de, tek başına masum görünür
    + _acc(["Y2"], bank="BANK-B", age=200)     # Y1'in devamı (Bank-B içi)
)
XBANK_TR = [
    Transfer("kurbanA", "M0", 12000, 1),
    Transfer("kurbanB", "M0", 11000, 2),
    Transfer("kurbanC", "M0", 10500, 3),
    Transfer("kurbanD", "M0", 11500, 4),
    Transfer("M0", "M1", 11000, 6),
    Transfer("M0", "M2", 11000, 7),
    Transfer("M0", "M3", 11000, 8),
    Transfer("M0", "Y1", 11000, 9),     # bankalar-arası bacak
    Transfer("Y1", "Y2", 10500, 20),   # Bank-B içinde devam
]


SCENARIOS = [
    {"id": "normal", "label": "Normal ağ", "type": "Katır örüntüsü yok",
     "accounts": NORMAL_ACC, "transfers": NORMAL_TR},
    {"id": "ring", "label": "Fan-in / fan-out halkası", "type": "Toplayıcı + dağıtım",
     "accounts": RING_ACC, "transfers": RING_TR},
    {"id": "cycle", "label": "Dairesel akım (layering)", "type": "Money cycling",
     "accounts": CYCLE_ACC, "transfers": CYCLE_TR},
    {"id": "xbank", "label": "Bankalar-arası zincir", "type": "Federated demo",
     "accounts": XBANK_ACC, "transfers": XBANK_TR},
]


def get_scenario(sid: str):
    for s in SCENARIOS:
        if s["id"] == sid:
            return s
    return None
