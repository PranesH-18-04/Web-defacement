"use client";

import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import Link from "next/link";
import { 
  Shield, Globe, AlertOctagon, AlertTriangle, CheckCircle, 
  Activity, ShieldCheck, Terminal, LogOut, ArrowUpRight, Plus, RefreshCw
} from "lucide-react";
import api from "../../lib/api";
import { BarChart, Bar, XAxis, YAxis, Tooltip, ResponsiveContainer, Cell } from "recharts";

export default function Dashboard() {
  const router = useRouter();
  const [stats, setStats] = useState<any>(null);
  const [assets, setAssets] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);
  const [user, setUser] = useState<any>({ email: "", role: "" });

  const fetchData = async () => {
    try {
      const statsData = await api.dashboard.getStats();
      const assetsData = await api.assets.list();
      setStats(statsData);
      setAssets(assetsData);
    } catch (err) {
      console.error("Failed to load dashboard data", err);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    const token = localStorage.getItem("token");
    if (!token) {
      router.push("/login");
      return;
    }
    setUser(api.auth.getUser());
    fetchData();
  }, [router]);

  const handleLogout = () => {
    api.auth.logout();
    router.push("/login");
  };

  if (loading) {
    return (
      <div className="flex h-screen w-screen items-center justify-center bg-slate-950">
        <div className="flex flex-col items-center gap-4">
          <div className="h-10 w-10 animate-spin rounded-full border-4 border-indigo-500 border-t-transparent" />
          <p className="text-sm text-slate-400">Loading security intelligence metrics...</p>
        </div>
      </div>
    );
  }

  // Formatting chart data based on stats
  const dist = stats?.status_distribution || { HEALTHY: 0, DEFACED: 0, VULNERABLE: 0, WARNING: 0 };
  const chartData = [
    { name: "Healthy", value: dist.HEALTHY, color: "#10b981" },
    { name: "Defaced", value: dist.DEFACED, color: "#f43f5e" },
    { name: "Vulnerable", value: dist.VULNERABLE, color: "#f59e0b" },
    { name: "Warning", value: dist.WARNING, color: "#eab308" },
  ];

  return (
    <div className="min-h-screen bg-slate-950 pb-12">
      
      {/* Top Navigation */}
      <nav className="border-b border-slate-900 bg-slate-950/80 backdrop-blur sticky top-0 z-50">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="flex justify-between h-16 items-center">
            <div className="flex items-center gap-8">
              <div className="flex items-center gap-2">
                <div className="flex h-9 w-9 items-center justify-center rounded-lg bg-indigo-600">
                  <Shield className="h-5 w-5 text-white" />
                </div>
                <span className="font-bold text-lg text-white tracking-wider">DefaceGuard</span>
              </div>
              <div className="hidden md:flex gap-4">
                <Link href="/dashboard" className="text-indigo-400 font-medium text-sm">Dashboard</Link>
                <Link href="/assets" className="text-slate-400 hover:text-white font-medium text-sm transition-all">Assets</Link>
                {user.role === "ADMIN" && (
                  <Link href="/logs" className="text-slate-400 hover:text-white font-medium text-sm transition-all">Audit Logs</Link>
                )}
              </div>
            </div>
            
            <div className="flex items-center gap-4">
              <div className="text-right hidden sm:block">
                <p className="text-xs text-slate-300 font-medium">{user.email}</p>
                <span className="inline-flex items-center rounded-full bg-indigo-500/10 px-2 py-0.5 text-2xs font-medium text-indigo-400 border border-indigo-500/25">
                  {user.role}
                </span>
              </div>
              <button 
                onClick={handleLogout}
                className="flex items-center justify-center h-9 w-9 rounded-lg border border-slate-800 text-slate-400 hover:text-white hover:bg-slate-900 transition-all cursor-pointer"
                title="Logout"
              >
                <LogOut className="h-4 w-4" />
              </button>
            </div>
          </div>
        </div>
      </nav>

      {/* Main Body */}
      <main className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 mt-8 space-y-8">
        
        {/* Title and actions */}
        <div className="flex flex-col sm:flex-row justify-between items-start sm:items-center gap-4">
          <div>
            <h1 className="text-3xl font-extrabold text-white tracking-tight">Security Command Center</h1>
            <p className="text-sm text-slate-400 mt-1">Multi-tenant asset protection and vulnerability monitoring engine.</p>
          </div>
          <div className="flex gap-2">
            <button 
              onClick={fetchData}
              className="flex items-center gap-2 rounded-xl border border-slate-800 bg-slate-900/40 px-4 py-2 text-sm font-semibold text-slate-300 hover:bg-slate-900 hover:text-white transition-all cursor-pointer"
            >
              <RefreshCw className="h-4 w-4" />
              Refresh Scan Status
            </button>
            <Link 
              href="/assets" 
              className="flex items-center gap-2 rounded-xl bg-indigo-600 px-4 py-2 text-sm font-semibold text-white shadow-lg shadow-indigo-600/10 hover:bg-indigo-500 transition-all"
            >
              <Plus className="h-4 w-4" />
              Register Asset
            </Link>
          </div>
        </div>

        {/* High Level Stats Grid */}
        <div className="grid grid-cols-2 md:grid-cols-5 gap-4">
          <div className="rounded-2xl glass p-5 border border-slate-800/80">
            <div className="flex justify-between items-start">
              <span className="text-2xs font-semibold text-slate-400 uppercase tracking-wider">Total Assets</span>
              <Globe className="h-4 w-4 text-indigo-400" />
            </div>
            <p className="text-3xl font-bold text-white mt-2">{stats?.total_assets || 0}</p>
          </div>
          
          <div className="rounded-2xl glass p-5 border border-slate-800/80">
            <div className="flex justify-between items-start">
              <span className="text-2xs font-semibold text-slate-400 uppercase tracking-wider">Healthy Assets</span>
              <CheckCircle className="h-4 w-4 text-emerald-400" />
            </div>
            <p className="text-3xl font-bold text-emerald-400 mt-2">{dist.HEALTHY}</p>
          </div>

          <div className={`rounded-2xl glass p-5 border border-slate-800/80 transition-all ${dist.DEFACED > 0 ? "border-red-500/50 shadow-md shadow-red-500/5 animate-pulse" : ""}`}>
            <div className="flex justify-between items-start">
              <span className="text-2xs font-semibold text-slate-400 uppercase tracking-wider">Defaced Sites</span>
              <AlertOctagon className={`h-4 w-4 ${dist.DEFACED > 0 ? "text-red-500" : "text-slate-400"}`} />
            </div>
            <p className="text-3xl font-bold text-red-500 mt-2">{dist.DEFACED}</p>
          </div>

          <div className="rounded-2xl glass p-5 border border-slate-800/80">
            <div className="flex justify-between items-start">
              <span className="text-2xs font-semibold text-slate-400 uppercase tracking-wider">Vulnerable (High)</span>
              <AlertTriangle className="h-4 w-4 text-amber-500" />
            </div>
            <p className="text-3xl font-bold text-amber-500 mt-2">{stats?.vulnerable_assets_count || 0}</p>
          </div>

          <div className="rounded-2xl glass p-5 border border-slate-800/80">
            <div className="flex justify-between items-start">
              <span className="text-2xs font-semibold text-slate-400 uppercase tracking-wider">Warnings</span>
              <Activity className="h-4 w-4 text-yellow-400" />
            </div>
            <p className="text-3xl font-bold text-yellow-400 mt-2">{dist.WARNING}</p>
          </div>
        </div>

        {/* Dynamic Visualization & Quick List */}
        <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
          
          {/* Chart Panel */}
          <div className="lg:col-span-1 rounded-2xl glass p-6 border border-slate-800/80 flex flex-col justify-between">
            <div>
              <h3 className="font-bold text-white text-base">Security Distribution</h3>
              <p className="text-xs text-slate-400 mt-1">Breakdown of registered targets by threat category.</p>
            </div>
            
            <div className="h-56 mt-4 w-full">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={chartData}>
                  <XAxis dataKey="name" stroke="#94a3b8" fontSize={11} tickLine={false} />
                  <YAxis stroke="#94a3b8" fontSize={11} tickLine={false} allowDecimals={false} />
                  <Tooltip 
                    contentStyle={{ background: "#0f172a", border: "1px solid #1e293b", borderRadius: "8px" }}
                    labelStyle={{ color: "#fff", fontWeight: "bold", fontSize: "12px" }}
                  />
                  <Bar dataKey="value" radius={[4, 4, 0, 0]}>
                    {chartData.map((entry, index) => (
                      <Cell key={`cell-${index}`} fill={entry.color} />
                    ))}
                  </Bar>
                </BarChart>
              </ResponsiveContainer>
            </div>
          </div>

          {/* Quick Assets Monitoring Grid */}
          <div className="lg:col-span-2 rounded-2xl glass p-6 border border-slate-800/80 space-y-4">
            <div className="flex justify-between items-center">
              <div>
                <h3 className="font-bold text-white text-base">Monitored Assets</h3>
                <p className="text-xs text-slate-400 mt-1">Active status tracker of configured web assets.</p>
              </div>
              <Link href="/assets" className="text-indigo-400 hover:text-indigo-300 text-xs font-semibold flex items-center gap-1">
                Manage Assets
                <ArrowUpRight className="h-3 w-3" />
              </Link>
            </div>

            <div className="overflow-x-auto">
              <table className="w-full text-left text-sm text-slate-300">
                <thead className="bg-slate-900/40 text-xs font-semibold text-slate-400 uppercase tracking-wider">
                  <tr>
                    <th className="p-3 rounded-l-xl">Asset Details</th>
                    <th className="p-3">Status</th>
                    <th className="p-3">Interval</th>
                    <th className="p-3 rounded-r-xl text-right">Action</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-900">
                  {assets.slice(0, 4).map((asset) => (
                    <tr key={asset.id} className="hover:bg-slate-900/20 transition-colors">
                      <td className="p-3">
                        <div>
                          <p className="font-semibold text-white">{asset.name}</p>
                          <p className="text-xs text-slate-500 truncate max-w-xs">{asset.url}</p>
                        </div>
                      </td>
                      <td className="p-3">
                        <span className={`inline-flex items-center gap-1 rounded-full px-2.5 py-0.5 text-xs font-medium border ${
                          asset.status === "HEALTHY" ? "bg-emerald-500/10 text-emerald-400 border-emerald-500/20" :
                          asset.status === "DEFACED" ? "bg-rose-500/10 text-rose-400 border-rose-500/20" :
                          asset.status === "VULNERABLE" ? "bg-amber-500/10 text-amber-400 border-amber-500/20" :
                          "bg-yellow-500/10 text-yellow-400 border-yellow-500/20"
                        }`}>
                          <span className={`h-1.5 w-1.5 rounded-full ${
                            asset.status === "HEALTHY" ? "bg-emerald-400" :
                            asset.status === "DEFACED" ? "bg-rose-400" :
                            asset.status === "VULNERABLE" ? "bg-amber-400" :
                            "bg-yellow-400"
                          }`} />
                          {asset.status}
                        </span>
                      </td>
                      <td className="p-3 text-slate-400 text-xs">{asset.scan_interval}m</td>
                      <td className="p-3 text-right">
                        <Link 
                          href={`/assets/${asset.id}`} 
                          className="text-xs font-bold text-indigo-400 hover:text-indigo-300"
                        >
                          Analyze report
                        </Link>
                      </td>
                    </tr>
                  ))}
                  {assets.length === 0 && (
                    <tr>
                      <td colSpan={4} className="text-center p-8 text-slate-500 text-xs">
                        No assets registered yet. Click "Register Asset" to begin monitoring.
                      </td>
                    </tr>
                  )}
                </tbody>
              </table>
            </div>
          </div>
        </div>

        {/* Immutable Audit Log feed */}
        <div className="rounded-2xl glass p-6 border border-slate-800/80 space-y-4">
          <div className="flex justify-between items-center">
            <div>
              <h3 className="font-bold text-white text-base flex items-center gap-2">
                <Terminal className="h-4 w-4 text-indigo-400" />
                Immutable System Audit Logs
              </h3>
              <p className="text-xs text-slate-400 mt-1">Tamper-evident cryptographic ledger of platform transactions.</p>
            </div>
            {user.role === "ADMIN" && (
              <Link href="/logs" className="text-indigo-400 hover:text-indigo-300 text-xs font-semibold flex items-center gap-1">
                View Full Audit trail
                <ArrowUpRight className="h-3 w-3" />
              </Link>
            )}
          </div>

          <div className="space-y-2">
            {stats?.recent_activities?.map((activity: any) => (
              <div key={activity.id} className="flex justify-between items-center rounded-xl bg-slate-900/30 border border-slate-900 p-3 text-xs">
                <div className="flex items-center gap-3">
                  <span className="font-mono text-slate-500">#{activity.id}</span>
                  <div>
                    <span className="font-semibold text-white tracking-wide">{activity.action}</span>
                    <span className="text-slate-400"> by </span>
                    <span className="text-indigo-300">{activity.email}</span>
                  </div>
                </div>
                <div className="text-right text-slate-500">
                  <p>{activity.ip_address}</p>
                  <p className="text-3xs">{new Date(activity.timestamp).toLocaleString()}</p>
                </div>
              </div>
            ))}
            {(!stats?.recent_activities || stats.recent_activities.length === 0) && (
              <p className="text-center p-4 text-slate-600 text-xs">No audit events generated yet.</p>
            )}
          </div>
        </div>

      </main>
    </div>
  );
}
