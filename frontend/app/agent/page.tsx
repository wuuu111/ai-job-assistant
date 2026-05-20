"use client";

import Link from "next/link";
import { FormEvent, useEffect, useState } from "react";
import { Bot, ExternalLink, Play } from "lucide-react";

import { EmptyState } from "@/components/empty-state";
import { PageHeader } from "@/components/page-header";
import { StatusPill } from "@/components/status-pill";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Label } from "@/components/ui/label";
import { Textarea } from "@/components/ui/textarea";
import { api, type AgentRun, type Resume } from "@/lib/api";
import { useAuth } from "@/lib/hooks";

export default function AgentPage() {
  const { loading } = useAuth();
  const [resumes, setResumes] = useState<Resume[]>([]);
  const [runs, setRuns] = useState<AgentRun[]>([]);
  const [resumeId, setResumeId] = useState("");
  const [urls, setUrls] = useState("");
  const [error, setError] = useState("");
  const [submitting, setSubmitting] = useState(false);

  useEffect(() => {
    void Promise.all([api.listResumes(), api.listAgentRuns()]).then(([resumeData, runData]) => {
      setResumes(resumeData);
      setRuns(runData);
      setResumeId((current) => current || resumeData[0]?.id || "");
    });
  }, []);

  async function onSubmit(event: FormEvent) {
    event.preventDefault();
    setError("");
    setSubmitting(true);
    try {
      const job_urls = urls
        .split(/\s+/)
        .map((url) => url.trim())
        .filter(Boolean)
        .slice(0, 10);
      const created = await api.createBatchAgentRun({ resume_id: resumeId, job_urls });
      window.location.href = `/agent/${created.run_id}`;
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not start agent run");
    } finally {
      setSubmitting(false);
    }
  }

  if (loading) return <p>Loading...</p>;

  return (
    <div className="space-y-6">
      <PageHeader
        title="Batch Agent"
        description="Submit public job URLs. The agent fetches job descriptions, ranks opportunities, and prepares a batch confirmation list."
      />
      <div className="grid gap-5 lg:grid-cols-[420px_1fr]">
        <Card>
          <CardHeader><CardTitle>Start batch triage</CardTitle></CardHeader>
          <CardContent>
            <form onSubmit={onSubmit} className="space-y-4">
              <div className="space-y-2">
                <Label>Resume</Label>
                <select className="h-10 w-full rounded-md border bg-background px-3 text-sm" value={resumeId} onChange={(event) => setResumeId(event.target.value)}>
                  {resumes.map((resume) => <option key={resume.id} value={resume.id}>{resume.title}</option>)}
                </select>
              </div>
              <div className="space-y-2">
                <Label>Job URLs</Label>
                <Textarea
                  className="min-h-52"
                  value={urls}
                  onChange={(event) => setUrls(event.target.value)}
                  placeholder={"https://company.com/jobs/role-1\nhttps://jobs.example.com/role-2"}
                />
                <p className="text-xs text-muted-foreground">Public HTML pages only. First version supports up to 10 URLs per run.</p>
              </div>
              {error && <p className="text-sm text-destructive">{error}</p>}
              <Button className="w-full" disabled={!resumeId || !urls.trim() || submitting}>
                <Play className="mr-2 h-4 w-4" />
                {submitting ? "Starting..." : "Start agent"}
              </Button>
            </form>
          </CardContent>
        </Card>

        <Card>
          <CardHeader><CardTitle>Recent agent runs</CardTitle></CardHeader>
          <CardContent className="space-y-3">
            {runs.map((run) => (
              <Link key={run.id} href={`/agent/${run.id}`} className="flex items-center justify-between rounded-md border p-3 hover:bg-muted">
                <div className="space-y-1">
                  <div className="flex items-center gap-2">
                    <p className="font-medium">Batch job triage</p>
                    <StatusPill status={run.status} />
                  </div>
                  <p className="text-sm text-muted-foreground">
                    {Array.isArray(run.input_json.job_urls) ? run.input_json.job_urls.length : 0} URLs · {new Date(run.created_at).toLocaleString()}
                  </p>
                </div>
                <ExternalLink className="h-4 w-4 text-muted-foreground" />
              </Link>
            ))}
            {!runs.length && (
              <EmptyState icon={Bot} title="No agent runs yet" description="Start with several public job URLs to create your first ranked opportunity list." />
            )}
          </CardContent>
        </Card>
      </div>
    </div>
  );
}
