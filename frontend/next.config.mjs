/** @type {import('next').NextConfig} */

// In production the browser talks only to the Vercel origin (/api/v1/...),
// and Vercel forwards those requests to the Flask API. That keeps the auth
// cookies and CSRF token same-origin, so sign-in works without cross-site cookies.
const backendUrl = (process.env.BACKEND_URL ?? "").replace(/\/+$/, "");

const isDev = process.env.NODE_ENV !== "production";

// Content-Security-Policy. Next.js 14 injects small inline scripts, so
// 'unsafe-inline' is needed for scripts until nonces are adopted; the policy
// still blocks framing, plugins, foreign form targets and unknown connections.
const csp = [
  "default-src 'self'",
  `script-src 'self' 'unsafe-inline'${isDev ? " 'unsafe-eval'" : ""}`,
  "style-src 'self' 'unsafe-inline'",
  "img-src 'self' data: blob: https://images.unsplash.com",
  "font-src 'self' data:",
  `connect-src 'self'${isDev ? " ws: wss:" : ""}`,
  "frame-ancestors 'none'",
  "base-uri 'self'",
  "form-action 'self'",
  "object-src 'none'",
].join("; ");

const securityHeaders = [
  // Report-only first: violations show in the browser console but nothing is
  // blocked. Rename to "Content-Security-Policy" once the console is clean.
  { key: "Content-Security-Policy-Report-Only", value: csp },
  { key: "X-Frame-Options", value: "DENY" },
  { key: "X-Content-Type-Options", value: "nosniff" },
  { key: "Referrer-Policy", value: "strict-origin-when-cross-origin" },
  { key: "Permissions-Policy", value: "camera=(), microphone=(), geolocation=()" },
  { key: "Strict-Transport-Security", value: "max-age=63072000" },
];

const nextConfig = {
  poweredByHeader: false,
  async headers() {
    return [{ source: "/:path*", headers: securityHeaders }];
  },
  images: {
    remotePatterns: [
      { protocol: "https", hostname: "images.unsplash.com" },
    ],
  },
  async rewrites() {
    if (!backendUrl) return [];
    return [
      { source: "/api/v1/:path*", destination: `${backendUrl}/api/v1/:path*` },
    ];
  },
};

export default nextConfig;
