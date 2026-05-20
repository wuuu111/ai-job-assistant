"use client";

import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { Bot, BriefcaseBusiness, FileText, Home, LogOut, Send, Settings, Sparkles, User } from "lucide-react";

import { Button } from "@/components/ui/button";
import { clearToken } from "@/lib/api";
import { cn } from "@/lib/utils";

const nav = [
  { href: "/dashboard", label: "Dashboard", icon: Home },
  { href: "/profile", label: "Profile", icon: User },
  { href: "/resumes", label: "Resumes", icon: FileText },
  { href: "/jobs", label: "Jobs", icon: BriefcaseBusiness },
  { href: "/agent", label: "Batch Agent", icon: Bot },
  { href: "/generate", label: "Generate", icon: Sparkles },
  { href: "/applications", label: "Applications", icon: Send },
  { href: "/settings", label: "Settings", icon: Settings }
];

export function AppShell({ children }: { children: React.ReactNode }) {
  const pathname = usePathname();
  const router = useRouter();
  const isAuth = pathname === "/login" || pathname === "/register";

  if (isAuth) return <>{children}</>;

  return (
    <div className="min-h-screen lg:grid lg:grid-cols-[248px_1fr]">
      <aside className="border-r bg-card px-4 py-5 lg:sticky lg:top-0 lg:h-screen">
        <Link href="/dashboard" className="mb-6 flex items-center gap-2 font-semibold">
          <Sparkles className="h-5 w-5 text-primary" />
          ApplyAI Assistant
        </Link>
        <nav className="flex gap-2 overflow-x-auto lg:block lg:space-y-1">
          {nav.map((item) => {
            const Icon = item.icon;
            const active = pathname === item.href || pathname.startsWith(`${item.href}/`);
            return (
              <Link
                key={item.href}
                href={item.href}
                className={cn(
                  "flex shrink-0 items-center gap-2 rounded-md px-3 py-2 text-sm text-muted-foreground hover:bg-muted hover:text-foreground",
                  active && "bg-muted text-foreground"
                )}
              >
                <Icon className="h-4 w-4" />
                {item.label}
              </Link>
            );
          })}
        </nav>
        <Button
          className="mt-6 w-full"
          variant="outline"
          onClick={() => {
            clearToken();
            router.push("/login");
          }}
        >
          <LogOut className="mr-2 h-4 w-4" />
          Sign out
        </Button>
      </aside>
      <main className="mx-auto w-full max-w-7xl px-4 py-6 lg:px-8">{children}</main>
    </div>
  );
}
