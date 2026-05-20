"use client";

import { FormEvent, useEffect, useState } from "react";

import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Textarea } from "@/components/ui/textarea";
import { api } from "@/lib/api";
import { useAuth } from "@/lib/hooks";

export default function ProfilePage() {
  const { loading } = useAuth();
  const [status, setStatus] = useState("");
  const [form, setForm] = useState({
    school: "",
    major: "",
    degree: "",
    graduation_year: "",
    target_roles: "",
    target_locations: "",
    skills: "",
    career_summary: ""
  });

  useEffect(() => {
    api.getProfile().then((profile) => {
      if (!profile) return;
      setForm({
        school: String(profile.school || ""),
        major: String(profile.major || ""),
        degree: String(profile.degree || ""),
        graduation_year: String(profile.graduation_year || ""),
        target_roles: Array.isArray(profile.target_roles) ? profile.target_roles.join(", ") : "",
        target_locations: Array.isArray(profile.target_locations) ? profile.target_locations.join(", ") : "",
        skills: Array.isArray(profile.skills) ? profile.skills.join(", ") : "",
        career_summary: String(profile.career_summary || "")
      });
    });
  }, []);

  async function onSubmit(event: FormEvent) {
    event.preventDefault();
    setStatus("Saving...");
    await api.updateProfile({
      ...form,
      graduation_year: form.graduation_year ? Number(form.graduation_year) : null,
      target_roles: form.target_roles.split(",").map((item) => item.trim()).filter(Boolean),
      target_locations: form.target_locations.split(",").map((item) => item.trim()).filter(Boolean),
      skills: form.skills.split(",").map((item) => item.trim()).filter(Boolean)
    });
    setStatus("Saved");
  }

  if (loading) return <p>Loading...</p>;

  return (
    <Card>
      <CardHeader><CardTitle>Profile</CardTitle></CardHeader>
      <CardContent>
        <form onSubmit={onSubmit} className="grid gap-4 md:grid-cols-2">
          {(["school", "major", "degree", "graduation_year", "target_roles", "target_locations", "skills"] as const).map((field) => (
            <div key={field} className="space-y-2">
              <Label>{field.replaceAll("_", " ")}</Label>
              <Input value={form[field]} onChange={(e) => setForm({ ...form, [field]: e.target.value })} />
            </div>
          ))}
          <div className="space-y-2 md:col-span-2">
            <Label>Career summary</Label>
            <Textarea value={form.career_summary} onChange={(e) => setForm({ ...form, career_summary: e.target.value })} />
          </div>
          <div className="flex items-center gap-3 md:col-span-2">
            <Button>Save profile</Button>
            <span className="text-sm text-muted-foreground">{status}</span>
          </div>
        </form>
      </CardContent>
    </Card>
  );
}
