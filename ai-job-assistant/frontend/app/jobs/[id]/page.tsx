"use client";

import { useEffect, useState } from "react";
import { useParams } from "next/navigation";

import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { api, type Job, type MatchReport, type Resume } from "@/lib/api";
import { useAuth } from "@/lib/hooks";

export default function JobDetailPage() {
  const { id } = useParams<{ id: string }>();
  const { loading } = useAuth();
  const [job, setJob] = useState<Job | null>(null);
  const [resumes, setResumes] = useState<Resume[]>([]);
  const [resumeId, setResumeId] = useState("");
  const [report, setReport] = useState<MatchReport | null>(null);
  const [message, setMessage] = useState("");

  useEffect(() => {
    Promise.all([api.getJob(id), api.listResumes()]).then(([jobData, resumeData]) => {
      setJob(jobData);
      setResumes(resumeData);
      setResumeId(resumeData[0]?.id || "");
    });
  }, [id]);

  async function runMatch() {
    if (!resumeId) return;
    setMessage("Running match...");
    const result = await api.runMatch({ resume_id: resumeId, job_id: id });
    setReport(result);
    setMessage("");
  }

  async function track() {
    setMessage("Saving application...");
    await api.createApplication({ job_id: id, status: "saved" });
    setMessage("Application saved");
  }

  if (loading || !job) return <p>Loading...</p>;

  return (
    <div className="space-y-5">
      <div className="flex flex-col justify-between gap-3 sm:flex-row sm:items-start">
        <div>
          <h1 className="text-2xl font-semibold">{job.job_title}</h1>
          <p className="text-sm text-muted-foreground">{job.company_name} {job.location ? `- ${job.location}` : ""}</p>
        </div>
        <Button variant="outline" onClick={track}>Track application</Button>
      </div>
      <div className="grid gap-4 lg:grid-cols-[1fr_360px]">
        <Card>
          <CardHeader><CardTitle>Job description</CardTitle></CardHeader>
          <CardContent>
            <pre className="whitespace-pre-wrap text-sm leading-6">{job.raw_jd}</pre>
          </CardContent>
        </Card>
        <div className="space-y-4">
          <Card>
            <CardHeader><CardTitle>Detected fit signals</CardTitle></CardHeader>
            <CardContent className="space-y-3 text-sm">
              <p><span className="font-medium">Required:</span> {job.required_skills.join(", ") || "None detected"}</p>
              <p><span className="font-medium">Preferred:</span> {job.preferred_skills.join(", ") || "None detected"}</p>
            </CardContent>
          </Card>
          <Card>
            <CardHeader><CardTitle>Match analysis</CardTitle></CardHeader>
            <CardContent className="space-y-3">
              <select className="h-10 w-full rounded-md border bg-background px-3 text-sm" value={resumeId} onChange={(e) => setResumeId(e.target.value)}>
                {resumes.map((resume) => <option key={resume.id} value={resume.id}>{resume.title}</option>)}
              </select>
              <Button className="w-full" onClick={runMatch} disabled={!resumeId}>Run match</Button>
              {message && <p className="text-sm text-muted-foreground">{message}</p>}
              {report && (
                <div className="space-y-3 text-sm">
                  <p className="text-3xl font-semibold">{report.match_score}%</p>
                  <p><span className="font-medium">Strengths:</span> {report.strengths.join(" ")}</p>
                  <p><span className="font-medium">Missing:</span> {report.missing_keywords.join(", ") || "None"}</p>
                  <p><span className="font-medium">Suggestions:</span> {report.suggestions.join(" ")}</p>
                </div>
              )}
            </CardContent>
          </Card>
        </div>
      </div>
    </div>
  );
}
