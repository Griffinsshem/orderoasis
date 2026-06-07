/**
 * middleware.ts — Next.js Route Protection
 * -----------------------------------------
 * Runs on the EDGE (before page renders) for every request.
 * Protects dashboard routes — redirects unauthenticated users to /login.
 * Redirects authenticated users away from /login and /register.
 */

import { NextResponse } from 'next/server'
import type { NextRequest } from 'next/server'

const PROTECTED_ROUTES = [
  '/dashboard',
  '/customer',
  '/restaurant',
  '/admin',
  '/orders',
  '/profile',
]

const AUTH_ROUTES = ['/login', '/register']

const ROLE_ROUTES: Record<string, string[]> = {
  '/admin': ['admin'],
  '/restaurant': ['restaurant_owner', 'admin'],
}

export function middleware(request: NextRequest) {
  const { pathname } = request.nextUrl

  const accessToken = request.cookies.get('access_token_cookie')
  const isAuthenticated = !!accessToken

  // ── PROTECT DASHBOARD ROUTES ── 
  const isProtectedRoute = PROTECTED_ROUTES.some(route =>
    pathname.startsWith(route)
  )

  if (isProtectedRoute && !isAuthenticated) {
    const loginUrl = new URL('/login', request.url)
    loginUrl.searchParams.set('redirect', pathname)
    return NextResponse.redirect(loginUrl)
  }

  const isAuthRoute = AUTH_ROUTES.some(route => pathname.startsWith(route))

  if (isAuthRoute && isAuthenticated) {
    return NextResponse.redirect(new URL('/customer', request.url))
  }

  const response = NextResponse.next()

  response.headers.set('X-Content-Type-Options', 'nosniff')
  response.headers.set('X-Frame-Options', 'DENY')
  response.headers.set('X-XSS-Protection', '1; mode=block')
  response.headers.set('Referrer-Policy', 'strict-origin-when-cross-origin')

  return response
}

export const config = {
  matcher: [
    '/((?!_next/static|_next/image|favicon.ico|public/).*)',
  ],
}
