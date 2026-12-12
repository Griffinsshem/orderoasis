import { clsx, type ClassValue } from "clsx";
import { twMerge } from "tailwind-merge";

/** Merge Tailwind classes safely */
export function cn(...inputs: ClassValue[]) {
  return twMerge(clsx(inputs));
}

/** Format KES currency */
export function formatPrice(amount: number): string {
  return new Intl.NumberFormat("en-KE", {
    style: "currency",
    currency: "KES",
    minimumFractionDigits: 0,
    maximumFractionDigits: 0,
  }).format(amount);
}

/** Format date/time for Nairobi EAT */
export function formatDate(iso: string): string {
  return new Intl.DateTimeFormat("en-KE", {
    timeZone: "Africa/Nairobi",
    day: "numeric",
    month: "short",
    year: "numeric",
    hour: "2-digit",
    minute: "2-digit",
  }).format(new Date(iso));
}

/** Truncate string with ellipsis */
export function truncate(str: string, length = 80): string {
  return str.length > length ? str.slice(0, length).trimEnd() + "…" : str;
}

/** Get star rating display */
export function ratingToStars(rating: number): string {
  return "★".repeat(Math.round(rating)) + "☆".repeat(5 - Math.round(rating));
}

/** Extract axios error message */
/** Machine-readable reason sent by the API (for example "email_not_verified"). */
export function getErrorCode(err: unknown): string | undefined {
  const e = err as { response?: { data?: { code?: unknown } } } | null;
  const code = e?.response?.data?.code;
  return typeof code === "string" ? code : undefined;
}

export function getErrorMessage(err: unknown): string {
  if (err && typeof err === "object" && "response" in err) {
    const e = err as {
      response?: { data?: { error?: string; message?: string; errors?: Record<string, unknown> } };
    };
    const d = e.response?.data;
    if (d?.error) return d.error;
    if (d?.message) return d.message;
    if (d?.errors) {
      const first = Object.values(d.errors).flat()[0];
      if (typeof first === "string") return first;
    }
    return "An error occurred.";
  }
  if (err instanceof Error) return err.message;
  return "An error occurred.";
}

/** Order status display label + colour */
export const STATUS_META: Record<
  string,
  { label: string; color: string; bg: string }
> = {
  pending:    { label: "Pending",     color: "text-yellow-400", bg: "bg-yellow-400/10" },
  confirmed:  { label: "Confirmed",   color: "text-blue-400",   bg: "bg-blue-400/10"   },
  preparing:  { label: "Preparing",   color: "text-orange-400", bg: "bg-orange-400/10" },
  out_for_delivery: { label: "On the way", color: "text-purple-400", bg: "bg-purple-400/10" },
  delivered:  { label: "Delivered",   color: "text-emerald-400",bg: "bg-emerald-400/10"},
  cancelled:  { label: "Cancelled",   color: "text-red-400",    bg: "bg-red-400/10"    },
  refunded:   { label: "Refunded",    color: "text-white/60",   bg: "bg-white/5"       },
};

/** Display helpers that tolerate partially-populated or stale persisted users. */
export function userFirstName(u: { first_name?: string; email: string }): string {
  return u.first_name?.trim() || u.email.split("@")[0];
}
export function userInitial(u: { first_name?: string; email: string }): string {
  return userFirstName(u)[0]?.toUpperCase() ?? "?";
}
