"use client";

import { useState } from "react";
import toast from "react-hot-toast";
import { post } from "@/lib/api";
import { getErrorMessage } from "@/lib/utils";

/**
 * "Send the verification email again" button. The API gives the same answer
 * whether or not the address is registered, so this never reveals who has an account.
 */
export function ResendVerification({ email }: { email: string }) {
  const [busy, setBusy] = useState(false);
  const [sent, setSent] = useState(false);

  const resend = async () => {
    setBusy(true);
    try {
      await post("/auth/resend-verification", { email });
      setSent(true);
      toast.success("If that account needs verifying, a new link is on its way.");
    } catch (err) {
      toast.error(getErrorMessage(err));
    } finally {
      setBusy(false);
    }
  };

  return (
    <button
      type="button"
      onClick={resend}
      disabled={busy || sent}
      className="text-gold-400 hover:text-gold-300 text-sm underline underline-offset-4 disabled:opacity-50 disabled:no-underline"
    >
      {busy ? "Sending…" : sent ? "Email sent. Check your inbox" : "Resend the email"}
    </button>
  );
}
