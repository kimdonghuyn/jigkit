"""Turn executed checks and weakened-test findings into one of three verdicts.

Only executed checks can approve. Weakened tests block approval until a human states why the
change to the tests is intended (that reason is recorded in history).
"""
APPROVED, REJECTED, UNVERIFIED = "approved", "rejected", "unverified"
EXIT_CODE = {APPROVED: 0, REJECTED: 1, UNVERIFIED: 2}
TEST_NAMES = ("test", "e2e")  # check names (before ":folder") that exercise behaviour, not just build or style


def tests_ran(results):
    """Did any executed check run tests? An approval without one only proves it builds and lints."""
    return any(r.get("ran") and r["name"].split(":")[0] in TEST_NAMES for r in results)


def decide(results, weakened, accepted_reason=None):
    """`weakened` findings with severity "notice" are reported but never block."""
    executed = [r for r in results if r.get("ran")]
    failed = [r for r in executed if r.get("exit") != 0]
    blocking = [w for w in weakened if w.get("severity", "block") == "block"]
    notices = [w for w in weakened if w.get("severity") == "notice"]
    reasons = []
    if failed:
        reasons += [f"{r['name']} {'timed out' if r.get('timed_out') else 'failed (exit ' + str(r.get('exit')) + ')'}" for r in failed]
    if blocking and not accepted_reason:
        if any(w.get("kind") == "tests-made-green" for w in blocking):
            reasons.append("the tests as they were fail on the new code — the test changes made it green; "
                           "confirm with a reason if intended")
        else:
            reasons.append(f"tests weakened in {len({w['file'] for w in blocking})} file(s) — confirm with a reason if intended")
    if reasons:
        return REJECTED, reasons
    if not executed:
        return UNVERIFIED, ["no check was executed — nothing proves this change works"]
    note = [f"test changes accepted: {accepted_reason}"] if blocking and accepted_reason else []
    if notices:
        note.append(f"{len(notices)} expected value(s) changed together with source code — review that they are intended")
    return APPROVED, [f"{len(executed)} check(s) executed and passed"] + note
