"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { BriefcaseBusiness, Plus } from "lucide-react";

import { EmptyState } from "@/components/empty-state";
import { PageHeader } from "@/components/page-header";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { api, type Job } from "@/lib/api";
import { useAuth } from "@/lib/hooks";

export default function JobsPage() {
  const { loading } = useAuth();
  const [jobs, setJobs] = useState<Job[]>([]);

  useEffect(() => {
    api.listJobs().then(setJobs);
  }, []);

  if (loading) return <p>Loading...</p>;

  return (
    <div className="space-y-5">
      <PageHeader
        title="Jobs"
        description="Save job descriptions, extract skills and responsibilities, and compare them with resumes."
        actions={
          <Button asChild>
            <Link href="/jobs/new"><Plus className="mr-2 h-4 w-4" />Add job</Link>
          </Button>
        }
      />
      <div className="grid gap-4 md:grid-cols-2">
        {jobs.map((job) => (
          <Card key={job.id}>
            <CardHeader><CardTitle>{job.job_title}</CardTitle></CardHeader>
            <CardContent className="space-y-3">
              <p className="text-sm text-muted-foreground">{job.company_name} {job.location ? `- ${job.location}` : ""}</p>
              <p className="text-sm">Required: {job.required_skills.join(", ") || "No skills detected"}</p>
              <Button variant="outline" asChild><Link href={`/jobs/${job.id}`}>View details</Link></Button>
            </CardContent>
          </Card>
        ))}
        {!jobs.length && (
          <EmptyState
            icon={BriefcaseBusiness}
            title="No jobs saved"
            description="Create your first job from a pasted JD to unlock matching and generation."
            action={<Button asChild><Link href="/jobs/new">Add job</Link></Button>}
          />
        )}
      </div>
    </div>
  );
}
