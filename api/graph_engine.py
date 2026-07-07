"""
MULE-GRAPH tespit motoru.

Para katırı (money mule) ağlarını HESAP-seviyesinde değil AĞ-seviyesinde yakalar.
Tek hesaba bakan kural tabanlı sistemler kördür; katır ağı doğası gereği ilişkiseldir:
fan-in/fan-out, dairesel transfer (cycle), hızlı geçiş (pass-through / düşük tutma),
yeni hesabın ani P2P patlaması, bilinen riskli düğüme bağlantı.

Motor saftır (ağ/servis gerektirmez) -> hızlı ve deterministik test edilir.
Her hesap skoru GEREKÇESİYLE döner (açıklanabilirlik).
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

import networkx as nx

# Bantlar (0-100 katır-olma skoru)
BAND_CLEAN = "TEMİZ"
BAND_WATCH = "İZLE"
BAND_MULE = "KATIR"

WATCH_THRESHOLD = 35
MULE_THRESHOLD = 65


@dataclass
class Account:
    id: str
    bank: str = "BANK-A"
    account_age_days: int = 365
    known_mule: bool = False


@dataclass
class Transfer:
    src: str
    dst: str
    amount: float
    t: int = 0  # göreli zaman (dk)


@dataclass
class Signal:
    code: str
    label: str
    points: int
    detail: str


@dataclass
class AccountScore:
    account_id: str
    score: int
    band: str
    signals: list[Signal] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return {
            "account_id": self.account_id,
            "score": self.score,
            "band": self.band,
            "signals": [
                {"code": s.code, "label": s.label, "points": s.points, "detail": s.detail}
                for s in self.signals
            ],
        }


def build_graph(accounts: list[Account], transfers: list[Transfer]) -> nx.DiGraph:
    g = nx.DiGraph()
    for a in accounts:
        g.add_node(a.id, bank=a.bank, age=a.account_age_days, known_mule=a.known_mule)
    for tr in transfers:
        if g.has_edge(tr.src, tr.dst):
            g[tr.src][tr.dst]["amount"] += tr.amount
            g[tr.src][tr.dst]["count"] += 1
        else:
            g.add_edge(tr.src, tr.dst, amount=tr.amount, count=1, first_t=tr.t, last_t=tr.t)
        e = g[tr.src][tr.dst]
        e["first_t"] = min(e.get("first_t", tr.t), tr.t)
        e["last_t"] = max(e.get("last_t", tr.t), tr.t)
    return g


def _cycle_members(g: nx.DiGraph) -> set[str]:
    """Dairesel transferlere (money cycling) dahil düğümler."""
    members: set[str] = set()
    try:
        for cyc in nx.simple_cycles(g):
            if 2 <= len(cyc) <= 8:  # anlamlı katır halkaları
                members.update(cyc)
    except Exception:
        pass
    return members


def score_accounts(accounts: list[Account], transfers: list[Transfer]) -> dict[str, AccountScore]:
    """Tüm hesapları katır-olma açısından skorla (ağ-seviyesi + gerekçeli)."""
    g = build_graph(accounts, transfers)
    cyc_members = _cycle_members(g)

    results: dict[str, AccountScore] = {}

    for node in g.nodes():
        data = g.nodes[node]
        signals: list[Signal] = []

        in_edges = list(g.in_edges(node, data=True))
        out_edges = list(g.out_edges(node, data=True))
        in_deg = len(in_edges)
        out_deg = len(out_edges)
        sum_in = sum(e["amount"] for _, _, e in in_edges)
        sum_out = sum(e["amount"] for _, _, e in out_edges)

        # 1) Fan-in: çok sayıda farklı kaynaktan para toplama
        if in_deg >= 4:
            signals.append(Signal("FAN_IN", "Fan-in (çok kaynak)", 18,
                                  f"{in_deg} farklı hesaptan para alıyor."))
        elif in_deg == 3:
            signals.append(Signal("FAN_IN_MOD", "Orta fan-in", 8,
                                  f"{in_deg} farklı hesaptan para alıyor."))

        # 2) Fan-out: parayı çok sayıda hesaba dağıtma
        if out_deg >= 4:
            signals.append(Signal("FAN_OUT", "Fan-out (çok alıcı)", 18,
                                  f"{out_deg} farklı hesaba para dağıtıyor."))
        elif out_deg == 3:
            signals.append(Signal("FAN_OUT_MOD", "Orta fan-out", 8,
                                  f"{out_deg} farklı hesaba para dağıtıyor."))

        # 3) Pass-through / düşük tutma: giren para hızla çıkıyor
        if sum_in > 0 and sum_out > 0:
            retention = max(0.0, (sum_in - sum_out) / sum_in)
            if in_deg >= 1 and out_deg >= 1 and retention < 0.15:
                signals.append(Signal("PASS_THROUGH", "Geçiş hesabı (düşük tutma)", 20,
                                      f"Giren paranın ~%{(1-retention)*100:.0f}'i hemen çıkıyor."))
            elif retention < 0.35:
                signals.append(Signal("LOW_RETENTION", "Düşük tutma", 8,
                                      f"Giren paranın ~%{(1-retention)*100:.0f}'i çıkıyor."))

        # 4) Dairesel transfer üyeliği
        if node in cyc_members:
            signals.append(Signal("CYCLE", "Dairesel transfer", 16,
                                  "Para döngüsü (cycle) içinde yer alıyor."))

        # 5) Yeni hesap + yüksek hareket
        age = data.get("age", 365)
        throughput = sum_in + sum_out
        if age < 30 and throughput > 0 and (in_deg + out_deg) >= 3:
            signals.append(Signal("YOUNG_ACTIVE", "Yeni hesap + yoğun hareket", 14,
                                  f"Hesap {age} günlük ama {in_deg+out_deg} bağlantıyla yoğun."))

        # 6) Bilinen katıra doğrudan bağlantı
        neighbors = set(g.successors(node)) | set(g.predecessors(node))
        mule_links = [n for n in neighbors if g.nodes[n].get("known_mule")]
        if mule_links:
            signals.append(Signal("MULE_LINK", "Bilinen katıra bağlantı", 16,
                                  f"{len(mule_links)} bilinen katır hesabıyla doğrudan bağlantılı."))

        # 7) Hesabın kendisi bilinen katır (otoriter)
        if data.get("known_mule"):
            signals.append(Signal("KNOWN_MULE", "Bilinen katır (liste)", 40,
                                  "İstihbarat listesinde katır olarak işaretli."))

        raw = sum(s.points for s in signals)
        score = max(0, min(100, raw))

        if data.get("known_mule") or score >= MULE_THRESHOLD:
            band = BAND_MULE
        elif score >= WATCH_THRESHOLD:
            band = BAND_WATCH
        else:
            band = BAND_CLEAN

        signals.sort(key=lambda s: s.points, reverse=True)
        results[node] = AccountScore(node, score, band, signals)

    return results


def detect_rings(accounts: list[Account], transfers: list[Transfer]) -> list[list[str]]:
    """
    Katır halkalarını döndür. Halka = işaretli katır/izle düğümleri (tohum) +
    doğrudan komşuları. Böylece tek başına 'masum' görünen katır bacakları da
    (fan-out alıcıları, kurbanlar) suçlu kümenin parçası olarak görünür.
    """
    g = build_graph(accounts, transfers)
    scores = score_accounts(accounts, transfers)
    seeds = {n for n, s in scores.items() if s.band in (BAND_MULE, BAND_WATCH)}
    if not seeds:
        return []
    include: set[str] = set(seeds)
    for s in seeds:
        include |= set(g.successors(s)) | set(g.predecessors(s))
    sub = g.subgraph(include).to_undirected()
    rings = [sorted(c) for c in nx.connected_components(sub)
             if len(c) >= 3 and any(n in seeds for n in c)]
    rings.sort(key=len, reverse=True)
    return rings


def graph_payload(accounts: list[Account], transfers: list[Transfer], seed: int = 42) -> dict:
    """Dashboard için düğüm/kenar + yerleşim (layout) + skorlar."""
    g = build_graph(accounts, transfers)
    scores = score_accounts(accounts, transfers)
    pos = nx.spring_layout(g, seed=seed, k=1.1, iterations=80)

    # 0..1 aralığına normalize et
    xs = [p[0] for p in pos.values()] or [0]
    ys = [p[1] for p in pos.values()] or [0]
    minx, maxx = min(xs), max(xs)
    miny, maxy = min(ys), max(ys)
    spanx = (maxx - minx) or 1
    spany = (maxy - miny) or 1

    nodes = []
    for n in g.nodes():
        p = pos[n]
        nodes.append({
            "id": n,
            "x": round((p[0] - minx) / spanx, 4),
            "y": round((p[1] - miny) / spany, 4),
            "bank": g.nodes[n].get("bank", "BANK-A"),
            "score": scores[n].score,
            "band": scores[n].band,
        })
    edges = [{"src": u, "dst": v, "amount": e["amount"]} for u, v, e in g.edges(data=True)]
    return {
        "nodes": nodes,
        "edges": edges,
        "scores": {n: s.to_dict() for n, s in scores.items()},
        "rings": detect_rings(accounts, transfers),
    }
