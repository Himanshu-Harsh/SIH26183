"use client";

import { useState } from "react";
import { useRouter } from "next/navigation";
import { api, setToken } from "@/lib/api";

const DEMO_ACCOUNTS = [
  { role: "INVESTIGATOR", email: "investigator@sih26183.demo", password: "Invest@12345" },
  { role: "SUPERVISOR", email: "supervisor@sih26183.demo", password: "Super@12345" },
  { role: "ADMIN", email: "admin@sih26183.demo", password: "Admin@12345" },
];

export default function LoginPage() {
  const router = useRouter();
  const [email, setEmail] = useState("investigator@sih26183.demo");
  const [password, setPassword] = useState("Invest@12345");
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);

  async function handleLogin(e: React.FormEvent) {
    e.preventDefault();
    setLoading(true);
    setError(null);
    try {
      const data = await api.login(email, password);
      setToken(data.access_token);
      router.push("/dashboard");
    } catch (err: any) {
      setError(err.message || "Login failed");
    } finally {
      setLoading(false);
    }
  }

  return (
    <main className="min-h-screen flex items-center justify-center px-4">
      <div className="w-full max-w-md">
        <div className="text-center mb-8">
          <h1 className="text-2xl font-bold text-white">SIH26183</h1>
          <p className="text-sm text-slate-400 mt-1">
            Real-Time Crypto Fraud Attribution &amp; Exchange Identification Platform
          </p>
          <p className="text-xs text-slate-500 mt-2">Decision-support tool for investigators — not an autonomous legal decision-maker.</p>
        </div>

        <form onSubmit={handleLogin} className="card p-6 space-y-4">
          <div>
            <label className="text-xs text-slate-400 block mb-1">Email</label>
            <input
              className="w-full bg-[#0a1224] border border-[#1f2c4d] rounded-lg px-3 py-2 text-sm outline-none focus:border-accent"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              type="email"
              required
            />
          </div>
          <div>
            <label className="text-xs text-slate-400 block mb-1">Password</label>
            <input
              className="w-full bg-[#0a1224] border border-[#1f2c4d] rounded-lg px-3 py-2 text-sm outline-none focus:border-accent"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              type="password"
              required
            />
          </div>
          {error && <p className="text-sm text-red-400">{error}</p>}
          <button
            type="submit"
            disabled={loading}
            className="w-full bg-accent hover:bg-blue-600 transition-colors rounded-lg py-2 text-sm font-medium disabled:opacity-50"
          >
            {loading ? "Signing in…" : "Sign in"}
          </button>
        </form>

        <div className="card p-4 mt-4">
          <p className="text-xs text-slate-400 mb-2">Demo accounts (RBAC roles):</p>
          <div className="space-y-1">
            {DEMO_ACCOUNTS.map((acc) => (
              <button
                key={acc.email}
                onClick={() => {
                  setEmail(acc.email);
                  setPassword(acc.password);
                }}
                className="w-full text-left text-xs text-slate-300 hover:text-accent flex justify-between px-2 py-1 rounded hover:bg-white/5"
              >
                <span>{acc.role}</span>
                <span className="text-slate-500">{acc.email}</span>
              </button>
            ))}
          </div>
        </div>
      </div>
    </main>
  );
}
