import React, { useState, useEffect, useRef } from "react";
import { createRoot } from "react-dom/client";
import {
  ClarifyPage,
  ConversationPanel,
  DependencyAndSimulationPanel,
} from "./Round3Panels";
import {
  FilePlus2,
  FolderOpen,
  CircleHelp,
  ShieldCheck,
  Check,
  CheckCheck,
  Sparkles,
  ChevronDown,
  X,
  LayoutGrid,
  UserRound,
  MessageSquareText,
  ListChecks,
  MessagesSquare,
  FileText,
  Eye,
  EyeOff,
  Plus,
  Trash2,
  Save,
  Pencil,
  Copy,
  History,
  CheckCircle2,
  CircleAlert,
  CircleDashed,
  Lightbulb,
  ChartNoAxesColumn,
  LockKeyhole,
  Search,
  Undo2,
  Menu,
  Download,
  TriangleAlert,
  ScanText,
  LoaderCircle,
  WandSparkles,
  Quote,
  Settings2,
  ChevronRight,
  Info,
  Shield,
} from "lucide-react";
import {
  api,
  initial,
  examples,
  normalizeRole,
  redact,
  byKeys,
  output,
  titleFor,
  repository,
  type Item,
  type Draft,
  type Analysis,
  type Meta,
  type Config,
  type Change,
} from "./data";
import "./style.css";

const tabs = [
  "Analysis",
  "Project brief",
  "Checklist",
  "Questions",
  "Guidance",
];
const tabIcons = [ScanText, FileText, ListChecks, MessagesSquare, Lightbulb];
const states = ["Confirmed", "Unclear", "Missing"] as const;
const symbols = {
  Confirmed: CheckCircle2,
  Unclear: CircleAlert,
  Missing: CircleDashed,
};
const sampleConfig: Config = {
  domains: [
    "Technology",
    "Design",
    "Marketing",
    "Finance",
    "Business",
    "Management",
    "Beginner",
  ],
  roles: [
    "Freelance developer",
    "Freelance designer",
    "Small software company",
    "Digital marketing agency",
    "Student team",
    "Project manager",
    "Client / small business owner",
  ],
  ai: false,
  browser: false,
};
function Selector({
  name,
  value,
  values,
  set,
  icon: Icon,
}: {
  name: string;
  value: string;
  values: string[];
  set: (v: string) => void;
  icon: typeof UserRound;
}) {
  return (
    <label className="selector">
      {name}
      <span>
        <Icon />
        <select value={value} onChange={(e) => set(e.target.value)}>
          {values.map((v) => (
            <option key={v}>{v}</option>
          ))}
        </select>
        <ChevronDown />
      </span>
    </label>
  );
}
function Dialog({
  name,
  close,
  children,
}: {
  name: string;
  close: () => void;
  children: React.ReactNode;
}) {
  const ref = useRef<HTMLDialogElement>(null);
  useEffect(() => {
    const el = ref.current!;
    el.showModal();
    return () => el.close();
  }, []);
  return (
    <dialog
      ref={ref}
      onCancel={(e) => {
        e.preventDefault();
        close();
      }}
      onClick={(e) => {
        if (e.target === ref.current) close();
      }}
      aria-label={name}
    >
      <div className="modal">
        <div className="row between">
          <h2>{name}</h2>
          <button aria-label="Close" className="icon" onClick={close}>
            <X />
          </button>
        </div>
        {children}
      </div>
    </dialog>
  );
}
function Intro() {
  return (
    <aside className="intro">
      <div className="glow" />
      <img src="/brief.svg" width="400" height="232" alt="" />
      <div className="benefits">
        <h2>What you’ll get</h2>
        {[
          [
            FileText,
            "Structured project brief",
            "Confirmed requirements, unclear wording and missing details.",
          ],
          [
            ListChecks,
            "Deliverables checklist",
            "A trackable list of work the client actually requested.",
          ],
          [
            MessagesSquare,
            "Client questions",
            "Prioritized questions to resolve gaps before you start.",
          ],
        ].map(([Icon, title, body]: any) => (
          <div className="benefit" key={title}>
            <span>
              <Icon />
            </span>
            <div>
              <h3>{title}</h3>
              <p>{body}</p>
            </div>
          </div>
        ))}
      </div>
    </aside>
  );
}
function Source({ d, h }: { d: Draft; h?: Item }) {
  const letters = Array.from(d.text);
  const ev = h?.evidence.filter((e) => e.source === "request") || [];
  const spans = ev.map((e) => [e.start, e.end]).sort((a, b) => a[0] - b[0]);
  const nodes: React.ReactNode[] = [];
  let pos = 0;
  for (const [start, end] of spans) {
    if (end <= pos) continue;
    if (start > pos) nodes.push(letters.slice(pos, start).join(""));
    nodes.push(
      <mark key={end}>
        {letters.slice(Math.max(pos, start), end).join("")}
      </mark>,
    );
    pos = end;
  }
  nodes.push(letters.slice(pos).join(""));
  const ref = useRef<HTMLDivElement>(null);
  useEffect(() => {
    const p = ref.current;
    const m = p?.querySelector("mark");
    if (p) p.scrollTop = m ? m.offsetTop - 35 : 0;
  }, [h]);
  return (
    <div className="source">
      <div className="row between">
        <h3 className="row">
          <Quote />
          Original request
        </h3>
        <LockKeyhole aria-label="Read only" />
      </div>
      <div className="original" ref={ref}>
        {nodes}
      </div>
      {h && (
        <div className="evidence">
          {!h.evidence.length ? (
            <p>
              No matching words in the request. This question comes from the
              review template.
            </p>
          ) : (
            h.evidence.map((e, i) => (
              <div key={i}>
                <b>
                  {e.source === "request"
                    ? "Request · characters " + (e.start + 1) + "–" + e.end
                    : e.source}
                </b>
                <p>“{e.quote}”</p>
              </div>
            ))
          )}
        </div>
      )}
    </div>
  );
}
function App() {
  const [configured, Ready] = useState(false);
  const [cfg, setCfg] = useState<Config>(sampleConfig),
    [draft, D] = useState<Draft>(initial),
    [a, A] = useState<Analysis>(),
    [meta, M] = useState<Meta>(),
    [saved, S] = useState<Meta[]>([]);
  const [screen, page] = useState("new"),
    [tab, T] = useState(0),
    [modal, pop] = useState(""),
    [chosen, H] = useState(""),
    [value, V] = useState(""),
    [src, setSrc] = useState("Client message"),
    [busy, B] = useState(false),
    [notice, N] = useState(""),
    [error, E] = useState(""),
    [consent, C] = useState(false),
    [dirty, Dirty] = useState(false),
    [filter, F] = useState("All"),
    [query, Q] = useState(""),
    [revision, R] = useState(0),
    [pending, P] = useState<Meta>(),
    [menu, setMenu] = useState(false);
  const d = draft;
  const repo = repository(cfg.browser);
  const next = useRef<() => void>(() => {});
  const timer = useRef<number>(0);
  const toast = (s: string) => {
    N(s);
    window.clearTimeout(timer.current);
    timer.current = window.setTimeout(() => N(""), 3600);
  };
  const open = (s: string) => {
    E("");
    pop(s);
    setMenu(false);
  };
  const close = () => open("");
  const selected = a?.items.find((i) => i.key === chosen);
  function edit(part: Partial<Draft>) {
    D({ ...d, ...part });
    Dirty(true);
  }
  async function run(fn: () => Promise<void>) {
    if (busy) return;
    B(true);
    E("");
    try {
      await fn();
    } catch (e) {
      E(e instanceof Error ? e.message : "Please try again.");
    } finally {
      B(false);
    }
  }
  useEffect(() => {
    api<Config>("config")
      .then(async (c) => {
        setCfg(c);
        Ready(true);
        try {
          S(await repository(c.browser).list());
        } catch {
          toast("Saved briefs are unavailable. You can still review and copy.");
        }
      })
      .catch(() =>
        E("Unable to reach the analysis service. Reload to reconnect."),
      );
  }, []);
  useEffect(() => {
    function unload(e: BeforeUnloadEvent) {
      if (dirty) {
        e.preventDefault();
        e.returnValue = true;
      }
    }
    window.addEventListener("beforeunload", unload);
    return () => window.removeEventListener("beforeunload", unload);
  }, [dirty]);
  function go(n: number) {
    T(n);
    F("All");
    close();
    window.scrollTo(0, 0);
  }
  function navigate(s: string) {
    setMenu(false);
    if (s === screen) return;
    next.current = () => {
      page(s);
      close();
      D(initial);
      A(undefined);
      H("");
      M(undefined);
      Dirty(false);
      Q("");
      C(false);
      go(0);
      if (s === "saved") run(async () => S(await repo.list()));
    };
    if (dirty) {
      open("Leave this draft?");
      return;
    }
    next.current();
  }
  async function compute(data: Draft, ai = false) {
    const compatible = { ...data, role: normalizeRole(data.role) };
    const r = await api<{
      result: Analysis;
      candidates: unknown[];
      message: string;
    }>("analyze", { draft: compatible, consent: ai });
    const updated = {
      ...compatible,
      candidates: r.candidates,
      approved: r.result.approved,
      checked: compatible.checked.filter((k) =>
        r.result.checklist.includes(k),
      ),
    };
    D(updated);
    A(r.result);
    page("review");
    close();
    if (r.message) toast(r.message);
    return r.result;
  }
  function start(data = d) {
    if (!data.text.trim()) {
      E("Paste a client request or choose an example first.");
      return;
    }
    run(async () => {
      await compute(data, consent);
      Dirty(true);
      go(0);
      M(undefined);
      C(false);
    });
  }
  function change(
    h: Pick<Item, "key">,
    kind: Change["kind"],
    text = "",
    source = "Reviewer",
  ) {
    run(async () => {
      const changes = [...d.changes, { kind, text, key: h.key, source }];
      const b = await compute({
        ...d,
        changes,
        approved: false,
        checked: d.checked.filter((k) => kind === "question" || k !== h.key),
      });
      Dirty(true);
      const changed = b.items.find((i) => i.key === h.key);
      if (
        (kind === "client" || kind === "verify") &&
        changed?.status !== "Confirmed"
      ) {
        toast(changed?.reason || "Still unresolved.");
      } else
        toast(
          kind === "client"
            ? "Answer recorded · Readiness " + b.score + "%"
            : kind === "edit"
              ? "Saved as a user edit. Verify it before approval."
              : "Review updated",
        );
    });
  }
  function field(h: Item, mode: string) {
    H(h.key);
    V(
      mode === "Record client answer"
        ? ""
        : mode === "Edit question"
          ? h.ask
          : h.value,
    );
    setSrc("Client message");
    open(mode);
  }
  function save(copy = false) {
    if (!a) return;
    run(async () => {
      const data = { ...d, title: value.trim() || titleFor(d, a) };
      const info = await repo.save(data, a, copy ? undefined : meta);
      M(info);
      D(data);
      Dirty(false);
      close();
      toast("Saved version " + info.version);
      S(await repo.list());
    });
  }
  function load(m: Meta, v = m.version) {
    run(async () => {
      const r = await repo.read(m, v);
      await compute(r.draft);
      M(v === r.meta.version ? r.meta : undefined);
      Dirty(v !== r.meta.version);
      go(0);
      if (v !== r.meta.version)
        toast("Opened version " + v + " as a new draft.");
    });
  }
  function copyText(text: string, what: string) {
    navigator.clipboard
      ?.writeText(text)
      .then(() => toast(what + " copied"))
      .catch(() => manual());
    if (!navigator.clipboard) manual();
    function manual() {
      V(text);
      open("Copy text");
    }
  }
  function exportText() {
    if (!a) return;
    const url = URL.createObjectURL(
      new Blob([output(d, a, tabs[tab])], { type: "text/plain;charset=utf-8" }),
    );
    const link = document.createElement("a");
    link.href = url;
    link.download = "BriefReady-" + tabs[tab] + ".txt";
    link.click();
    setTimeout(() => URL.revokeObjectURL(url), 500);
  }
  const addDeliverable = (
    <button
      className="soft mt-5"
      onClick={() => {
        V("");
        open("Add deliverable");
      }}
    >
      <Plus />
      Add deliverable
    </button>
  );
  const help = (
    <>
      <p>
        Turn one client message into an editable project brief. No account is
        needed.
      </p>
      <ol className="steps">
        <li>
          <strong>Paste the request.</strong> Choose your role and project
          domain independently. Preview and redact personal data before
          analysis.
        </li>
        <li>
          <strong>Inspect the evidence.</strong> Select any finding to see its
          source, risk and reason. Ambiguities and missing decisions remain
          open.
        </li>
        <li>
          <strong>Clarify the scope.</strong> Copy the questions, ask your
          client, then record their actual answers. You can also edit the brief
          and verify your own changes separately.
        </li>
        <li>
          <strong>Prepare the handoff.</strong> Copy the brief or checklist
          anytime. Approve after resolving every item to unlock suggestions for
          your role.
        </li>
      </ol>
      <button className="soft" onClick={() => open("Privacy & storage")}>
        <ShieldCheck />
        Privacy & storage
      </button>
    </>
  );
  const privacy = (
    <>
      <p>
        Analysis sends the text to the BriefReady API over the current
        connection. The app processes unsaved drafts in memory. It never
        contacts the client.
      </p>
      <p>
        {cfg.ai
          ? "OpenAI is optional. If you opt in, the previewed text and domain go to OpenAI for analysis and may be subject to provider logging."
          : "This instance uses rules only. No text goes to an external AI service."}{" "}
        Automatic redaction can miss information. Remove confidential details
        yourself before analyzing.
      </p>
      <p>
        {cfg.browser
          ? "This demo saves versions only in this browser’s IndexedDB. Clearing site data removes them."
          : "Saving stores the request, answers and versions in a database tied to this browser’s anonymous token. Clearing site data removes your access."}{" "}
        Anyone with access to this browser profile can see saved briefs. Delete
        a brief to remove all its versions. Briefs expire 30 days after the last
        save and are cleared on the next storage cleanup.
      </p>
      <p>
        Readiness is a review aid. It does not imply legal acceptance or client
        approval.
      </p>
    </>
  );
  const selectors = (
    role: string,
    domain: string,
    set: (p: Partial<Draft>) => void,
  ) => (
    <div className="grid gap-4 sm:grid-cols-2">
      <Selector
        icon={UserRound}
        name="Your role"
        values={cfg.roles}
        value={role}
        set={(role) => set({ role })}
      />
      <Selector
        icon={LayoutGrid}
        name="Project domain"
        values={cfg.domains}
        value={domain}
        set={(domain) => set({ domain })}
      />
    </div>
  );
  const [context, setContext] = useState(initial);
  const saveDialog = () => {
    if (a) {
      V(titleFor(d, a));
      open("Save brief");
    }
  };
  const row = (h: Item, mode = "analysis") => {
    const Icon = symbols[h.status];
    return (
      <div className={"finding " + h.status} key={h.key}>
        <button
          className="view"
          onClick={() => field(h, "Requirement details")}
        >
          <Icon />
          <span>
            <span className="row wrap">
              <strong>{h.value || h.label}</strong>
              {h.conflict && <span className="tag red">Conflict</span>}
              {h.negative && <span className="tag">Exclusion</span>}
              {mode !== "analysis" && (
                <span className={"tag " + h.status}>
                  {h.status === "Confirmed" ? "Confirmed" : "To be confirmed"}
                </span>
              )}
            </span>
            <small>
              {h.value ? h.label + " · " : ""}
              {h.origin}
              {h.blocker ? " · Blocker" : ""}
            </small>
            {mode === "analysis" && h.status !== "Confirmed" && (
              <span className="hint">{h.reason}</span>
            )}
          </span>
        </button>
        <button
          className="icon"
          title={"Edit " + h.label}
          aria-label={"Edit " + h.label}
          onClick={() => field(h, "Edit requirement")}
        >
          <Pencil />
        </button>
      </div>
    );
  };
  const alert = error && (
    <div role="alert" className="error">
      <TriangleAlert />
      {error}
      <button className="icon" onClick={() => E("")} aria-label="Dismiss">
        <X />
      </button>
    </div>
  );
  const section = (
    name: string,
    desc: string,
    children: React.ReactNode,
    copyMode?: string,
    disabled = false,
  ) => (
    <section className="card section">
      <div className="row between wrap">
        <h2>{name}</h2>
        {copyMode && a && (
          <div className="row">
            <button
              className="icon"
              aria-label="Download text"
              title="Download text"
              onClick={exportText}
              disabled={disabled}
            >
              <Download />
            </button>
            <button
              disabled={disabled}
              className="primary small"
              onClick={() =>
                copyText(
                  output(d, a, copyMode),
                  copyMode === "Project brief" ? "Brief" : copyMode,
                )
              }
            >
              <Copy />
              Copy{" "}
              {copyMode === "Project brief" ? "brief" : copyMode.toLowerCase()}
            </button>
          </div>
        )}
      </div>
      <p className="muted">{desc}</p>
      {children}
    </section>
  );
  return (
    <>
      <header>
        <div className="shell bar">
          <button className="logo" onClick={() => navigate("new")}>
            <img src="/mark.svg" alt="" />
            Brief<span>Ready</span>
          </button>
          <nav className={menu ? "open" : ""}>
            <button
              className={screen !== "saved" ? "active" : ""}
              onClick={() => navigate("new")}
            >
              <FilePlus2 />
              New brief
            </button>
            <button
              className={screen === "saved" ? "active" : ""}
              onClick={() => navigate("saved")}
            >
              <FolderOpen />
              Saved briefs
              {saved.length > 0 && (
                <span className="count">{saved.length}</span>
              )}
            </button>
          </nav>
          <button
            aria-label="How it works"
            className="help"
            onClick={() => open("How it works")}
          >
            <CircleHelp />
            <span>How it works</span>
          </button>
          <button
            className="hamb"
            aria-label="Menu"
            onClick={() => setMenu(!menu)}
          >
            <Menu />
          </button>
        </div>
      </header>
      <main className="shell">
        {!modal && alert}
        {screen === "new" && (
          <>
            <div className="welcome">
              <h1>Create a project brief</h1>
              <p>
                Turn a client’s request into a clear scope, deliverables and
                questions.
              </p>
            </div>
            <div className="layout">
              <section className="card intake">
                <div className="row between titlebar">
                  <h2>
                    <MessageSquareText />
                    Client request
                  </h2>
                  <button
                    className="example"
                    onClick={() => open("Try an example")}
                  >
                    <WandSparkles />
                    Try an example
                    <ChevronDown />
                  </button>
                </div>
                <div className="inputwrap">
                  <textarea
                    id="client"
                    aria-label="Client request"
                    value={d.text}
                    maxLength={6000}
                    placeholder={
                      "Paste your client’s message, email or project notes here…\n\nFor example, “I need a modern website for my clothing store with online payments. Can we get it done ASAP?”"
                    }
                    onChange={(e) => {
                      edit({ text: e.target.value });
                      E("");
                    }}
                  />
                  <div className="row between">
                    <button
                      onClick={() => {
                        V(redact(d.text));
                        open("Preview & redact");
                      }}
                      className="text"
                      disabled={!d.text.trim()}
                    >
                      <EyeOff />
                      Preview & redact
                    </button>
                    <small>
                      {d.text.length.toLocaleString("en-US")} / 6,000
                    </small>
                  </div>
                </div>
                {selectors(d.role, d.domain, edit)}
                {cfg.ai && (
                  <label className="check">
                    <input
                      type="checkbox"
                      checked={consent}
                      onChange={(e) => C(e.target.checked)}
                    />
                    Also send this request and domain to OpenAI for assisted
                    extraction. Provider retention may apply.
                  </label>
                )}
                <div className="bottomrow">
                  <button
                    onClick={() => open("Privacy & storage")}
                    className="privacy"
                  >
                    <ShieldCheck />
                    Only saved when you choose
                  </button>
                  <button
                    className="primary big"
                    disabled={busy || !configured}
                    onClick={() => start()}
                  >
                    {busy ? <LoaderCircle className="spin" /> : <Sparkles />}
                    {busy ? "Analyzing…" : "Analyze request"}
                  </button>
                </div>
              </section>
              <Intro />
            </div>
          </>
        )}
        {screen === "saved" && (
          <>
            <div className="welcome row between wrap">
              <div>
                <h1>Saved briefs</h1>
                <p>
                  {cfg.browser
                    ? "Stored in this browser"
                    : "Private to this session"}{" "}
                  for 30 days after the last save.
                </p>
              </div>
              <button className="primary" onClick={() => navigate("new")}>
                <Plus />
                New brief
              </button>
            </div>
            {saved.length > 0 && (
              <label className="search row">
                <Search />
                <input
                  aria-label="Search saved briefs"
                  placeholder="Search by title or domain"
                  value={query}
                  onChange={(e) => Q(e.target.value)}
                />
              </label>
            )}
            {saved
              .filter((m) =>
                (m.title + m.domain)
                  .toLowerCase()
                  .includes(query.toLowerCase()),
              )
              .map((m) => (
                <div className="card saved" key={m.id}>
                  <FileText />
                  <button className="grow left" onClick={() => load(m)}>
                    <h3>{m.title}</h3>
                    <small>
                      {m.domain} · {m.score}% ready ·{" "}
                      {m.approved ? "Reviewed" : "Draft"} ·{" "}
                      {new Date(m.updated * 1000).toLocaleDateString()}
                    </small>
                  </button>
                  <button
                    className="soft"
                    onClick={() => {
                      P(m);
                      R(m.version);
                      open("Version history");
                    }}
                  >
                    <History />v{m.version}
                  </button>
                  <button
                    aria-label={"Delete " + m.title}
                    className="icon"
                    onClick={() => {
                      P(m);
                      open("Delete brief?");
                    }}
                  >
                    <Trash2 />
                  </button>
                </div>
              ))}
            {!saved.length && (
              <section className="card empty">
                <FolderOpen />
                <h2>Your saved briefs will appear here</h2>
                <p>
                  Analyze a request, then choose Save brief to keep a version.
                </p>
              </section>
            )}
            {!!saved.length &&
              !saved.some((m) =>
                (m.title + m.domain)
                  .toLowerCase()
                  .includes(query.toLowerCase()),
              ) && <p>No matching briefs.</p>}
          </>
        )}
        {screen === "review" && a && (
          <>
            <div className="headReview row between wrap">
              <div className="min-w-0">
                <div className="row wrap">
                  <span className="tag">
                    {a.approved ? "Reviewed" : "Draft"}
                    {meta ? " · v" + meta.version : ""}
                    {dirty && meta ? " · unsaved" : ""}
                  </span>
                  <button
                    title="Change role or domain"
                    className="context"
                    onClick={() => {
                      setContext(d);
                      open("Review context");
                    }}
                  >
                    <Settings2 />
                    {d.role} · {d.domain}
                  </button>
                </div>
                <h1>
                  {titleFor(d, a)}{" "}
                  <button
                    className="icon"
                    aria-label="Rename brief"
                    onClick={() => {
                      V(titleFor(d, a));
                      open("Rename brief");
                    }}
                  >
                    <Pencil />
                  </button>
                </h1>
              </div>
              <div className="row wrap">
                <button className="soft" onClick={saveDialog}>
                  <Save />
                  {meta ? "Save version" : "Save brief"}
                </button>
                {tab !== 1 && (
                  <button className="primary" onClick={() => go(1)}>
                    <FileText />
                    View brief
                  </button>
                )}
              </div>
            </div>
            <div className="tabs">
              {tabs.map((t, n) => {
                const Icon = tabIcons[n];
                return (
                  <button
                    key={t}
                    onClick={() => go(n)}
                    className={tab === n ? "active" : ""}
                  >
                    <Icon />
                    {t}
                    {[2, 3].includes(n) && (
                      <span className="count">
                        {n === 2 ? a.checklist.length : a.questions.length}
                      </span>
                    )}
                    {n === 4 && !a.approved && <LockKeyhole />}
                  </button>
                );
              })}
            </div>
            <div className="reviewLayout">
              <div className="workspace">
                {tab === 0 &&
                  section(
                    "Requirement analysis",
                    "Select a finding to inspect its wording and evidence.",
                    <>
                      <div className="filters">
                        {["All", ...states].map((s) => (
                          <button
                            className={s === filter ? "sel" : ""}
                            onClick={() => F(s)}
                            key={s}
                          >
                            {s}{" "}
                            {
                              a.items.filter(
                                (h) => s === "All" || h.status === s,
                              ).length
                            }
                          </button>
                        ))}
                      </div>
                      {states
                        .filter((s) => filter === "All" || filter === s)
                        .map((s) => {
                          const items = a.items.filter((h) => h.status === s);
                          return (
                            <div key={s} className="group">
                              <h3>
                                {s === "Missing" ? "Missing decisions" : s}
                                <span className="count">{items.length}</span>
                              </h3>
                              {items.map((h) => row(h))}
                              {!items.length && (
                                <p>No {s.toLowerCase()} items.</p>
                              )}
                            </div>
                          );
                        })}
                    </>,
                  )}
                {tab === 1 &&
                  section(
                    "Project brief",
                    "Edit individual fields. User wording stays separate until verified.",
                    <>
                      {a.groups.map((g) => (
                        <div key={g.name} className="group">
                          <h3>{g.name}</h3>
                          {a.items
                            .filter((h) => h.category === g.name)
                            .map((h) => row(h, "brief"))}
                        </div>
                      ))}
                      {addDeliverable}
                      <label className="field">
                        Reviewer notes · unverified
                        <textarea
                          maxLength={3000}
                          value={d.notes}
                          placeholder="Add context for the handoff…"
                          onChange={(e) => edit({ notes: e.target.value })}
                        />
                      </label>
                      <button
                        className="soft"
                        onClick={() => {
                          V(output(d, a, "Project brief"));
                          open("Copy text");
                        }}
                      >
                        <Eye />
                        Preview full text
                      </button>
                    </>,
                    "Project brief",
                  )}
                {tab === 2 &&
                  section(
                    "Deliverables checklist",
                    "Only confirmed work is included. Completion is tracked separately from readiness.",
                    <>
                      <div className="progress">
                        <span
                          style={{
                            width:
                              (100 * d.checked.length) /
                                (a.checklist.length || 1) +
                              "%",
                          }}
                        />
                      </div>
                      <p>
                        {d.checked.length} of {a.checklist.length} complete
                      </p>
                      {byKeys(a, a.checklist).map((h) => (
                        <div className="finding" key={h.key}>
                          <label className="check grow">
                            <input
                              type="checkbox"
                              checked={d.checked.includes(h.key)}
                              onChange={(e) =>
                                edit({
                                  checked: e.target.checked
                                    ? [...d.checked, h.key]
                                    : d.checked.filter((k) => k !== h.key),
                                })
                              }
                            />
                            <span>{h.value}</span>
                          </label>
                          <button
                            aria-label="Inspect evidence"
                            className="icon"
                            onClick={() => field(h, "Requirement details")}
                          >
                            <Quote />
                          </button>
                          <button
                            aria-label={"Edit " + h.label}
                            className="icon"
                            onClick={() => field(h, "Edit requirement")}
                          >
                            <Pencil />
                          </button>
                        </div>
                      ))}
                      {!a.checklist.length && (
                        <p>
                          Confirm at least one deliverable to start this
                          checklist.
                        </p>
                      )}
                      <div className="row wrap">
                        {addDeliverable}
                        <button className="soft mt-5" onClick={() => go(3)}>
                          <MessagesSquare />
                          Resolve open questions
                        </button>
                      </div>
                    </>,
                    "Checklist",
                    !a.checklist.length,
                  )}
                {tab === 3 &&
                  section(
                    "Client questions",
                    "Ask the client directly, then record their answers here. Blockers come first.",
                    <>
                      {byKeys(a, a.questions).map((h, n) => (
                        <div className="question" key={h.key}>
                          <div className="row between">
                            <div className="row wrap">
                              <span
                                className={
                                  "tag " +
                                  (h.blocker
                                    ? "red"
                                    : h.severity === "High"
                                      ? "Unclear"
                                      : "")
                                }
                              >
                                {h.blocker ? "Blocker" : h.severity + " risk"}
                              </span>
                              <small>{h.label}</small>
                            </div>
                            <button
                              className="icon"
                              aria-label="Edit question"
                              onClick={() => field(h, "Edit question")}
                            >
                              <Pencil />
                            </button>
                          </div>
                          <h3>
                            {n + 1}. {h.ask}
                          </h3>
                          <p>{h.conflict ? h.reason : h.consequence}</p>
                          <div className="row wrap">
                            <button
                              className="soft"
                              onClick={() => field(h, "Record client answer")}
                            >
                              <MessageSquareText />
                              Record answer
                            </button>
                            <button
                              className="text"
                              onClick={() => field(h, "Requirement details")}
                            >
                              Why this matters
                            </button>
                            <button
                              className="icon ml-auto"
                              aria-label="Copy question"
                              onClick={() => copyText(h.ask, "Question")}
                            >
                              <Copy />
                            </button>
                          </div>
                        </div>
                      ))}
                      {!a.questions.length && (
                        <div className="empty">
                          <CheckCircle2 />
                          <h3>All questions resolved</h3>
                          <button className="primary" onClick={() => go(4)}>
                            Review guidance
                          </button>
                        </div>
                      )}
                    </>,
                    "Questions",
                    !a.questions.length,
                  )}
                {tab === 4 &&
                  section(
                    "Role guidance",
                    "Recommendations for " +
                      d.role.toLowerCase() +
                      " · " +
                      d.domain +
                      ".",
                    a.approved ? (
                      <>
                        <div className="callout">
                          Planning suggestions only. These do not change your
                          client’s scope or agreed targets.
                        </div>
                        {a.advice.map(([t, p]) => (
                          <div className="question" key={t}>
                            <h3>{t}</h3>
                            <p>{p}</p>
                          </div>
                        ))}
                        <button
                          className="soft"
                          onClick={() =>
                            run(async () => {
                              await compute({ ...d, approved: false });
                              Dirty(true);
                            })
                          }
                        >
                          Reopen review
                        </button>
                      </>
                    ) : (
                      <div className="empty">
                        <LockKeyhole />
                        <h2>
                          {a.ready
                            ? "Ready for your review"
                            : "Guidance is locked"}
                        </h2>
                        <p>
                          {a.ready
                            ? "Check the full brief and approve it to see tailored suggestions."
                            : "Confirm a deliverable and resolve all " +
                              a.questions.length +
                              " open decisions before approving the brief."}
                        </p>
                        <button
                          className="primary"
                          onClick={() =>
                            a.ready
                              ? open("Approve brief?")
                              : go(a.questions.length ? 3 : 0)
                          }
                        >
                          {a.ready ? "Review and approve" : "Resolve decisions"}
                        </button>
                      </div>
                    ),
                  )}
              </div>
              <aside className="right">
                <section className="card side">
                  <Source d={d} />
                  <button
                    className="text mt-3"
                    onClick={() => open("Original request")}
                  >
                    <Eye />
                    View full request
                  </button>
                </section>
                <section className="card side">
                  <h3 className="row">
                    <ChartNoAxesColumn />
                    Project readiness
                  </h3>
                  <div className="row meter">
                    <span
                      className="ring"
                      style={{
                        background:
                          "conic-gradient(#089c91 " + a.score + "%,#e7eef2 0)",
                      }}
                    >
                      <b>{a.score}%</b>
                    </span>
                    <div>
                      <strong>{a.band}</strong>
                      <p>
                        {a.blockers} blockers · {a.questions.length} open
                      </p>
                    </div>
                  </div>
                  {a.groups.map((g) => (
                    <div className="stat" key={g.name}>
                      <span>{g.name}</span>
                      <div className="progress">
                        <span
                          style={{ width: (100 * g.done) / g.total + "%" }}
                        />
                      </div>
                      <span>
                        {g.done}/{g.total}
                      </span>
                    </div>
                  ))}
                  <button
                    className="text mt-4"
                    onClick={() => open("Readiness & risk")}
                  >
                    <Info />
                    How scoring works
                  </button>
                </section>
                <section className="card side">
                  <h3 className="row">
                    <Shield />
                    Scope risks
                  </h3>
                  <p className="muted">
                    {a.items.filter((h) => h.conflict).length} conflicts ·{" "}
                    {
                      a.items.filter(
                        (h) =>
                          h.status !== "Confirmed" && h.severity === "High",
                      ).length
                    }{" "}
                    high risks
                  </p>
                  {byKeys(a, a.questions.slice(0, 3)).map((h) => (
                    <button
                      className="risk"
                      key={h.key}
                      onClick={() => field(h, "Requirement details")}
                    >
                      {h.label} <ChevronRight />
                    </button>
                  ))}
                  <button
                    className="text mt-3"
                    onClick={() => go(a.questions.length ? 3 : 4)}
                  >
                    {a.questions.length
                      ? "View all questions"
                      : "Review guidance"}
                  </button>
                </section>
                <button className="text" onClick={() => open("Change history")}>
                  <History />
                  Change history ({d.changes.length})
                </button>
              </aside>
            </div>
          </>
        )}
      </main>
      <footer className="shell">
        <span>BriefReady</span>
        <button onClick={() => open("Privacy & storage")}>
          Privacy & storage
        </button>
      </footer>
      {notice && (
        <div role="status" className="toast">
          {notice}
        </div>
      )}
      {modal && (
        <Dialog name={modal} close={close} key={modal}>
          {alert}
          {modal === "How it works" && help}
          {modal === "Privacy & storage" && privacy}
          {modal === "Try an example" && (
            <>
              <p>
                Choose a sample to replace the current input. Your role stays
                the same.
              </p>
              <div className="choices">
                {examples.map(([title, domain, text]) => (
                  <button
                    key={title}
                    onClick={() => {
                      edit({ text, domain });
                      close();
                    }}
                  >
                    <span>
                      <strong>{title}</strong>
                      <small>{domain}</small>
                    </span>
                    <ChevronRight />
                  </button>
                ))}
              </div>
            </>
          )}
          {modal === "Preview & redact" && (
            <>
              <p>
                Review the suggested redactions. Remove names and other
                sensitive information manually. This text becomes the original
                request for this review.
              </p>
              <textarea
                rows={8}
                maxLength={6000}
                aria-label="Redacted preview"
                value={value}
                onChange={(e) => V(e.target.value)}
              />
              <div className="actions">
                <button className="soft" onClick={close}>
                  Cancel
                </button>
                <button
                  className="primary"
                  disabled={!value.trim()}
                  onClick={() => {
                    edit({ text: value });
                    close();
                  }}
                >
                  Apply redactions
                </button>
              </div>
            </>
          )}
          {modal === "Leave this draft?" && (
            <>
              <p>
                Unsaved work will be lost.{" "}
                {a && "Save a version to keep your changes."}
              </p>
              <div className="actions">
                <button className="soft" onClick={close}>
                  Stay
                </button>
                <button className="danger" onClick={next.current}>
                  Discard changes
                </button>
                {a && (
                  <button className="primary" onClick={saveDialog}>
                    Save brief
                  </button>
                )}
              </div>
            </>
          )}
          {modal === "Add deliverable" && (
            <>
              <p>
                Add an item you did not see in the extraction. It will appear
                under Unclear until verified. An edit never changes the original
                request.
              </p>
              <label className="field">
                Deliverable
                <textarea
                  rows={3}
                  maxLength={500}
                  autoFocus
                  value={value}
                  onChange={(e) => V(e.target.value)}
                />
              </label>
              <div className="actions">
                <button className="soft" onClick={close}>
                  Cancel
                </button>
                <button
                  className="primary"
                  disabled={busy || !value.trim()}
                  onClick={() => {
                    go(1);
                    change(
                      { key: "manual_" + (d.changes.length + 1) },
                      "edit",
                      value.trim(),
                    );
                  }}
                >
                  Add to brief
                </button>
              </div>
            </>
          )}
          {modal === "Original request" && <Source d={d} />}
          {modal === "Copy text" && (
            <>
              <textarea
                aria-label="Full text"
                rows={14}
                readOnly
                value={value}
                onFocus={(e) => e.target.select()}
              />
              <p>
                Select the text and use your device’s Copy command if clipboard
                access is blocked.
              </p>
              <button
                className="primary"
                onClick={() => {
                  copyText(value, "Text");
                }}
              >
                Copy text
              </button>
            </>
          )}
          {modal === "Review context" && (
            <>
              {selectors(context.role, context.domain, (p) =>
                setContext({ ...context, ...p }),
              )}
              <p>
                Changing the template recalculates gaps and clears approval.
                Answers to inapplicable questions stay in history.
              </p>
              <button
                className="primary"
                onClick={() =>
                  run(async () => {
                    await compute({ ...context, approved: false });
                    Dirty(true);
                    go(0);
                  })
                }
              >
                Update analysis
              </button>
            </>
          )}
          {["Save brief", "Rename brief"].includes(modal) && a && (
            <form
              onSubmit={(e) => {
                e.preventDefault();
                if (modal === "Save brief") save();
                else {
                  edit({ title: value.trim() });
                  close();
                }
              }}
            >
              <label className="field">
                Brief name
                <input
                  value={value}
                  maxLength={100}
                  onChange={(e) => V(e.target.value)}
                  required
                />
              </label>
              {modal === "Save brief" && (
                <p>
                  Save the request, edits, answers and checklist{" "}
                  {cfg.browser
                    ? "in this browser"
                    : "in the database for this browser session"}{" "}
                  for 30 days after your last save.
                </p>
              )}
              <div className="actions">
                <button type="button" className="soft" onClick={close}>
                  Cancel
                </button>
                <button className="primary" disabled={busy || !value.trim()}>
                  <Check />
                  {modal === "Save brief"
                    ? "Save version " + ((meta?.version || 0) + 1)
                    : "Rename"}
                </button>
              </div>
            </form>
          )}
          {modal === "Version history" && pending && (
            <>
              <p>
                {pending.title} · Older versions open as independent drafts.
              </p>
              <label className="field">
                Saved version
                <select value={revision} onChange={(e) => R(+e.target.value)}>
                  {Array.from(
                    { length: pending.version },
                    (_, i) => pending.version - i,
                  ).map((v) => (
                    <option key={v} value={v}>
                      Version {v}
                      {v === pending.version ? " (latest)" : ""}
                    </option>
                  ))}
                </select>
              </label>
              <button
                className="primary"
                onClick={() => load(pending, revision)}
              >
                Open version
              </button>
            </>
          )}
          {modal === "Delete brief?" && pending && (
            <>
              <p>
                Delete “{pending.title}” and all {pending.version} saved
                versions? This cannot be undone.
              </p>
              <div className="actions">
                <button className="soft" onClick={close}>
                  Cancel
                </button>
                <button
                  className="danger"
                  onClick={() =>
                    run(async () => {
                      await repo.remove(pending);
                      S(await repo.list());
                      close();
                      toast("Brief deleted");
                    })
                  }
                >
                  Delete all versions
                </button>
              </div>
            </>
          )}
          {modal === "Change history" && (
            <>
              {!d.changes.length && (
                <p>Edits and recorded answers will appear here.</p>
              )}
              {d.changes.map((c, i) => (
                <div key={i} className="question">
                  <b>
                    {i + 1}.{" "}
                    {a?.items.find((h) => h.key === c.key)?.label || c.key} ·{" "}
                    {c.kind}
                  </b>
                  <p>{c.text || "Status changed"}</p>
                  <small>{c.source}</small>
                </div>
              ))}
            </>
          )}
          {modal === "Approve brief?" && a && (
            <>
              <p>
                Check that every stated requirement and recorded answer matches
                the agreed scope. Your review is separate from client sign-off.
              </p>
              <textarea
                readOnly
                rows={10}
                aria-label="Review draft"
                value={output(d, a, "Project brief")}
              />
              <button
                className="primary"
                disabled={busy}
                onClick={() =>
                  run(async () => {
                    await compute({ ...d, approved: true });
                    Dirty(true);
                    toast("Review approved");
                  })
                }
              >
                <CheckCheck />
                Approve reviewed brief
              </button>
            </>
          )}
          {modal === "Readiness & risk" && a && (
            <>
              <p>
                Each category contributes its weight multiplied by its fraction
                of confirmed decisions. The total is normalized to 100 across
                applicable categories.
              </p>
              {a.groups.map((g) => (
                <div
                  className="row between border-b border-slate-200 py-2"
                  key={g.name}
                >
                  <strong>{g.name}</strong>
                  <span>
                    {g.weight} × {g.done}/{g.total} ={" "}
                    {((g.weight * g.done) / g.total).toFixed(1)}
                  </span>
                </div>
              ))}
              <p>
                Below 50 means significant gaps. From 50 to 79, clarify scope.
                At 80 or above, the scope is well defined. Even 100% does not
                indicate client approval.
              </p>
              <p>
                Risk = impact × likelihood, each rated 1–3. Scores 1–2 are low,
                3–4 medium and 6–9 high. Critical blockers prevent approval even when
                the completeness score is high. Dependencies break ties. These are
                planning heuristics.
              </p>
            </>
          )}
          {modal === "Requirement details" && selected && (
            <>
              <div className="row wrap">
                <span className={"tag " + selected.status}>
                  {selected.status}
                </span>
                <strong>{selected.label}</strong>
              </div>
              <h3>{selected.value || selected.ask}</h3>
              <Source d={d} h={selected} />
              <p>{selected.reason}</p>
              {selected.status !== "Confirmed" && (
                <div className="callout">
                  <strong>
                    {selected.blocker ? "Blocker · " : ""}
                    {selected.severity} risk · {selected.impact} impact ×{" "}
                    {selected.likelihood} likelihood = {selected.risk}
                  </strong>
                  <p>{selected.consequence}</p>
                  <b>{selected.ask}</b>
                </div>
              )}
              <div className="actions">
                {d.changes.some((c) => c.key === selected.key) && (
                  <button
                    className="text"
                    onClick={() => change(selected, "reset")}
                  >
                    <Undo2 />
                    {selected.key.startsWith("manual_") ? "Remove" : "Reset"}
                  </button>
                )}
                <button
                  className="soft"
                  onClick={() => field(selected, "Edit requirement")}
                >
                  <Pencil />
                  Edit
                </button>
                {selected.status === "Confirmed" && (
                  <button
                    className="soft"
                    onClick={() => change(selected, "flag")}
                  >
                    Flag as unclear
                  </button>
                )}
                {selected.origin === "User edit" && !selected.conflict && (
                  <button
                    className="soft"
                    onClick={() =>
                      change(selected, "verify", selected.value, "Reviewer")
                    }
                  >
                    Verify my edit
                  </button>
                )}
                <button
                  className="primary"
                  onClick={() => field(selected, "Record client answer")}
                >
                  Record answer
                </button>
              </div>
            </>
          )}
          {selected &&
            [
              "Record client answer",
              "Edit requirement",
              "Edit question",
            ].includes(modal) && (
              <form
                onSubmit={(e) => {
                  e.preventDefault();
                  change(
                    selected,
                    modal === "Record client answer"
                      ? "client"
                      : modal === "Edit question"
                        ? "question"
                        : "edit",
                    value.trim(),
                    modal === "Record client answer" ? src : "Reviewer",
                  );
                }}
              >
                <h3>{selected.label}</h3>
                <p>
                  {modal === "Edit requirement"
                    ? "Your correction stays labeled as a user edit. Open its details to verify it, or record an actual client answer."
                    : selected.ask}
                </p>
                <label className="field">
                  {modal === "Record client answer"
                    ? "Actual client answer"
                    : modal === "Edit requirement"
                      ? "Revised wording"
                      : "Question"}
                  <textarea
                    rows={4}
                    autoFocus
                    maxLength={1200}
                    required
                    value={value}
                    onChange={(e) => V(e.target.value)}
                  />
                </label>
                {modal === "Record client answer" && (
                  <>
                    <label className="field">
                      Answer source
                      <input
                        required
                        maxLength={100}
                        value={src}
                        onChange={(e) => setSrc(e.target.value)}
                      />
                    </label>
                    <p>
                      By recording, you confirm this is an actual answer from
                      the client. It remains separate from the original request.
                    </p>
                  </>
                )}
                <div className="actions">
                  <button className="soft" type="button" onClick={close}>
                    Cancel
                  </button>
                  <button
                    className="primary"
                    disabled={busy || !value.trim() || !src.trim()}
                  >
                    {modal === "Record client answer"
                      ? "Confirm answer"
                      : "Apply edit"}
                  </button>
                </div>
              </form>
            )}
        </Dialog>
      )}
    </>
  );
}
const clarifyToken = new URLSearchParams(window.location.search).get("clarify");
createRoot(document.getElementById("root")!).render(
  clarifyToken ? <ClarifyPage token={clarifyToken} /> : <App />,
);
