"""
Federated (bankalar-arası) sinyal paylaşımı simülasyonu.

Yapısal problem: bir bankanın katır tespiti, alıcı bankadaki modele hiç ulaşmaz.
Her banka yalnızca KENDİ hesaplarını görür. Bankalar-arası bir katır bacağı
(A bankasından B bankasındaki Y1'e) B tarafından tek başına 'temiz' görülebilir.

Burada minimal, gizlilik-korumalı bir paylaşım gösterilir:
banka ham müşteri verisi PAYLAŞMAZ; yalnızca hash'lenmiş risk sinyali paylaşır
(hash(hesap_id) -> "bu hesap doğrulanmış katırdan fon aldı"). Alıcı banka
kendi hesap id'lerini aynı şemayla hash'leyip eşleştirir ve erken işaretler.
"""

from __future__ import annotations

import hashlib

from .graph_engine import (
    Account, Transfer, build_graph, score_accounts,
    BAND_MULE, BAND_WATCH, Signal, AccountScore,
    WATCH_THRESHOLD, MULE_THRESHOLD, BAND_CLEAN,
)

_SALT = "mule-graph-federation-v1"


def anon(account_id: str) -> str:
    """Gizlilik-korumalı takma ad (ham id paylaşılmaz)."""
    return hashlib.sha256((_SALT + account_id).encode()).hexdigest()[:12]


def _visible_to(bank: str, accounts, transfers):
    """Bir bankanın görebildiği alt-graf: kendi hesapları + onlara değen transferler."""
    own = {a.id for a in accounts if a.bank == bank}
    vis_acc = [a for a in accounts if a.id in own]
    # Diğer bankadaki uç noktaları 'dış' düğüm olarak ekle (görünür ama sahiplenilmez)
    ext_ids = set()
    vis_tr = []
    for tr in transfers:
        if tr.src in own or tr.dst in own:
            vis_tr.append(tr)
            if tr.src not in own:
                ext_ids.add(tr.src)
            if tr.dst not in own:
                ext_ids.add(tr.dst)
    id_to_acc = {a.id: a for a in accounts}
    for eid in ext_ids:
        base = id_to_acc.get(eid)
        vis_acc.append(Account(eid, bank="DIŞ", account_age_days=base.account_age_days if base else 365))
    return own, vis_acc, vis_tr


def run_federated(accounts: list[Account], transfers: list[Transfer]) -> dict:
    """
    Federasyon KAPALI ve AÇIK durumları karşılaştır.
    Döner: her banka için işaretlenen hesaplar ve 'yalnız federasyonla yakalanan' hesaplar.
    """
    banks = sorted({a.bank for a in accounts})
    result = {"banks": {}, "federated_only_catches": []}

    # 1) Her banka kendi görünürlüğüyle skorlar (federasyon KAPALI)
    own_map = {}
    local_scores = {}
    for bank in banks:
        own, vis_acc, vis_tr = _visible_to(bank, accounts, transfers)
        own_map[bank] = own
        scores = score_accounts(vis_acc, vis_tr)
        local_scores[bank] = {aid: scores[aid] for aid in own if aid in scores}

    # 2) Paylaşılan anonim sinyaller: doğrulanmış katırlar + onların DIŞ alıcıları
    #    (bir katır başka bankadaki bir hesaba para gönderdiyse, o hesabın hash'i paylaşılır)
    shared: dict[str, dict] = {}   # anon(dst) -> {from_bank, reason}
    for bank in banks:
        own = own_map[bank]
        for aid, sc in local_scores[bank].items():
            if sc.band == BAND_MULE:
                # bu katırın dış (başka banka) alıcıları
                for tr in transfers:
                    if tr.src == aid and tr.dst not in own:
                        shared[anon(tr.dst)] = {"from_bank": bank}

    # 3) Federasyon AÇIK: her banka kendi hesap hash'lerini paylaşılan sinyalle eşler
    fed_scores = {}
    for bank in banks:
        own, vis_acc, vis_tr = _visible_to(bank, accounts, transfers)
        base = score_accounts(vis_acc, vis_tr)
        fed = {}
        for aid in own:
            sc = base.get(aid)
            if sc is None:
                continue
            hit = shared.get(anon(aid))
            if hit:
                boosted = list(sc.signals) + [Signal(
                    "FEDERATED_HIT", "Federated sinyal (bankalar-arası)", 45,
                    f"{hit['from_bank']} doğrulanmış bir katırdan bu hesaba fon aktarıldığını bildirdi.")]
                new_score = min(100, sum(s.points for s in boosted))
                new_band = BAND_MULE if new_score >= MULE_THRESHOLD else (
                    BAND_WATCH if new_score >= WATCH_THRESHOLD else BAND_CLEAN)
                boosted.sort(key=lambda s: s.points, reverse=True)
                fed[aid] = AccountScore(aid, new_score, new_band, boosted)
            else:
                fed[aid] = sc
        fed_scores[bank] = fed

    # 4) Karşılaştır: federasyonla banda giren (KATIR/İZLE) ama tek başına TEMİZ olanlar
    for bank in banks:
        before = {aid: local_scores[bank][aid].band for aid in local_scores[bank]}
        after = {aid: fed_scores[bank][aid].band for aid in fed_scores[bank]}
        flagged_before = [a for a, b in before.items() if b != BAND_CLEAN]
        flagged_after = [a for a, b in after.items() if b != BAND_CLEAN]
        result["banks"][bank] = {
            "flagged_without_federation": sorted(flagged_before),
            "flagged_with_federation": sorted(flagged_after),
            "scores_with_federation": {a: fed_scores[bank][a].to_dict() for a in fed_scores[bank]},
        }
        for aid in flagged_after:
            if before.get(aid, BAND_CLEAN) == BAND_CLEAN:
                result["federated_only_catches"].append({"account": aid, "bank": bank})

    return result
