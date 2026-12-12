"use client";

import { Suspense, useEffect, useRef, useState } from "react";
import Link from "next/link";
import { useSearchParams } from "next/navigation";
import { Mail } from "lucide-react";
import { get } from "@/lib/api";
import { getErrorCode } from "@/lib/utils";
import { AuthShell, authInput } from "@/components/auth/auth-shell";
import { ResendVerification } from "@/components/auth/resend-verification";

type Status = "checking" | "verified" | "already" | "failed";

function VerifyEmail() {
  const token = useSearchParams().get("token") ?? "";
  const [status, setStatus] = useState<Status>(token ? "checking" : "failed");
  const [email, setEmail] = useState("");
  // React runs effects twice in development; a verification link must only be used once.
  const started = useRef(false);

  useEffect(() => {
    if (!token || started.current) return;
    started.current = true;
    get("/auth/verify-email", { token })
      .then(() => setStatus("verified"))
      .catch((err) => setStatus(getErrorCode(err) === "already_verified" ? "already" : "failed"));
  }, [token]);

  if (status === "checking") {
    return (
      <AuthShell title="Verifying your email" subtitle="One moment…">
        <div className="flex justify-center py-4" role="status" aria-live="polite">
          <div className="h-8 w-8 animate-spin rounded-full border-2 border-white/10 border-t-amber-400" />
        </div>
      </AuthShell>
    );
  }

  if (status === "verified" || status === "already") {
    return (
      <AuthShell
        title={status === "verified" ? "Email verified" : "Already verified"}
        subtitle={status === "verified" ? "Your account is ready" : "This account is already active"}
      >
        <Link href="/auth/login" className="btn-gold w-full block text-center">Sign in</Link>
      </AuthShell>
    );
  }

  const looksLikeEmail = /^\S+@\S+\.\S+$/.test(email.trim());
  return (
    <AuthShell title="This link can't be used" subtitle="It may have expired or be incomplete">
      <p className="text-sm text-white/70">
        Verification links expire after 24 hours. Enter your email and we will send a fresh one.
      </p>
      <div>
        <label htmlFor="email" className="block text-xs text-white/50 mb-1.5 font-medium">Email</label>
        <div className="relative">
          <Mail size={14} className="absolute left-3 top-1/2 -translate-y-1/2 text-white/30" />
          <input
            id="email"
            type="email"
            autoComplete="email"
            placeholder="you@example.com"
            value={email}
            onChange={(e) => setEmail(e.target.value)}
            className={`${authInput} pl-9`}
          />
        </div>
      </div>
      {looksLikeEmail && <ResendVerification email={email.trim()} />}
    </AuthShell>
  );
}

export default function VerifyEmailPage() {
  return (
    <Suspense fallback={null}>
      <VerifyEmail />
    </Suspense>
  );
}
