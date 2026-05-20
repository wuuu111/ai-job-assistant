"use client";

import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { useAuth } from "@/lib/hooks";

export default function SettingsPage() {
  const { user, loading } = useAuth();
  if (loading) return <p>Loading...</p>;
  return (
    <Card>
      <CardHeader><CardTitle>Settings</CardTitle></CardHeader>
      <CardContent className="space-y-3 text-sm">
        <p><span className="font-medium">Email:</span> {user?.email}</p>
        <p><span className="font-medium">Plan:</span> {user?.plan}</p>
        <p><span className="font-medium">Credits:</span> {user?.credits}</p>
      </CardContent>
    </Card>
  );
}
