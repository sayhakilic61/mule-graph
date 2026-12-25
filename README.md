# 🕸️ Mule-Graph — Para Katırı (Money Mule) Ağı Tespiti

![Lisans](https://img.shields.io/badge/Lisans-T%C3%BCm%20Haklar%C4%B1%20Sakl%C4%B1-8A2BE2)
![python](https://img.shields.io/badge/python-3.12-3776ab)
![fastapi](https://img.shields.io/badge/FastAPI-async-009688)
![networkx](https://img.shields.io/badge/NetworkX-graph-ff7043)
![docker](https://img.shields.io/badge/Docker-compose-2496ed)
![tests](https://img.shields.io/badge/tests-10%2F10%20passing-15803d)

> Network-level detection of **money mule accounts** — the receiving side of the scam economy — with a privacy-preserving **cross-bank federated signal** demo.

Katır (mule) hesapları KYC'den geçmiş, tek tek "normal" görünen hesaplardır; tek hesaba bakan kural tabanlı sistemler onları kaçırır. Bu motor **ağ-seviyesinde** çalışır ve sektörün asıl çözemediği yapısal probleme dokunur: **bankalar-arası körlük**.

---

## Neden bu problem hâlâ açık?

İki duvar var:
1. **Kurum-içi silo** — bir bankanın fraud ekibinin katır tespiti, aynı bankanın AML modeline bile ulaşmaz.
2. **Bankalar-arası körlük** — katır ağı doğası gereği bankalar arasıdır. A bankasından çıkan para, B bankasındaki katırlara dağılır. Kimse komşusunun grafiğini göremez; federated/anonim paylaşım modelleri sektörde henüz yeni yeni deneniyor.

Çözüm hesap-seviyesinden **ağ-seviyesine** geçmektir — grafik analizi.

## Ne yapıyor

- **Grafik tespiti** — hesaplar düğüm, transferler kenar. Örüntüler: fan-in (çok kaynaktan toplama), fan-out (çok alıcıya dağıtma), dairesel transfer (cycle / layering), geçiş hesabı (pass-through / düşük tutma), yeni hesap + yoğun hareket, bilinen katıra bağlantı.
- **Açıklanabilir skorlama** — her hesap TEMİZ / İZLE / KATIR bandına düşer; hangi sinyalin kaç puan kattığı gösterilir.
- **Katır halkası tespiti** — tek başına masum görünen katır bacakları (fan-out alıcıları) da suçlu kümenin parçası olarak işaretlenir.
- **Federated (bankalar-arası) simülasyon** — gizlilik-korumalı sinyal paylaşımı: banka ham müşteri verisi paylaşmaz; yalnız hash'lenmiş risk sinyali paylaşır. Alıcı bankanın tek başına göremediği katır bacağı böylece yakalanır.

## Federated demo (öne çıkan)

`Bankalar-arası zincir` senaryosunda: Bank-A toplayıcı katır M0'ı yakalar, ama fonun bir bacağı Bank-B'deki `Y1`'e gider. Bank-B `Y1`'i tek başına baktığında **temiz** görür (`federasyon KAPALI → []`). Bank-A'nın gizlilik-korumalı sinyaliyle `Y1` **KATIR** olarak işaretlenir (`federasyon AÇIK → [Y1]`). İşte sektörün "yapamıyoruz" dediği şeyin çalışan bir prototipi.

## Mimari

```
Dashboard (SVG grafik + federated panel)
        │
        ▼
   FastAPI  ──►  Grafik motoru (NetworkX, saf & test edilir)
                     ├─ hesap skorlama (açıklanabilir)
                     ├─ halka tespiti (connected components)
                     └─ federated (hash'li sinyal paylaşımı)
```

## Proje yapısı

```
mule-graph/
├── api/
│   ├── graph_engine.py   # grafik kurma + örüntü tespiti + skorlama
│   ├── federated.py      # bankalar-arası anonim sinyal paylaşımı
│   ├── scenarios.py      # demo ağları (normal / halka / döngü / bankalar-arası)
│   ├── main.py           # FastAPI: dashboard + API
│   ├── static/index.html # SVG grafik dashboard
│   └── Dockerfile
├── tests/test_engine.py  # birim + senaryo + federated testleri
├── docker-compose.yml    # güvenlik öncelikli (tek port, izole ağ)
├── preflight.sh          # kurulum ÖNCESİ kontrol
└── verify.sh             # kurulum SONRASI kontrol
```

## Güvenli kurulum

```bash
cp .env.example .env
./preflight.sh
docker compose up -d --build
./verify.sh
```

Dashboard: `http://<host>:8093` (port `.env`'den ayarlanır). Yalnız dashboard portu host'a açılır; `network_mode: host` yok; DNS'e dokunulmaz; ağ subnet'i izole edilir.

## Testler

```bash
python -m pytest tests/ -v
```

## Yazar

**Sayha Kılıç** — banka ödeme sistemleri & altyapı mühendisi
[GitHub](https://github.com/sayhakilic61) · [sayha.cloud](https://sayha.cloud)

## Lisans

**Tüm Hakları Saklıdır.** Kod yalnızca görüntüleme ve inceleme içindir; yazılı izin olmadan kopyalanamaz, değiştirilemez, dağıtılamaz veya başka projelerde kullanılamaz. Ayrıntılar ve FSEK uyarısı: [LICENSE](LICENSE).

© 2026 Sayha Kılıç

---

*Bu depo, gerçek banka verisi/altyapısı olmadan sentetik senaryolarla çalışan bir referans/gösterim projesidir. `scam-shield` (yetkili ödeme dolandırıcılığı) ile birlikte scam ekonomisini iki uçtan — gönderen ve alıcı — kıskaca alır.*
