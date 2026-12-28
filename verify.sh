#!/usr/bin/env bash
# Linux, from project root. Never deploy or change remote state.
set -eu
umask 077
mkdir "${1:?Supply a new output directory}"
export EVIDENCE_DIR="$(realpath "$1")" PYTHONDONTWRITEBYTECODE=1
unset PYTHONOPTIMIZE
browser=${BROWSER_PYTHON:-python}
out=$EVIDENCE_DIR
pid=
finish() {
    rc=$?
    if [[ -n $pid ]]; then
        awk '/^VmHWM:|^VmRSS:|^Threads:/' "/proc/$pid/status" > "$out/server-memory.txt" || true
        kill "$pid" 2>/dev/null || true
        wait "$pid" || true
    fi
    echo "overall $rc" >> "$out/status.txt"
}
trap finish EXIT
run() {
    local name=$1 code=0
    shift
    echo "Running $name"
    "$@" > "$out/$name.txt" 2>&1 || code=$?
    echo "$name $code" >> "$out/status.txt"
    if (( code )); then tail -20 "$out/$name.txt"; return "$code"; fi
}
{
    git rev-parse HEAD 2>/dev/null || echo "Archive without Git metadata"
    git status --porcelain --untracked-files=no 2>/dev/null || true
    python -V
    "$browser" -c 'import importlib.metadata as m; print("playwright",m.version("playwright"))'
    chromium --version
    echo 'Local automation only. No independent sign-off.'
} > "$out/version.txt"
sha256sum *.py standalone/*.{py,txt} requirements-simulator.txt verify.sh verification/*.{py,sha256,md} > "$out/source.sha256"
run originals sha256sum -c verification/external.sha256
run preflight python verification/preflight.py
run dependencies uv pip check --python "$(command -v python)"
run regression python -m pytest -q -p no:cacheprovider test_simulator.py test_rock_r3.py test_rock_r4.py test_rock_r5.py
run oracle python -m pytest -q -p no:cacheprovider verification/test_contract.py test_limits.py
run drafts python -m pytest -q -p no:cacheprovider test_drafts.py
run port python -c 'import socket; s=socket.socket(); s.setsockopt(socket.SOL_SOCKET,socket.SO_REUSEADDR,1); s.bind(("127.0.0.1",8501)); s.listen(1)'
python -m streamlit run standalone/simulator.py --server.address 127.0.0.1 --server.port 8501 --server.headless true --browser.gatherUsageStats false > "$out/service.log" 2>&1 &
pid=$!
ready() {
    for _ in {1..60}; do
        kill -0 "$pid" || return 1
        if [[ $(curl --noproxy '*' -fs --max-time 2 http://127.0.0.1:8501/_stcore/health) == ok ]]; then echo ok; return 0; fi
        sleep 1
    done
    return 1
}
run health ready
run browser "$browser" -u verify_browser.py
run transfers "$browser" -u verify_transfer.py
run visibility "$browser" -u verify_visibility.py
run recovery "$browser" -u verify_drafts.py
run replay python verification/replay.py "$out"
run unchanged sha256sum -c "$out/source.sha256"
kill -0 "$pid"
echo 'Local verification complete. Independent review is recorded separately.'
