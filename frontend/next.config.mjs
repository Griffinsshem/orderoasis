/** @type {import('next').NextConfig} */

// In production the browser talks only to the Vercel origin (/api/v1/...),
// and Vercel forwards those requests to the Flask API. That keeps the auth
// cookies and CSRF token same-origin, so sign-in works without cross-site cookies.
const backendUrl = (process.env.BACKEND_URL ?? "").replace(/\/+$/, "");

const nextConfig = {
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
