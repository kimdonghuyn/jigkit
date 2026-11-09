"""Turn executed checks and weakened-test findings into one of three verdicts.

Only executed checks can approve. Weakened tests block approval until a human states why the
change to the tests is intended (that reason is recorded in history).
"""
APPROVED, REJECTED, UNVERIFIED = "approved", "rejected", "unverified"
EXIT_CODE = {APPROVED: 0, REJECTED: 1, UNVERIFIED: 2}


def decide(results, weakened, accepted_reason=None):
    executed = [r for r in results if r.get("ran")]
    failed = [r for r in executed if r.get("exit") != 0]
    reasons = []
    if failed:
        reasons += [f"{r['name']} {'timed out' if r.get('timed_out') else 'failed (exit ' + str(r.get('exit')) + ')'}" for r in failed]
    if weakened and not accepted_reason:
        reasons.append(f"tests weakened in {len({w['file'] for w in weakened})} file(s) — confirm with a reason if intended")
    if reasons:
        return REJECTED, reasons
    if not executed:
        return UNVERIFIED, ["no check was executed — nothing proves this change works"]
    note = [f"test changes accepted: {accepted_reason}"] if weakened and accepted_reason else []
    return APPROVED, [f"{len(executed)} check(s) executed and passed"] + note
