"""End-to-end checks using synthetic text and fresh Chromium contexts."""

import os
import re
import sys

from playwright.sync_api import expect, sync_playwright

url = sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:8100"
browser_path = os.environ.get("CHROMIUM")


def click(p, name):
    p.get_by_role("button", name=name, exact=True).first.click()


def tab(p, n):
    p.locator(".tabs button").nth(n).click()


def analyze(p):
    click(p, "Try an example")
    p.get_by_text("Online store", exact=True).click()
    click(p, "Analyze request")
    expect(p.get_by_text("Requirement analysis")).to_be_visible(timeout=25000)


def record(p, text):
    click(p, "Record answer")
    p.get_by_label("Actual client answer").fill(text)
    p.get_by_label("Answer source").fill("Synthetic QA meeting")
    click(p, "Confirm answer")
    expect(p.locator("dialog")).to_have_count(0, timeout=20000)


def readclip(p):
    return p.evaluate("navigator.clipboard.readText()")


def widths(p):
    assert p.evaluate("document.documentElement.scrollWidth <= window.innerWidth")


def run_tests(p, b):
    p.set_default_timeout(15000)
    p.goto(url)
    click(p, "Analyze request")
    expect(p.get_by_role("alert")).to_contain_text("Paste")
    unicode = b.new_page(viewport={"width": 1280, "height": 900})
    unicode.goto(url)
    unicode.get_by_label("Client request").fill(
        "🎨 Build a website. No login. No payment gateway."
    )
    click(unicode, "Analyze request")
    expect(unicode.get_by_text("Requirement analysis")).to_be_visible(timeout=25000)
    unicode.get_by_text("website", exact=True).first.click()
    assert "".join(unicode.locator("mark").all_text_contents()) == "website"
    unicode.keyboard.press("Escape")
    tab(unicode, 2)
    expect(unicode.get_by_role("checkbox")).to_have_count(1)
    assert unicode.locator("label.check").all_text_contents() == ["website"]
    unicode.close()
    p.get_by_label("Client request").fill("Contact me at user@example.org")
    click(p, "Preview & redact")
    expect(p.get_by_label("Redacted preview")).to_have_value("Contact me at [email]")
    click(p, "Apply redactions")
    analyze(p)
    p.get_by_text("payment option", exact=True).click()
    assert "".join(p.locator("mark").all_text_contents()) == "payment option"
    p.keyboard.press("Escape")
    tab(p, 4)
    expect(p.get_by_text("Guidance is locked")).to_be_visible()
    tab(p, 2)
    expect(p.get_by_role("checkbox")).to_have_count(2)
    p.get_by_role("checkbox").first.check()
    click(p, "Copy checklist")
    expect(p.get_by_role("status")).to_contain_text("copied")
    assert readclip(p) == "[x] e-commerce website\n[ ] payment option"
    tab(p, 3)
    click(p, "Copy questions")
    expect(p.get_by_role("status")).to_contain_text("Questions copied")
    assert "ASAP" in readclip(p).splitlines()[0]
    old = p.locator(".ring").inner_text()
    record(p, "15 February 2027")
    assert old != p.locator(".ring").inner_text()
    click(p, "Save brief")
    click(p, "Save version 1")
    expect(p.get_by_text("Saved version 1", exact=True)).to_be_visible()
    tab(p, 1)
    p.get_by_role(
        "button", name=re.compile(r"Edit Feature.*Payment", re.IGNORECASE)
    ).first.click()
    p.get_by_label("Revised wording").fill("Payment via Stripe")
    click(p, "Apply edit")
    expect(p.get_by_text("Payment via Stripe", exact=True)).to_be_visible()
    tab(p, 2)
    expect(p.get_by_role("checkbox")).to_have_count(1)
    tab(p, 1)
    p.get_by_text("Payment via Stripe", exact=True).click()
    click(p, "Verify my edit")
    expect(
        p.get_by_text("Feature · Payment option · Verified edit", exact=True)
    ).to_be_visible()
    p.get_by_label("Reviewer notes", exact=False).fill(
        "Check branding with the client."
    )
    click(p, "Copy brief")
    expect(p.get_by_role("status")).to_contain_text("Brief copied")
    copied = readclip(p)
    assert all(
        part in copied
        for part in (
            "Payment via Stripe",
            "15 February 2027",
            "Synthetic QA meeting",
            "Check branding",
            "ORIGINAL REQUEST",
            "To be confirmed",
        )
    )
    click(p, "Save version")
    click(p, "Save version 2")
    expect(p.get_by_text("Saved version 2", exact=True)).to_be_visible()
    p.reload()
    expect(p.locator("nav .count")).to_have_text("1")
    p.locator("nav button").nth(1).click()
    click(p, "v2")
    expect(p.get_by_label("Saved version")).to_have_value("2")
    click(p, "Open version")
    expect(p.locator(".ring")).to_be_visible()
    tab(p, 2)
    expect(p.get_by_role("checkbox").first).to_be_checked()
    p.locator("nav button").nth(1).click()
    isolated = b.new_page()
    isolated.goto(url)
    isolated.locator("nav button").nth(1).click()
    expect(isolated.get_by_text("Your saved briefs will appear here")).to_be_visible()
    isolated.close()
    p.get_by_role("button", name=re.compile("^Delete ")).first.click()
    click(p, "Delete all versions")
    expect(p.get_by_text("Your saved briefs will appear here")).to_be_visible()
    print(
        "PASS  intake, redaction, evidence, account-free copies, edits, answers, versioned save, isolation, deletion"
    )
    p.locator("nav button").first.click()
    analyze(p)
    tab(p, 3)
    answers = {
        "deadline": "10 March 2027",
        "scope": "Home, products, contact and checkout",
        "gateway": "Stripe",
        "objective": "Sell clothing online to students",
        "budget": "INR 80000",
        "ownership": "Client supplies all copy",
        "done": "All 4 checkout tests pass and client signs off",
        "security": "HTTPS and role-based access",
        "platform": "Chrome and Safari",
        "performance": "Load in under 2 seconds",
    }
    for _ in range(16):
        if p.locator(".question").count() == 0:
            break
        q = p.locator(".question").first
        label = q.locator("small").first.inner_text().lower()
        question = q.locator("h3").inner_text()
        ans = next(
            (val for k, val in answers.items() if k in label),
            "Two clicks to checkout"
            if "simple" in question
            else "Use navy and white with geometric type",
        )
        record(p, ans)
        if p.locator(".question").count():
            assert p.locator(".question h3").first.inner_text() != question, question
    expect(p.locator(".ring")).to_have_text("100%")
    tab(p, 4)
    click(p, "Review and approve")
    click(p, "Approve reviewed brief")
    expect(p.get_by_text("Architecture options")).to_be_visible(timeout=12000)
    tab(p, 1)
    click(p, "Copy brief")
    expect(p.get_by_role("status")).to_contain_text("Brief copied")
    text = readclip(p)
    assert (
        "Reviewed" in text
        and "Architecture options" not in text
        and "To be confirmed" not in text
    )
    print("PASS  all decisions, score, approval, guidance, reviewed copy")
    for w in [375, 390, 768, 1024, 1366]:
        p.set_viewport_size({"width": w, "height": 800})
        for idx in range(5):
            tab(p, idx)
            widths(p)
    print("PASS  25 tab/viewport checks")
    mobile = b.new_page(viewport={"width": 375, "height": 800})
    mobile.goto(url)
    widths(mobile)
    analyze(mobile)
    widths(mobile)
    tab(mobile, 3)
    widths(mobile)
    record(mobile, "5 January 2027")
    widths(mobile)
    mobile.close()
    print("PASS  mobile paste to answer")


if __name__ == "__main__":
    with sync_playwright() as pw:
        b = pw.chromium.launch(executable_path=browser_path)
        p = b.new_page(permissions=["clipboard-read", "clipboard-write"])
        errors = []
        p.on("pageerror", lambda err: errors.append(str(err)))
        run_tests(p, b)
        assert not errors, errors
        b.close()
