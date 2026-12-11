import { NextResponse, type NextRequest } from "next/server";
import { hasSession, isProtectedPath, loginUrlFor } from "@/lib/route-guard";

export function middleware(req: NextRequest) {
  const { pathname, search } = req.nextUrl;
  if (!isProtectedPath(pathname)) return NextResponse.next();

  if (hasSession((name) => req.cookies.has(name))) return NextResponse.next();

  const url = req.nextUrl.clone();
  const target = loginUrlFor(pathname, search);
  url.pathname = target.split("?")[0];
  url.search = target.includes("?") ? "?" + target.split("?")[1] : "";
  return NextResponse.redirect(url);
}

export const config = {
  matcher: ["/orders/:path*", "/profile/:path*", "/account/:path*", "/dashboard/:path*"],
};
