"use client";

import { useState } from "react";
import toast from "react-hot-toast";
import { get, post } from "@/lib/api";
import { useAuth } from "@/store/auth";
import { safeNextPath } from "@/lib/route-guard";
import { getErrorMessage } from "@/lib/utils";
import type { User } from "@/lib/types";

/**
 * "Try the demo": one click signs the visitor in as a shared demo account.
 * No password is stored in or sent from the browser. The server decides who
 * the visitor becomes. Shown only when NEXT_PUBLIC_DEMO_LOGIN=1.
 */
type Role = "customer" | "owner";

const ROLES: { role: Role; label: string; hint: string; destination: string }[] = [
  { role: "customer", label: "Browse as a customer", hint: "Order food, track orders", destination: "/restaurants" },
  { role: "owner", label: "Explore the owner dashboard", hint: "Manage a restaurant and its orders", destination: "/dashboard" },
];

export function DemoLogin() {
  const setUser = useAuth((s) => s.setUser);
  const [busy, setBusy] = useState<Role | null>(null);

  if (process.env.NEXT_PUBLIC_DEMO_LOGIN !== "1") return null;

  const enter = async (role: Role, destination: string) => {
    setBusy(role);
    try {
      await post("/auth/demo-login", { role });
      const user = await get<User>("/auth/me");
      setUser(user);
      const next = safeNextPath(new URLSearchParams(window.location.search).get("next"));
      // Full page load, same reason as the normal sign-in (see the login page).
      window.location.assign(role === "customer" ? next ?? destination : destination);
    } catch (err: unknown) {
      toast.error(getErrorMessage(err) || "The demo is not available right now.");
      setBusy(null);
    }
  };

  return (
    <section aria-labelledby="demo-heading" className="card-glass p-4 mt-6 space-y-3">
      <div>
        <h2 id="demo-heading" className="font-display font-bold text-sm text-gradient-gold">
          Just looking? Try the demo
        </h2>
        <p className="text-white/40 text-xs mt-1">
          One click, no sign-up. It&rsquo;s a shared account, so account settings are locked
          and anything you create is visible to other visitors. Please don&rsquo;t enter personal details.
        </p>
      </div>
      <div className="grid gap-2">
        {ROLES.map(({ role, label, hint, destination }) => (
          <button
            key={role}
            type="button"
            disabled={busy !== null}
            onClick={() => enter(role, destination)}
            className="w-full text-left rounded-lg border border-white/10 bg-white/5 hover:border-gold-500/40 px-3 py-2.5 transition-colors disabled:opacity-50"
          >
            <span className="block text-sm text-white">
              {busy === role ? "Signing you in…" : label}
            </span>
            <span className="block text-xs text-white/40">{hint}</span>
          </button>
        ))}
      </div>
    </section>
  );
}
