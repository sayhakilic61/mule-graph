#!/usr/bin/env bash
# MULE-GRAPH VERIFY — 'docker compose up -d' SONRASI çalıştır.
set -uo pipefail
cd "$(dirname "$0")"
RED='\033[0;31m'; GREEN='\033[0;32m'; YELLOW='\033[1;33m'; NC='\033[0m'
ok(){ echo -e "${GREEN}  ✓${NC} $1"; }; warn(){ echo -e "${YELLOW}  ! ${NC} $1"; }; fail(){ echo -e "${RED}  ✗${NC} $1"; }
echo "=== MULE-GRAPH verify (kurulum sonrası) ==="; echo

if command -v docker >/dev/null 2>&1; then
  SUBNET=$(docker network inspect mule-graph-net -f '{{range .IPAM.Config}}{{.Subnet}}{{end}}' 2>/dev/null || echo "")
  if [ -n "${SUBNET}" ]; then
    echo "Container subnet'i: ${SUBNET}"
    if echo "${SUBNET}" | grep -qE '^192\.168\.10\.'; then fail "Subnet LAN ile ÇAKIŞIYOR! 'docker compose down' yap, bana yaz."
    else ok "Subnet LAN 192.168.10.0/24 ile çakışmıyor."; fi
    if command -v ip >/dev/null 2>&1; then
      PREFIX=$(echo "${SUBNET}" | cut -d. -f1-2)
      if ip -o -4 addr show 2>/dev/null | grep -vE 'docker|br-|veth|flannel|cni|mule-graph' | grep -q " ${PREFIX}\."; then
        warn "Subnet ön eki (${PREFIX}.x) FİZİKSEL bir arayüze benziyor — çıktıyı bana gönder."; fi
    fi
  else warn "Subnet okunamadı."; fi
  echo
  PUB=$(docker ps --filter "name=mule-graph" --format '{{.Names}} -> {{.Ports}}')
  echo "Yayınlanan portlar:"; echo "${PUB}" | sed 's/^/    /'
  echo
  ST=$(docker inspect -f '{{.State.Status}}' mule-graph-api 2>/dev/null || echo "yok")
  [ "$ST" = "running" ] && ok "mule-graph-api çalışıyor." || fail "mule-graph-api durumu: $ST"
fi
echo
echo "Dashboard:  http://192.168.10.103:${HOST_PORT:-8093}"
echo "Bitince ekran görüntüsü at."
