import type { NextConfig } from "next";

const API_URL = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";

const nextConfig: NextConfig = {
  // The browser talks to the API through the site: /api/... goes on to the API (lib/account.ts), and listing
  // photos rendered on the server (the home page's big photo) use plain /uploads/... addresses. So anything that
  // can open the site, a phone on the same Wi-Fi included, can use all of it, while the API itself only listens
  // on this PC, and the login cookie belongs to the site.
  experimental: {
    // the API takes photos up to 15 MB (one per request, see lib/listings.ts); Next's default limit here is 10 MB
    proxyClientMaxBodySize: "16mb",
  },
  async rewrites() {
    return [
      { source: "/api/:path*", destination: `${API_URL}/:path*` },
      { source: "/uploads/:path*", destination: `${API_URL}/uploads/:path*` },
    ];
  },
};

export default nextConfig;
