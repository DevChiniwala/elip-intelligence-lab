"use client";
import { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import {
  Download,
  RefreshCw,
  ShieldCheck,
  Sparkles,
  Trash2,
} from "lucide-react";
import { api } from "@/lib/api";
import type { Demo } from "@/lib/types";
import { Button } from "@/components/ui/button";
import { Modal } from "@/components/ui/dialog";
import { useNotice } from "@/components/providers";
import { Kicker, Tag } from "./common";

export function SettingsPage({
  demo,
  revision,
  load,
  loading,
}: {
  demo: Demo;
  revision: number;
  load: () => void;
  loading: boolean;
}) {
  const [resetOpen, setResetOpen] = useState(false),
    [deleteOpen, setDeleteOpen] = useState(false),
    client = useQueryClient(),
    notice = useNotice();
  const diagnostics = useQuery({
    queryKey: ["diagnostics"],
    queryFn: () =>
      api<{
        storage: string;
        provider: string;
        events: {
          request_id: string;
          route: string;
          method: string;
          status: number;
          duration_ms: number;
        }[];
        scope: string;
      }>("/diagnostics"),
  });
  const reset = useMutation({
    mutationFn: () => api("/demo/reset", "POST"),
    onSuccess: () => {
      setResetOpen(false);
      client.invalidateQueries();
      notice(
        "Demo reset. Synthetic jobs and profile remain; personal workspace records are cleared.",
      );
    },
    onError: (e: Error) => notice(e.message, true),
  });
  const remove = useMutation({
    mutationFn: () => api("/data", "DELETE", { expected_revision: revision }),
    onSuccess: () => {
      setDeleteOpen(false);
      client.invalidateQueries();
      notice(
        "Tenant data deleted. Demo visits provision a new synthetic identity.",
      );
    },
    onError: (e: Error) => notice(e.message, true),
  });
  const download = useMutation({
    mutationFn: () => api<object>("/data/export"),
    onSuccess: (data) => {
      const url = URL.createObjectURL(
        new Blob([JSON.stringify(data, null, 2)], { type: "application/json" }),
      );
      const a = document.createElement("a");
      a.href = url;
      a.download = "career-data-export.json";
      a.click();
      URL.revokeObjectURL(url);
      notice("Career data exported.");
    },
    onError: (e: Error) => notice(e.message, true),
  });
  return (
    <>
      <div className="page-header compact">
        <div>
          <Kicker>YOUR WORKSPACE, YOUR RULES</Kicker>
          <h1>Make yourself at home.</h1>
          <p>
            Inspect the system. Revisit the demo. Stay in control of your data.
          </p>
        </div>
      </div>
      <section className="panel settings-panel">
        <div className="section-heading">
          <div>
            <h2>How this lab works</h2>
            <p>Mode is explicit, never disguised as a live model.</p>
          </div>
          <Tag>{demo.demo_mode ? "Synthetic demo" : "Tenant mode"}</Tag>
        </div>
        <div className="settings-row">
          <div>
            <strong>Preference extraction</strong>
            <p>
              {demo.extraction_mode === "demo"
                ? "Deterministic rules for supported career statements. Ambiguous inputs ask for clarification."
                : "Live provider extraction with validated JSON and evidence checks."}
            </p>
          </div>
          <Tag>{demo.extraction_mode}</Tag>
        </div>
        <div className="settings-row">
          <div>
            <strong>Persistent storage</strong>
            <p>
              {diagnostics.data?.storage === "postgresql"
                ? "PostgreSQL · native full-text + pgvector retrieval"
                : process.env.NEXT_PUBLIC_RUNTIME === "browser"
                  ? "SQLite in this browser · persisted on this device · reproducible feature-hash embeddings"
                  : "SQLite developer profile · local lexical + reproducible feature-hash embeddings"}
            </p>
          </div>
          <Tag>{diagnostics.data?.storage ?? "Checking…"}</Tag>
        </div>
        <div className="settings-row">
          <div>
            <strong>Feedback learning</strong>
            <p>
              Confirmed, durable soft preferences shape ranking. No automatic
              promotion into hard constraints. Implicit ranking is not enabled
              in this release.
            </p>
          </div>
          <ShieldCheck size={18} />
        </div>
      </section>
      <section className="panel settings-panel">
        <h2>Explore the canonical scenario</h2>
        <p>
          Load the synthetic Applied AI candidate, remote-only preferences,
          seven tracked opportunities and three traceable frontend declines.
          Then preview Bengaluru and confirm a feedback suggestion.
        </p>
        <div className="row gap">
          <Button onClick={load} disabled={loading || !demo.demo_mode}>
            <Sparkles size={15} />
            {loading ? "Loading…" : "Load canonical demo"}
          </Button>
          <Button
            variant="outline"
            onClick={() => setResetOpen(true)}
            disabled={!demo.demo_mode}
          >
            <RefreshCw size={15} />
            Reset demo
          </Button>
        </div>
        <small className="fine-print">
          Loading replaces this demo tenant’s records. Jobs and companies are
          fabricated fixtures.
        </small>
      </section>
      <section className="panel settings-panel">
        <h2>Privacy & portability</h2>
        <div className="settings-row">
          <div>
            <strong>Export your career data</strong>
            <p>
              Download preferences, history, conversations, applications, events
              and feedback as JSON.
            </p>
          </div>
          <Button
            variant="outline"
            onClick={() => download.mutate()}
            disabled={download.isPending}
          >
            <Download size={15} />
            Export data
          </Button>
        </div>
        <div className="settings-row">
          <div>
            <strong>Delete tenant data</strong>
            <p>
              Remove stored records and their dependent personal data. This is
              permanent.
            </p>
          </div>
          <Button variant="destructive" onClick={() => setDeleteOpen(true)}>
            <Trash2 size={15} />
            Delete data
          </Button>
        </div>
      </section>
      <section className="panel table-scroll">
        <div className="section-heading">
          <div>
            <h2>Observed diagnostics</h2>
            <p>{diagnostics.data?.scope}</p>
          </div>
          <Button
            size="sm"
            variant="outline"
            onClick={() => diagnostics.refetch()}
          >
            Refresh
          </Button>
        </div>
        {diagnostics.error ? (
          <p role="alert">{diagnostics.error.message}</p>
        ) : (
          <table>
            <thead>
              <tr>
                <th>Route</th>
                <th>Method</th>
                <th>Status</th>
                <th>Duration</th>
              </tr>
            </thead>
            <tbody>
              {diagnostics.data?.events
                .slice(-10)
                .reverse()
                .map((e) => (
                  <tr key={e.request_id}>
                    <td>
                      <code>{e.route}</code>
                    </td>
                    <td>{e.method}</td>
                    <td>{e.status}</td>
                    <td>{e.duration_ms}ms</td>
                  </tr>
                ))}
            </tbody>
          </table>
        )}
      </section>
      <Modal
        open={resetOpen}
        onClose={() => setResetOpen(false)}
        title="Reset this demo workspace?"
        description="This clears memory, conversations, applications, feedback and evaluation runs for the demo tenant."
      >
        <div className="dialog-actions">
          <Button variant="outline" onClick={() => setResetOpen(false)}>
            Keep workspace
          </Button>
          <Button onClick={() => reset.mutate()} disabled={reset.isPending}>
            Reset demo workspace
          </Button>
        </div>
      </Modal>
      <Modal
        open={deleteOpen}
        onClose={() => setDeleteOpen(false)}
        title="Permanently delete your data?"
        description="All tenant-owned rows and their dependent personal records are removed. This cannot be undone."
      >
        <div className="dialog-actions">
          <Button variant="outline" onClick={() => setDeleteOpen(false)}>
            Keep data
          </Button>
          <Button
            variant="destructive"
            onClick={() => remove.mutate()}
            disabled={remove.isPending}
          >
            Permanently delete
          </Button>
        </div>
      </Modal>
    </>
  );
}
