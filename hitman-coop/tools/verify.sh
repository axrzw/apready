#!/usr/bin/env bash
# Verifies a HITMAN Co-op source tree on Linux without the game:
#   core tests under ASan/UBSan, relay tests, and nettest host/join over real UDP:
#   clean link, bad link (120 ms, 5% loss, 6 s outage), 15 s outage + rejoin, relay join code,
#   and in our fork a game of four (three named bots through the relay).
# usage: hitman-coop/tools/verify.sh <path to hitman-coop source> [work dir]
set -u
SRC=$(cd "$1" && pwd); WORK=${2:-$(mktemp -d)}; mkdir -p "$WORK"
TOOLS=$(cd "$(dirname "$0")" && pwd); SHIM=$TOOLS/linux-shim
FAILS=0; ok() { echo "PASS  $1"; }; bad() { echo "FAIL  $1"; FAILS=$((FAILS+1)); }
CXX="g++ -std=c++23 -O1 -g -fsanitize=address,undefined -I$SRC/core/include -I$SHIM"
CORE="$SRC/core/src/Connection.cpp $SRC/core/src/GameEvents.cpp $SRC/core/src/Interpolation.cpp $SRC/core/src/Protocol.cpp $SRC/core/src/RelaySocket.cpp $SRC/core/src/Session.cpp $(ls $SRC/core/src/SocketHub.cpp $SRC/core/src/PlayerHub.cpp $SRC/core/src/Party.cpp 2>/dev/null) $WORK/Socket_linux.cpp"

python3 -I "$SHIM/make_socket.py" "$SRC/core/src/Socket.cpp" "$WORK/Socket_linux.cpp" || { echo "FAIL  socket shim"; exit 1; }
$CXX $CORE $SRC/core/tests/*.cpp -o "$WORK/coop_tests" 2> "$WORK/build-tests.log" || { bad "build core tests (see $WORK/build-tests.log)"; }
$CXX -I"$SHIM/inc" -DCOOP_DEFAULT_RELAY='""' $CORE "$SRC/core/nettest/NetTest.cpp" -o "$WORK/nettest" 2> "$WORK/build-nettest.log" || { bad "build nettest (see $WORK/build-nettest.log)"; }

if [ -x "$WORK/coop_tests" ]; then
  timeout 600 "$WORK/coop_tests" > "$WORK/tests.log" 2>&1
  grep -q " 0 failed, 0 failed checks" "$WORK/tests.log" && ok "core tests: $(grep -oE '^[0-9]+ tests' "$WORK/tests.log")" || bad "core tests (see $WORK/tests.log)"
fi
timeout 300 python3 -I "$SRC/server/test_relay.py" > "$WORK/relay-tests.log" 2>&1 && ok "relay server tests" || bad "relay server tests"
[ -x "$WORK/nettest" ] || { echo "$FAILS failed"; exit 1; }

cd "$WORK"
pair() { # name host_port join_target secs [proxy args...]
  local name=$1 hp=$2 target=$3 secs=$4; shift 4
  (timeout 120 ./nettest host "$hp" --relay none --seconds "$((secs+3))" > "host-$name.log" 2>&1 &)
  [ $# -gt 0 ] && (timeout 120 python3 -I "$TOOLS/badnet.py" "$@" > /dev/null 2>&1 &)
  sleep 1
  timeout 120 ./nettest join "$target" --relay none --seconds "$secs" > "join-$name.log" 2>&1
}
pair clean 47201 127.0.0.1:47201 12
[ "$(grep -c '^  PASS' join-clean.log)" = 4 ] && ok "two copies, clean link" || bad "two copies, clean link"
pair badnet 47211 127.0.0.1:47212 30 47212 47211 60 20 0.05 "14-20"
[ "$(grep -c '^  PASS' join-badnet.log)" = 4 ] && ok "bad link: 120 ms, 5% loss, 6 s outage" || bad "bad link"
pair drop 47221 127.0.0.1:47222 25 47222 47221 30 5 0.0 "8-23"
grep -q "Lost connection to the host" join-drop.log && ok "15 s outage: clean 'lost connection'" || bad "15 s outage message"
sleep 2; timeout 60 ./nettest join 127.0.0.1:47221 --relay none --seconds 8 > join-rejoin.log 2>&1
[ "$(grep -c "friend joined" host-drop.log)" -ge 2 ] && grep -q "partner visible" join-rejoin.log && ok "rejoin after the drop" || bad "rejoin after the drop"
grep -qiE "AddressSanitizer|runtime error" *.log && bad "sanitizer reports in nettest logs" || ok "no sanitizer reports"

(timeout 60 python3 -I "$SRC/server/relay.py" --port 47230 > relay.log 2>&1 &); sleep 1
(timeout 60 ./nettest host 47231 --relay 127.0.0.1:47230 --seconds 12 > host-relay.log 2>&1 &); sleep 3
CODE=$(grep -oP "JOIN CODE:\s+\K[A-Z0-9]{6}" host-relay.log | head -1)
timeout 60 ./nettest join "${CODE:-NONE}" --relay 127.0.0.1:47230 --seconds 12 > join-relay.log 2>&1
[ "$(grep -c '^  PASS' join-relay.log)" = 4 ] && ok "relay join code ($CODE)" || bad "relay join code"
if grep -q -- "--players" "$SRC/core/nettest/NetTest.cpp"; then # our fork: a game of four through the relay
  (timeout 90 python3 -I "$SRC/server/relay.py" --port 47240 > relay4.log 2>&1 &); sleep 1
  (timeout 90 ./nettest host 47241 --relay 127.0.0.1:47240 --players 4 --seconds 60 > host-four.log 2>&1 &); sleep 3
  CODE=$(grep -oP "JOIN CODE:\s+\K[A-Z0-9]{6}" host-four.log | head -1)
  for n in one two three; do (timeout 80 ./nettest bot "${CODE:-NONE}" "b$n-cmd.txt" --relay 127.0.0.1:47240 --name "Bot $n" > "bot-$n.log" 2>&1 &); sleep 1.5; done
  sleep 8; for n in one two three; do echo others > "b$n-cmd.txt"; done; sleep 2
  timeout 20 ./nettest bot "${CODE:-NONE}" bfour-cmd.txt --relay 127.0.0.1:47240 --name "Bot four" > bot-four.log 2>&1
  echo quit > bthree-cmd.txt; sleep 6; echo others > bone-cmd.txt; sleep 2
  grep -q "Players: 3 of 3: Bot one, Bot two, Bot three$" host-four.log && [ "$(grep -l 'Others: 2 shown' bot-one.log bot-two.log bot-three.log | wc -l)" = 3 ] &&
    ok "four players: three bots in sync, each sees the other two" || bad "four players: three bots together"
  grep -qi "full" bot-four.log && ok "four players: a fourth guest is turned away" || bad "four players: a fourth guest"
  grep -q "Players: 2 of 3: Bot one, Bot two$" host-four.log && grep -q "Others: 1 shown, 0 poses, names: Bot two" bot-one.log &&
    ! grep -q "Session ended" bot-one.log bot-two.log && ok "four players: one leaves, two play on" || bad "four players: one leaves"
  grep -q " [1-9][0-9]* over 5 m" bot-one.log bot-two.log bot-three.log && bad "four players: NPCs out of place" || ok "four players: every sync check agrees"
  grep -qiE "AddressSanitizer|runtime error" *.log && bad "sanitizer reports (four players)" || true
fi
pkill -f "nettest host" 2>/dev/null; pkill -f "relay.py --port 47230" 2>/dev/null; pkill -f "relay.py --port 47240" 2>/dev/null; pkill -f badnet.py 2>/dev/null
echo "logs: $WORK"; echo "$FAILS failed"; [ $FAILS = 0 ]
