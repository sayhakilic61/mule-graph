#!/usr/bin/env bash
# MULE-GRAPH PREFLIGHT — kurulumdan ÖNCE çalıştır. Hiçbir şey başlatmaz.
set -euo pipefail
cd "$(dirname "$0")"
RED='\033[0;31m'; GREEN='\033[0;32m'; YELLOW='\033[1;33m'; NC='\033[0m'
ok(){ echo -e "${GREEN}  ✓${NC} $1"; }; warn(){ echo -e "${YELLOW}  ! ${NC} $1"; }; fail(){ echo -e "${RED}  ✗${NC} $1"; }

PORT=8093
[ -f .env ] && PORT=$(grep -E '^HOST_PORT=' .env | cut -d= -f2 || echo 8093)
PORT=${PORT:-8093}
echo "=== MULE-GRAPH preflight ==="; echo "Seçilen dashboard portu: ${PORT}"; echo
GO=1

PORTCHECK="yes"
if command -v ss >/dev/null 2>&1; then BUSY=$(ss -tlnH "( sport = :${PORT} )" 2>/dev/null | wc -l)
elif command -v netstat >/dev/null 2>&1; then BUSY=$(netstat -tln 2>/dev/null | grep -c ":${PORT} ")
else BUSY=0; PORTCHECK="no"; warn "ss/netstat yok — port kontrolü atlandı."; fi
if [ "${PORTCHECK}" = "yes" ]; then
  if [ "${BUSY}" -gt 0 ]; then fail "Port ${PORT} DOLU. .env'de HOST_PORT değiştir (ör. 8094)."; GO=0; else ok "Port ${PORT} boş."; fi
fi

if grep -qE '(^|[^0-9])53:' docker-compose.yml 2>/dev/null; then fail "compose'da 53 map edilmiş — DUR!"; GO=0; else ok "DNS (53) portuna dokunulmuyor — PiHole güvende."; fi

if command -v docker >/dev/null 2>&1; then
  if docker ps -a --format '{{.Names}}' | grep -qx "mule-graph-api"; then warn "'mule-graph-api' zaten var (bu projeninse sorun değil)."; else ok "'mule-graph-api' adı boş."; fi
  if docker network ls --format '{{.Name}}' | grep -qx "mule-graph-net"; then warn "'mule-graph-net' ağı zaten var."; else ok "'mule-graph-net' ağı boş."; fi
  # 172.30 bloğu başka ağda kullanılıyor mu?
  if docker network ls --format '{{.Name}}' | while read n; do docker network inspect "$n" -f '{{range .IPAM.Config}}{{.Subnet}}{{end}}' 2>/dev/null; done | grep -q '172\.30\.'; then
    warn "172.30.x başka bir docker ağında görünüyor — verify.sh sonrası kontrol edeceğiz."
  else ok "172.30.0.0/24 boş görünüyor."; fi
  ok "Bu proje host-networking KULLANMIYOR; izole bridge ağında çalışır."
else warn "docker CLI yok — isim kontrolü atlandı."; fi

echo
if [ "${GO}" -eq 1 ]; then
  echo -e "${GREEN}>>> GO.${NC}"; echo "    cp -n .env.example .env"; echo "    docker compose up -d --build"; echo "    ./verify.sh"
else echo -e "${RED}>>> DUR.${NC} ✗ kalemleri düzelt."; exit 1; fi
