"""BriefReady domain vocabulary and review policies. Edit here to add a field."""

VERSION = "2026.12.1"
WEIGHTS = {
    "Objective": 15,
    "Scope": 25,
    "Functionality": 20,
    "Deadline & budget": 15,
    "Responsibilities": 10,
    "Acceptance": 15,
}
ROLES = {
    "Freelance developer": [
        (
            "Architecture options",
            "Compare a hosted service with a custom build against the verified constraints. Record interface contracts and data boundaries.",
        ),
        (
            "Backlog and dependencies",
            "Turn each deliverable into a user story. Link external APIs, credentials and deployment access before estimation.",
        ),
        (
            "Test plan",
            "Agree on one happy path, one failure case and one access-control test per feature.",
        ),
    ],
    "Freelance designer": [
        (
            "Moodboard",
            "Bring two contrasting visual directions and agree on references, type and color before high-fidelity work.",
        ),
        (
            "Design handoff",
            "List breakpoints, component states, source assets and export formats. Include a keyboard and contrast check.",
        ),
        (
            "Review gates",
            "Name a reviewer for sketches, prototype and final files. Agree on revision limits.",
        ),
    ],
    "Small software company": [
        (
            "Work breakdown",
            "Split scope by module. Assign engineering, testing and handover owners to each module.",
        ),
        (
            "Staffing and milestones",
            "Check capacity and dependencies before agreeing discovery, implementation and acceptance dates.",
        ),
        (
            "Commercial risks",
            "Separate recurring fees, support coverage and change requests from the delivery estimate.",
        ),
    ],
    "Digital marketing agency": [
        (
            "Campaign objective",
            "Connect a specific audience segment and channel to one conversion action.",
        ),
        (
            "KPI and tracking plan",
            "Propose a baseline, target and measurement window. Verify attribution events and consent before launch.",
        ),
        (
            "Content calendar",
            "Group assets by channel. Schedule draft, approval and release with a named owner.",
        ),
    ],
    "Student team": [
        (
            "Interview agenda",
            "Ask who has the problem, what they do today and what would make the result useful. Play back the answers.",
        ),
        (
            "Requirements workshop",
            "Write “As a user, I want … so that …” for each need. Sort stories into essential and optional.",
        ),
        (
            "First working version",
            "Pick one end-to-end task. Identify what you need to learn, build a small prototype and test it with a classmate.",
        ),
    ],
    "Project manager": [
        (
            "Prioritized backlog",
            "Order dependencies before dependent work. Agree on milestone entry and exit conditions.",
        ),
        (
            "RACI",
            "Record who is responsible, accountable, consulted and informed for every deliverable and escalation.",
        ),
        (
            "KPI plan",
            "Suggest a baseline, target, measurement owner and review cadence. Validate targets with the sponsor.",
        ),
    ],
    "Client / small business owner": [
        (
            "Decision checklist",
            "Nominate decision makers. Agree on an approval path, change limits and stop conditions.",
        ),
        (
            "Cost assumptions",
            "Separate one-off and recurring costs. Check cash-flow timing and expose uncertain assumptions.",
        ),
        (
            "ROI measurement",
            "Compare observed benefits with total cost over an agreed period. Ask the owner to verify each input.",
        ),
    ],
}
# category, label, question, reason, impact, likelihood, critical, dependency rank
FIELDS = {}


def field(key, category, label, ask, why, i=2, l=2, critical=False, dep=0):
    FIELDS[key] = (list(WEIGHTS)[category], label, ask, why, i, l, critical, dep)


field(
    "goal",
    0,
    "Project objective",
    "What outcome should the project achieve, and for whom?",
    "An unstated goal makes it hard to judge value.",
    3,
    2,
    False,
    2,
)
field(
    "scope",
    1,
    "Deliverables",
    "What exactly should be delivered in this release?",
    "An undefined deliverable makes an estimate unreliable.",
    3,
    3,
    True,
    4,
)
field(
    "details",
    1,
    "Scope boundaries",
    "Which items are included in the first release, and what is excluded?",
    "An open scope can expand beyond the estimate.",
    3,
    3,
    True,
    2,
)
field(
    "features",
    2,
    "Functionality",
    "What should people be able to do with the result?",
    "Missing behavior makes implementation and testing uncertain.",
    3,
    2,
    True,
    1,
)
field(
    "deadline",
    3,
    "Delivery deadline",
    "What exact date or delivery window must we meet?",
    "An uncertain deadline blocks scheduling.",
    3,
    3,
    True,
    5,
)
field(
    "budget",
    3,
    "Budget",
    "What budget range and currency are approved?",
    "Cost limits affect feasible choices.",
    3,
    2,
    False,
    2,
)
field(
    "owner",
    4,
    "Content & ownership",
    "Who provides the inputs and owns delivery or approvals?",
    "Unassigned work can delay handoff.",
    3,
    2,
    False,
    1,
)
field(
    "accept",
    5,
    "Definition of done",
    "Which measurable tests or approval steps define completion?",
    "Without an acceptance check, completion can be disputed.",
    3,
    2,
    True,
    0,
)
field(
    "platform",
    2,
    "Platform",
    "Which devices, browsers or platforms must be supported?",
    "Platform requirements affect compatibility tests.",
)
field(
    "security",
    2,
    "Data & security",
    "What data, access permissions and security controls are required?",
    "Undefined access can expose private data.",
    3,
    2,
)
field(
    "performance",
    5,
    "Performance",
    "Which performance threshold and test conditions should we meet?",
    "A speed claim needs a measurable target.",
    2,
    1,
)
field(
    "gateway",
    2,
    "Payment gateway",
    "Which provider and payment methods should checkout support?",
    "Provider choice affects integration and testing.",
    3,
    3,
    True,
    1,
)
field(
    "visual",
    1,
    "Visual direction",
    "Which references or brand rules define the visual style?",
    "Style preferences can cause repeated redesigns.",
)
field(
    "assets",
    4,
    "Source assets",
    "Who supplies approved copy, images, fonts and brand assets?",
    "Missing assets can stall design.",
)
field(
    "accessibility",
    5,
    "Accessibility",
    "Which accessibility standard or checks must the design pass?",
    "Accessibility affects review and handoff.",
    2,
    2,
)
field(
    "revisions",
    1,
    "Revision limits",
    "How many revisions and review rounds are included?",
    "Unlimited revisions can change the cost.",
)
field(
    "audience",
    0,
    "Target audience",
    "Who exactly is the target audience?",
    "The intended user changes design and messaging.",
    2,
    3,
)
field(
    "channels",
    1,
    "Channels",
    "Which channels and formats are in scope?",
    "Channel requirements affect cost and creative work.",
)
field(
    "conversion",
    2,
    "Conversion goal",
    "Which action counts as a conversion?",
    "A campaign needs an observable outcome.",
)
field(
    "attribution",
    5,
    "Attribution",
    "How will conversions be tracked and attributed?",
    "Attribution changes how success is measured.",
)
field(
    "period",
    1,
    "Reporting period",
    "Which dates and reporting frequency should the report cover?",
    "Mismatched periods distort comparison.",
    3,
    2,
)
field(
    "currency",
    2,
    "Reporting currency",
    "Which currency and exchange-rate convention should be used?",
    "Currency assumptions can distort totals.",
    3,
    2,
)
field(
    "controls",
    5,
    "Financial controls",
    "Which reconciliation and review checks must pass?",
    "Unreviewed results can lead to reporting errors.",
    3,
    2,
)
field(
    "data",
    4,
    "Data access",
    "Who can provide access to the required data sources?",
    "Unavailable records can block the report.",
    3,
    2,
    True,
    1,
)
field(
    "value",
    0,
    "Value proposition",
    "What customer problem and benefit should we focus on?",
    "A weak value definition can misdirect work.",
)
field(
    "metrics",
    5,
    "Success measures",
    "Which KPI, baseline and target will demonstrate success?",
    "An undefined target cannot be evaluated.",
    3,
    2,
)
field(
    "constraints",
    2,
    "Constraints",
    "What resource, regulatory or operational limits apply?",
    "Hidden constraints can invalidate the plan.",
)
field(
    "dependencies",
    2,
    "Dependencies",
    "What must be ready first, and who is responsible?",
    "External dependencies can block the schedule.",
    3,
    2,
    True,
    1,
)
field(
    "raci",
    4,
    "Decision roles",
    "Who is responsible, accountable, consulted and informed?",
    "Unclear authority delays approvals.",
)
field(
    "milestones",
    1,
    "Milestones",
    "What milestones and handoffs should be scheduled?",
    "Weak checkpoints hide delays.",
)
field(
    "escalation",
    4,
    "Escalation",
    "Who handles blockers, and how soon should they respond?",
    "Issues can remain unresolved.",
    1,
    2,
)
field(
    "stakeholders",
    4,
    "People to involve",
    "Who should we talk to and show the first version to?",
    "Missing a key person can lead to rework.",
)
field(
    "feasibility",
    2,
    "First working version",
    "What can we build with our current skills, time and tools?",
    "An oversized first version may be impossible to finish.",
)
DOMAINS = {
    "Technology": (
        "platform performance security",
        "Consider documenting deployment, API failure behavior, privacy and a rollback test.",
    ),
    "Design": (
        "visual assets revisions accessibility audience",
        "Review sample screens with real content, assistive technology and agreed brand assets.",
    ),
    "Marketing": (
        "audience channels conversion attribution",
        "Test the tracking path with a sample campaign before committing spend.",
    ),
    "Finance": (
        "period currency controls data",
        "Reconcile a sample period with the data owner. This is planning guidance only. Seek qualified financial and compliance review.",
    ),
    "Business": (
        "value metrics constraints",
        "Test assumptions with one customer segment and decide how to measure value.",
    ),
    "Management": (
        "dependencies raci milestones escalation",
        "Map the critical path, handoffs and escalation thresholds before fixing dates.",
    ),
    "Beginner": (
        "stakeholders feasibility",
        "Ask a real user to walk through the first version. Record what was confusing and choose one change to test.",
    ),
}
BASE = ["goal", "scope", "details", "features", "deadline", "budget", "owner", "accept"]
FEATURE_QUESTIONS = {
    "Technology": (
        "Which pages, screens or modules are in scope?",
        "Which actions and integrations must work at launch?",
    ),
    "Design": (
        "Which formats, sizes and variants should be delivered?",
        "How will the design be used and what states must it cover?",
    ),
    "Marketing": (
        "Which assets and how many posts or ads are required?",
        "What should the campaign do from first click to conversion?",
    ),
    "Finance": (
        "Which reports and breakdowns are required?",
        "Which calculations or filters must be available?",
    ),
    "Business": (
        "Which services or work packages are in scope?",
        "Which processes must the solution support?",
    ),
    "Management": (
        "Which workstreams are included in the plan?",
        "How should progress and blockers be tracked?",
    ),
    "Beginner": (
        "Which parts do we need to build first?",
        "What should someone be able to do with it?",
    ),
}
ROLE_PROMPTS = {
    "Freelance developer": "Include any required APIs.",
    "Freelance designer": "Include design handoff formats.",
    "Small software company": "Include any ongoing support.",
    "Digital marketing agency": "Include channel-specific outputs.",
    "Student team": "What can wait until later?",
    "Project manager": "Which other tasks depend on this?",
    "Client / small business owner": "What can be left for later?",
}
