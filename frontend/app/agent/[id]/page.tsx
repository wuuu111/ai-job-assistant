"use client";

import { useEffect, useMemo, useState } from "react";
import { useParams } from "next/navigation";
import { CheckCircle2, Loader2 } from "lucide-react";

import { PageHeader } from "@/components/page-header";
import { StatusPill } from "@/components/status-pill";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { api, type AgentRun } from "@/lib/api";
import { useAuth } from "@/lib/hooks";

type Candidate = {
  candidate_id: string;
  job_id?: string;
  url: string;
  status: string;
  company_name?: string;
  job_title?: string;
  match_score?: number;
  priority?: string;
  priority_score?: number;
  missing_keywords?: string[];
  suggestions?: string[];
  error_message?: string;
};

export default function AgentRunDetailPage() {
  const { id } = useParams<{ id: string }>();
  const { loading } = useAuth();
  const [run, setRun] = useState<AgentRun | null>(null);
  const [selected, setSelected] = useState<Set<string>>(new Set());
  const [message, setMessage] = useState("");

  useEffect(() => {
    let active = true;
    async function load() {
      const data = await api.getAgentRun(id);
      if (!active) return;
      setRun(data);
      if (["pending", "running"].includes(data.status)) {
        window.setTimeout(load, 2000);
      }
    }
    void load();
    return () => {
      active = false;
    };
  }, [id]);

  const candidates = useMemo(() => {
    const artifact = run?.artifacts?.find((item) => item.type === "ranking");
    const raw = artifact?.data.candidates;
    return Array.isArray(raw) ? (raw as Candidate[]) : [];
  }, [run]);

  function toggle(candidateId: string) {
    setSelected((current) => {
      const next = new Set(current);
      if (next.has(candidateId)) next.delete(candidateId);
      else next.add(candidateId);
      return next;
    });
  }

  async function confirm() {
    if (!run) return;
    setMessage("Saving applications...");
    const result = await api.confirmAgentRun(run.id, { candidate_ids: Array.from(selected) });
    setMessage(`Saved ${result.created_application_ids.length} applications.`);
    setRun(await api.getAgentRun(run.id));
  }

  if (loading || !run) return <p>Loading...</p>;

  return (
    <div className="space-y-6">
      <PageHeader
        title="Agent run"
        description="Review ranked jobs, failed imports, and confirm which opportunities should become tracked applications."
        actions={<StatusPill status={run.status} />}
      />

      <div className="grid gap-4 md:grid-cols-4">
        <Card>
          <CardHeader><CardTitle>Total URLs</CardTitle></CardHeader>
          <CardContent><p className="text-3xl font-semibold">{String(run.summary.total_urls ?? 0)}</p></CardContent>
        </Card>
        <Card>
          <CardHeader><CardTitle>Ready</CardTitle></CardHeader>
          <CardContent><p className="text-3xl font-semibold">{String(run.summary.ready_count ?? 0)}</p></CardContent>
        </Card>
        <Card>
          <CardHeader><CardTitle>Failed</CardTitle></CardHeader>
          <CardContent><p className="text-3xl font-semibold">{String(run.summary.failed_count ?? 0)}</p></CardContent>
        </Card>
        <Card>
          <CardHeader><CardTitle>Confirmed</CardTitle></CardHeader>
          <CardContent><p className="text-3xl font-semibold">{String(run.summary.confirmed_count ?? 0)}</p></CardContent>
        </Card>
      </div>

      <Card>
        <CardHeader className="flex flex-row items-center justify-between">
          <CardTitle>Ranked opportunities</CardTitle>
          <Button onClick={confirm} disabled={run.status !== "waiting_for_review" || selected.size === 0}>
            <CheckCircle2 className="mr-2 h-4 w-4" />
            Confirm selected
          </Button>
        </CardHeader>
        <CardContent className="space-y-3">
          {candidates.map((candidate) => (
            <div key={candidate.candidate_id} className="grid gap-3 rounded-md border p-4 lg:grid-cols-[32px_1fr_120px_120px] lg:items-start">
              <input
                type="checkbox"
                className="mt-1 h-4 w-4"
                disabled={run.status !== "waiting_for_review" || candidate.status !== "ready"}
                checked={selected.has(candidate.candidate_id)}
                onChange={() => toggle(candidate.candidate_id)}
              />
              <div className="space-y-2">
                <div>
                  <p className="font-medium">{candidate.job_title || "Manual JD needed"}</p>
                  <p className="text-sm text-muted-foreground">{candidate.company_name || candidate.url}</p>
                </div>
                {candidate.status === "ready" ? (
                  <p className="text-sm text-muted-foreground">{candidate.suggestions?.join(" ")}</p>
                ) : (
                  <p className="text-sm text-destructive">{candidate.error_message || "Could not process this URL."}</p>
                )}
                {!!candidate.missing_keywords?.length && (
                  <p className="text-xs text-muted-foreground">Missing: {candidate.missing_keywords.slice(0, 8).join(", ")}</p>
                )}
              </div>
              <div>
                <p className="text-xs text-muted-foreground">Match</p>
                <p className="text-lg font-semibold">{candidate.match_score ?? 0}%</p>
              </div>
              <div>
                <p className="text-xs text-muted-foreground">Priority</p>
                <p className="text-lg font-semibold">{candidate.priority || "N/A"}</p>
              </div>
            </div>
          ))}
          {!candidates.length && (
            <div className="flex items-center gap-2 text-sm text-muted-foreground">
              <Loader2 className="h-4 w-4 animate-spin" />
              Agent is preparing ranking results.
            </div>
          )}
          {message && <p className="text-sm text-muted-foreground">{message}</p>}
        </CardContent>
      </Card>

      <Card>
        <CardHeader><CardTitle>Step timeline</CardTitle></CardHeader>
        <CardContent className="space-y-2">
          {run.steps?.map((step) => (
            <div key={step.id} className="flex items-center justify-between rounded-md border p-3">
              <div className="space-y-1">
                <p className="font-medium">{step.node_name.replaceAll("_", " ")}</p>
                {step.error_message && <p className="text-sm text-destructive">{step.error_message}</p>}
              </div>
              <div className="flex items-center gap-3">
                {step.latency_ms != null && <span className="text-xs text-muted-foreground">{step.latency_ms}ms</span>}
                <StatusPill status={step.status} />
              </div>
            </div>
          ))}
        </CardContent>
      </Card>
    </div>
  );
}
