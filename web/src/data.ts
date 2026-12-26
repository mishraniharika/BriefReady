export type Message = {
  id: string;
  author: string;
  source_type: "initial" | "followup" | "upload" | "client_link";
  timestamp: number;
  order: number;
  body: string;
};
export type ConflictResolution = {
  key: string;
  current_value: string;
  current_source_id: string;
  status: "superseded" | "resolved" | "unresolved";
  reason: string;
  resolved_by: string;
  resolved_at: number;
};
export type DependencyEdge = {
  from_key: string;
  to_key: string;
  basis: string;
  kind: "blocks" | "informs";
  critical: boolean;
};
export type RequirementHistoryEntry = {
  message_id: string;
  author: string;
  order: number;
  value: string;
  status: string;
  relation: "initial" | "new" | "supersedes" | "contradiction" | "unclear_revision";
  evidence: Evidence[];
};
export type Change = {
  key: string;
  kind: "client" | "edit" | "verify" | "flag" | "reset" | "question";
  text: string;
  source: string;
};
export type Draft = {
  title: string;
  text: string;
  domain: string;
  role: string;
  messages?: Message[];
  changes: Change[];
  resolutions?: ConflictResolution[];
  deferred_keys?: string[];
  checked: string[];
  approved: boolean;
  notes: string;
  candidates: unknown[];
};
export type Evidence = {
  source: string;
  source_label?: string;
  message_order?: number;
  start: number;
  end: number;
  quote: string;
  change?: number;
};
export type Item = {
  key: string;
  field: string;
  label: string;
  category: string;
  value: string;
  status: "Confirmed" | "Missing" | "Unclear";
  reason: string;
  consequence: string;
  ask: string;
  deliver: boolean;
  negative: boolean;
  conflict: boolean;
  evidence: Evidence[];
  origin: string;
  blocker: boolean;
  risk: number;
  severity: string;
  impact: number;
  likelihood: number;
  history?: RequirementHistoryEntry[];
  depends_on?: string[];
  blocks?: string[];
  downstream_affected?: string[];
  deferrable?: boolean;
  deferred?: boolean;
  resolution?: ConflictResolution;
};
export type Analysis = {
  items: Item[];
  score: number;
  questions: string[];
  checklist: string[];
  approved: boolean;
  ready: boolean;
  band: string;
  groups: { name: string; weight: number; total: number; done: number }[];
  blockers: number;
  critical_blockers?: string[];
  deferrable_items?: string[];
  dependencies?: DependencyEdge[];
  advice: [string, string][];
  version: string;
};
export type Meta = {
  id: string;
  title: string;
  domain: string;
  role: string;
  updated: number;
  score: number;
  approved: number;
  version: number;
};
export type Config = {
  domains: string[];
  roles: string[];
  ai: boolean;
  browser: boolean;
};
export const initial: Draft = {
  title: "",
  text: "",
  domain: "Technology",
  role: "Freelance developer",
  messages: [],
  changes: [],
  resolutions: [],
  deferred_keys: [],
  checked: [],
  notes: "",
  candidates: [],
  approved: false,
};
export const normalizeRole = (role: string) =>
  role === "Client / business owner" ? "Client / small business owner" : role;
export const examples = [
  [
    "Online store",
    "Technology",
    "Build a modern e-commerce website for my clothing business with a payment option. It should be simple and ready ASAP.",
  ],
  [
    "Brand identity",
    "Design",
    "We need a fresh, modern logo and brand kit for our bakery, plus two posters. Use a blue and white palette. We will supply the photos. Budget ₹25,000. We'd like it quickly.",
  ],
  [
    "Product launch",
    "Marketing",
    "Launch an Instagram campaign for students to drive app installs. We need 10 reels and a content calendar. Budget ₹40,000. The campaign should be engaging and ready by 15 January 2027.",
  ],
  [
    "Monthly reporting",
    "Finance",
    "Prepare a monthly cash flow report in INR with CSV export and an expense dashboard. The finance team will provide data. It must be easy to understand.",
  ],
  [
    "Conflicting requests",
    "Technology",
    "Create a booking website with login and online payments. No login. Deliver by 10 January 2027. The deadline is 20 January 2027. Budget $2,000. Maximum budget $1,200.",
  ],
  [
    "Business planning",
    "Business",
    "Create a business plan to grow sales by 20% for our coffee shop. Include a forecast and a simple dashboard. Budget $5,000.",
  ],
  [
    "Launch coordination",
    "Management",
    "We need a project plan and a milestone tracker for the launch. Phase 1 depends on design approval. We want everything soon.",
  ],
  [
    "Student project",
    "Beginner",
    "Build a campus app for students. Users should be able to search for events and book tickets. Maybe add notifications. Make it user-friendly.",
  ],
];
export function redact(text: string) {
  return text
    .replace(/[\w.+-]+@[\w.-]+\.[A-Za-z]{2,}/g, "[email]")
    .replace(/https?:\/\/\S+/gi, "[link]")
    .replace(
      /\b(?:sk-|ghp_)[\w-]{12,}|(?:password|secret|api[_ -]?key)\s*[:=]\s*\S+/gi,
      "[secret]",
    )
    .replace(/(?<!\d)\+?(?:\d[ ().-]?){9,15}\d(?!\d)/g, "[number]");
}
export function titleFor(d: Draft, a: Analysis) {
  const topic = a.items.find(
    (i) => i.field === "scope" && i.status === "Confirmed" && !i.negative,
  )?.value;
  return (
    d.title.trim() ||
    (topic
      ? topic[0].toUpperCase() + topic.slice(1, 58) + " brief"
      : d.domain + " project brief")
  );
}
export const byKeys = (a: Analysis, keys: string[]) =>
  keys.map((k) => a.items.find((i) => i.key === k)!);
export function output(d: Draft, a: Analysis, mode: string) {
  const questions = byKeys(a, a.questions)
    .map((i, n) => n + 1 + ". " + i.ask)
    .join("\n");
  const checks = byKeys(a, a.checklist)
    .map((i) => (d.checked.includes(i.key) ? "[x] " : "[ ] ") + i.value)
    .join("\n");
  if (mode === "Questions") return questions;
  if (mode === "Checklist") return checks;
  const groups = a.groups.map(
    (g) =>
      g.name.toUpperCase() +
      "\n" +
      a.items
        .filter((i) => i.category === g.name)
        .map((i) => {
          const ev = i.evidence.at(-1);
          const from = ev?.source === "request" ? "Request" : ev?.source;
          return (
            "• " +
            i.label +
            " — " +
            (i.status === "Confirmed"
              ? (i.negative ? "Excluded · " : "") + i.value + " [" + from + "]"
              : (i.value ? i.value + " · " : "") +
                "To be confirmed (" +
                i.status.toLowerCase() +
                ", " +
                i.origin +
                ")")
          );
        })
        .join("\n"),
  );
  return [
    titleFor(d, a),
    d.domain + " · " + (a.approved ? "Reviewed" : "Draft"),
    "ORIGINAL REQUEST\n“" + d.text + "”",
    ...groups,
    d.notes && "REVIEWER NOTES (unverified)\n" + d.notes,
    checks && "DELIVERABLES\n" + checks,
    questions && "QUESTIONS FOR THE CLIENT\n" + questions,
  ]
    .filter(Boolean)
    .join("\n\n");
}
export async function api<T>(
  path: string,
  data?: unknown,
  method?: string,
): Promise<T> {
  const headers: Record<string, string> = {
    "Content-Type": "application/json",
  };
  if (path.startsWith("projects")) {
    let token = localStorage.getItem("brief-session");
    if (!token) {
      token = Array.from(crypto.getRandomValues(new Uint8Array(32)), (n) =>
        n.toString(16).padStart(2, "0"),
      ).join("");
      localStorage.setItem("brief-session", token);
    }
    headers["X-Brief-Session"] = token;
  }
  const r = await fetch("/api/" + path, {
    method: method || (data ? "POST" : "GET"),
    headers,
    body: data ? JSON.stringify(data) : undefined,
    cache: "no-store",
  });
  const j = await r.json().catch(() => null);
  if (!r.ok || !j)
    throw new Error(
      j?.detail || "The service is unavailable. Please try again.",
    );
  return j;
}
type RecordSet = { meta: Meta; versions: Draft[] };
async function local<T>(
  action: (s: IDBObjectStore, rows: RecordSet[]) => T,
): Promise<T> {
  return new Promise((resolve, reject) => {
    const open = indexedDB.open("BriefReady", 1);
    open.onupgradeneeded = () =>
      open.result.createObjectStore("briefs", { keyPath: "meta.id" });
    open.onerror = () => reject(new Error("Browser storage is unavailable."));
    open.onsuccess = () => {
      const db = open.result;
      const tx = db.transaction("briefs", "readwrite");
      const store = tx.objectStore("briefs");
      const request = store.getAll();
      let value: T;
      request.onsuccess = () => {
        try {
          const rows = request.result.filter((r: RecordSet) => {
            if (r.meta.updated < Date.now() / 1000 - 30 * 86400) {
              store.delete(r.meta.id);
              return false;
            }
            return true;
          });
          value = action(store, rows);
        } catch (e) {
          tx.abort();
          reject(e);
        }
      };
      tx.oncomplete = () => {
        db.close();
        resolve(value);
      };
      tx.onabort = () => {
        db.close();
        reject(new Error("Unable to save to this browser."));
      };
    };
  });
}
export function repository(browser: boolean) {
  return {
    list: () =>
      browser
        ? local((_, rows) =>
            rows.map((r) => r.meta).sort((a, b) => b.updated - a.updated),
          )
        : api<Meta[]>("projects"),
    read: (m: Meta, v: number) =>
      browser
        ? local((_, rows) => {
            const r = rows.find((r) => r.meta.id === m.id);
            if (!r?.versions[v - 1]) throw new Error("Version not found.");
            return { draft: r.versions[v - 1], meta: r.meta };
          })
        : api<{ draft: Draft; meta: Meta }>(
            "projects/" + m.id + "?version=" + v,
          ),
    remove: (m: Meta) =>
      browser
        ? local((s) => {
            s.delete(m.id);
          })
        : api("projects/" + m.id, undefined, "DELETE"),
    save: (d: Draft, a: Analysis, m?: Meta) =>
      browser
        ? local((s, rows) => {
            const prev = rows.find((r) => r.meta.id === m?.id);
            if (m && prev?.meta.version !== m.version)
              throw new Error(
                "The saved version changed in another tab. Reopen it first.",
              );
            if (prev && prev.versions[0].text !== d.text)
              throw new Error("The original request cannot change.");
            const versions = [...(prev?.versions || []), d];
            const meta = {
              title: d.title,
              id: m?.id || crypto.randomUUID(),
              role: d.role,
              domain: d.domain,
              score: a.score,
              updated: Math.floor(Date.now() / 1000),
              approved: +a.approved,
              version: versions.length,
            };
            s.put({ meta, versions });
            return meta;
          })
        : api<Meta>(m ? "projects/" + m.id + "/versions" : "projects", {
            draft: d,
            version: m?.version || 0,
          }),
  };
}
