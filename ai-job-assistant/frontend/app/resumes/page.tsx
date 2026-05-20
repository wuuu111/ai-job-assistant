"use client";

import { FormEvent, useEffect, useState } from "react";
import { FileText, Upload } from "lucide-react";

import { EmptyState } from "@/components/empty-state";
import { PageHeader } from "@/components/page-header";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { api, type Resume } from "@/lib/api";
import { useAuth } from "@/lib/hooks";

export default function ResumesPage() {
  const { loading } = useAuth();
  const [resumes, setResumes] = useState<Resume[]>([]);
  const [file, setFile] = useState<File | null>(null);
  const [title, setTitle] = useState("");
  const [message, setMessage] = useState("");

  useEffect(() => {
    void api.listResumes().then(setResumes);
  }, []);

  async function onSubmit(event: FormEvent) {
    event.preventDefault();
    if (!file) return;
    setMessage("Uploading...");
    const data = new FormData();
    data.append("file", file);
    if (title) data.append("title", title);
    await api.uploadResume(data);
    setFile(null);
    setTitle("");
    setMessage("Uploaded");
    setResumes(await api.listResumes());
  }

  if (loading) return <p>Loading...</p>;

  return (
    <div className="space-y-6">
      <PageHeader
        title="Resumes"
        description="Upload source resumes for parsing, match reports, and tailored generation."
      />
      <Card>
        <CardHeader><CardTitle>Upload resume</CardTitle></CardHeader>
        <CardContent>
          <form onSubmit={onSubmit} className="grid gap-4 md:grid-cols-[1fr_1fr_auto] md:items-end">
            <div className="space-y-2">
              <Label>Title</Label>
              <Input value={title} onChange={(e) => setTitle(e.target.value)} placeholder="Software internship resume" />
            </div>
            <div className="space-y-2">
              <Label>File</Label>
              <Input type="file" accept=".pdf,.docx,.txt,.md" onChange={(e) => setFile(e.target.files?.[0] || null)} />
            </div>
            <Button disabled={!file}>
              <Upload className="mr-2 h-4 w-4" />
              Upload
            </Button>
          </form>
          {message && <p className="mt-3 text-sm text-muted-foreground">{message}</p>}
        </CardContent>
      </Card>
      <div className="grid gap-4 md:grid-cols-2">
        {resumes.map((resume) => (
          <Card key={resume.id}>
            <CardHeader><CardTitle>{resume.title}</CardTitle></CardHeader>
            <CardContent>
              <p className="text-sm text-muted-foreground">
                Skills: {Array.isArray(resume.parsed_json.skills) ? (resume.parsed_json.skills as string[]).join(", ") : "Not detected"}
              </p>
            </CardContent>
          </Card>
        ))}
        {!resumes.length && (
          <EmptyState
            icon={FileText}
            title="No resumes uploaded"
            description="Upload a PDF, DOCX, TXT, or Markdown resume to start matching against job descriptions."
          />
        )}
      </div>
    </div>
  );
}
