"""Conservative extraction. All offsets are Unicode code points into immutable sources."""

import re
from typing import Literal

from pydantic import BaseModel, Field, field_validator

from .templates import (
    BASE,
    DOMAINS,
    FEATURE_QUESTIONS,
    FIELDS,
    ROLE_PROMPTS,
    ROLES,
    VERSION,
    WEIGHTS,
)


class Change(BaseModel):
    key: str = Field(pattern=r"^[a-z0-9_]{1,80}$")
    kind: Literal["client", "edit", "reset", "verify", "flag", "question"]
    text: str = Field(max_length=1200, default="")
    source: str = Field(max_length=100, default="Client message")

    @field_validator("text", "source")
    @classmethod
    def clean(cls, v):
        return v.strip()


class Candidate(BaseModel):
    category: Literal[
        "scope", "features", "goal", "owner", "details", "accept", "deadline", "budget"
    ]
    status: Literal["Confirmed", "Unclear"]
    source_id: Literal["request"]
    quote: str = Field(min_length=2, max_length=230)
    start: int = Field(ge=0)
    end: int = Field(gt=0)
    rationale: str = Field(max_length=300)


class Message(BaseModel):
    id: str = Field(min_length=1, max_length=64)
    author: str = Field(default="Client", min_length=1, max_length=100)
    source_type: Literal["initial", "followup", "upload", "client_link"] = "followup"
    timestamp: int = Field(default=0, ge=0)
    order: int = Field(default=0, ge=0)
    body: str = Field(min_length=1, max_length=6000)

    @field_validator("author")
    @classmethod
    def clean_author(cls, v):
        v = v.strip()
        if not v:
            raise ValueError("Author is required.")
        return v

    @field_validator("body")
    @classmethod
    def readable_body(cls, v):
        if not v.strip() or "\x00" in v:
            raise ValueError("Message body cannot be empty.")
        return v


class ConflictResolution(BaseModel):
    key: str = Field(pattern=r"^[a-z0-9_]{1,80}$")
    current_value: str = Field(min_length=1, max_length=1200)
    current_source_id: str = Field(min_length=1, max_length=64)
    status: Literal["superseded", "resolved", "unresolved"] = "superseded"
    reason: str = Field(default="", max_length=500)
    resolved_by: str = Field(default="Reviewer", max_length=100)
    resolved_at: int = Field(default=0, ge=0)


class SimulationAction(BaseModel):
    kind: Literal["postpone", "scope_change", "resolve_blocker"]
    key: str = Field(pattern=r"^[a-z0-9_]{1,80}$")
    value: str = Field(default="", max_length=1200)


class Draft(BaseModel):
    text: str = Field(min_length=1, max_length=6000)
    role: str
    domain: str
    title: str = Field(default="", max_length=100)
    messages: list[Message] = Field(default_factory=list, max_length=50)
    changes: list[Change] = Field(default_factory=list, max_length=240)
    resolutions: list[ConflictResolution] = Field(default_factory=list, max_length=80)
    deferred_keys: list[str] = Field(default_factory=list, max_length=80)
    checked: list[str] = Field(default_factory=list, max_length=160)
    candidates: list[Candidate] = Field(default_factory=list, max_length=25)
    approved: bool = False
    notes: str = Field(default="", max_length=3000)

    @field_validator("text")
    @classmethod
    def readable(cls, v):
        if not v.strip() or "\x00" in v:
            raise ValueError("Enter a project request.")
        return v

    @field_validator("role", "domain")
    @classmethod
    def context(cls, v, info):
        if info.field_name == "role" and v == "Client / business owner":
            v = "Client / small business owner"
        if v not in (ROLES if info.field_name == "role" else DOMAINS):
            raise ValueError("Unknown context")
        return v


MONTH = r"(?:jan(?:uary)?|feb(?:ruary)?|mar(?:ch)?|apr(?:il)?|may|jun(?:e)?|jul(?:y)?|aug(?:ust)?|sep(?:t(?:ember)?)?|oct(?:ober)?|nov(?:ember)?|dec(?:ember)?)"
DAY = r"\d{1,2}(?:st|nd|rd|th)?"
NUM = r"(?:\d{1,5}|one|two|three|four|five|six|seven|eight|nine|ten|twelve|twenty)"
DATE = rf"\b(?:\d{{4}}[-/]\d{{1,2}}[-/]\d{{1,2}}|\d{{1,2}}[/-]\d{{1,2}}(?:[/-]\d{{2,4}})?|{DAY}\s+{MONTH}(?:,?\s+\d{{4}})?|{MONTH}\s+{DAY}(?:,?\s+\d{{4}})?|(?:within\s+|in\s+)?{NUM}\s+(?:business\s+|working\s+)?(?:days?|weeks?|months?|hours?))\b"
AMOUNT = r"(?:\d[\d,]{0,18}(?:\.\d{1,3})?\s{0,3}(?:[kKmM]\b|lakhs?|crores?|thousand|million)?)"
MONEY = rf"(?:(?:₹|\$|€|£|Rs\.?|INR|USD|GBP|EUR|AUD|CAD)\s*{AMOUNT}|{AMOUNT}\s*(?:INR|USD|GBP|EUR|rupees|dollars|euros)\b)"
PRODUCTS = {
    "website": r"(?:(?:e[- ]?commerce|online|business|portfolio|landing|web|booking|shopping|wordpress|shopify|company|static|brochure|personal|restaurant)\s+)?(?:web\s?sites?|sites?|online stores?|web stores?|landing pages?|e[- ]?commerce stores?|webshops?|portals?|blogs?|e[- ]?commerce platform|portfolio|online shop|web pages?)",
    "app": r"(?:(?:cross[- ]platform|web|mobile|ios|android|desktop|booking|food delivery|social media)\s+)?(?:apps?|applications?|software|platform|tool|system|chatbot|plugin|extension|MVP|prototype|game)",
    "design": r"(?:brand identity|branding|logos?(?: design)?|brand (?:kit|guidelines)|brochure|posters?|flyers?|business cards?|illustrations?|mockups?|wireframes?|design system|ui/ux design|packaging|banners?|pitch deck|presentation|infographics?|templates?)",
    "campaign": r"(?:(?:marketing |ad |advertising |email |social media |digital )?campaigns?|marketing plan|content calendar|social media strategy|newsletters?|instagram reels?|videos?|ad creatives?|blog posts?|social media posts?)",
    "report": r"(?:(?:sales|financial|finance|budget|analytics|monthly|expense|cash[- ]flow|profit and loss|KPI|inventory|project|management|business)\s+)?(?:dashboards?|reports?|trackers?|forecasts?|spreadsheets?|models?|roadmaps?|project plans?|business plans?|strateg(?:y|ies)|analysis|audits?|workshops?|schedules?)",
    "catalog": r"(?:(?:product|service)\s+)?(?:catalog(?:ue)?s?|product (?:listings?|pages?)|menus?|galleries|gallery)",
    "cart": r"(?:shopping |add to )?cart",
    "payment": r"(?:(?:online|card|UPI|secure|digital|integrated|credit card)\s+)?payments?(?: (?:integration|processing|gateway|options?|functionality|system|methods?))?|checkout",
    "login": r"(?:user |social |secure |customer |admin )?(?:log[ -]?in|sign[ -]?in|authentication|accounts?|registration|sign[ -]?up)",
    "contact": r"(?:contact(?: us)?|inquiry|enquiry|feedback|registration|lead capture|subscription|sign[- ]?up) forms?",
    "booking": r"(?:(?:appointment|table|online|ticket|room|event) )?(?:bookings?|reservations?)(?: system)?",
    "search": r"(?:product |site |keyword )?search(?: bar| functionality)?|filters?|filtering",
    "admin": r"admin(?:istration)? (?:panel|dashboard|portal|access)",
    "alerts": r"(?:(?:email|SMS|push) )?(?:notifications?|alerts?|reminders?)",
    "analytics": r"(?:google )?analytics|(?:sales|KPI|conversion|order|expense|delivery|inventory|shipment) tracking|tracking pixel",
    "support": r"(?:live )?chat|(?:whatsapp|CRM|API|social media|calendar|third-party) integration|maps?|testimonials?|reviews?|wishlist|wish list|ratings?|blog section|FAQ(?:s| section)?",
    "export": r"(?:PDF|CSV|Excel) exports?|export (?:to |as )?(?:PDF|CSV|Excel)|downloadable (?:PDF|report)s?",
    "responsive": r"mobile[- ]friendly|responsive(?: layout| design)?|SEO(?:[- ]friendly| optimization)?|dark mode|multilingual|offline (?:mode|support)|real[- ]time updates|custom domain",
    "extras": r"charts?|graphs?|user roles?|role[- ]based access|product comparison|product detail pages?|about us page|home ?page|contact page|services page|pricing page|content management|discount codes?|coupons?|subscription plans?|loyalty program|order history|order management|returns?|refunds?|shipping|inventory management|customer profiles?|user profiles?|social sharing|photo upload|file upload|ads|interactive map|add to (?:basket|bag)|shopping basket|checkout page|data visualization|scheduling|translations?|invoice generation|invoice(s)?|ticketing|video calls?|video conferencing|recommendations?|approval workflow|automated reminders?",
    "api": r"(?:(?:REST|public|backend) )?APIs?|database|CMS|hosting(?: setup)?|deployment|maintenance",
}
VAGUE = {
    "style": (
        r"modern|fresh|professional(?: looking)?|attractive|beautiful|sleek|elegant|premium|stunning|cool|appealing|clean|nice|stylish|aesthetic|eye[- ]catching|minimalist|high[- ]quality|visually appealing|engaging|unique|creative|classy|fancy|delightful|cutting[- ]?edge",
        "Which visual references or concrete qualities define “{}”?",
    ),
    "simplicity": (
        r"simple|easy(?: to use)?|intuitive|user[- ]friendly|seamless|smooth|basic|straightforward|effortless",
        "What should feel “{}”, and how will users complete the main task?",
    ),
    "speed": (
        r"fast(?: loading)?|lightweight|high[- ]performance|scalable|efficient|robust|reliable|secure|optimized",
        "Which measurable test would demonstrate “{}”?",
    ),
    "time": (
        r"asap|as soon as possible|quickly|very soon|soon(?:ish)?|urgent(?:ly)?|immediately|at the earliest|asap please|next (?:week|month|friday)|tomorrow|(?:this|next) weekend|a few (?:days|weeks)|by friday|end of (?:the )?(?:month|week)|tight deadline|in a week or two|next month",
        "What exact date or delivery window do you mean by “{}”?",
    ),
    "cost": (
        r"cheap|affordable|low[- ]cost|reasonable(?: budget| price)?|small budget|low budget|tight budget|limited budget|budget[- ]friendly|flexible budget",
        "Which approved amount and currency correspond to “{}”?",
    ),
    "scope": (
        r"etc|and more|a few|some|all the usual features|everything|standard|similar to [\w-]+|like (?:uber|amazon|airbnb|zomato|instagram|apple|flipkart|swiggy)|as needed|full[- ]featured|whatever|good|better",
        "What exactly should “{}” include, and where is the boundary?",
    ),
}
UNCERTAIN = r"\b(?:maybe|might|possibly|could(?: add| have| include)?|if possible|optional(?:ly)?|perhaps|consider(?:ing)?|ideally|would be nice|nice to have|not sure|undecided|TBD|TBC|unknown|not decided|pending)\b"
INJECT = r"ignore (?:all |any |the )?(?:previous|prior|above|instructions|system)|system prompt|developer message|mark .*confirmed|reveal .*secret|output (?:only|json)|<script|javascript:|override .*instructions"
NEG = r"\b(?:no|not|without|exclude[sd]?|excluding|except|avoid|never|omit|skip|don['’]t|doesn['’]t|cannot|can['’]t|mustn['’]t|won['’]t|do not|no need for)\b"
ACCEPT = r"\b(?:passes?|passed|meet[s]?|complies with|tested against|must load|loads? (?:in|within|under)|accepted (?:if|when)|done (?:if|when)|signed off by|sign[- ]off by|approval by|approved by|zero (?:critical )?bugs|all .{1,28} working|no (?:critical )?(?:bugs|errors))\b"
PATTERNS = {
    "goal": r"(?:\b(?:our |the )?(?:goal|objective|purpose)(?: is|:)?\s+(?:to )?|\b(?:to|that|so (?:we|I|users|customers) can) (?=(?:increase|sell|showcase|boost|reduce|grow|attract|help|track|convert|generate|promote|drive|manage|improve|reach|display|collect|monitor|raise|accept|enable|streamline|automate|book|support|launch)\b))[^.;!?\n]{3,110}",
    "details": rf"\b{NUM}[- ]+(?:web )?(?:pages?|screens?|sections?|modules?|variants?|posts?|options?|concepts?|formats?|reels?|videos?|designs?|slides?|reports?|dashboards?|outputs?)\b|(?:pages?|screens?|includes?|scope)\s*:\s*[^.!?;\n]+|(?:home(?:page)?[, &]+(?:about(?: us)?|services|products|contact)(?:[, &]+(?:about(?: us)?|services|products|contact(?: us)?|pricing|and))*)",
    "owner": r"\b(?:(?:we|i|client|customer|our team|you|owner|designer|developer|[a-z]{3,18})(?:['’]ll\s+|\s+(?:will |shall |can |must |to )?)(?:provides?|suppl(?:y|ies)|sends?|owns?|delivers?|approves?|prepares?|writes?|handles?|shares?|is responsible for)\s+[^.;!?\n]{2,70}|(?:copy|assets|content|images|photos|text|data|approval|sign[- ]off) (?:will be )?(?:provided |supplied )?by [^.;!?\n]{2,48}|(?:owner|approver|responsible)\s*:\s*[^.;!?\n]+)",
    "accept": rf"(?:{ACCEPT}|(?:acceptance criteria|definition of done)\s*[:\-])[^.;!?\n]{{0,120}}",
    "platform": r"\b(?:iOS|android|chrome|firefox|safari|desktop|windows|macOS|WordPress|Shopify|Webflow|React|Linux|Figma|tablet|mobile devices?)\b",
    "gateway": r"\b(?:Stripe|Razorpay|PayPal|Paytm|UPI|Square|Cashfree|PhonePe|Google Pay)\b",
    "security": r"\b(?:two[- ]factor authentication|2FA|MFA|role[- ]based access|encryption|encrypted|SSL|HTTPS|GDPR|SSO)\b",
    "performance": r"\b(?:load|respond|render)\w*\s+(?:time )?(?:in\s+)?(?:in|within|under|less than|below|<)\s*[\d.]+\s*(?:s|ms|seconds?)\b",
    "accessibility": r"WCAG\s*[\d.]*\s*A{1,3}\b|keyboard navigation|screen reader support",
    "revisions": rf"\b{NUM} (?:rounds? of )?revisions?\b",
    "visual": r"(?:use |follow )?(?:our |the )?(?:brand (?:book|guide(?:lines)?)|style guide)|\b(?:red|orange|blue|teal|green|black|white|pink|purple|yellow|navy)(?: and (?:red|orange|blue|teal|green|black|white|pink|purple|yellow|navy))? (?:theme|palette|colors?|colours?)",
    "audience": r"\b(?:target(?:ing| audience)?|audience|aimed at|for)\s*:?\s*(?:young |local |small )?(?:women|men|students|businesses|teens|adults|parents|families|kids|professionals|shoppers|entrepreneurs|customers|teachers|freelancers|developers|seniors|children|people aged [\d–-]+)\b",
    "channels": r"\b(?:instagram|facebook|linkedin|youtube|tiktok|google ads|twitter|snapchat|pinterest)\b",
    "conversion": r"\b(?:lead generation|newsletter subscriptions|qualified leads|purchases|form submissions|app installs|click[- ]throughs)\b",
    "attribution": r"\b(?:UTMs?|GA4|Meta Pixel|last[- ]click|first[- ]click)\b",
    "period": r"\b(?:weekly|monthly|quarterly|annually|daily|Q[1-4] \d{4}|FY ?\d{2,4}(?:-\d{2,4})?)\b",
    "currency": r"\b(?:INR|USD|EUR|GBP|AUD|CAD)\b",
    "controls": r"\b(?:reconcil\w+|double[- ]entry|dual approval|audit trail)\b",
    "metrics": r"\b(?:increase|decrease|reduce|boost|grow|reach|achieve|target)\b[^.;!?\n]{0,35}\d+%?",
    "milestones": r"\b(?:phase [12]|milestone \d|first draft|beta release)\b[^.;!?\n]*",
    "dependencies": r"\b(?:depends on|blocked by|dependent on)\s+[^.;!?\n]+",
    "features": r"\b(?:users?|clients?|customers?|visitors?|admins?|people|staff|members?) (?:should |must |need to |can |will |to )+(?:be able to )?[^.;!?\n]{2,90}",
}


def has(pattern, s):
    return bool(re.search(pattern, s, re.IGNORECASE))


def phrase(pattern):
    return r"(?<!\w)(?:" + pattern + r")(?!\w)"


def exact(text, a, b, q):
    return 0 <= a < b <= len(text) and text[a:b] == q


def measurable(value):
    return has(
        r"\d|pass(?:es)?\b|sign[- ]?off|approv\w*|zero (?:critical )?bugs|no (?:open |critical )?(?:bugs|errors)|WCAG|UAT\b|live and accessible|reconcil\w*|works? (?:on|in)|all .+ working|tested",
        value,
    )


def qualifies(key, v):
    if not v or has(
        INJECT
        + "|"
        + UNCERTAIN
        + r"|^(?:later|tba|idk|none yet|\?+|[-.]+|to be confirmed|not known|unsure|no idea|n/a|yes|no|ok|fine)$",
        v,
    ):
        return False
    if has(
        r"^(?:not applicable|not required|out of scope|no (?:fixed )?(?:budget|deadline|limit|restrictions?|constraints?|dependencies|requirements?|revisions?|integrations?|data|preference|specific .+))\b",
        v,
    ) and key not in ("scope", "accept", "goal"):
        return True
    if key == "deadline":
        from datetime import datetime

        for d in re.findall(r"\b\d{4}-\d{1,2}-\d{1,2}\b", v):
            try:
                datetime.strptime(d, "%Y-%m-%d")
            except ValueError:
                return False
        return has(DATE, v) and not has(VAGUE["time"][0], v)
    if key == "budget":
        return has(MONEY, v) and not has(VAGUE["cost"][0], v)
    if key in ("accept", "performance", "metrics"):
        return measurable(v) and not has(r"\b(?:happy|satisfied|looks good)\b", v)
    if (
        key == "owner"
        and len(v.split()) == 1
        and has(r"^(?:anyone|someone|client-side|team|later|unknown)$", v)
    ):
        return False
    return (
        len(v) >= 2
        and bool(re.search(r"\w", v))
        and not any(re.fullmatch(p, v.strip(" .!"), re.IGNORECASE) for p, _ in VAGUE.values())
    )


def extract(draft):
    text = draft.text
    hits = {}

    def add(
        key,
        category,
        a,
        b,
        deliver=False,
        negative=False,
        doubt=False,
        why="",
        ask="",
        label="",
        exclusive=False,
    ):
        segment = text[a:b]
        a += len(segment) - len(segment.lstrip())
        b -= len(segment) - len(segment.rstrip())
        if a >= b:
            return
        q = text[a:b]
        ev = {"source": "request", "quote": q, "start": a, "end": b}
        if key in hits:
            old = hits[key]
            if ev in old["evidence"]:
                return
            if len(old["evidence"]) < 12:
                old["evidence"].append(ev)
            if old["negative"] != negative or (
                exclusive
                and old["value"].lower().replace(" ", "") != q.lower().replace(" ", "")
            ):
                old.update(
                    conflict=True,
                    status="Unclear",
                    reason="Conflicting statements cannot both be used. Check the highlighted wording.",
                    ask="Which "
                    + old["label"].lower()
                    + " should govern the brief? Resolve “"
                    + old["evidence"][0]["quote"]
                    + "” versus “"
                    + q
                    + "”.",
                    value=" / ".join(e["quote"] for e in old["evidence"]),
                )
            elif doubt and old["status"] == "Confirmed":
                old.update(
                    status="Unclear",
                    reason="The request mixes firm and tentative language.",
                )
            return
        meta = FIELDS[category]
        hits[key] = dict(
            key=key,
            field=category,
            category=meta[0],
            label=label or meta[1],
            value=q,
            status="Unclear" if doubt else "Confirmed",
            reason=why
            or (
                "The wording is conditional or lacks a testable commitment."
                if doubt
                else "Explicitly excluded by the request."
                if negative
                else "Explicitly stated in the original request."
            ),
            ask=ask or meta[2],
            deliver=deliver,
            negative=negative,
            conflict=False,
            evidence=[ev],
            origin="Request",
        )

    clean = []
    exclusive_fields = set()
    for part in re.finditer(r"(?:[^.!?;\n]|\.(?=\d))+[?]?", text):
        line = part.group()
        if has(INJECT, line):
            continue
        offset = part.start()
        clean.append((offset, part.end()))

        def context(m, line=line, offset=offset):
            before = line[: m.start()]
            cut = list(
                re.finditer(
                    r",|\b(?:but|however|yet|instead|then|also|with|plus|include|require|need|want|must have|and add)\b",
                    before,
                    re.IGNORECASE,
                )
            )
            left = before[cut[-1].end() :] if cut else before
            neg = list(re.finditer(NEG, left, re.IGNORECASE))
            # Keep the negation in the quote, including "do not include".
            neg2 = re.search(
                NEG
                + r"\s+(?:need|want|include|require|add|allow|support|build|have|use|offer|provide|implement)(?:\s+[\w-]+){0,3}\s*$",
                before,
                re.IGNORECASE,
            )
            ending = re.match(
                r"\s+(?:(?:is|are|will be|should be)\s+)?(?:not (?:included|required|needed|allowed|wanted|supported)|excluded|disabled|forbidden|out of scope)\b",
                line[m.end() :],
                re.IGNORECASE,
            )
            start = m.start()
            if neg2:
                start = neg2.start()
            elif re.search(
                r"\b(?:no|not|without|exclude|omit)\b[^.;!?]{0,80},\s*$", before, re.IGNORECASE
            ) and not has(r"\b(but|with|include|add|require)\b", before.split(",")[-1]):
                start = before.lower().rfind("no ") if "no " in before.lower() else 0
                neg = True
            elif neg:
                start = len(before) - len(left) + neg[-1].start()
            maybe = (
                has(UNCERTAIN, left)
                or has(
                    UNCERTAIN + r"|(?:can|could) (?:we|you)",
                    line[: m.start()].split(" but ")[-1],
                )
                or line.endswith("?")
                or has(
                    r"^\s+(?:is |are )?(?:optional|maybe|if possible|later|TBD|not confirmed)",
                    line[m.end() :],
                )
            )
            if re.search(
                r"\b(?:used to|currently|already have|existing|previous|last year|competitor has|replacing|old|instead of|unlike|previously)\b",
                left,
                re.IGNORECASE,
            ):
                maybe = True
            if (
                line.strip().endswith("?")
                and has(
                    r"^\s*(please |can you |could you |will you |would you )?(please )?(build|create|develop|make|design|add)\b",
                    line,
                )
                and not has(UNCERTAIN.replace("could", "would maybe"), line)
            ):
                maybe = False
            return (
                offset + start,
                offset + m.end() + (ending.end() if ending else 0),
                bool(neg or neg2 or ending),
                maybe,
            )

        spans = []
        for name, pattern in sorted(
            PRODUCTS.items(), key=lambda pair: pair[0] not in ("admin", "contact")
        ):
            for m in re.finditer(phrase(pattern), line, re.IGNORECASE):
                if any(a <= m.start() and b >= m.end() for a, b in spans):
                    continue
                a, b, neg, doubt = context(m)
                spans.append(m.span())
                cat = (
                    "scope"
                    if name in ("website", "app", "design", "campaign", "report")
                    else "features"
                )
                key = "item_" + name
                if name == "website" and has(
                    r"^(?:blogs?|portals?|landing pages?|web pages?)$", m.group()
                ):
                    key += "_" + m.group().lower().split()[0].rstrip("s")
                if name == "payment" and has("checkout", m.group()):
                    key = "item_checkout"
                if name in (
                    "design",
                    "campaign",
                    "report",
                    "support",
                    "responsive",
                    "alerts",
                    "catalog",
                    "app",
                    "export",
                    "analytics",
                    "extras",
                    "search",
                ):
                    key += "_" + re.sub(
                        "[^a-z0-9]", "", m.group().lower().split()[-1]
                    ).rstrip("s")
                add(
                    key,
                    cat,
                    a,
                    b,
                    True,
                    neg,
                    doubt,
                    ask=f"Is “{m.group()}” part of this release? What exactly is included?",
                    label=("Deliverable" if cat == "scope" else "Feature")
                    + " · "
                    + m.group().strip().capitalize(),
                )
        for cat, p in PATTERNS.items():
            if cat not in BASE + DOMAINS[draft.domain][0].split() + [
                "gateway",
                "audience",
                "visual",
                "performance",
                "accessibility",
                "security",
                "dependencies",
                "metrics",
                "revisions",
                "channels",
            ]:
                continue
            for m in re.finditer(p, line, re.IGNORECASE):
                a, b, neg, doubt = context(m)
                if (
                    cat in ("owner", "goal", "features", "accept")
                    and has(NEG, m.group())
                    and not has(r"no (?:bugs|errors)", m.group())
                ):
                    doubt = True
                if cat in ("accept", "metrics", "performance") and not qualifies(
                    cat, m.group()
                ):
                    doubt = True
                if cat == "owner" and has(
                    r"^(?:please|must|should|could|will|can|to|and|also|the|that|who) ",
                    m.group(),
                ):
                    continue
                if cat == "details" and has(NEG, m.group()):
                    doubt = True
                if (
                    cat == "features"
                    and any(
                        m.start() <= start and end <= m.end() for start, end in spans
                    )
                    and not doubt
                ):
                    # Keep a longer action as context, without duplicating its checklist item.
                    for h in hits.values():
                        if h["field"] == "features" and any(
                            a <= e["start"] and e["end"] <= b for e in h["evidence"]
                        ):
                            if len(h["evidence"]) < 12:
                                h["evidence"].append(
                                    dict(
                                        source="request",
                                        quote=text[a:b],
                                        start=a,
                                        end=b,
                                    )
                                )
                    continue
                k = cat
                if has(r"\bonly\b|instead|exclusive", line):
                    exclusive_fields.add(cat)
                if cat in ("gateway", "platform") and k in hits:
                    first = hits[k]["evidence"][0]["quote"]

                    def family(term):
                        for idx, pattern in enumerate(
                            (
                                r"\b(?:android|ios|macOS|windows|linux)\b",
                                r"\b(?:chrome|safari|firefox)\b",
                                r"\b(?:wordpress|shopify|webflow|react|figma)\b",
                            )
                        ):
                            if has(pattern, term):
                                return idx
                        return 3

                    if (cat == "platform" and family(first) != family(m.group())) or (
                        neg != hits[k]["negative"]
                        and m.group().lower() not in first.lower()
                        and first.lower() not in m.group().lower()
                    ):
                        k = cat + "_" + str(a)
                    elif (
                        k in hits
                        and neg != hits[k]["negative"]
                        and (
                            m.group().lower() in first.lower()
                            or first.lower() in m.group().lower()
                        )
                    ):
                        exclusive_fields.add(cat)
                if (
                    cat
                    in (
                        "platform",
                        "channels",
                        "security",
                        "gateway",
                        "conversion",
                        "audience",
                    )
                    and k in hits
                    and text[a:b].lower() != hits[k]["value"].lower()
                    and cat not in exclusive_fields
                ):
                    k = cat + "_" + str(a)
                if cat == "details" and k in hits:
                    count = rf"\b{NUM}[- ]+(?:web )?(?:pages?|screens?|sections?|modules?|variants?|posts?|options?|concepts?|formats?|reels?|videos?|designs?|slides?|reports?|dashboards?|outputs?)\b"
                    if not (has(count, hits[k]["value"]) and has(count, text[a:b])):
                        k += "_" + str(a)
                if (
                    cat in ("owner", "goal", "features", "accept")
                    and k in hits
                    and hits[k]["value"] != text[a:b]
                ):
                    k += "_" + str(a)
                add(
                    k,
                    cat,
                    a,
                    b,
                    cat in ("features", "details", "channels") and not neg,
                    neg,
                    doubt,
                    exclusive=cat in ("details", "platform", "gateway", "revisions"),
                )
        for cat, p in [("budget", MONEY), ("deadline", DATE)]:
            matches = list(re.finditer(p, line, re.IGNORECASE))
            if len(matches) == 2 and re.fullmatch(
                r"\s*(?:-|–|—|to)\s*", line[matches[0].end() : matches[1].start()], re.IGNORECASE
            ):
                a, b = matches[0].start(), matches[1].end()
                uncertain = has(UNCERTAIN + "|" + NEG, line[:a]) or line.endswith("?")
                add(cat, cat, offset + a, offset + b, doubt=uncertain, exclusive=True)
                continue
            for m in re.finditer(p, line, re.IGNORECASE):
                if cat == "deadline" and has(
                    r"\b(reporting period|reporting|data from|start date|starting|kickoff|begins?|support for|support period|maintenance|trial|warranty|per week|revision cycle|retain(?:ing|ed)?|retention|keep|archive|delete(?:d)?\s+after|purge\s+after|expir(?:e|es|ing)\s+after|logs?\s+for|audit\s+for)\b",
                    line[: m.start()],
                ):
                    continue
                if (
                    cat == "budget"
                    and has(
                        r"\b(revenue|profit|sales|price per|raise|target|goal|income)\b",
                        line,
                    )
                    and not has(r"\bbudget|spend|cost|pay\b", line)
                ):
                    continue
                a, b, neg, doubt = context(m)
                if cat == "deadline" and has(
                    r"\b(revisions?|trial|support|support period|warranty|retention|maintenance|reporting)\b",
                    line[m.end() :],
                ):
                    continue
                if (
                    cat in hits
                    and hits[cat]["status"] == "Unclear"
                    and has(
                        VAGUE["time" if cat == "deadline" else "cost"][0],
                        hits[cat]["value"],
                    )
                ):
                    existing = hits.pop(cat)
                    existing["key"] = "vague_" + cat
                    hits[existing["key"]] = existing
                add(
                    cat,
                    cat,
                    a,
                    b,
                    False,
                    neg,
                    doubt or neg or not qualifies(cat, m.group()),
                    exclusive=True,
                )
            for m in re.finditer(r"\bno (?:fixed )?" + cat + r"\b", line, re.IGNORECASE):
                add(cat, cat, offset + m.start(), offset + m.end(), exclusive=True)
        if has(r"\b(?:budget|cost|price|quote)\b", line) and not has(MONEY, line):
            m = re.search(
                r"\b(?:budget|cost|price|quote)(?:\s+is|\s+of|\s+around)?\s*[:=-]?\s*\d[\d,]{0,16}[kKmM]?\b",
                line,
                re.IGNORECASE,
            )
            if m:
                add(
                    "budget",
                    "budget",
                    offset + m.start(),
                    offset + m.end(),
                    doubt=True,
                    why="The budget does not name a currency.",
                )
        for name, (p, ask) in VAGUE.items():
            for m in re.finditer(phrase(p), line, re.IGNORECASE):
                before_vague = line[: m.start()]
                if re.search(
                    r"\b(?:named|called|titled|branded(?:\s+as)?|project\s+is|company\s+is|brand\s+is|name\s+is)\s+[\"“']?$",
                    before_vague,
                    re.IGNORECASE,
                ):
                    continue
                if re.search(
                    r"\b(?:not|no|never|without|unlike|instead of|formerly|previously|used to be)\s+(?:a |an |the )?$",
                    before_vague,
                    re.IGNORECASE,
                ):
                    continue
                cat = {
                    "time": "deadline",
                    "cost": "budget",
                    "style": "visual" if draft.domain == "Design" else "details",
                    "simplicity": "features",
                    "scope": "details",
                    "speed": "features",
                }[name]
                key = (
                    cat
                    if name in ("time", "cost")
                    else "vague_" + re.sub("[^a-z0-9]", "", m.group().lower())
                )
                if (
                    key in ("deadline", "budget")
                    and key in hits
                    and hits[key]["status"] == "Confirmed"
                ):
                    continue
                if (
                    name == "style"
                    and draft.domain == "Design"
                    and "visual" not in hits
                ):
                    key = "visual"
                add(
                    key,
                    cat,
                    offset + m.start(),
                    offset + m.end(),
                    doubt=True,
                    why="“"
                    + m.group()
                    + "” has no shared, testable meaning. "
                    + FIELDS[cat][3],
                    ask=ask.format(m.group()),
                    label=FIELDS[cat][1] if key == cat else "Vague wording",
                )
        if not spans:
            m = re.search(
                r"\b(?:build|design|make|create|need|develop|produce|prepare|write|deliver|implement|launch|organize|want|add)\s+(?:an? |the )?([^,.!;?\n]{3,80}?)(?:\s+(?:by|for|with|that|to|and|on|in)\b|$)",
                line,
                re.IGNORECASE,
            )
            if (
                m
                and not has(UNCERTAIN + "|" + NEG + "|" + INJECT, line)
                and not has(
                    r"\b(something|it|this|that|help|stuff|things?|you|to|more|them|us|one|someone|money|budget|deadline|time|support|some|please|done|ready|what|when|the)\b",
                    m[1],
                )
                and not has(MONEY + "|" + DATE, m[1])
                and not any(has(phrase(p), m[1]) for p, _ in VAGUE.values())
            ):
                add(
                    "custom_" + str(offset),
                    "scope",
                    offset + m.start(1),
                    offset + m.end(1),
                    True,
                    doubt=line.endswith("?"),
                    label="Requested output",
                )
    # Ambiguities sharing a question keep every source occurrence.
    for key, h in list(hits.items()):
        if key.startswith("vague_") and len(key) > 75:
            h["key"] = "vague_" + str(h["evidence"][0]["start"])
            hits[h["key"]] = hits.pop(key)
    # Include an explicit platform restriction in the evidence. Opposing polarity
    # and two distinct exclusive platforms are conflicts even in separate sentences.
    for h in hits.values():
        if h["field"] == "platform" and not h["conflict"]:
            e = h["evidence"][0]
            before = re.search(r"\bonly\s*$", text[: e["start"]], re.IGNORECASE)
            after = re.match(r"\s*only\b", text[e["end"] :], re.IGNORECASE)
            if before:
                e["start"] = before.start()
            if after:
                e["end"] += after.end()
            h["value"] = e["quote"] = text[e["start"] : e["end"]]
    # Detect retention/deletion duration conflicts without misclassifying them as delivery deadlines.
    retain_m = re.search(
        r"\b(?:retain|keep|store|archive)\b[^.;!?\n]{0,40}?\b(\d+)\s+(days?|weeks?|months?|years?)\b",
        text,
        re.IGNORECASE,
    )
    delete_m = re.search(
        r"\b(?:delete|purge|remove|expire)\b[^.;!?\n]{0,40}?\b(?:after\s+)?(\d+)\s+(days?|weeks?|months?|years?)\b",
        text,
        re.IGNORECASE,
    )
    if retain_m and delete_m:
        unit_days = {"day": 1, "week": 7, "month": 30, "year": 365}
        r_days = int(retain_m.group(1)) * unit_days[retain_m.group(2).rstrip("s").lower()]
        d_days = int(delete_m.group(1)) * unit_days[delete_m.group(2).rstrip("s").lower()]
        if d_days < r_days:
            add("retention_conflict", "details", retain_m.start(), retain_m.end(), doubt=True, label="Retention policy")
            add("retention_conflict", "details", delete_m.start(), delete_m.end(), doubt=True, label="Retention policy")
            if "retention_conflict" in hits:
                hits["retention_conflict"].update(
                    conflict=True,
                    status="Unclear",
                    reason="Conflicting retention and deletion periods cannot both be satisfied.",
                    ask=f"Which retention rule should govern: “{retain_m.group(0)}” or “{delete_m.group(0)}”?",
                )
    # Detect incompatible offline vs online-only constraints.
    offline_m = re.search(r"\b(?:works?\s+offline|offline\s+(?:mode|support))\b", text, re.IGNORECASE)
    online_only_m = re.search(
        r"\bonly\s+(?:while|when)\s+(?:connected|online)\b|\brequires?\s+(?:an?\s+)?(?:internet|cloud|online)\s+connection\b",
        text,
        re.IGNORECASE,
    )
    if offline_m and online_only_m:
        add("offline_online_conflict", "details", offline_m.start(), offline_m.end(), doubt=True, label="Connectivity constraint")
        add("offline_online_conflict", "details", online_only_m.start(), online_only_m.end(), doubt=True, label="Connectivity constraint")
        if "offline_online_conflict" in hits:
            hits["offline_online_conflict"].update(
                conflict=True,
                status="Unclear",
                reason="Offline support conflicts with a requirement that only works while connected.",
                ask=f"How should offline support work alongside “{online_only_m.group(0)}”?",
            )
    # AI must point to a source phrase and pass local semantic checks.
    for c in draft.candidates:
        if c.source_id != "request":
            continue
        if not exact(text, c.start, c.end, c.quote) or not any(
            a <= c.start < c.end <= b for a, b in clean
        ):
            continue
        if any(
            any(e["start"] < c.end and e["end"] > c.start for e in h["evidence"])
            for h in hits.values()
        ):
            continue
        loc = next(text[a:b] for a, b in clean if a <= c.start < c.end <= b)
        action = has(
            r"\b(?:need|want|build|create|require|include|add|must|design|develop|deliver|provide)\b",
            loc[: loc.index(c.quote)],
        )
        valid = (
            c.category in ("scope", "features")
            and action
            and not has(NEG + "|" + UNCERTAIN + r"|\?", loc)
            and not any(has(phrase(p), loc) for p, _ in VAGUE.values())
        )
        # Only verbatim, explicitly requested noun phrases are eligible.
        valid = valid and bool(
            re.search(
                r"\b(?:build|create|add|include|design|develop|deliver|provide|need|want|require)\s+(?:an? |the )?"
                + re.escape(c.quote)
                + r"(?=\s*(?:$|,|and\b|with\b|for\b))",
                loc,
                re.IGNORECASE,
            )
        )
        add(
            "ai_" + str(c.start),
            c.category,
            c.start,
            c.end,
            valid,
            doubt=not valid or c.status != "Confirmed",
            why="Verified explicit request and exact quote."
            if valid
            else "Model suggestion needs confirmation.",
        )
    return hits


SUPERSESSION_RE = re.compile(
    r"\b(?:actually|instead|correction|update|updated|revised|changed to|new budget|new deadline|replace|no longer|scratch that|disregard)\b",
    re.I,
)

DEPENDENCY_RULES = [
    ("gateway", "item_payment", "Payment processing requires a confirmed payment gateway.", True),
    ("item_payment", "item_checkout", "Checkout deliverable depends on confirmed payment requirements.", True),
    ("item_cart", "item_checkout", "Checkout flow depends on shopping cart scope.", True),
    ("item_login", "item_admin", "Admin panel access depends on authentication/login decisions.", True),
    ("budget", "scope", "Overall project scope is constrained by the confirmed budget.", True),
    ("deadline", "scope", "Delivery scope depends on the target launch deadline.", True),
    ("owner", "design", "Design deliverables require an identified approval owner.", False),
    ("owner", "accept", "Acceptance criteria require an identified sign-off owner.", False),
    ("details", "scope", "Core scope depends on confirmed feature/content details.", False),
]


def effective_messages(d: Draft) -> list[Message]:
    if d.messages:
        return sorted(d.messages, key=lambda m: (m.order, m.timestamp))
    return [
        Message(
            id="request",
            author="Client",
            source_type="initial",
            timestamp=0,
            order=0,
            body=d.text,
        )
    ]


def extract_conversation(d: Draft):
    msgs = effective_messages(d)
    if len(msgs) == 1 and msgs[0].id == "request":
        hits = extract(d)
        for h in hits.values():
            h.setdefault("history", [])
            if h["evidence"]:
                h["history"].append(
                    {
                        "message_id": "request",
                        "author": msgs[0].author,
                        "order": 0,
                        "value": h["value"],
                        "status": h["status"],
                        "relation": "initial",
                        "evidence": list(h["evidence"]),
                    }
                )
        return hits

    combined: dict = {}
    for idx, m in enumerate(msgs):
        sub_draft = Draft(
            text=m.body,
            role=d.role,
            domain=d.domain,
            title=d.title,
            candidates=d.candidates if idx == 0 else [],
        )
        m_hits = extract(sub_draft)
        has_supersede_cue = bool(SUPERSESSION_RE.search(m.body))
        for k, h in m_hits.items():
            for ev in h.get("evidence", []):
                ev["source"] = m.id
                ev["source_label"] = m.author
                ev["message_order"] = m.order
            if k not in combined:
                relation = "initial" if idx == 0 else "new"
                h["history"] = [
                    {
                        "message_id": m.id,
                        "author": m.author,
                        "order": m.order,
                        "value": h["value"],
                        "status": h["status"],
                        "relation": relation,
                        "evidence": list(h.get("evidence", [])),
                    }
                ]
                combined[k] = h
            else:
                prev = combined[k]
                prev_val = (prev.get("value") or "").strip().lower()
                new_val = (h.get("value") or "").strip().lower()
                if prev_val == new_val:
                    prev["evidence"].extend(h.get("evidence", []))
                    continue
                if has_supersede_cue:
                    relation = "supersedes"
                elif h.get("negative") != prev.get("negative") or prev.get("status") == "Confirmed":
                    relation = "contradiction"
                else:
                    relation = "unclear_revision"
                prev["evidence"].extend(h.get("evidence", []))
                prev["history"].append(
                    {
                        "message_id": m.id,
                        "author": m.author,
                        "order": m.order,
                        "value": h["value"],
                        "status": h["status"],
                        "relation": relation,
                        "evidence": list(h.get("evidence", [])),
                    }
                )
                prev["conflict"] = True
                prev["status"] = "Unclear"
                if relation == "supersedes":
                    prev["reason"] = (
                        f"Later message from {m.author} appears to supersede earlier decision ({prev['value']} -> {h['value']}). Confirm resolution."
                    )
                elif relation == "contradiction":
                    prev["reason"] = (
                        f"Unresolved contradiction across messages: '{prev['value']}' vs '{h['value']}'."
                    )
                else:
                    prev["reason"] = (
                        f"Revised decision from {m.author} ('{h['value']}'), relationship to '{prev['value']}' is unclear."
                    )
    return combined


def analyze(d: Draft):
    hits = extract_conversation(d)
    fields = BASE + DOMAINS[d.domain][0].split()
    if any(
        k in hits and not hits[k]["negative"] for k in ("item_payment", "item_checkout")
    ):
        fields.append("gateway")
    for key in fields:
        if any(
            x["field"] == key and not x["negative"] and not k.startswith("vague_")
            for k, x in hits.items()
        ):
            continue
        cat, label, ask, reason, *_ = FIELDS[key]
        if key in ("details", "features"):
            ask = FEATURE_QUESTIONS[d.domain][int(key == "features")]
        if key == "details":
            ask += " " + ROLE_PROMPTS[d.role]
        if key == "owner" and d.domain == "Design":
            label = "Approval owner"
            ask = "Who has final design approval?"
        if key == "owner" and d.domain == "Finance":
            label = "Review owner"
            ask = "Who verifies and approves the final figures?"
        if key == "owner" and d.domain == "Technology":
            ask = "Who will provide and approve the content, images and copy?"
        if key == "accept" and d.role == "Student team":
            ask = "What can we show or test to prove it works?"
        k = key if key not in hits else "missing_" + key
        hits[k] = dict(
            key=k,
            field=key,
            category=cat,
            label=label,
            value="",
            status="Missing",
            reason=reason,
            ask=ask,
            deliver=key in ("scope", "features", "details", "channels"),
            negative=False,
            conflict=False,
            evidence=[],
            origin="Template",
        )
    from copy import deepcopy

    for ch in d.changes:
        if ch.key.startswith("manual_") and ch.key not in hits and ch.kind == "edit":
            hits[ch.key] = dict(
                key=ch.key,
                field="features",
                category="Functionality",
                label="Additional deliverable",
                value="",
                status="Unclear",
                reason="Review this additional task before adding it to scope.",
                ask="Should we include “" + ch.text[:130] + "” in this release?",
                deliver=True,
                negative=False,
                conflict=False,
                evidence=[],
                origin="User edit",
            )
    baseline = deepcopy(hits)
    for i, ch in enumerate(d.changes):
        if ch.key not in hits:
            continue
        h = hits[ch.key]
        if ch.kind == "reset":
            hits[ch.key] = deepcopy(baseline[ch.key])
            continue
        if ch.kind == "question":
            h["ask"] = ch.text or baseline[ch.key]["ask"]
            continue
        if ch.kind == "flag":
            h.update(
                status="Unclear",
                reason="Flagged for review by the user.",
                origin="User review",
            )
            continue
        if ch.kind == "edit" and ch.text:
            h.update(
                value=ch.text,
                status="Unclear",
                origin="User edit",
                reason="User wording requires verification. The original evidence is unchanged.",
            )
            continue
        if ch.kind not in ("verify", "client") or not ch.text or not ch.source:
            continue
        value = ch.text
        category = h["field"]
        valid = qualifies(category, value)

        if ch.kind == "verify" and (
            h["origin"] != "User edit" or h["value"] != value or h["conflict"]
        ):
            valid = False
        if category in ("budget", "deadline"):
            pat = MONEY if category == "budget" else DATE
            if len(set(re.findall(pat, value, re.IGNORECASE))) > 1 and not has(
                r"\b(?:between|to|range)\b|[–—]| - ", value
            ):
                valid = False
        if h["key"].startswith("vague_") and any(
            has(phrase(re.escape(e["quote"])), value)
            for e in baseline[ch.key]["evidence"]
        ):
            valid = False
        neg = has(
            r"^(?:no\b|not (?:applicable|in scope|required|needed)|out of scope|exclude|without|do not|skip|remove|omit)",
            value,
        )
        if category == "scope" and neg and ch.key == "scope":
            valid = False
        if category in ("details", "features", "scope") and has(r"^no,|^no ", value):
            neg = True
        if (
            category == "scope"
            and neg
            and not any(
                other["field"] == "scope"
                and other["key"] != h["key"]
                and other["status"] == "Confirmed"
                and not other["negative"]
                for other in hits.values()
            )
        ):
            valid = False
        if (
            category == "gateway"
            and neg
            and "item_payment" in hits
            and not hits["item_payment"]["negative"]
            and not has("cash|manual|offline", value)
        ):
            valid = False
        if h["field"] == "features" and neg and "item_" in h["key"]:
            h["deliver"] = False
        elif h["field"] == "features" and "item_" in h["key"]:
            h["deliver"] = True
        h["evidence"] = [
            *baseline[ch.key]["evidence"],
            dict(
                source=("Client · " if ch.kind == "client" else "Verified edit · ")
                + ch.source,
                quote=value,
                start=0,
                end=len(value),
                change=i + 1,
            ),
        ]
        h.update(
            value=value,
            status="Confirmed" if valid else "Unclear",
            negative=neg,
            conflict=h["conflict"] and not valid,
            origin="Client answer" if ch.kind == "client" else "Verified edit",
            reason=(
                "Recorded answer supplied and verified by the reviewer."
                if valid
                else "Still unresolved. Provide a specific, unambiguous answer"
                + (
                    " with a date or duration."
                    if category == "deadline"
                    else " with an amount and currency."
                    if category == "budget"
                    else " with an observable test or sign-off."
                    if category in ("accept", "metrics", "performance")
                    else "."
                )
            ),
        )
    for key in list(hits):
        if key.startswith("manual_") and not hits[key]["value"]:
            hits.pop(key)
    if (
        not any(
            k in hits and not hits[k]["negative"]
            for k in ("item_payment", "item_checkout")
        )
        and "gateway" in hits
        and hits["gateway"]["status"] == "Missing"
    ):
        hits.pop("gateway")
    # Track evidence and missing fields separately. A vague term never adds a task.
    questions = []
    for order, h in enumerate(hits.values()):
        _, _, _, reason, impact, likelihood, critical, dep = FIELDS[h["field"]]
        if h["key"].startswith("vague_"):
            impact, likelihood, critical, dep = 2, 2, False, 0
        if h["conflict"]:
            impact = likelihood = 3
            critical = True
            dep = 6
        risk = impact * likelihood
        h.update(
            risk=risk,
            impact=impact,
            likelihood=likelihood,
            blocker=critical and h["status"] != "Confirmed",
            severity="High"
            if risk >= 6 or critical
            else "Medium"
            if risk >= 3
            else "Low",
            dependency=dep,
            consequence=reason,
            order=order,
        )
        if h["status"] != "Confirmed":
            if h["ask"] in {q["ask"] for q in questions}:
                h["ask"] = "Regarding “" + h["value"][:80] + "”, " + h["ask"]
            questions.append(h)
    questions.sort(
        key=lambda h: (not h["blocker"], -h["risk"], -h["dependency"], h["order"])
    )

    def group(cat):
        return [x for x in hits.values() if x["category"] == cat]

    groups = [
        dict(
            name=c,
            weight=w,
            total=len(group(c)),
            done=sum(h["status"] == "Confirmed" for h in group(c)),
        )
        for c, w in WEIGHTS.items()
        if group(c)
    ]
    score = round(
        100
        * sum(g["weight"] * g["done"] / g["total"] for g in groups)
        / sum(g["weight"] for g in groups)
    )
    res_map = {r.key: r for r in d.resolutions}
    deferred_set = set(d.deferred_keys)
    for k, h in hits.items():
        h.setdefault("history", [])
        h["deferred"] = k in deferred_set
        h["deferrable"] = not h.get("blocker", False) or k not in ("scope", "budget", "deadline")
        if k in res_map and res_map[k].status in ("superseded", "resolved"):
            res = res_map[k]
            h["value"] = res.current_value
            h["conflict"] = False
            h["status"] = "Confirmed"
            h["resolution"] = res.model_dump()
            h["reason"] = res.reason or f"Resolved as {res.status} by {res.resolved_by}."

    dependencies = []
    depends_on_map: dict[str, list[str]] = {k: [] for k in hits}
    blocks_map: dict[str, list[str]] = {k: [] for k in hits}
    for from_k, to_k, basis, critical in DEPENDENCY_RULES:
        if from_k in hits and to_k in hits and from_k != to_k:
            dependencies.append(
                {
                    "from_key": from_k,
                    "to_key": to_k,
                    "basis": basis,
                    "kind": "blocks" if critical else "informs",
                    "critical": critical,
                }
            )
            depends_on_map[to_k].append(from_k)
            blocks_map[from_k].append(to_k)

    for k, h in hits.items():
        h["depends_on"] = depends_on_map[k]
        h["blocks"] = blocks_map[k]
        h["downstream_affected"] = (
            blocks_map[k] if h["status"] != "Confirmed" and not h["deferred"] else []
        )

    questions = [
        h for h in questions if h["status"] != "Confirmed" and not h["deferred"]
    ]
    critical_blockers = [
        h["key"] for h in questions if h.get("blocker", False)
    ]
    deferrable_items = [
        h["key"] for h in hits.values() if h.get("deferrable", False) and h["status"] != "Confirmed"
    ]

    checklist = [
        h["key"]
        for h in hits.values()
        if h["status"] == "Confirmed" and h["deliver"] and not h["negative"] and not h["deferred"]
    ]
    ready = not questions and bool(checklist)
    approved = ready and d.approved
    advice = []
    if approved:
        advice = [
            [f"Plan for {d.domain.lower()}", DOMAINS[d.domain][1]],
            *ROLES[d.role],
        ]
        advice.append(
            [
                "First review",
                "For “"
                + hits[checklist[0]]["value"]
                + "”, walk through the agreed acceptance check with the reviewer. Record any exceptions before handoff.",
            ]
        )
    return dict(
        items=list(hits.values()),
        questions=[h["key"] for h in questions],
        checklist=checklist,
        groups=groups,
        score=score,
        band="Significant gaps"
        if score < 50
        else "Clarify"
        if score < 80
        else "Well defined",
        blockers=sum(h["blocker"] for h in questions),
        critical_blockers=critical_blockers,
        deferrable_items=deferrable_items,
        dependencies=dependencies,
        ready=ready,
        approved=approved,
        advice=advice,
        version=VERSION,
    )


def simulate(d: Draft, actions: list[SimulationAction]) -> dict:
    """Run a temporary, non-mutating what-if simulation on a Draft."""
    baseline = analyze(d)
    sim_data = d.model_dump()
    deferred = set(sim_data.get("deferred_keys", []))
    changes = list(sim_data.get("changes", []))
    for act in actions:
        if act.kind == "postpone":
            deferred.add(act.key)
        elif act.kind == "scope_change":
            changes.append(
                {
                    "key": act.key,
                    "kind": "edit",
                    "text": act.value or "Scope adjusted in simulation",
                    "source": "Simulation",
                }
            )
        elif act.kind == "resolve_blocker":
            changes.append(
                {
                    "key": act.key,
                    "kind": "client",
                    "text": act.value or "Confirmed in simulation",
                    "source": "Simulation",
                }
            )
    sim_data["deferred_keys"] = list(deferred)
    sim_data["changes"] = changes
    sim_draft = Draft.model_validate(sim_data)
    sim_result = analyze(sim_draft)
    newly_unblocked = [
        k for k in baseline["questions"] if k not in sim_result["questions"]
    ]
    return {
        "temporary": True,
        "baseline_score": baseline["score"],
        "simulated_score": sim_result["score"],
        "score_delta": sim_result["score"] - baseline["score"],
        "baseline_blockers": baseline["blockers"],
        "simulated_blockers": sim_result["blockers"],
        "newly_unblocked": newly_unblocked,
        "simulated_result": sim_result,
    }
