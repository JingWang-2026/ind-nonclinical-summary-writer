import clsx from "clsx";
import type { ButtonHTMLAttributes, InputHTMLAttributes, ReactNode, SelectHTMLAttributes } from "react";

export function Button({
  className,
  variant = "primary",
  ...props
}: ButtonHTMLAttributes<HTMLButtonElement> & { variant?: "primary" | "secondary" | "danger" }) {
  return (
    <button
      className={clsx(
        "focus-ring inline-flex h-9 items-center justify-center gap-2 rounded-md px-3 text-sm font-medium transition",
        "disabled:cursor-not-allowed disabled:opacity-55",
        variant === "primary" && "bg-brand text-white hover:bg-brand/90",
        variant === "secondary" && "border border-border bg-panel text-ink hover:bg-canvas",
        variant === "danger" && "bg-danger text-white hover:bg-danger/90",
        className
      )}
      {...props}
    />
  );
}

export function Input(props: InputHTMLAttributes<HTMLInputElement>) {
  return (
    <input
      className="focus-ring h-10 w-full rounded-md border border-border bg-panel px-3 text-sm text-ink placeholder:text-muted"
      {...props}
    />
  );
}

export function Select(props: SelectHTMLAttributes<HTMLSelectElement>) {
  return <select className="focus-ring h-10 w-full rounded-md border border-border bg-panel px-3 text-sm text-ink" {...props} />;
}

export function Field({ label, children }: { label: string; children: ReactNode }) {
  return (
    <label className="grid gap-1.5 text-sm font-medium text-ink">
      <span>{label}</span>
      {children}
    </label>
  );
}

export function StatusBadge({ status }: { status: string }) {
  const tone =
    status === "parsed"
      ? "border-emerald-300 bg-emerald-50 text-emerald-800"
      : status === "failed"
        ? "border-red-300 bg-red-50 text-red-800"
        : status === "parsing"
          ? "border-sky-300 bg-sky-50 text-sky-800"
          : "border-border bg-canvas text-muted";
  return <span className={clsx("inline-flex rounded-full border px-2 py-1 text-xs font-medium", tone)}>{status}</span>;
}

export function EmptyState({ title, body }: { title: string; body: string }) {
  return (
    <div className="rounded-lg border border-dashed border-border bg-panel px-6 py-10 text-center">
      <p className="text-sm font-semibold text-ink">{title}</p>
      <p className="mx-auto mt-2 max-w-xl text-sm text-muted">{body}</p>
    </div>
  );
}
