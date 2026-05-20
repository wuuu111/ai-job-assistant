import { cn } from "@/lib/utils";

const toneByStatus: Record<string, string> = {
  saved: "bg-muted text-muted-foreground",
  applied: "bg-primary/10 text-primary",
  interviewing: "bg-amber-100 text-amber-800",
  offer: "bg-emerald-100 text-emerald-800",
  rejected: "bg-destructive/10 text-destructive",
  withdrawn: "bg-muted text-muted-foreground",
  pending: "bg-muted text-muted-foreground",
  running: "bg-amber-100 text-amber-800",
  success: "bg-emerald-100 text-emerald-800",
  failed: "bg-destructive/10 text-destructive"
};

export function StatusPill({ status, className }: { status: string; className?: string }) {
  return (
    <span className={cn("inline-flex rounded-md px-2 py-1 text-xs font-medium", toneByStatus[status] || toneByStatus.saved, className)}>
      {status.replaceAll("_", " ")}
    </span>
  );
}
