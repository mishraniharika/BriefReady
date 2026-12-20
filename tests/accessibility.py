import os
import sys

from playwright.sync_api import sync_playwright

with sync_playwright() as pw:
    b = pw.chromium.launch(executable_path=os.getenv("CHROMIUM"))
    p = b.new_page()
    p.goto(sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:8100")
    p.evaluate(open("web/node_modules/axe-core/axe.min.js").read())

    def audit(name):
        violations = p.evaluate(
            """async()=> (await window.axe.run()).violations.map(x=>[x.id,x.nodes.length,x.nodes[0].html.slice(0,128),x.nodes[0].failureSummary.slice(0,140)])"""
        )
        print(name, violations)
        assert not violations

    audit("entry")
    p.get_by_text("Try an example").click()
    p.get_by_text("Online store", exact=True).click()
    p.get_by_text("Analyze request").click()
    p.get_by_text("Requirement analysis").wait_for()
    for i in range(5):
        p.locator(".tabs button").nth(i).click()
        audit(i)
