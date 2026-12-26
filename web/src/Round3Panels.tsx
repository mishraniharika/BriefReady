import React, { useState } from "react";
import {
  Analysis,
  ConflictResolution,
  Draft,
  Item,
  Message,
} from "./data";

export function ClarifyPage({ token }: { token: string }) {
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [data, setData] = useState<{
    project_title: string;
    domain: string;
    version: number;
    expires_at: number;
    questions: { key: string; label: string; ask: string; current_value: string }[];
    confirmed_summary: { key: string; label: string; value: string }[];
  } | null>(null);
  const [answers, setAnswers] = useState<Record<string, string>>({});
  const [clientName, setClientName] = useState("");
  const [submitted, setSubmitted] = useState(false);
  const [submitting, setSubmitting] = useState(false);

  React.useEffect(() => {
    let active = true;
    fetch(`/api/clarify/${encodeURIComponent(token)}`)
      .then(async (res) => {
        const body = await res.json().catch(() => ({}));
        if (!res.ok) {
          throw new Error(body.detail || "This clarification link is invalid or expired.");
        }
        return body;
      })
      .then((d) => {
        if (active) {
          setData(d);
          setLoading(false);
        }
      })
      .catch((e: Error) => {
        if (active) {
          setError(e.message);
          setLoading(false);
        }
      });
    return () => {
      active = false;
    };
  }, [token]);

  async function submit(e: React.FormEvent) {
    e.preventDefault();
    setSubmitting(true);
    setError("");
    try {
      const res = await fetch(`/api/clarify/${encodeURIComponent(token)}`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          answers,
          client_name: clientName.trim() || "Client (via link)",
        }),
      });
      const body = await res.json().catch(() => ({}));
      if (!res.ok) {
        throw new Error(body.detail || "Could not submit answers.");
      }
      setSubmitted(true);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not submit answers.");
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <main className="mx-auto max-w-2xl px-4 py-10">
      <div className="rounded-xl border border-slate-200 bg-white p-6 shadow-sm">
        <p className="text-xs font-semibold uppercase tracking-wide text-slate-500">
          BriefReady · Client Clarification
        </p>
        {loading && <p className="mt-4 text-sm text-slate-600">Loading clarification request…</p>}
        {!loading && error && (
          <div className="mt-4 rounded-lg border border-rose-200 bg-rose-50 p-4 text-sm text-rose-800" role="alert">
            {error}
          </div>
        )}
        {!loading && submitted && (
          <div className="mt-4 rounded-lg border border-emerald-200 bg-emerald-50 p-4 text-sm text-emerald-900">
            <p className="font-semibold">Thank you — your answers have been recorded.</p>
            <p className="mt-1">
              This one-time link is now closed. Your responses are attributed to{" "}
              <span className="font-medium">{clientName.trim() || "Client (via link)"}</span>.
            </p>
          </div>
        )}
        {!loading && !error && !submitted && data && (
          <form onSubmit={submit} className="mt-4 space-y-5">
            <div>
              <h1 className="text-xl font-semibold text-slate-900">{data.project_title || "Project Brief"}</h1>
              <p className="text-sm text-slate-600">
                Domain: {data.domain} · Version {data.version} · Expires{" "}
                {new Date(data.expires_at * 1000).toLocaleString()}
              </p>
            </div>
            <div>
              <label className="block text-sm font-medium text-slate-800" htmlFor="client-name">
                Your name or role (for attribution)
              </label>
              <input
                id="client-name"
                type="text"
                maxLength={100}
                value={clientName}
                onChange={(e) => setClientName(e.target.value)}
                placeholder="e.g. Alex (Client)"
                className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
              />
            </div>
            <div className="space-y-4">
              {data.questions.map((q) => (
                <div key={q.key} className="rounded-lg border border-slate-200 bg-slate-50 p-4">
                  <p className="text-xs font-semibold uppercase text-slate-500">{q.label}</p>
                  <p className="mt-1 text-sm font-medium text-slate-900">{q.ask}</p>
                  {q.current_value && (
                    <p className="mt-1 text-xs text-slate-600">Current note: {q.current_value}</p>
                  )}
                  <textarea
                    rows={3}
                    maxLength={1200}
                    value={answers[q.key] || ""}
                    onChange={(e) => setAnswers((prev) => ({ ...prev, [q.key]: e.target.value }))}
                    placeholder="Enter your clarification…"
                    className="mt-2 w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm"
                  />
                </div>
              ))}
            </div>
            <button
              type="submit"
              disabled={submitting}
              className="rounded-lg bg-slate-900 px-4 py-2 text-sm font-medium text-white hover:bg-slate-800 disabled:opacity-50"
            >
              {submitting ? "Submitting…" : "Submit clarification"}
            </button>
          </form>
        )}
      </div>
    </main>
  );
}

export function ConversationPanel({
  draft,
  onAddMessage,
}: {
  draft: Draft;
  onAddMessage: (msg: Message) => void;
}) {
  const [author, setAuthor] = useState("Client follow-up");
  const [body, setBody] = useState("");
  const [uploadError, setUploadError] = useState("");

  const messages: Message[] =
    draft.messages && draft.messages.length > 0
      ? draft.messages
      : draft.text.trim()
      ? [
          {
            id: "request",
            author: "Client",
            source_type: "initial",
            timestamp: 0,
            order: 0,
            body: draft.text,
          },
        ]
      : [];

  function handleAdd(e: React.FormEvent) {
    e.preventDefault();
    const cleaned = body.trim();
    if (!cleaned) return;
    onAddMessage({
      id: `msg-${Date.now()}`,
      author: author.trim() || "Client",
      source_type: "followup",
      timestamp: Math.floor(Date.now() / 1000),
      order: messages.length,
      body: cleaned,
    });
    setBody("");
  }

  function handleFile(e: React.ChangeEvent<HTMLInputElement>) {
    setUploadError("");
    const file = e.target.files?.[0];
    if (!file) return;
    if (file.size > 16000) {
      setUploadError("File too large (max 16 KB plain text).");
      return;
    }
    const reader = new FileReader();
    reader.onload = () => {
      const text = typeof reader.result === "string" ? reader.result.trim() : "";
      if (!text || text.includes("\0")) {
        setUploadError("Unsupported or empty text file.");
        return;
      }
      onAddMessage({
        id: `upload-${Date.now()}`,
        author: `${file.name} (upload)`,
        source_type: "upload",
        timestamp: Math.floor(Date.now() / 1000),
        order: messages.length,
        body: text.slice(0, 6000),
      });
    };
    reader.readAsText(file);
    e.target.value = "";
  }

  return (
    <section className="rounded-xl border border-slate-200 bg-white p-4">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <h3 className="text-sm font-semibold text-slate-900">
          Conversation sources ({messages.length})
        </h3>
        <label className="cursor-pointer rounded-md border border-slate-300 px-2.5 py-1 text-xs font-medium text-slate-700 hover:bg-slate-50">
          Upload .txt/.md
          <input type="file" accept=".txt,.md,text/plain" className="sr-only" onChange={handleFile} />
        </label>
      </div>
      {uploadError && <p className="mt-2 text-xs text-rose-700">{uploadError}</p>}
      <div className="mt-3 space-y-2">
        {messages.map((m) => (
          <div key={m.id} className="rounded-lg border border-slate-100 bg-slate-50 p-2.5 text-xs">
            <div className="flex items-center justify-between text-slate-500">
              <span className="font-semibold text-slate-800">{m.author}</span>
              <span>
                #{m.order + 1} · {m.source_type}
              </span>
            </div>
            <p className="mt-1 whitespace-pre-wrap text-slate-700">{m.body}</p>
          </div>
        ))}
      </div>
      <form onSubmit={handleAdd} className="mt-3 space-y-2">
        <div className="flex gap-2">
          <input
            type="text"
            maxLength={100}
            value={author}
            onChange={(e) => setAuthor(e.target.value)}
            placeholder="Author / source"
            aria-label="Message author"
            className="w-44 rounded-lg border border-slate-300 px-2.5 py-1.5 text-xs"
          />
          <input
            type="text"
            maxLength={6000}
            value={body}
            onChange={(e) => setBody(e.target.value)}
            placeholder="Add follow-up message or correction…"
            aria-label="Follow-up message"
            className="flex-1 rounded-lg border border-slate-300 px-2.5 py-1.5 text-xs"
          />
          <button
            type="submit"
            className="rounded-lg bg-slate-900 px-3 py-1.5 text-xs font-medium text-white hover:bg-slate-800"
          >
            Add
          </button>
        </div>
      </form>
    </section>
  );
}

export function DependencyAndSimulationPanel({
  draft,
  analysis,
  onApplyDeferred,
}: {
  draft: Draft;
  analysis: Analysis;
  onApplyDeferred: (key: string) => void;
}) {
  const [simResult, setSimResult] = useState<{
    temporary: boolean;
    baseline_score: number;
    simulated_score: number;
    score_delta: number;
    newly_unblocked: string[];
    actionKey: string;
  } | null>(null);
  const [simLoading, setSimLoading] = useState(false);

  const deps = analysis.dependencies || [];
  const deferrable = (analysis.items || []).filter(
    (i: Item) => i.deferrable && i.status !== "Confirmed" && !i.deferred
  );

  async function runSim(key: string) {
    setSimLoading(true);
    try {
      const res = await fetch("/api/analyze/simulate", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          draft,
          actions: [{ kind: "postpone", key }],
        }),
      });
      if (res.ok) {
        const data = await res.json();
        setSimResult({ ...data, actionKey: key });
      }
    } finally {
      setSimLoading(false);
    }
  }

  return (
    <section className="rounded-xl border border-slate-200 bg-white p-4">
      <h3 className="text-sm font-semibold text-slate-900">
        Dependencies &amp; Scope Simulation
      </h3>
      {deps.length === 0 ? (
        <p className="mt-2 text-xs text-slate-600">
          No cross-requirement dependencies detected for the current items.
        </p>
      ) : (
        <ul className="mt-2 space-y-1.5 text-xs">
          {deps.map((d, idx) => (
            <li key={idx} className="rounded-md bg-slate-50 px-2.5 py-1.5 text-slate-700">
              <span className="font-semibold">{d.from_key}</span> →{" "}
              <span className="font-semibold">{d.to_key}</span>{" "}
              <span className="text-slate-500">({d.critical ? "Critical" : "Informs"})</span>:{" "}
              {d.basis}
            </li>
          ))}
        </ul>
      )}
      {deferrable.length > 0 && (
        <div className="mt-3 flex flex-wrap items-center gap-2">
          <span className="text-xs font-medium text-slate-700">Simulate postponing:</span>
          {deferrable.slice(0, 4).map((item) => (
            <button
              key={item.key}
              type="button"
              disabled={simLoading}
              onClick={() => runSim(item.key)}
              className="rounded-md border border-slate-300 px-2 py-1 text-xs text-slate-700 hover:bg-slate-50"
            >
              {item.label}
            </button>
          ))}
        </div>
      )}
      {simResult && (
        <div className="mt-3 rounded-lg border border-amber-200 bg-amber-50 p-3 text-xs text-amber-950">
          <p className="font-semibold">
            Temporary Simulation (not saved): Postponing {simResult.actionKey}
          </p>
          <p className="mt-1">
            Readiness: {simResult.baseline_score}% → {simResult.simulated_score}% (
            {simResult.score_delta >= 0 ? "+" : ""}
            {simResult.score_delta}%) · Unblocked: {simResult.newly_unblocked.length}
          </p>
          <div className="mt-2 flex gap-2">
            <button
              type="button"
              onClick={() => {
                onApplyDeferred(simResult.actionKey);
                setSimResult(null);
              }}
              className="rounded bg-amber-900 px-2.5 py-1 font-medium text-white hover:bg-amber-800"
            >
              Apply to project
            </button>
            <button
              type="button"
              onClick={() => setSimResult(null)}
              className="rounded border border-amber-300 px-2.5 py-1 font-medium text-amber-900 hover:bg-amber-100"
            >
              Discard
            </button>
          </div>
        </div>
      )}
    </section>
  );
}
