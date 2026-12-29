#!/usr/bin/env bash
# Run from the release checkout root, with pinned Python and Chromium available.
set -eu
umask 077
mkdir "${1:?Use a fresh evidence directory}"
export EVIDENCE_DIR="$(realpath "$1")" PYTHONDONTWRITEBYTECODE=1
unset PYTHONOPTIMIZE
out=$EVIDENCE_DIR
browser=${BROWSER_PYTHON:-python}
pid=
finish(){
    rc=$?
    if [[ -n $pid ]]; then
        kill "$pid" 2>/dev/null || true
        wait "$pid" || true
    fi
    echo "overall $rc" >>"$out/status.txt"
}
trap finish EXIT
run(){
    name=$1
    shift
    code=0
    echo "Running $name"
    "$@" >"$out/$name.txt" 2>&1 || code=$?
    echo "$name $code" >>"$out/status.txt"
    if ((code)); then tail -20 "$out/$name.txt"; return "$code"; fi
}
{ git rev-parse HEAD || true; python -V; chromium --version; "$browser" -c 'import importlib.metadata as m;print("playwright",m.version("playwright"))'; cat standalone/requirements.txt; } > "$out/version.txt"
sha256sum prototype/*.{py,js,sh} test*.py verification/test_contract.py verification/external.sha256 ds_core.py standalone/*.py standalone/requirements.txt >"$out/source.sha256"
run originals sha256sum -c verification/external.sha256
run legacy python -m pytest -q -p no:cacheprovider test_simulator.py test_rock_r3.py test_rock_r4.py test_rock_r5.py verification/test_contract.py test_limits.py test_drafts.py
run model python -m pytest -q -p no:cacheprovider prototype/test_v2.py
run diagnostics python -m pytest -q -p no:cacheprovider prototype/test_diagnostics.py
run interpretation python -m pytest -q -p no:cacheprovider prototype/test_interpretation.py
run rock_v2 python -m pytest -q -p no:cacheprovider test_rock_v2_diagnostics.py
run diagnostic_edges python prototype/diag_edges.py
run counter python prototype/v2counter.py
run port python -c 'import socket; s=socket.socket(); s.setsockopt(socket.SOL_SOCKET,socket.SO_REUSEADDR,1); s.bind(("127.0.0.1",8534));s.listen(1)'
python -m streamlit run standalone/simulator.py --server.address 127.0.0.1 --server.port 8534 --server.headless true --browser.gatherUsageStats false >"$out/service.log" 2>&1 &
pid=$!
for _ in {1..45}; do
    kill -0 "$pid"
    if [[ $(curl --noproxy '*' -fs --max-time 2 http://127.0.0.1:8534/_stcore/health) == ok ]];then break;fi
    sleep 1
done
run browser "$browser" -u prototype/browser.py
run replay python prototype/replay.py "$out"
run oracle python prototype/v2oracle.py "$out"
run diagnostic_oracle python prototype/diag_oracle.py "$out"
run diagnostic_replay python prototype/diagnostic_replay.py "$out" --fixture
run unchanged sha256sum -c "$out/source.sha256"
