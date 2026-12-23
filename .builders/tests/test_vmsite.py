"""Does the VM lane's page say which runner a run drew, and survive one that does not?

The page is a series: the same wheels, served in the same guest, one
run a week. Its numbers are the emulator's on whatever hosted runner
GitHub assigned, and the two it has assigned so far differ by a factor
of two -- 27 minutes for the five stages on an EPYC 9V45, 50 on a Xeon
8573C (runs 50134881230 and 50151753451, 2026-12-17). A series that
does not name the runner reads the second of those as a regression in
the wheels.

So the workflow adds the runner to each summary and vmsite.py puts it
in the table, on the run's own page and under each bar group. What
needs a test and not a comment:

    a run with a runner         -> named, in the short form an axis has room for
    a run published without one -> an em dash, and the page still builds
    a failed stage              -> on the page as a failure, not left out
    one run                     -> no chart: one bar is not a series
    index.json                  -> what docs/javascripts/vm.js reads from it

The second matters because summaries are never rewritten: every run
published before the runner was kept stays on the page as it was.

Synthetic summaries, no guest, no network: it runs in CI beside ruff.

    python3 -I .builders/tests/test_vmsite.py
"""

import json
import sys
import tempfile
from pathlib import Path

# The module under test, found relative to this file rather than from an
# install, so the test runs against the working tree.
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import vmsite  # noqa: E402

EPYC = "AMD EPYC 9V45 96-Core Processor"
XEON = "Intel(R) Xeon(R) Platinum 8573C"


def summary(runner=None, fail=None, scale=1.0):
    """One run as vm-test.sh writes it, with the workflow's addition."""
    stages = [{"name": "install", "result": "pass",
               "metrics": {"seconds": 127.1 * scale}, "checks": []}]
    for name in vmsite.STAGES:
        failed = name == fail
        stages.append({
            "name": name,
            "result": "fail" if failed else "pass",
            "metrics": {} if failed else {
                "startup_s": 190.4 * scale, "seconds": 305.2 * scale,
                "decode_tps": 0.141 / scale,
                "computed_s": 22.2 * scale, "cached_s": 12.6 * scale},
            "checks": [{"result": "fail" if failed else "pass",
                        "name": "/health answered", "detail": ""}],
        })
    s = {"schema": 1, "arch": "gfx1250",
         "rocm_torch": "10.2.0.20261220+gfx1250.671a1817",
         "stages": stages}
    if runner:
        s["runner"] = {"cpu": runner, "cpus": 4}
    return s


def build(runs):
    """{stamp: summary} -> the directory vmsite wrote, as {name: text}."""
    with tempfile.TemporaryDirectory() as d:
        root = Path(d)
        for stamp, s in runs.items():
            (root / stamp).mkdir()
            (root / stamp / "summary.json").write_text(json.dumps(s))
        rc = vmsite.main([str(root)])
        if rc != 0:
            raise AssertionError(f"vmsite.main returned {rc}")
        return {str(p.relative_to(root)): p.read_text()
                for p in root.rglob("*") if p.is_file()}


def check(what, got, want):
    if got != want:
        raise AssertionError(f"{what}: got {got!r}, want {want!r}")
    print(f"  ok  {what} = {got!r}")


def test_runner_is_named_short():
    """Two words each, and the two runners seen so far stay distinct."""
    check("EPYC", vmsite.runner_of({"runner": {"cpu": EPYC}}), "EPYC 9V45")
    check("Xeon", vmsite.runner_of({"runner": {"cpu": XEON}}), "Xeon 8573C")
    check("in full", vmsite.runner_of({"runner": {"cpu": XEON}}, short=False),
          XEON)
    older = {"runner": {"cpu": "Intel(R) Xeon(R) CPU E5-2673 v4 @ 2.30GHz"}}
    check("a clock speed is dropped", vmsite.runner_of(older), "Xeon E5-2673")


def test_run_without_a_runner_still_builds():
    """A summary from before the runner was kept: a dash, not a crash."""
    check("no runner key", vmsite.runner_of({}), None)
    check("an empty one", vmsite.runner_of({"runner": {"cpu": None}}), None)
    out = build({"20261217T191000Z": summary(),
                 "20261227T120000Z": summary(EPYC)})
    index = out["index.html"]
    check("both runs listed", index.count("<tr><td><a href="), 2)
    check("the old run has a dash", "<td>—</td>" in index, True)
    check("the new run is named", "<td>EPYC 9V45</td>" in index, True)
    check("the markdown has the column",
          "| run | build | runner |" in out["index.md"], True)


def test_runner_is_under_each_bar_group():
    """The chart names the runner where the eye is, not only in the table."""
    out = build({"20261220T120000Z": summary(EPYC),
                 "20261227T120000Z": summary(XEON, scale=2.0)})
    svg = out["stage.svg"]
    check("EPYC on the axis", ">EPYC 9V45</text>" in svg, True)
    check("Xeon on the axis", ">Xeon 8573C</text>" in svg, True)
    run = out["20261227T120000Z/index.html"]
    check("the run's page has it in full", f"{XEON}, 4 CPUs" in run, True)


def test_failed_stage_is_published_as_a_failure():
    """A lane that stopped passing is what the page is for."""
    out = build({"20261220T120000Z": summary(EPYC),
                 "20261227T120000Z": summary(EPYC, fail="nixl-nvme")})
    index = out["index.html"]
    check("the failure is on the index", '<td class="fail">FAIL</td>' in index,
          True)
    check("and the run before it is not", index.count('class="fail"'), 1)


def test_one_run_draws_no_chart():
    """One bar is not a series, and a stale chart is not left behind."""
    out = build({"20261227T120000Z": summary(EPYC)})
    check("no charts", sorted(n for n in out if n.endswith(".svg")), [])
    check("but a page", "index.html" in out, True)


def test_index_json_is_what_the_docs_page_reads():
    """docs/javascripts/vm.js draws the site's page from this file alone."""
    out = build({"20261217T191000Z": summary(),
                 "20261220T120000Z": summary(EPYC),
                 "20261227T120000Z": summary(XEON, fail="nixl-nvme")})
    runs = json.loads(out["index.json"])["runs"]
    check("newest first", [r["stamp"] for r in runs],
          ["20261227T120000Z", "20261220T120000Z", "20261217T191000Z"])
    new, _, old = runs
    check("the keys vm.js names", sorted(new),
          ["build", "runner", "runner_cpu", "stages", "stamp"])
    check("the runner, short", new["runner"], "Xeon 8573C")
    check("and in full", new["runner_cpu"], XEON)
    check("no runner is null, not a dash", old["runner"], None)
    check("every stage, in order", [st["name"] for st in new["stages"]],
          ["install"] + vmsite.STAGES)
    failed = [st["name"] for st in new["stages"] if st["result"] == "fail"]
    check("the failure is carried", failed, ["nixl-nvme"])
    check("a stage's keys", sorted(new["stages"][1]),
          ["metrics", "name", "result"])
    check("the metrics the charts plot",
          {"seconds", "startup_s", "decode_tps", "cached_s"}
          <= set(new["stages"][1]["metrics"]), True)


def main() -> int:
    tests = [
        test_runner_is_named_short,
        test_run_without_a_runner_still_builds,
        test_runner_is_under_each_bar_group,
        test_failed_stage_is_published_as_a_failure,
        test_one_run_draws_no_chart,
        test_index_json_is_what_the_docs_page_reads,
    ]
    failed = 0
    for test in tests:
        print(f"{test.__name__}:")
        try:
            test()
        except AssertionError as exc:
            print(f"  FAIL  {exc}")
            failed += 1
    if failed:
        print(f"\n{failed} of {len(tests)} failed")
        return 1
    print(f"\n{len(tests)} passed")
    return 0


if __name__ == "__main__":
    sys.exit(main())
