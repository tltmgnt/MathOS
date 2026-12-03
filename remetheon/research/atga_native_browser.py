"""Measure native deterministic workspace behavior in a disposable browser.

Only reviewed template-generated code is used. Never load model proposals.
Browser observations are scoped fixture evidence, not release acceptance.
"""
import argparse
from importlib.metadata import version
import json
import math
import os
from pathlib import Path
import statistics
import subprocess
import sys
import tempfile
import time
from urllib.parse import urlsplit

from remetheon.research import atga_acceptance as ac
from remetheon.research import atga_execute as ex
from remetheon.research import atga_feature_execute as fx
from remetheon.research import atga_repair as planner

CASES = ("native-math", "unsupported-input", "keyboard-controls", "responsive-layout",
         "page-history-isolation", "clear-inflight", "interaction-timing")
TRIALS = 12
PLAYWRIGHT_VERSION = "1.57.0"
SERVER = """import sys
from pathlib import Path
sys.path.insert(0,sys.argv[1])
from mathos.workspace import LocalServer, WorkspaceHandler
with LocalServer(('127.0.0.1',0),WorkspaceHandler) as server:
    Path(sys.argv[2]).write_text(str(server.server_port))
    server.serve_forever()
"""


def require(condition, message):
    if not condition:
        raise AssertionError(message)


def allowed_request(url, method, origin):
    """Only permit the three exact local workspace requests."""
    try:
        parts = urlsplit(url)
        local = urlsplit(origin)
        return (parts.scheme == local.scheme and parts.netloc == local.netloc
                and not parts.query and not parts.fragment
                and (method, parts.path) in {("GET", "/"), ("GET", "/workspace.js"),
                                             ("POST", "/api/solve")})
    except ValueError:
        return False


def timing_summary(samples):
    if type(samples) is not list or len(samples) != TRIALS or any(type(v) is not int or v < 0 for v in samples):
        raise ValueError("Incomplete timing samples")
    ordered = sorted(samples)
    return {"samples_ms": samples, "median_ms": statistics.median(samples),
            "p95_ms": ordered[math.ceil(.95 * len(ordered)) - 1], "max_ms": ordered[-1]}


def start_server(root, tmp):
    home = tmp / "home"
    home.mkdir()
    port_file = tmp / "port"
    process = subprocess.Popen([sys.executable, "-I", "-B", "-c", SERVER, str(root), str(port_file)],
                               cwd=tmp, env={"PATH": os.defpath, "HOME": str(home), "TMPDIR": str(home)},
                               stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        deadline = time.monotonic() + 10
        while time.monotonic() < deadline:
            if process.poll() is not None:
                raise ValueError("Local workspace process exited")
            if port_file.exists():
                value = port_file.read_text().strip()
                if value.isascii() and value.isdigit() and 1 <= int(value) <= 65535:
                    return process, "http://127.0.0.1:" + value
            time.sleep(.05)
        raise ValueError("Workspace startup timed out")
    except BaseException:
        stop_server(process)
        raise


def stop_server(process):
    process.terminate()
    try:
        process.wait(timeout=5)
    except subprocess.TimeoutExpired:
        process.kill()
        process.wait(timeout=5)


def run_cases(browser, origin):
    from playwright.sync_api import expect

    def session(width=1280, init=None):
        ctx = browser.new_context(viewport={"width": width, "height": 800},
                                  service_workers="block", accept_downloads=False)
        blocked, errors = [], []
        def route_request(route):
            if allowed_request(route.request.url, route.request.method, origin):
                route.continue_()
            else:
                blocked.append("unexpected-page-request")
                route.abort()
        ctx.route("**/*", route_request)
        if init:
            ctx.add_init_script(init)
        page = ctx.new_page()
        page.set_default_timeout(5000)
        page.on("pageerror", lambda error: errors.append("uncaught-page-error"))
        try:
            page.goto(origin + "/", wait_until="load", timeout=10000)
            expect(page.locator("#status")).to_have_text("Ready.")
            return ctx, page, blocked, errors
        except BaseException:
            ctx.close()
            raise

    def solve(page, equation):
        page.get_by_label("Equation", exact=True).fill(equation)
        started = time.perf_counter_ns()
        page.get_by_role("button", name="Solve and verify").click()
        expect(page.locator("#status")).to_have_text("Result received. Check verification status.")
        elapsed = (time.perf_counter_ns() - started) // 1_000_000
        result = json.loads(page.locator("#result").inner_text())
        require(result["verification_status"] == "verified", "Native verification missing")
        require(isinstance(result["evidence"], list) and bool(result["evidence"]), "Evidence missing")
        return result["answer"], elapsed

    def native_math(page):
        for equation, expected in (("2x + 5 = 13", "4"), ("3x = 1", "1/3"),
                                   ("-3x + 4 = 2", "2/3"), ("0x = 0", "Infinitely many solutions"),
                                   ("0x = 1", "No solution")):
            require(solve(page, equation)[0] == expected, "Incorrect mathematical result")

    def unsupported(page):
        page.get_by_label("Equation", exact=True).fill("x^2=4")
        page.get_by_role("button", name="Solve and verify").click()
        expect(page.locator("#status")).to_have_text("Unable to solve.")
        expect(page.locator("#result")).to_contain_text("Unsupported problem")
        expect(page.locator("#history li")).to_have_count(0)

    def keyboard(page):
        page.keyboard.press("Tab")
        expect(page.get_by_label("Equation", exact=True)).to_be_focused()
        page.keyboard.type("2x = 6")
        page.keyboard.press("Tab")
        expect(page.get_by_role("button", name="Solve and verify")).to_be_focused()
        page.keyboard.press("Enter")
        expect(page.locator("#status")).to_have_text("Result received. Check verification status.")
        require(json.loads(page.locator("#result").inner_text())["answer"] == "3", "Keyboard solve failed")
        page.get_by_role("button", name="Clear workspace").focus()
        page.keyboard.press("Enter")
        expect(page.get_by_label("Equation", exact=True)).to_be_focused()
        expect(page.locator("#history li")).to_have_count(0)
        expect(page.locator("#status")).to_have_attribute("aria-live", "polite")

    def responsive(page):
        for width in (320, 390, 1280):
            page.set_viewport_size({"width": width, "height": 800})
            require(page.evaluate("document.documentElement.scrollWidth <= innerWidth"), "Horizontal overflow")
            expect(page.get_by_label("Equation", exact=True)).to_be_visible()
            expect(page.get_by_role("button", name="Solve and verify")).to_be_visible()
            columns = page.locator(".layout").evaluate("(e)=>getComputedStyle(e).gridTemplateColumns.split(' ').length")
            require(columns == (1 if width <= 720 else 2), "Responsive grid mismatch")

    def history(page):
        for n in range(11):
            require(solve(page, f"x = {n}")[0] == str(n), "History equation failed")
        expect(page.locator("#history li")).to_have_count(10)
        expect(page.locator("#history li").first).to_contain_text("x = 10")
        second, other, blocked, errors = session()
        try:
            expect(other.locator("#history li")).to_have_count(0)
            expect(other.locator("#result")).to_have_text("No result yet.")
            require(not blocked and not errors, "Second session request or script error")
            require(other.evaluate("localStorage.length === 0 && sessionStorage.length === 0 && document.cookie === ''"),
                    "Unexpected persistent browser storage")
        finally:
            second.close()
        require(page.evaluate("localStorage.length === 0 && sessionStorage.length === 0 && document.cookie === ''"),
                "Unexpected persistent browser storage")
        page.reload(wait_until="load")
        expect(page.locator("#history li")).to_have_count(0)
        expect(page.locator("#result")).to_have_text("No result yet.")

    def clear_inflight(page):
        # Deliberately delay a synthetic response even after abort, testing the
        # actual UI generation guard rather than relying on network cancellation.
        page.evaluate("""() => {
            window.fetch = () => new Promise(resolve => {
                window.releaseFixture = () => resolve({
                    ok:true, json:async()=>({answer:'99', verification_status:'verified',evidence:['fixture']})
                });
            });
        }""")
        page.get_by_label("Equation", exact=True).fill("x = 99")
        page.get_by_role("button", name="Solve and verify").click()
        expect(page.locator("#status")).to_have_text("Solving…")
        page.get_by_role("button", name="Clear workspace").click()
        page.evaluate("async () => { window.releaseFixture(); await new Promise(r=>setTimeout(r,100)); }")
        expect(page.locator("#history li")).to_have_count(0)
        expect(page.locator("#result")).to_have_text("No result yet.")
        expect(page.locator("#status")).to_have_text("Workspace cleared.")

    timings = {}
    def measure(page):
        samples = []
        for n in range(TRIALS):
            answer, elapsed = solve(page, f"2x = {2*n}")
            require(answer == str(n), "Timing trial math failed")
            samples.append(elapsed)
        timings.update(timing_summary(samples))

    functions = (native_math, unsupported, keyboard, responsive, history, clear_inflight, measure)
    results = []
    for name, fn in zip(CASES, functions):
        ctx = None
        start = time.perf_counter_ns()
        try:
            ctx, page, blocked, errors = session()
            fn(page)
            require(not blocked and not errors, "Unexpected page request or script error")
            row = {"case": name, "status": "PASS"}
        except Exception as error:
            # Avoid copying potentially sensitive browser diagnostic text into reports.
            row = {"case": name, "status": "FAIL", "error_type": type(error).__name__}
        finally:
            if ctx is not None:
                ctx.close()
        row["elapsed_ms"] = (time.perf_counter_ns() - start) // 1_000_000
        results.append(row)
    return results, timings


def benchmark(checkout, source, *, allow_run=False, executable=None):
    if allow_run is not True:
        raise ValueError("Explicit reviewed browser benchmark opt-in required")
    if os.name != "posix" or os.geteuid() == 0:
        raise ValueError("Unprivileged browser runner required")
    if version("playwright") != PLAYWRIGHT_VERSION:
        raise ValueError("Unexpected Playwright version")
    from playwright.sync_api import sync_playwright
    request, candidate = fx.prepare(checkout, source)
    _, after = fx.snapshots(source, request["campaign"], candidate)
    # Never execute candidate-supplied validation scripts or model code.
    files = {k: v for k, v in after.items() if k not in fx.SCRIPTS}
    with tempfile.TemporaryDirectory(prefix="atga-native-browser-") as tmp:
        root = Path(tmp)
        staged = root / "source"
        ex.stage(staged, files)
        process, origin = start_server(staged, root)
        try:
            with sync_playwright() as p:
                options = {"headless": True, "chromium_sandbox": True, "timeout": 20000}
                if executable is not None:
                    options["executable_path"] = str(Path(executable).resolve(strict=True))
                browser = p.chromium.launch(**options)
                try:
                    browser_version = browser.version
                    rows, timings = run_cases(browser, origin)
                finally:
                    browser.close()
        finally:
            stop_server(process)
    again, again_candidate = fx.prepare(checkout, source)
    if planner.canonical((again, again_candidate)) != planner.canonical((request, candidate)):
        raise ValueError("Source or candidate changed during browser benchmark")
    passed = len(rows) == len(CASES) and all(row["status"] == "PASS" for row in rows)
    body = {"schema": "mathos.atga-native-browser/1", "subject": request["campaign"]["subject"],
            "candidate_digest": candidate["digest"], "campaign_sha256": request["sha256"],
            "tru_commit": planner.TRU_COMMIT, "browser": {"engine": "chromium", "version": browser_version,
            "playwright": PLAYWRIGHT_VERSION, "sandbox_requested": True},
            "cases": rows, "interaction_timings": timings, "status": "PASS" if passed else "FAIL",
            "verified_gate_count": 0, "release_disposition": "HOLD", "execution_authorized": False,
            "scope": "Deterministic workspace candidate on local Chromium; automated fixture evidence, not independent acceptance"}
    return {"body": body, "digest": ex.fingerprint(body)}


def check_summary(packet, subject, expected_digest):
    """Validate a retained report summary, not historical browser execution."""
    if (type(packet) is not dict or set(packet) != {"body", "digest"}
            or not ex.valid_sha(expected_digest) or packet["digest"] != expected_digest
            or ex.fingerprint(packet["body"]) != expected_digest):
        raise ValueError("Browser report identity mismatch")
    b = packet["body"]
    if (b.get("schema") != "mathos.atga-native-browser/1" or b.get("subject") != subject
            or b.get("tru_commit") != planner.TRU_COMMIT or not ex.valid_sha(b.get("candidate_digest"))
            or not ex.valid_sha(b.get("campaign_sha256")) or b.get("status") != "PASS"
            or b.get("release_disposition") != "HOLD" or b.get("execution_authorized") is not False
            or type(b.get("verified_gate_count")) is not int or b["verified_gate_count"] != 0):
        raise ValueError("Browser report scope mismatch")
    runtime = b["browser"]
    if (runtime.get("engine") != "chromium" or runtime.get("playwright") != PLAYWRIGHT_VERSION
            or runtime.get("sandbox_requested") is not True or type(runtime.get("version")) is not str
            or not runtime["version"]):
        raise ValueError("Browser runtime mismatch")
    rows = b["cases"]
    if type(rows) is not list or [row.get("case") for row in rows] != list(CASES):
        raise ValueError("Missing native browser case")
    for row in rows:
        if (set(row) != {"case", "status", "elapsed_ms"} or row["status"] != "PASS"
                or type(row["elapsed_ms"]) is not int or row["elapsed_ms"] < 0):
            raise ValueError("Browser case not passed")
    timings = b["interaction_timings"]
    if planner.canonical(timing_summary(timings["samples_ms"])) != planner.canonical(timings):
        raise ValueError("Inconsistent browser timing summary")
    return {"digest": expected_digest, "cases": len(CASES), "timing_trials": TRIALS,
            "status": "candidate-browser-summary-consistent-not-attested"}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("checkout", type=Path)
    p.add_argument("source", type=Path)
    p.add_argument("--output", type=Path, required=True)
    p.add_argument("--chromium-executable", type=Path)
    p.add_argument("--allow-reviewed-browser-run", action="store_true")
    args = p.parse_args()
    try:
        if args.output.resolve().is_relative_to(args.source.resolve(strict=True)) or args.output.exists():
            raise ValueError("Use a new report path outside the source checkout")
        packet = benchmark(args.checkout, args.source, allow_run=args.allow_reviewed_browser_run,
                           executable=args.chromium_executable)
        with args.output.open("x", encoding="utf-8") as out:
            json.dump(packet, out, indent=2, sort_keys=True)
            out.write("\n")
        print("Native browser benchmark " + packet["body"]["status"] + "; release HOLD")
        return 0 if packet["body"]["status"] == "PASS" else 1
    except Exception as error:
        # Report the exception class without leaking source or browser data.
        p.exit(1, f"Native browser benchmark unavailable or rejected ({type(error).__name__}); no acceptance granted\n")


if __name__ == "__main__":
    raise SystemExit(main())
