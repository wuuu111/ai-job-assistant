"use client";

import { useEffect, useState } from "react";
import { Send } from "lucide-react";

import { EmptyState } from "@/components/empty-state";
import { PageHeader } from "@/components/page-header";
import { StatusPill } from "@/components/status-pill";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { api, type Application } from "@/lib/api";
import { useAuth } from "@/lib/hooks";

const statuses = ["saved", "applied", "interviewing", "offer", "rejected", "withdrawn"];

export default function ApplicationsPage() {
  const { loading } = useAuth();
  const [applications, setApplications] = useState<Application[]>([]);

  useEffect(() => {
    void api.listApplications().then(setApplications);
  }, []);

  async function updateStatus(id: string, status: string) {
    await api.updateApplication(id, { status });
    setApplications(await api.listApplications());
  }

  if (loading) return <p>Loading...</p>;

  return (
    <div className="space-y-5">
      <PageHeader
        title="Applications"
        description="Track saved jobs through applied, interview, offer, and rejected statuses."
      />
      <div className="grid gap-4 md:grid-cols-2">
        {applications.map((application) => (
          <Card key={application.id}>
            <CardHeader className="flex flex-row items-center justify-between">
              <CardTitle>Application</CardTitle>
              <StatusPill status={application.status} />
            </CardHeader>
            <CardContent className="space-y-3">
              <p className="text-sm text-muted-foreground">Job ID: {application.job_id}</p>
              <select className="h-10 w-full rounded-md border bg-background px-3 text-sm" value={application.status} onChange={(e) => updateStatus(application.id, e.target.value)}>
                {statuses.map((status) => <option key={status} value={status}>{status}</option>)}
              </select>
              <Button variant="outline" onClick={() => updateStatus(application.id, application.status)}>Save</Button>
            </CardContent>
          </Card>
        ))}
        {!applications.length && (
          <EmptyState
            icon={Send}
            title="No tracked applications"
            description="Open a job detail page and save it as an application to start tracking status."
          />
        )}
      </div>
    </div>
  );
}
