/** @type {import('next').NextConfig} */
const nextConfig = {
  reactStrictMode: true,
  env: {
    // Empty string => relative "/api/..." calls, proxied by Nginx to the
    // backend service (see nginx/nginx.conf and docker-compose.yml). For
    // standalone frontend dev without Nginx, set NEXT_PUBLIC_API_BASE in
    // .env.local to e.g. http://localhost:8000.
    NEXT_PUBLIC_API_BASE: process.env.NEXT_PUBLIC_API_BASE || "",
  },
};

module.exports = nextConfig;
