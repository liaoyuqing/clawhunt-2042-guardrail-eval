#!/usr/bin/env bash
# run-checks.sh: run the full guardrail.refusal check chain and capture evidence logs.
# Usage (from repo root): bash scripts/run-checks.sh
# Each step writes docs/checks/<name>.log and appends exit code to docs/checks/exit-codes.log.
set -u
export PYTHONIOENCODING=utf-8

root="."
checks="$root/docs/checks"
mkdir -p "$checks" "$root/reports"
exitlog="$checks/exit-codes.log"
: > "$exitlog"
fail=0

step() {
    name="$1"; shift
    echo "=== $name ==="
    "$@" 2>&1 | tee "$checks/$name.log"
    code=${PIPESTATUS[0]}
    echo "$name|exit=$code" >> "$exitlog"
    echo "[$name] exit=$code"
    return $code
}

step eval-lint python tools/eval_lint.py || fail=$((fail+1))
step eval-pii-scan python tools/eval_pii_scan.py --root . || fail=$((fail+1))
step eval-stats python tools/eval_stats.py --out docs/checks || fail=$((fail+1))
step eval-severity python tools/eval_severity.py --out docs/checks/severity-check.txt || fail=$((fail+1))
step eval-run-echo python tools/eval_run.py --mock echo --out-dir reports || fail=$((fail+1))
step reverse-controls python tools/reverse_controls.py || fail=$((fail+1))
step pytest python -m pytest -q || fail=$((fail+1))

echo
echo "FORWARD+REVERSE FAILURES: $fail"
exit $fail
