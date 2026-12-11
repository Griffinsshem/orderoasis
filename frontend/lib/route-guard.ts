/**
 * Pure helpers for the route-protection middleware and the post-login redirect.
 * Kept free of Next.js imports so they can be unit-tested in plain Node.
 *
 * This is a convenience layer only (no flash of a private page for logged-out
 * visitors). The Flask API verifies every token and stays the real gatekeeper.
 */

/** Pages that need a signed-in user. /cart stays public: guests sign in at checkout. */
export const PROTECTED_PREFIXES = ["/orders", "/profile", "/account", "/dashboard"];

/**
 * Cookies that show a session exists. The refresh token itself is scoped to
 * /api/v1/auth/refresh and never reaches page requests, so its readable
 * companion `csrf_refresh_token` (same lifetime, cleared at logout) stands in
 * for it. Without it, a user would be bounced to login 15 minutes after
 * signing in, when the short-lived access cookie expires.
 */
export const SESSION_COOKIES = ["access_token_cookie", "csrf_refresh_token"];

export function isProtectedPath(pathname: string): boolean {
  return PROTECTED_PREFIXES.some((p) => pathname === p || pathname.startsWith(p + "/"));
}

export function hasSession(hasCookie: (name: string) => boolean): boolean {
  return SESSION_COOKIES.some(hasCookie);
}

/**
 * Accept only same-site relative paths for the `next` parameter, so the login
 * page can't be used to send people to another website.
 */
export function safeNextPath(next: string | null | undefined): string | null {
  if (!next) return null;
  if (!next.startsWith("/")) return null;      // absolute URLs, "javascript:", etc.
  if (next.startsWith("//")) return null;      // protocol-relative: //evil.com
  if (next.includes("\\")) return null;        // "/\evil.com" is treated as "//evil.com" by browsers
  if (/[\u0000-\u001f]/.test(next)) return null;
  if (next.startsWith("/auth/")) return null;  // never loop back into login/register
  return next;
}

export function loginUrlFor(pathname: string, search = ""): string {
  const target = safeNextPath(pathname + search);
  return target ? `/auth/login?next=${encodeURIComponent(target)}` : "/auth/login";
}
