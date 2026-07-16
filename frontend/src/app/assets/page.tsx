"use client";

import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import Link from "next/link";
import { 
  Shield, Globe, Plus, Trash2, Play, RefreshCw, X, AlertTriangle, ArrowLeft
} from "lucide-react";
import api from "../../lib/api";

export default function AssetsPage() {
  const router = useRouter();
  const [assets, setAssets] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);
  const [user, setUser] = useState<any>({ email: "", role: "" });
  
  // Modal states
  const [showAddModal, setShowAddModal] = useState(false);
  const [newName, setNewName] = useState("");
  const [newUrl, setNewUrl] = useState("");
  const [newInterval, setNewInterval] = useState(60);
  const [modalError, setModalError] = useState("");
  const [submitting, setSubmitting] = useState(false);

  // Scanning progress states
  const [scanningStates, setScanningStates] = useState<Record<number, boolean>>({});

  const fetchAssets = async () => {
    try {
      const data = await api.assets.list();
      setAssets(data);
    } catch (err) {
      console.error("Failed to fetch assets", err);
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
    fetchAssets();
  }, [router]);

  const handleRegister = async (e: React.FormEvent) => {
    e.preventDefault();
    setModalError("");
    setSubmitting(true);

    try {
      await api.assets.create({
        name: newName,
        url: newUrl,
        scan_interval: newInterval
      });
      setShowAddModal(false);
      setNewName("");
      setNewUrl("");
      setNewInterval(60);
      fetchAssets();
    } catch (err: any) {
      setModalError(err.message || "Failed to register asset");
    } finally {
      setSubmitting(false);
    }
  };

  const handleDelete = async (id: number) => {
    if (!confirm("Are you sure you want to delete this asset? Snapshots and scan records will be lost.")) {
      return;
    }
    try {
      await api.assets.delete(id);
      fetchAssets();
    } catch (err) {
      alert("Failed to delete asset");
    }
  };

  const handleScanTrigger = async (id: number) => {
    setScanningStates(prev => ({ ...prev, [id]: true }));
    try {
      await api.assets.triggerScan(id);
      alert("Scan task queued! Status will update shortly.");
      fetchAssets();
    } catch (err: any) {
      alert(err.message || "Failed to trigger scan");
    } finally {
      setScanningStates(prev => ({ ...prev, [id]: false }));
    }
  };

  const isReadOnly = user.role === "VIEWER";

  if (loading) {
    return (
      <div className="flex h-screen w-screen items-center justify-center bg-slate-950">
        <div className="flex flex-col items-center gap-4">
          <div className="h-10 w-10 animate-spin rounded-full border-4 border-indigo-500 border-t-transparent" />
          <p className="text-sm text-slate-400">Loading protected assets register...</p>
        </div>
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-slate-950 pb-12">
      {/* Top Nav */}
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
                <Link href="/dashboard" className="text-slate-400 hover:text-white font-medium text-sm transition-all">Dashboard</Link>
                <Link href="/assets" className="text-indigo-400 font-medium text-sm">Assets</Link>
                {user.role === "ADMIN" && (
                  <Link href="/logs" className="text-slate-400 hover:text-white font-medium text-sm transition-all">Audit Logs</Link>
                )}
              </div>
            </div>
            
            <div className="flex items-center gap-4">
              <div className="text-right">
                <p className="text-xs text-slate-300 font-medium">{user.email}</p>
                <span className="inline-flex items-center rounded-full bg-indigo-500/10 px-2 py-0.5 text-2xs font-medium text-indigo-400 border border-indigo-500/25">
                  {user.role}
                </span>
              </div>
            </div>
          </div>
        </div>
      </nav>

      {/* Main content */}
      <main className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 mt-8 space-y-6">
        
        {/* Back Link */}
        <Link href="/dashboard" className="flex items-center gap-2 text-xs font-semibold text-slate-400 hover:text-indigo-400 transition-all w-fit">
          <ArrowLeft className="h-3 w-3" />
          Return to Command Center
        </Link>

        {/* Title Section */}
        <div className="flex flex-col sm:flex-row justify-between items-start sm:items-center gap-4">
          <div>
            <h1 className="text-3xl font-extrabold text-white tracking-tight">Monitored Web Assets</h1>
            <p className="text-sm text-slate-400 mt-1">Register and configure web assets scoping scans, alerts, and thresholds.</p>
          </div>
          {!isReadOnly && (
            <button
              onClick={() => setShowAddModal(true)}
              className="flex items-center gap-2 rounded-xl bg-indigo-600 px-4 py-2.5 text-sm font-semibold text-white shadow-lg shadow-indigo-600/20 hover:bg-indigo-500 transition-all cursor-pointer"
            >
              <Plus className="h-4.5 w-4.5" />
              Add Monitored Asset
            </button>
          )}
        </div>

        {/* Assets table card */}
        <div className="rounded-2xl glass border border-slate-800/80 overflow-hidden">
          <div className="overflow-x-auto">
            <table className="w-full text-left text-sm text-slate-300">
              <thead className="bg-slate-900/60 text-xs font-semibold text-slate-400 uppercase tracking-wider">
                <tr>
                  <th className="p-4 rounded-l-xl">Asset Details</th>
                  <th className="p-4">Target Domain URL</th>
                  <th className="p-4">Scan Period</th>
                  <th className="p-4">Security Status</th>
                  <th className="p-4 rounded-r-xl text-right">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-900">
                {assets.map((asset) => (
                  <tr key={asset.id} className="hover:bg-slate-900/20 transition-colors">
                    <td className="p-4 font-semibold text-white">{asset.name}</td>
                    <td className="p-4 text-xs font-mono text-indigo-300 truncate max-w-xs">
                      <a href={asset.url} target="_blank" rel="noreferrer" className="hover:underline flex items-center gap-1.5">
                        <Globe className="h-3.5 w-3.5 shrink-0 text-slate-500" />
                        {asset.url}
                      </a>
                    </td>
                    <td className="p-4 text-slate-400 text-xs">Every {asset.scan_interval} mins</td>
                    <td className="p-4">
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
                    <td className="p-4 text-right">
                      <div className="flex justify-end gap-2 items-center">
                        <Link 
                          href={`/assets/${asset.id}`}
                          className="rounded-lg border border-slate-800 bg-slate-900/40 px-3 py-1.5 text-xs font-bold text-slate-300 hover:text-white hover:bg-slate-900 transition-all"
                        >
                          Reports
                        </Link>
                        
                        {!isReadOnly && (
                          <>
                            <button
                              disabled={scanningStates[asset.id]}
                              onClick={() => handleScanTrigger(asset.id)}
                              className="rounded-lg border border-slate-800 bg-slate-900/40 px-3 py-1.5 text-xs font-bold text-slate-300 hover:text-indigo-400 hover:border-indigo-500/50 hover:bg-slate-900 transition-all flex items-center gap-1 cursor-pointer"
                              title="Scan target URL now"
                            >
                              {scanningStates[asset.id] ? (
                                <RefreshCw className="h-3.5 w-3.5 animate-spin" />
                              ) : (
                                <Play className="h-3.5 w-3.5 fill-current text-slate-400 hover:text-indigo-400" />
                              )}
                              Scan
                            </button>
                            
                            <button
                              onClick={() => handleDelete(asset.id)}
                              className="rounded-lg border border-slate-800 bg-slate-900/40 p-1.5 text-xs font-bold text-rose-400 hover:bg-rose-950/20 hover:border-rose-500/50 transition-all cursor-pointer"
                              title="Delete asset"
                            >
                              <Trash2 className="h-4 w-4" />
                            </button>
                          </>
                        )}
                      </div>
                    </td>
                  </tr>
                ))}
                {assets.length === 0 && (
                  <tr>
                    <td colSpan={5} className="text-center p-12 text-slate-500 text-xs">
                      No registered assets in scope.
                    </td>
                  </tr>
                )}
              </tbody>
            </table>
          </div>
        </div>

      </main>

      {/* Add Modal */}
      {showAddModal && (
        <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-slate-950/80 backdrop-blur-sm">
          <div className="w-full max-w-md rounded-2xl glass p-6 border border-slate-800 shadow-2xl relative">
            <button 
              onClick={() => setShowAddModal(false)}
              className="absolute right-4 top-4 text-slate-500 hover:text-white"
            >
              <X className="h-5 w-5" />
            </button>

            <h3 className="text-lg font-bold text-white mb-2">Register Monitored Asset</h3>
            <p className="text-xs text-slate-400 mb-4">Input details below. Initial baseline checks are executed immediately.</p>

            {modalError && (
              <div className="flex items-center gap-2 rounded-lg bg-red-950/50 border border-red-500/30 p-3 text-xs text-red-200 mb-4">
                <AlertTriangle className="h-4 w-4 text-red-400 shrink-0" />
                <p>{modalError}</p>
              </div>
            )}

            <form onSubmit={handleRegister} className="space-y-4">
              <div>
                <label className="block text-xs font-semibold text-slate-400 mb-1">Asset Name</label>
                <input
                  type="text"
                  required
                  value={newName}
                  onChange={(e) => setNewName(e.target.value)}
                  placeholder="Company Homepage"
                  className="w-full rounded-xl bg-slate-900 border border-slate-800 py-2 px-3 text-sm text-slate-200 placeholder-slate-500 focus:outline-none focus:ring-2 focus:ring-indigo-500/50"
                />
              </div>

              <div>
                <label className="block text-xs font-semibold text-slate-400 mb-1">Target URL</label>
                <input
                  type="url"
                  required
                  value={newUrl}
                  onChange={(e) => setNewUrl(e.target.value)}
                  placeholder="https://example.com"
                  className="w-full rounded-xl bg-slate-900 border border-slate-800 py-2 px-3 text-sm text-slate-200 placeholder-slate-500 focus:outline-none focus:ring-2 focus:ring-indigo-500/50 font-mono"
                />
              </div>

              <div>
                <label className="block text-xs font-semibold text-slate-400 mb-1">Scan Frequency (Minutes)</label>
                <input
                  type="number"
                  required
                  min={5}
                  value={newInterval}
                  onChange={(e) => setNewInterval(Number(e.target.value))}
                  placeholder="60"
                  className="w-full rounded-xl bg-slate-900 border border-slate-800 py-2 px-3 text-sm text-slate-200 focus:outline-none focus:ring-2 focus:ring-indigo-500/50"
                />
              </div>

              <button
                type="submit"
                disabled={submitting}
                className="w-full flex items-center justify-center gap-2 rounded-xl bg-indigo-600 py-2.5 text-sm font-semibold text-white shadow-lg shadow-indigo-600/20 hover:bg-indigo-500 transition-all cursor-pointer mt-4"
              >
                {submitting ? (
                  <span className="h-4 w-4 animate-spin rounded-full border-2 border-white border-t-transparent" />
                ) : (
                  "Verify & Register"
                )}
              </button>
            </form>
          </div>
        </div>
      )}
    </div>
  );
}
