"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { ArrowRight, Bot, BriefcaseBusiness, CheckCircle2, FileText, Sparkles, Upload } from "lucide-react";

import { EmptyState } from "@/components/empty-state";
import { PageHeader } from "@/components/page-header";
import { StatusPill } from "@/components/status-pill";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { api, type AgentRun, type Job, type Resume } from "@/lib/api";
import { useAuth } from "@/lib/hooks";

export default function DashboardPage() {
  const { user, loading } = useAuth();
  const [resumes, setResumes] = useState<Resume[]>([]);
  const [jobs, setJobs] = useState<Job[]>([]);
  const [agentRuns, setAgentRuns] = useState<AgentRun[]>([]);

  useEffect(() => {
    if (!user) return;
    Promise.all([api.listResumes(), api.listJobs(), api.listAgentRuns()]).then(([resumeData, jobData, runData]) => {
      setResumes(resumeData);
      setJobs(jobData);
      setAgentRuns(runData);
    });
  }, [user]);

  if (loading) return <p>Loading...</p>;

  const nextAction =
    resumes.length === 0
      ? { href: "/resumes", label: "Upload resume", icon: Upload }
      : jobs.length === 0
        ? { href: "/jobs/new", label: "Add job", icon: BriefcaseBusiness }
        : { href: "/generate", label: "Generate materials", icon: Sparkles };
  const NextIcon = nextAction.icon;

  return (
    <div className="space-y-6">
      <PageHeader
        title={`Welcome, ${user?.full_name}`}
        description="Manage resumes, job descriptions, match reports, generated writing, and tracked applications from one workspace."
        actions={
          <Button asChild>
            <Link href={nextAction.href}>
              <NextIcon className="mr-2 h-4 w-4" />
              {nextAction.label}
            </Link>
          </Button>
        }
      />

      <div className="grid gap-4 md:grid-cols-4">
        <Card>
          <CardHeader><CardTitle>Credits</CardTitle></CardHeader>
          <CardContent>
            <p className="text-3xl font-semibold">{user?.credits}</p>
            <p className="mt-1 text-sm text-muted-foreground">{user?.plan} plan</p>
          </CardContent>
        </Card>
        <Card>
          <CardHeader><CardTitle>Resumes</CardTitle></CardHeader>
          <CardContent className="flex items-center justify-between">
            <span className="text-3xl font-semibold">{resumes.length}</span>
            <FileText className="h-7 w-7 text-primary" />
          </CardContent>
        </Card>
        <Card>
          <CardHeader><CardTitle>Jobs</CardTitle></CardHeader>
          <CardContent className="flex items-center justify-between">
            <span className="text-3xl font-semibold">{jobs.length}</span>
            <BriefcaseBusiness className="h-7 w-7 text-primary" />
          </CardContent>
        </Card>
        <Card>
          <CardHeader><CardTitle>Agent runs</CardTitle></CardHeader>
          <CardContent className="flex items-center justify-between">
            <span className="text-3xl font-semibold">{agentRuns.length}</span>
            <Bot className="h-7 w-7 text-primary" />
          </CardContent>
        </Card>
      </div>

      <div className="grid gap-4 lg:grid-cols-[1fr_360px]">
        <Card>
          <CardHeader><CardTitle>Workflow</CardTitle></CardHeader>
          <CardContent className="grid gap-3 md:grid-cols-3">
            {[
              { title: "1. Upload resume", href: "/resumes", done: resumes.length > 0 },
              { title: "2. Add job description", href: "/jobs/new", done: jobs.length > 0 },
              { title: "3. Run batch agent", href: "/agent", done: agentRuns.length > 0 }
            ].map((step) => (
              <Link key={step.title} href={step.href} className="rounded-lg border p-4 transition-colors hover:bg-muted">
                <div className="mb-3 flex items-center justify-between">
                  <span className="text-sm font-medium">{step.title}</span>
                  {step.done ? <CheckCircle2 className="h-4 w-4 text-primary" /> : <ArrowRight className="h-4 w-4 text-muted-foreground" />}
                </div>
                <p className="text-sm text-muted-foreground">
                  {step.done ? "Completed for this workspace." : "Open this step to continue setup."}
                </p>
              </Link>
            ))}
          </CardContent>
        </Card>

        <Card>
          <CardHeader><CardTitle>Next best action</CardTitle></CardHeader>
          <CardContent className="space-y-4">
            <p className="text-sm text-muted-foreground">
              {resumes.length === 0
                ? "Start by uploading a resume. Match reports and generations need resume source material."
                : jobs.length === 0
                  ? "Add a job description so the system can extract skills and responsibilities."
                  : "Run the batch agent to rank multiple public job URLs, or generate tailored materials for one saved job."}
            </p>
            <Button className="w-full" asChild>
              <Link href={resumes.length ? "/agent" : nextAction.href}>
                {resumes.length ? <Bot className="mr-2 h-4 w-4" /> : <NextIcon className="mr-2 h-4 w-4" />}
                {resumes.length ? "Run batch agent" : nextAction.label}
              </Link>
            </Button>
          </CardContent>
        </Card>
      </div>

      <div className="grid gap-4 lg:grid-cols-2">
        <Card>
          <CardHeader><CardTitle>Recent resumes</CardTitle></CardHeader>
          <CardContent className="space-y-3">
            {resumes.slice(0, 4).map((resume) => (
              <div key={resume.id} className="flex items-center justify-between rounded-md border p-3">
                <div>
                  <p className="font-medium">{resume.title}</p>
                  <p className="text-sm text-muted-foreground">{new Date(resume.created_at).toLocaleDateString()}</p>
                </div>
                <FileText className="h-4 w-4 text-muted-foreground" />
              </div>
            ))}
            {!resumes.length && (
              <EmptyState icon={FileText} title="No resumes yet" description="Upload one resume to unlock job matching and generation." />
            )}
          </CardContent>
        </Card>

        <Card>
          <CardHeader><CardTitle>Recent jobs</CardTitle></CardHeader>
          <CardContent className="space-y-3">
            {jobs.slice(0, 4).map((job) => (
              <Link key={job.id} href={`/jobs/${job.id}`} className="flex items-center justify-between rounded-md border p-3 hover:bg-muted">
                <div>
                  <p className="font-medium">{job.job_title}</p>
                  <p className="text-sm text-muted-foreground">{job.company_name}</p>
                </div>
                <ArrowRight className="h-4 w-4 text-muted-foreground" />
              </Link>
            ))}
            {!jobs.length && (
              <EmptyState icon={BriefcaseBusiness} title="No jobs yet" description="Paste a job description to build a targeted application workflow." />
            )}
          </CardContent>
        </Card>
      </div>

      <Card>
        <CardHeader><CardTitle>Recent agent runs</CardTitle></CardHeader>
        <CardContent className="space-y-3">
          {agentRuns.slice(0, 4).map((run) => (
            <Link key={run.id} href={`/agent/${run.id}`} className="flex items-center justify-between rounded-md border p-3 hover:bg-muted">
              <div className="space-y-1">
                <div className="flex items-center gap-2">
                  <p className="font-medium">Batch job triage</p>
                  <StatusPill status={run.status} />
                </div>
                <p className="text-sm text-muted-foreground">
                  {Array.isArray(run.input_json.job_urls) ? run.input_json.job_urls.length : 0} URLs
                </p>
              </div>
              <ArrowRight className="h-4 w-4 text-muted-foreground" />
            </Link>
          ))}
          {!agentRuns.length && (
            <EmptyState icon={Bot} title="No agent runs yet" description="Use Batch Agent to triage several public job URLs at once." />
          )}
        </CardContent>
      </Card>
    </div>
  );
}
