"use client";

import { FormEvent, useState } from "react";
import { useRouter } from "next/navigation";

import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Textarea } from "@/components/ui/textarea";
import { api } from "@/lib/api";
import { useAuth } from "@/lib/hooks";

export default function NewJobPage() {
  const router = useRouter();
  const { loading } = useAuth();
  const [error, setError] = useState("");
  const [form, setForm] = useState({ company_name: "", job_title: "", location: "", job_url: "", raw_jd: "" });

  async function onSubmit(event: FormEvent) {
    event.preventDefault();
    setError("");
    try {
      const job = await api.createJob(form);
      router.push(`/jobs/${job.id}`);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not create job");
    }
  }

  if (loading) return <p>Loading...</p>;

  return (
    <Card>
      <CardHeader><CardTitle>Add job description</CardTitle></CardHeader>
      <CardContent>
        <form onSubmit={onSubmit} className="grid gap-4 md:grid-cols-2">
          <div className="space-y-2">
            <Label>Company</Label>
            <Input value={form.company_name} onChange={(e) => setForm({ ...form, company_name: e.target.value })} required />
          </div>
          <div className="space-y-2">
            <Label>Role</Label>
            <Input value={form.job_title} onChange={(e) => setForm({ ...form, job_title: e.target.value })} required />
          </div>
          <div className="space-y-2">
            <Label>Location</Label>
            <Input value={form.location} onChange={(e) => setForm({ ...form, location: e.target.value })} />
          </div>
          <div className="space-y-2">
            <Label>Job URL</Label>
            <Input value={form.job_url} onChange={(e) => setForm({ ...form, job_url: e.target.value })} />
          </div>
          <div className="space-y-2 md:col-span-2">
            <Label>Job description</Label>
            <Textarea className="min-h-72" value={form.raw_jd} onChange={(e) => setForm({ ...form, raw_jd: e.target.value })} required />
          </div>
          {error && <p className="text-sm text-destructive md:col-span-2">{error}</p>}
          <Button className="md:col-span-2">Save job</Button>
        </form>
      </CardContent>
    </Card>
  );
}
