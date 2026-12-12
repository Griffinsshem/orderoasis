"use client";

import { useEffect } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { useForm } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import { z } from "zod";
import { useMutation, useQuery } from "@tanstack/react-query";
import toast from "react-hot-toast";
import { Footer } from "@/components/layout/footer";
import { get, patch } from "@/lib/api";
import { getErrorMessage, formatDate } from "@/lib/utils";
import type { User } from "@/lib/types";
import { useAuth } from "@/store/auth";

const schema = z.object({
  first_name: z.string().trim().min(1, "First name required").max(50),
  last_name:  z.string().trim().min(1, "Last name required").max(50),
  phone:      z.string().trim().optional(),
});
type FormData = z.infer<typeof schema>;

const input =
  "w-full bg-white/5 border border-white/10 rounded-lg px-3 py-2.5 text-sm text-white placeholder:text-white/25 focus:outline-none focus:border-gold-500/50 transition-colors";

export default function ProfilePage() {
  const router  = useRouter();
  const isAuth  = useAuth(s => s.user !== null);
  const hydrated = useAuth(s => s.hasHydrated);
  const setUser = useAuth(s => s.setUser);

  useEffect(() => {
    // Wait until the saved login state has loaded; before that, isAuth is always false.
    if (hydrated && !isAuth) router.push("/auth/login");
  }, [hydrated, isAuth, router]);

  const { data: profile, isLoading, isError } = useQuery({
    queryKey: ["profile"],
    queryFn: () => get<User>("/users/profile"),
    enabled: isAuth,
  });

  const { register, handleSubmit, reset, formState: { errors, isDirty } } = useForm<FormData>({
    resolver: zodResolver(schema),
  });

  useEffect(() => {
    if (profile) {
      reset({
        first_name: profile.first_name ?? "",
        last_name:  profile.last_name ?? "",
        phone:      profile.phone ?? "",
      });
    }
  }, [profile, reset]);

  const save = useMutation({
    mutationFn: (data: FormData) =>
      patch<User>("/users/profile", {
        first_name: data.first_name,
        last_name:  data.last_name,
        ...(data.phone ? { phone: data.phone } : {}),
      }),
    onSuccess: (user) => {
      setUser(user);
      reset({
        first_name: user.first_name ?? "",
        last_name:  user.last_name ?? "",
        phone:      user.phone ?? "",
      });
      toast.success("Profile updated");
    },
    onError: (err) => toast.error(getErrorMessage(err)),
  });

  return (
    <>
      <main className="min-h-screen bg-obsidian-950 pt-24 pb-20">
        <div className="max-w-2xl mx-auto px-6">
          <h1 className="font-display font-bold text-3xl mb-8">Your profile</h1>

          {isLoading && <div className="card-glass rounded-2xl h-72 animate-pulse" />}

          {isError && (
            <p className="text-white/50">We couldn&apos;t load your profile. Please refresh and try again.</p>
          )}

          {profile && (
            <form onSubmit={handleSubmit((d) => save.mutate(d))} className="card-glass p-6 space-y-5">
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
                <div>
                  <label htmlFor="first_name" className="block text-xs text-white/50 mb-1.5 font-medium">First name</label>
                  <input id="first_name" {...register("first_name")} autoComplete="given-name" className={input} />
                  {errors.first_name && <p className="text-red-400 text-xs mt-1">{errors.first_name.message}</p>}
                </div>
                <div>
                  <label htmlFor="last_name" className="block text-xs text-white/50 mb-1.5 font-medium">Last name</label>
                  <input id="last_name" {...register("last_name")} autoComplete="family-name" className={input} />
                  {errors.last_name && <p className="text-red-400 text-xs mt-1">{errors.last_name.message}</p>}
                </div>
              </div>

              <div>
                <label htmlFor="email" className="block text-xs text-white/50 mb-1.5 font-medium">Email</label>
                <input id="email" value={profile.email} readOnly className={`${input} opacity-60 cursor-not-allowed`} />
                <p className="text-white/30 text-xs mt-1">
                  {profile.is_email_verified ? "Verified" : "Not verified yet"}
                </p>
              </div>

              <div>
                <label htmlFor="phone" className="block text-xs text-white/50 mb-1.5 font-medium">Phone</label>
                <input id="phone" {...register("phone")} type="tel" autoComplete="tel" placeholder="+254 7XX XXX XXX" className={input} />
                {errors.phone && <p className="text-red-400 text-xs mt-1">{errors.phone.message}</p>}
              </div>

              <div className="flex items-center justify-between pt-2">
                <p className="text-white/30 text-xs">
                  {profile.created_at ? `Member since ${formatDate(profile.created_at)}` : ""}
                </p>
                <button type="submit" disabled={!isDirty || save.isPending} className="btn-gold disabled:opacity-50">
                  {save.isPending ? "Saving…" : "Save changes"}
                </button>
              </div>
            </form>
          )}

          <p className="text-white/40 text-sm mt-6">
            Looking for password or two-factor settings?{" "}
            <Link href="/account/settings" className="text-gold-400 hover:text-gold-300 transition-colors">
              Account settings
            </Link>
          </p>
        </div>
      </main>
      <Footer />
    </>
  );
}
