"""Browser tests of the actual deterministic MathOS workspace.

Run on a separately reviewed, disposable nonroot Linux runner.
No external model assets, no disabled Chromium sandbox.
"""
import argparse
import json
from pathlib import Path
import math
import os
import statistics
import threading
import traceback
import time
from urllib.parse import urlsplit

from remetheon.workspace import LocalServer, WorkspaceHandler
from remetheon.research import atga_acceptance as ac
from remetheon.research import atga_installed_browser as installed

CASES = installed.CASES
TRIALS = 12

def require(condition, message):
    if not condition:
        raise AssertionError(message)


def allowed_request(url, method, origin):
    """Only permit the exact local workspace requests."""
    try:
        parts = urlsplit(url)
        local = urlsplit(origin)
        return (parts.scheme == local.scheme and parts.netloc == local.netloc
                and not parts.query and not parts.fragment
                and (method, parts.path) in {("GET", "/"), ("GET", "/workspace.js"), ("GET", "/notation.js"), ("GET", "/capture.js"), ("GET", "/canvas.js"), ("GET", "/voice.js"), ("GET", "/tutor.js"), ("GET", "/verify.js"), ("GET", "/practice.js"), ("GET", "/evidence.js"),
                                             ("POST", "/api/solve"), ("POST", "/api/ocr"), ("POST", "/api/tutor"), ("POST", "/api/verify-steps"), ("POST", "/api/practice"), ("POST", "/api/evidence")})
    except ValueError:
        return False


def timing_summary(samples):
    if type(samples) is not list or len(samples) != TRIALS or any(type(v) is not int or v < 0 for v in samples):
        raise ValueError("Incomplete timing samples")
    ordered = sorted(samples)
    return {"samples_ms": samples, "median_ms": statistics.median(samples),
            "p95_ms": ordered[math.ceil(.95 * len(ordered)) - 1], "max_ms": ordered[-1]}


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
        expect(page.get_by_role("link",name="Skip to equation editor")).to_be_focused()
        page.keyboard.press("Enter")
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

    def notation(page):
        input = page.get_by_label("Equation", exact=True)
        input.fill("[x^2,1/3;sqrt(2),π]")
        preview = page.locator("#notation-preview")
        expect(preview.locator("math mtable mtr")).to_have_count(2)
        expect(preview.locator("mtd")).to_have_count(4)
        for tag in ("msup", "mfrac", "msqrt"):
            expect(preview.locator(tag)).to_have_count(1)
        expect(page.locator("#notation-status")).to_contain_text("Preview only")
        page.get_by_role("button", name="Solve and verify").click()
        expect(page.locator("#result")).to_contain_text("not a verified solution")
        expect(page.locator("#history li")).to_have_count(0)
        input.fill("x+1")
        input.select_text()
        page.get_by_role("button", name="Insert fraction").click()
        expect(input).to_have_value("(x+1)/(b)")
        expect(input).to_be_focused()
        expect(preview.locator("mfrac")).to_have_count(1)
        input.fill("x^")
        expect(page.locator("#notation-status")).to_contain_text("Incomplete")
        expect(preview.locator("math")).to_have_count(0)
        require(solve(page,"2x+5=13")[0]=="4","Linear solver regression")
        expect(page.locator("#notation-status")).to_contain_text("Native linear solver available")
        page.get_by_role("button", name="Clear workspace").click()
        expect(preview).to_have_text("No expression yet.")

    def capture(page):
        # Mock the OCR transport; verify the actual browser confirmation flow.
        import base64
        png = base64.b64decode("iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8/x8AAwMCAO+/l0sAAAAASUVORK5CYII=")
        page.route("**/api/ocr", lambda route: route.fulfill(
            status=200, content_type="application/json",
            body=json.dumps({"text":"2x + 5 = 18", "confirmation_required":True,
                             "verification_status":"unverified"})))
        page.locator("#capture-file").set_input_files({"name":"equation.png","mimeType":"image/png","buffer":png})
        page.get_by_role("button", name="Recognize locally").click()
        expect(page.locator("#capture-text")).to_have_value("2x + 5 = 18")
        expect(page.locator("#problem")).to_have_value("")
        expect(page.locator("#history li")).to_have_count(0)
        page.locator("#capture-text").fill("2x + 5 = 13")
        page.get_by_role("button", name="Confirm and insert equation").click()
        expect(page.locator("#problem")).to_have_value("2x + 5 = 13")
        expect(page.locator("#history li")).to_have_count(0)
        require(solve(page,"2x + 5 = 13")[0]=="4","Confirmed equation solve failed")
        page.get_by_role("button", name="Clear workspace").click()
        expect(page.locator("#capture-text")).to_have_value("")
        expect(page.locator("#capture-confirm")).to_be_disabled()

    def scratchpad(page):
        canvas = page.locator("#scratch-canvas")
        canvas.scroll_into_view_if_needed()
        rect = canvas.bounding_box()
        require(rect is not None, "Canvas unavailable")
        page.mouse.move(rect["x"] + rect["width"] * .15, rect["y"] + rect["height"] * .2)
        page.mouse.down()
        page.mouse.move(rect["x"] + rect["width"] * .5, rect["y"] + rect["height"] * .5, steps=8)
        page.mouse.up()
        expect(page.locator("#scratch-undo")).to_be_enabled()
        page.locator("#scratch-undo").click()
        expect(page.locator("#scratch-redo")).to_be_enabled()
        page.locator("#scratch-redo").click()
        expect(page.locator("#scratch-undo")).to_be_enabled()
        for key, value in (("x","0"),("y","0"),("w","100"),("h","100")):
            page.locator("#scratch-"+key).fill(value)
        page.locator("#scratch-set-region").click()
        expect(page.locator("#scratch-ocr")).to_be_enabled()
        requests = []
        def fixture(route):
            requests.append(route.request.headers.get("content-type"))
            route.fulfill(status=200, content_type="application/json",
                          body=json.dumps({"text":"x = 4","confirmation_required":True,
                                           "verification_status":"unverified"}))
        page.route("**/api/ocr", fixture)
        page.locator("#scratch-ocr").click()
        expect(page.locator("#capture-status")).to_contain_text("Canvas region staged")
        require(not requests, "Staging unexpectedly submitted image")
        page.locator("#capture-read").click()
        expect(page.locator("#capture-text")).to_have_value("x = 4")
        require(requests == ["image/png"], "Expected one explicit cropped PNG request")
        expect(page.locator("#problem")).to_have_value("")
        page.locator("#capture-confirm").click()
        expect(page.locator("#problem")).to_have_value("x = 4")
        page.locator("#clear").click()
        expect(page.locator("#scratch-undo")).to_be_disabled()
        expect(page.locator("#scratch-ocr")).to_be_disabled()
        expect(page.locator("#capture-confirm")).to_be_disabled()

    def voice(page):
        start = page.locator("#voice-start")
        expect(start).to_be_disabled()
        page.locator("#voice-consent").check()
        expect(start).to_be_enabled()
        start.click()
        expect(page.locator("#voice-stop")).to_be_enabled()
        require(page.evaluate("typeof window.voiceFixture?.onresult === 'function'"),
                "Speech recognition fixture was not installed")
        page.evaluate("window.voiceFixture.onresult({results:[[{transcript:'two x equals eight'}]]})")
        expect(page.locator("#voice-text")).to_have_value("2 x = 8")
        expect(page.locator("#problem")).to_have_value("")
        page.locator("#voice-insert").click()
        expect(page.locator("#problem")).to_have_value("2 x = 8")
        expect(page.locator("#history li")).to_have_count(0)
        require(solve(page,"2x=8")[0]=="4","Voice confirmation solve failed")
        page.locator("#voice-speak").click()
        require(page.evaluate("window.readbackFixture")=="Answer: 4. Verification status: verified.",
                "Verification-aware readback mismatch")
        start.click()
        page.locator("#clear").click()
        page.evaluate("window.voiceFixture.onresult({results:[[{transcript:'x equals nine'}]]})")
        expect(page.locator("#voice-text")).to_have_value("")
        expect(start).to_be_disabled()
        expect(page.locator("#voice-insert")).to_be_disabled()

    # add_init_script executes source text; invoke the fixture initializer explicitly.
    voice_init = """(() => {
        window.SpeechRecognition = class {
            start(){window.voiceFixture=this;}
            abort(){}
        };
        Object.defineProperty(window,'speechSynthesis',{value:{
            getVoices:()=>[{localService:true,lang:'en-US'}],
            cancel:()=>{},speak:u=>{window.readbackFixture=u.text;}
        }});
        window.SpeechSynthesisUtterance=class {constructor(text){this.text=text;}};
    })();"""
    def tutor(page):
        page.locator("#problem").fill("3x=1")
        for n in range(1,4):
            page.locator("#tutor-hint").click()
            expect(page.locator("#tutor-status")).to_have_text(f"Hint {n} of 3.")
        expect(page.locator("#tutor-output")).not_to_contain_text("x = 1/3")
        page.locator("#tutor-answer").fill("1/2")
        page.locator("#tutor-check").click()
        expect(page.locator("#tutor-status")).to_have_text("Try again.")
        page.locator("#tutor-answer").fill("2/6")
        page.locator("#tutor-check").click()
        expect(page.locator("#tutor-status")).to_have_text("Answer correct.")
        page.locator("#tutor-derive").click()
        expect(page.locator("#tutor-output li")).to_have_count(3)
        expect(page.locator("#tutor-output pre")).to_contain_text("exact-substitution")
        page.locator("#tutor-alternative").click()
        expect(page.locator("#tutor-output")).to_contain_text("Divide every term")
        page.locator("#tutor-topic").select_option("divide")
        page.locator("#tutor-why").click()
        expect(page.locator("#tutor-output")).to_contain_text("nonzero coefficient 3")
        expect(page.locator("#history li")).to_have_count(0)
        page.locator("#problem").fill("x^2=4")
        expect(page.locator("#tutor-output")).to_be_empty()
        page.locator("#tutor-hint").click()
        expect(page.locator("#tutor-status")).to_contain_text("linear equations only")
        page.locator("#clear").click()
        expect(page.locator("#tutor-answer")).to_have_value("")

    def proof(page):
        page.locator("#problem").fill("2x+5=13")
        page.locator("#proof-steps").fill("subtract 5: 2x=9\ndivide 2: x=4")
        page.locator("#proof-check").click()
        expect(page.locator("#proof-status")).to_contain_text("First unverified step: 1")
        expect(page.locator("#proof-output li").nth(1)).to_contain_text("blocked")
        page.locator("#proof-steps").fill("subtract 5: 2x=8")
        page.locator("#proof-check").click()
        expect(page.locator("#proof-status")).to_contain_text("not yet isolated")
        page.locator("#proof-steps").fill("subtract 5: 2x=8\ndivide 2: x=4")
        page.locator("#proof-check").click()
        expect(page.locator("#proof-status")).to_contain_text("Complete proof verified")
        expect(page.locator("#proof-output li")).to_have_count(2)
        expect(page.locator("#proof-output details")).to_have_count(2)
        expect(page.locator("#history li")).to_have_count(0)
        page.locator("#problem").fill("x=7")
        expect(page.locator("#proof-steps")).to_have_value("")
        expect(page.locator("#proof-output")).to_be_empty()

    def practice(page):
        for answer in ("1","2","3"):
            page.locator("#practice-next").click()
            expect(page.locator("#practice-grade")).to_be_enabled()
            page.locator("#practice-answer").fill(answer)
            page.locator("#practice-grade").click()
            expect(page.locator("#practice-next")).to_be_enabled()
        expect(page.locator("#practice-summary li").first).to_contain_text("practice target reached")
        expect(page.locator("#practice-status")).to_contain_text("Next skill unlocked")
        page.locator("#practice-next").click()
        expect(page.locator("#practice-grade")).to_be_enabled()
        page.locator("#practice-hint").click()
        expect(page.locator("#practice-status")).to_contain_text("Assisted attempt")
        page.locator("#practice-answer").fill("4")
        page.locator("#practice-grade").click()
        expect(page.locator("#practice-streak")).to_have_text("Current unassisted correct streak: 0/3.")
        expect(page.locator("#practice-next")).to_be_enabled()
        other, fresh, blocked, errors = session()
        try:
            expect(fresh.locator("#practice-summary li").first).to_contain_text("0/0 correct")
            require(not blocked and not errors, "Unexpected second session request or error")
        finally:
            other.close()
        page.locator("#clear").click()
        expect(page.locator("#practice-summary li").first).to_contain_text("0/0 correct")
        expect(page.locator("#practice-grade")).to_be_disabled()

    def privacy(page):
        require(solve(page,"2x=8")[0]=="4","Native solver failed")
        page.locator("#tutor-answer").fill("private fixture")
        page.locator("#proof-steps").fill("private fixture")
        page.locator("#practice-next").click()
        expect(page.locator("#practice-grade")).to_be_enabled()
        page.locator("#practice-answer").fill("private fixture")
        page.locator("#voice-text").fill("private fixture")
        page.locator("#scratch-x").fill("55")
        page.get_by_role("button", name="Clear all workspace data").click()
        for selector in ("#problem","#tutor-answer","#proof-steps","#practice-answer","#voice-text","#capture-text"):
            expect(page.locator(selector)).to_have_value("")
        expect(page.locator("#scratch-x")).to_have_value("0")
        expect(page.locator("#history li")).to_have_count(0)
        expect(page.locator("#result")).to_have_text("No result yet.")
        expect(page.locator("#practice-grade")).to_be_disabled()
        expect(page.locator("#voice-consent")).not_to_be_checked()
        expect(page.locator("#privacy-status")).to_contain_text("Workspace data cleared")
        require(page.evaluate("localStorage.length === 0 && sessionStorage.length === 0 && document.cookie === ''"),
                "Unexpected persistent storage")
        page.locator("#problem").fill("x=123")
        page.evaluate("dispatchEvent(new PageTransitionEvent('pagehide',{persisted:true}))")
        expect(page.locator("#problem")).to_have_value("")
        require(page.evaluate("""() => [...document.querySelectorAll('input,textarea,select')].every(e=>e.labels && e.labels.length > 0)"""),"Unlabeled input")
        expect(page.get_by_role("navigation",name="Workspace sections")).to_be_visible()
        for width in (320,390,1280):
            page.set_viewport_size({"width":width,"height":800})
            require(page.evaluate("document.documentElement.scrollWidth <= innerWidth"),"Privacy navigation overflow")

    def evidence(page):
        page.locator("#problem").fill("2x+5=13")
        page.locator("#proof-steps").fill("subtract 5: 2x=8\ndivide 2: x=4")
        page.locator("#evidence-create").click()
        expect(page.locator("#evidence-status")).to_contain_text("Replay matched")
        original = page.locator("#evidence-packet").input_value()
        packet = json.loads(original)
        expect(page.locator("#evidence-output")).to_contain_text("provenance unattested")
        page.locator("#evidence-replay").click()
        expect(page.locator("#evidence-status")).to_contain_text("Replay matched")
        packet["body"]["status"] = "invalid"
        page.locator("#evidence-packet").fill(json.dumps(packet))
        page.locator("#evidence-replay").click()
        expect(page.locator("#evidence-status")).to_contain_text("Evidence rejected")
        expect(page.locator("#evidence-output")).to_be_empty()
        page.locator("#evidence-packet").fill(original)
        page.locator("#privacy-clear").click()
        expect(page.locator("#evidence-packet")).to_have_value("")
        expect(page.locator("#evidence-output")).to_be_empty()

    functions = (native_math, unsupported, keyboard, responsive, history, clear_inflight, measure, notation, capture, scratchpad, voice, tutor, proof, practice, privacy, evidence)
    results = []
    for name, fn in zip(CASES, functions):
        ctx = None
        start = time.perf_counter_ns()
        try:
            ctx, page, blocked, errors = session(init=voice_init if name == "voice-confirmation" else None)
            fn(page)
            require(not blocked and not errors, "Unexpected page request or script error")
            row = {"case": name, "status": "PASS"}
        except Exception as error:
            # Retain fixture source location, not potentially sensitive browser content.
            frames = [f for f in traceback.extract_tb(error.__traceback__)
                      if f.filename == __file__ or Path(f.filename).resolve() == Path(__file__).resolve()]
            row = {"case": name, "status": "FAIL", "error_type": type(error).__name__}
            if frames:
                row["fixture_line"] = frames[-1].lineno
                row["fixture_function"] = frames[-1].name
            if ctx is not None:
                row["blocked_requests"] = len(blocked)
                row["uncaught_page_errors"] = len(errors)
            print("Browser fixture failed: " + json.dumps(row, sort_keys=True), flush=True)
        finally:
            if ctx is not None:
                ctx.close()
        row["elapsed_ms"] = (time.perf_counter_ns() - start) // 1_000_000
        results.append(row)
    return results, timings



def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[1]
    subject = ac.subject(root)
    if args.output and (args.output.resolve().is_relative_to(root) or args.output.exists()):
        raise ValueError("Use a new output path outside the source checkout")
    if os.name != "posix" or os.geteuid() == 0:
        raise ValueError("Unprivileged browser runner required")
    from importlib.metadata import version
    if version("playwright") != "1.57.0":
        raise ValueError("Expected reviewed Playwright version")
    from playwright.sync_api import sync_playwright
    with LocalServer(("127.0.0.1", 0), WorkspaceHandler) as server:
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            with sync_playwright() as p:
                browser = p.chromium.launch(headless=True, chromium_sandbox=True, timeout=20000)
                try:
                    rows, timings = run_cases(browser, "http://127.0.0.1:" + str(server.server_port))
                    result = installed.report(subject, browser.version, rows, timings)
                finally:
                    browser.close()
        finally:
            server.shutdown()
            thread.join(timeout=5)
    if ac.subject(root) != subject:
        raise ValueError("Installed source changed during browser run")
    if args.output:
        with args.output.open("x", encoding="utf-8") as out:
            json.dump(result, out, indent=2, sort_keys=True)
            out.write("\n")
    print(json.dumps(result, indent=2, sort_keys=True))
    return 0 if len(rows) == len(CASES) and all(row["status"] == "PASS" for row in rows) else 1


if __name__ == "__main__":
    raise SystemExit(main())
