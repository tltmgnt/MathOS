"""
REMETHEON AI — Local Web Interface.

Provides a browser interface for solving supported
linear equations without paid AI services.
"""

import html
import json
import os
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import parse_qs

from remetheon.core import Remetheon
from models.omega_welfare_solver import optimize_policies

PAGE = """
<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>REMETHEON AI</title>
<style>
* { box-sizing: border-box; }
:focus-visible { outline: 3px solid #fdd663; outline-offset: 4px; }
.skip-link { position: absolute; left: 1rem; top: 1rem; padding: 0.75rem; background: #101827; color: white; transform: translateY(-200%); }
.skip-link:focus { transform: none; }
body {
    font-family: system-ui, sans-serif;
    background: #101827;
    color: white;
    max-width: 700px;
    margin: 50px auto;
    padding: 20px;
}
h1 { color: #69b7ff; }
input, button {
    padding: 14px;
    font-size: 16px;
    border-radius: 8px;
}
input {
    width: 100%;
    margin-bottom: 15px;
}
button {
    background: #0759b0;
    color: white;
    border: none;
    cursor: pointer;
}
pre {
    background: #1e293b;
    padding: 20px;
    border-radius: 10px;
    white-space: pre-wrap;
    overflow-wrap: anywhere;
}
</style>
</head>
<body>
<a class="skip-link" href="#main">Skip to main content</a>
<main id="main" tabindex="-1">
<h1>REMETHEON AI</h1>
<p>Mathematical Reasoning & Verification</p>
<section style="background:#1e293b;padding:20px;border-radius:10px;margin:20px 0;">
  <h2 style="color:#69b7ff;">Ω Welfare Optimization</h2>

  <p>WE THE PEOPLE Ω — Universal Welfare Framework</p>

  <div style="overflow-x:auto;text-align:center;padding:15px 0;">
    <math display="block" xmlns="http://www.w3.org/1998/Math/MathML">
      <msubsup>
        <mi>𝒲</mi>
        <mi>Ω</mi>
        <mo>*</mo>
      </msubsup>
      <mo>=</mo>
      <munder>
        <mo>max</mo>
        <mrow><mi>π</mi><mo>∈</mo><mi>Π</mi></mrow>
      </munder>
      <msubsup>
        <mo>∫</mo><mn>0</mn><mi>T</mi>
      </msubsup>
      <msup>
        <mi>e</mi>
        <mrow><mo>−</mo><mi>ρ</mi><mi>t</mi></mrow>
      </msup>
      <mo>[</mo>
      <munderover>
        <mo>∑</mo>
        <mrow><mi>i</mi><mo>=</mo><mn>1</mn></mrow>
        <mi>n</mi>
      </munderover>
      <msub><mi>w</mi><mi>i</mi></msub>
      <msub><mi>U</mi><mi>i</mi></msub>
      <mo>(</mo><mi>t</mi><mo>)</mo>
      <mo>−</mo><mi>λ</mi><mi>R</mi><mo>(</mo><mi>t</mi><mo>)</mo>
      <mo>−</mo><mi>μ</mi><mi>G</mi><mo>(</mo><mi>t</mi><mo>)</mo>
      <mo>]</mo>
      <mi>d</mi><mi>t</mi>
    </math>
  </div>

  <p>Maximizing weighted welfare while accounting for risk
  and governance costs over time.</p>
  <details><summary>Read the welfare equation in words</summary>
  <p>W star subscript Omega equals the maximum over policies pi in Pi of the integral from zero to T of exp of negative rho times t, multiplied by the following bracket: the sum from i equals one to n of weight i times utility i of t, minus lambda times risk of t, minus mu times governance cost of t. Integrate with respect to t.</p></details>
</section>
<section aria-labelledby="equation-heading">
<h2 id="equation-heading">Solve a linear equation</h2>
<form method="POST" action="/#equation-results">
<label for="problem">Equation</label>
<p id="problem-help">Enter a linear equation, for example 2x + 5 = 13.</p>
<input
    id="problem"
    aria-describedby="problem-help"
    name="problem"
    placeholder="Example: 2x + 5 = 13"
    required
>
<br>
<button type="submit">Solve & Verify</button>
</form>

<h3 id="equation-results" tabindex="-1">Equation results</h3>
<pre aria-labelledby="equation-results">{result}</pre>
</section>

<p>Offline mathematical engine — no API key required.</p>
<p>Optional local learner workspace: start <code>python -m remetheon.workspace</code> and visit http://127.0.0.1:8001.</p>
<hr>
<section id="omega-calculator">
  <h2>Ω Welfare Calculator</h2>
  <p>Compare policies using weighted welfare,
  risk penalties, and governance costs.</p>

  <label for="omega-input">Policy data (JSON)</label>
  <textarea id="omega-input" rows="18"
    style="width:95%;background:#1e293b;color:white;
    padding:12px;border-radius:8px;">{
  "parameters": {
    "times": [0, 1],
    "weights": [1],
    "rho": 0,
    "risk_penalty": 1,
    "governance_penalty": 1
  },
  "policies": {
    "Policy_A": {
      "utilities": [[10, 10]],
      "risks": [1, 1],
      "governance": [1, 1]
    },
    "Policy_B": {
      "utilities": [[6, 6]],
      "risks": [1, 1],
      "governance": [1, 1]
    }
  }
}</textarea>

  <br>
  <button type="button" onclick="calculateOmega()">
    Calculate Welfare
  </button>

  <h3>Calculation Results</h3>
  <pre id="omega-results" role="status" aria-live="polite" aria-atomic="true">
Enter policy data and select Calculate Welfare.
  </pre>
</section>
</main>
<footer><p>Accessibility: use the <a style="color:#69b7ff" href="https://github.com/tltmgnt/REMETHEON-AI/issues">repository issue tracker</a> to report barriers without private information, if the tracker is accessible. A separate staffed contact is not yet available.</p></footer>

<script>
if (location.hash === '#equation-results') {
  document.getElementById('equation-results').focus();
}
async function calculateOmega() {
  const output = document.getElementById(
    "omega-results"
  );
  const input = document.getElementById(
    "omega-input"
  );

  output.textContent = "Calculating...";

  try {
    const payload = JSON.parse(input.value);

    const response = await fetch(
      "/api/omega-welfare",
      {
        method: "POST",
        headers: {
          "Content-Type": "application/json"
        },
        body: JSON.stringify(payload)
      }
    );

    const result = await response.json();

    if (!response.ok) {
      output.textContent = "Error: " +
        (result.error || "Request failed");
      return;
    }

    output.textContent = JSON.stringify(
      result,
      null,
      2
    );
  } catch (error) {
    output.textContent = "Error: " +
      error.message;
  }
}
</script>
</body>
</html>
"""


class RemetheonHandler(BaseHTTPRequestHandler):

    def send_page(self, result="Enter an equation to begin."):
        content = PAGE.replace(
    "{result}",
    html.escape(result)
).encode("utf-8")

        self.send_response(200)
        self.send_header(
            "Content-Type",
            "text/html; charset=utf-8"
        )
        self.send_header(
            "Content-Length",
            str(len(content))
        )
        self.end_headers()
        self.wfile.write(content)

    def do_GET(self):
        self.send_page()
    def send_json(self, status, data):
        content = json.dumps(data, allow_nan=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(content)))
        self.end_headers()
        self.wfile.write(content)

    def do_omega_welfare(self):
        try:
            length = int(self.headers.get("Content-Length", "0"))

            if length <= 0 or length > 65536:
                self.send_json(413, {"error": "Invalid request size"})
                return

            data = json.loads(
                self.rfile.read(length).decode("utf-8")
            )

            if not isinstance(data, dict):
                raise ValueError("Expected a JSON object")

            policies = data.get("policies")
            parameters = data.get("parameters")

            if not isinstance(policies, dict) or not policies:
                raise ValueError("Provide at least one policy")

            if not isinstance(parameters, dict):
                raise ValueError("Provide a parameters object")

            if len(policies) > 20:
                raise ValueError("Maximum 20 policies")

            times = parameters.get("times")
            weights = parameters.get("weights")

            if not isinstance(times, list) or not 2 <= len(times) <= 100:
                raise ValueError("Provide 2–100 time points")

            if not isinstance(weights, list) or not 1 <= len(weights) <= 100:
                raise ValueError("Provide 1–100 participant weights")

            for policy in policies.values():
                if not isinstance(policy, dict):
                    raise ValueError("Each policy must be an object")

            result = optimize_policies(policies, **parameters)
            self.send_json(200, result)

        except (ValueError, TypeError, KeyError, OverflowError) as error:
            self.send_json(400, {"error": str(error)})
    def do_POST(self):
        if self.path == "/api/omega-welfare":
            self.do_omega_welfare()
            return
        length = int(self.headers.get("Content-Length", 0))

        if length > 4096:
            self.send_error(413, "Request too large")
            return

        body = self.rfile.read(length).decode("utf-8")
        form = parse_qs(body)
        problem = form.get("problem", [""])[0]

        try:
            result = Remetheon().solve(
                problem,
                domain="mathematics",
            )
            output = json.dumps(
                result.to_dict(),
                indent=2,
            )
        except ValueError as error:
            output = f"Error: {error}"

        self.send_page(output)

def main():
    host = os.environ.get("MATHOS_HOST", "127.0.0.1")
    port = int(os.environ.get("PORT", "8000"))

    server = HTTPServer(
        (host, port),
        RemetheonHandler,
    )

    print(f"REMETHEON AI running on {host}:{port}")
    server.serve_forever()


if __name__ == "__main__":
    main()
    
