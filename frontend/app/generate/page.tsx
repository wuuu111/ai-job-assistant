"use client";

import { FormEvent, useEffect, useState } from "react";
import ReactMarkdown from "react-markdown";
import { Clipboard, Sparkles } from "lucide-react";

import { PageHeader } from "@/components/page-header";
import { StatusPill } from "@/components/status-pill";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { api, type Generation, type Job, type Resume } from "@/lib/api";
import { useAuth } from "@/lib/hooks";

const types = [
  "cover_letter",
  "resume_bullets",
  "why_company",
  "why_role",
  "interview_qa",
  "linkedin_message",
  "application_answer",
  "follow_up_email"
];

export default function GeneratePage() {
  const { loading } = useAuth();
  const [resumes, setResumes] = useState<Resume[]>([]);
  const [jobs, setJobs] = useState<Job[]>([]);
  const [form, setForm] = useState({ resume_id: "", job_id: "", type: "cover_letter" });
  const [generation, setGeneration] = useState<Generation | null>(null);
  const [error, setError] = useState("");

  useEffect(() => {
    Promise.all([api.listResumes(), api.listJobs()]).then(([resumeData, jobData]) => {
      setResumes(resumeData);
      setJobs(jobData);
      setForm((current) => ({
        ...current,
        resume_id: current.resume_id || resumeData[0]?.id || "",
        job_id: current.job_id || jobData[0]?.id || ""
      }));
    });
  }, []);

  useEffect(() => {
    if (!generation || generation.status === "success" || generation.status === "failed") return;
    const timer = window.setInterval(async () => {
      const next = await api.getGeneration(generation.id);
      setGeneration(next);
      if (next.status === "success" || next.status === "failed") window.clearInterval(timer);
    }, 2000);
    return () => window.clearInterval(timer);
  }, [generation]);

  async function onSubmit(event: FormEvent) {
    event.preventDefault();
    setError("");
    setGeneration(null);
    try {
      const created = await api.createGeneration(form);
      setGeneration({ id: created.generation_id, status: "pending", resume_id: form.resume_id, job_id: form.job_id, type: form.type, created_at: new Date().toISOString() });
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not start generation");
    }
  }

  if (loading) return <p>Loading...</p>;

  return (
    <div className="space-y-5">
      <PageHeader
        title="Generate"
        description="Create tailored cover letters, resume bullets, outreach messages, and interview prep from a selected resume and job."
      />
      <div className="grid gap-5 lg:grid-cols-[360px_1fr]">
        <Card>
          <CardHeader><CardTitle>Generation setup</CardTitle></CardHeader>
          <CardContent>
            <form onSubmit={onSubmit} className="space-y-4">
              <select className="h-10 w-full rounded-md border bg-background px-3 text-sm" value={form.resume_id} onChange={(e) => setForm({ ...form, resume_id: e.target.value })}>
                {resumes.map((resume) => <option key={resume.id} value={resume.id}>{resume.title}</option>)}
              </select>
              <select className="h-10 w-full rounded-md border bg-background px-3 text-sm" value={form.job_id} onChange={(e) => setForm({ ...form, job_id: e.target.value })}>
                {jobs.map((job) => <option key={job.id} value={job.id}>{job.company_name} - {job.job_title}</option>)}
              </select>
              <select className="h-10 w-full rounded-md border bg-background px-3 text-sm" value={form.type} onChange={(e) => setForm({ ...form, type: e.target.value })}>
                {types.map((type) => <option key={type} value={type}>{type.replaceAll("_", " ")}</option>)}
              </select>
              {error && <p className="text-sm text-destructive">{error}</p>}
              <Button className="w-full" disabled={!form.resume_id || !form.job_id}>
                <Sparkles className="mr-2 h-4 w-4" />
                Start generation
              </Button>
            </form>
          </CardContent>
        </Card>
        <Card>
          <CardHeader className="flex flex-row items-center justify-between">
            <div className="space-y-1">
              <CardTitle>Result</CardTitle>
              {generation && <StatusPill status={generation.status} />}
            </div>
            {generation?.output && (
              <Button variant="outline" size="sm" onClick={() => navigator.clipboard.writeText(generation.output || "")}>
                <Clipboard className="mr-2 h-4 w-4" />
                Copy
              </Button>
            )}
          </CardHeader>
          <CardContent>
            {!generation && <p className="text-sm text-muted-foreground">Choose a resume, job, and output type to begin.</p>}
            {generation && generation.status !== "success" && generation.status !== "failed" && (
              <p className="text-sm text-muted-foreground">Checking every 2 seconds while the worker runs.</p>
            )}
            {generation?.status === "failed" && <p className="text-sm text-destructive">{generation.error_message || "Generation failed"}</p>}
            {generation?.output && <div className="prose prose-sm max-w-none"><ReactMarkdown>{generation.output}</ReactMarkdown></div>}
          </CardContent>
        </Card>
      </div>
    </div>
  );
}
