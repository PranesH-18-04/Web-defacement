"use client";

import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import Link from "next/link";
import { 
  Shield, Terminal, ShieldCheck, ShieldAlert, ArrowLeft, RefreshCw, Key
} from "lucide-react";
import api from "../../lib/api";

export default function AuditLogsPage() {
  const router = useRouter();
  const [logs, setLogs] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);
  const [user, setUser] = useState<any>({ role: "" });
  
  // Verification states
  const [verifying, setVerifying] = useState(false);
  const [verifyResult, setVerifyResult] = useState<any>(null);

  const fetchLogs = async () => {
    try {
      const data = await api.logs.list();
      setLogs(data);
    } catch (err) {
      console.error("Failed to load audit logs", err);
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
    const currentUser = api.auth.getUser();
    setUser(currentUser);
    
    if (currentUser.role !== "ADMIN") {
      router.push("/dashboard");
      return;
    }
    fetchLogs();
  }, [router]);

  const handleVerifyChain = async () => {
    setVerifying(true);
    setVerifyResult(null);
    try {
      const result = await api.logs.verify();
      setVerifyResult(result);
    } catch (err) {
      alert("Failed to run cryptographic audit check");
    } finally {
      setVerifying(false);
    }
  };

  if (loading) {
    return (
      <div className="flex h-screen w-screen items-center justify-center bg-slate-950">
        <div className="flex flex-col items-center gap-4">
          <div className="h-10 w-10 animate-spin rounded-full border-4 border-indigo-500 border-t-transparent" />
          <p className="text-sm text-slate-400">Loading tamper-evident ledger...</p>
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
                <Link href="/assets" className="text-slate-400 hover:text-white font-medium text-sm transition-all">Assets</Link>
                <Link href="/logs" className="text-indigo-400 font-medium text-sm">Audit Logs</Link>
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

      {/* Main Layout */}
      <main className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 mt-8 space-y-6">
        
        {/* Back navigation */}
        <Link href="/dashboard" className="flex items-center gap-2 text-xs font-semibold text-slate-400 hover:text-indigo-400 transition-all w-fit">
          <ArrowLeft className="h-3 w-3" />
          Return to Command Center
        </Link>

        {/* Title */}
        <div className="flex flex-col sm:flex-row justify-between items-start sm:items-center gap-4">
          <div>
            <h1 className="text-3xl font-extrabold text-white tracking-tight flex items-center gap-2.5">
              <Terminal className="h-7 w-7 text-indigo-400 shrink-0" />
              Cryptographic Audit Trail
            </h1>
            <p className="text-sm text-slate-400 mt-1">Immutable, tamper-evident ledger logging all platform actions.</p>
          </div>
          
          <button
            onClick={handleVerifyChain}
            disabled={verifying}
            className="flex items-center gap-2 rounded-xl bg-indigo-600 px-4 py-2.5 text-sm font-semibold text-white shadow-lg hover:bg-indigo-500 transition-all cursor-pointer"
          >
            {verifying ? (
              <RefreshCw className="h-4.5 w-4.5 animate-spin" />
            ) : (
              <ShieldCheck className="h-4.5 w-4.5" />
            )}
            Verify Chain Integrity
          </button>
        </div>

        {/* Verification Alert Banner */}
        {verifyResult && (
          <div className={`flex items-start gap-3 rounded-2xl border p-4 text-sm ${
            verifyResult.integrity_check_passed
              ? "bg-emerald-950/20 border-emerald-500/30 text-emerald-200"
              : "bg-rose-950/20 border-rose-500/30 text-rose-200"
          }`}>
            {verifyResult.integrity_check_passed ? (
              <>
                <ShieldCheck className="h-6 w-6 text-emerald-400 shrink-0 mt-0.5" />
                <div>
                  <h4 className="font-bold text-white">Cryptographic Check Passed</h4>
                  <p className="text-xs text-slate-400 mt-0.5">All log chain hashes calculated sequentially match. No deletion, alteration, or tampering detected.</p>
                </div>
              </>
            ) : (
              <>
                <ShieldAlert className="h-6 w-6 text-rose-400 shrink-0 mt-0.5" />
                <div>
                  <h4 className="font-bold text-white">Integrity Mismatch Detected!</h4>
                  <p className="text-xs text-slate-400 mt-0.5">
                    Hash chaining has broken! Corrupted or altered log entries detected:{" "}
                    <strong className="text-rose-300">
                      {verifyResult.corrupted_record_ids?.map((id: number) => `#${id}`).join(", ")}
                    </strong>
                  </p>
                </div>
              </>
            )}
          </div>
        )}

        {/* Audit Log Table Card */}
        <div className="rounded-2xl glass border border-slate-800/80 overflow-hidden">
          <div className="overflow-x-auto">
            <table className="w-full text-left text-sm text-slate-300">
              <thead className="bg-slate-900/60 text-xs font-semibold text-slate-400 uppercase tracking-wider">
                <tr>
                  <th className="p-4 rounded-l-xl">ID</th>
                  <th className="p-4">Timestamp</th>
                  <th className="p-4">Action</th>
                  <th className="p-4">Operator</th>
                  <th className="p-4">Client IP</th>
                  <th className="p-4">Details (Payload)</th>
                  <th className="p-4 rounded-r-xl">Cryptographic Chain Hash</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-900">
                {logs.map((log) => (
                  <tr key={log.id} className="hover:bg-slate-900/10 transition-colors">
                    <td className="p-4 font-mono font-bold text-slate-500">#{log.id}</td>
                    <td className="p-4 text-xs text-slate-400 whitespace-nowrap">
                      {new Date(log.timestamp).toLocaleString()}
                    </td>
                    <td className="p-4 font-semibold text-white">{log.action}</td>
                    <td className="p-4 text-indigo-300 text-xs truncate max-w-[120px]" title={log.user_id ? "User ID " + log.user_id : "System Action"}>
                      {log.user_id ? `User Account` : "System/Cron"}
                    </td>
                    <td className="p-4 font-mono text-xs text-slate-400">{log.ip_address || "None"}</td>
                    <td className="p-4">
                      <div className="rounded bg-slate-900/60 p-2 font-mono text-3xs text-slate-400 max-w-xs overflow-x-auto">
                        {JSON.stringify(log.metadata_json || {})}
                      </div>
                    </td>
                    <td className="p-4">
                      <div className="flex items-center gap-1.5 text-xs text-indigo-400">
                        <Key className="h-3 w-3 shrink-0 text-indigo-500/60" />
                        <span className="font-mono text-3xs truncate max-w-[100px]" title={log.chain_hash}>
                          {log.chain_hash}
                        </span>
                      </div>
                    </td>
                  </tr>
                ))}
                {logs.length === 0 && (
                  <tr>
                    <td colSpan={7} className="text-center p-12 text-slate-500 text-xs">
                      No audit events present in the ledger.
                    </td>
                  </tr>
                )}
              </tbody>
            </table>
          </div>
        </div>

      </main>
    </div>
  );
}
