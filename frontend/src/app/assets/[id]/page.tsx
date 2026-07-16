"use client";

import { useEffect, useState } from "react";
import { useRouter, useParams } from "next/navigation";
import Link from "next/link";
import { 
  Shield, Globe, ArrowLeft, ShieldAlert, ShieldCheck, Play, 
  RefreshCw, Server, ShieldX, Check, AlertOctagon, Terminal, KeyRound
} from "lucide-react";
import api from "../../../lib/api";

const BACKEND_URL = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

export default function AssetDetailPage() {
  const router = useRouter();
  const params = useParams();
  const assetId = params.id as string;

  const [asset, setAsset] = useState<any>(null);
  const [scans, setScans] = useState<any[]>([]);
  const [snapshots, setSnapshots] = useState<any[]>([]);
  const [selectedScan, setSelectedScan] = useState<any>(null);
  const [loading, setLoading] = useState(true);
  const [scanning, setScanning] = useState(false);
  const [user, setUser] = useState<any>({ role: "" });

  const fetchData = async () => {
    try {
      const assetData = await api.assets.get(assetId);
      const scansData = await api.assets.getScans(assetId);
      const snapshotsData = await api.assets.getSnapshots(assetId);
      
      setAsset(assetData);
      setScans(scansData);
      setSnapshots(snapshotsData);

      if (scansData.length > 0) {
        setSelectedScan(scansData[0]); // Default to latest scan
      }
    } catch (err) {
      console.error("Error loading asset details", err);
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
  }, [assetId, router]);

  const handleScan = async () => {
    setScanning(true);
    try {
      await api.assets.triggerScan(assetId);
      alert("Scan triggered! Refreshing status...");
      await fetchData();
    } catch (err: any) {
      alert(err.message || "Failed to trigger scan");
    } finally {
      setScanning(false);
    }
  };

  if (loading) {
    return (
      <div className="flex h-screen w-screen items-center justify-center bg-slate-950">
        <div className="flex flex-col items-center gap-4">
          <div className="h-10 w-10 animate-spin rounded-full border-4 border-indigo-500 border-t-transparent" />
          <p className="text-sm text-slate-400">Loading asset intelligence profile...</p>
        </div>
      </div>
    );
  }

  if (!asset) {
    return (
      <div className="flex h-screen w-screen items-center justify-center bg-slate-950 text-slate-400">
        Asset not found.
      </div>
    );
  }

  // Get active images
  const baselineSnapshot = snapshots.length > 0 ? snapshots[snapshots.length - 1] : null;
  const currentSnapshot = snapshots.length > 0 ? snapshots[0] : null;

  const baselineUrl = baselineSnapshot ? `${BACKEND_URL}${baselineSnapshot.image_url}` : "";
  const latestUrl = currentSnapshot ? `${BACKEND_URL}${currentSnapshot.image_url}` : "";

  // Details from selected scan
  const report = selectedScan?.raw_results || {};
  const ssl = report.ssl_report || {};
  const headers = report.header_report || { missing: [], present: [], grade: "F" };
  const ports = report.port_report || { open_ports: [], scanned_ports: [] };
  const tech = report.tech_report || { detected_technologies: [] };
  const deface = report.defacement_report || { visual_similarity: 100, findings: [], is_defaced: false };
  const ai = report.ai_analysis || null;

  const isReadOnly = user.role === "VIEWER";

  return (
    <div className="min-h-screen bg-slate-950 pb-16">
      
      {/* Navbar */}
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
                {user.role === "ADMIN" && (
                  <Link href="/logs" className="text-slate-400 hover:text-white font-medium text-sm transition-all">Audit Logs</Link>
                )}
              </div>
            </div>
          </div>
        </div>
      </nav>

      <main className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 mt-8 space-y-6">
        
        {/* Navigation & Controls */}
        <div className="flex flex-col sm:flex-row justify-between items-start sm:items-center gap-4">
          <Link href="/assets" className="flex items-center gap-2 text-xs font-semibold text-slate-400 hover:text-indigo-400 transition-all">
            <ArrowLeft className="h-3 w-3" />
            Back to Assets
          </Link>
          
          {!isReadOnly && (
            <button
              onClick={handleScan}
              disabled={scanning}
              className="flex items-center gap-2 rounded-xl bg-indigo-600 px-4 py-2 text-sm font-semibold text-white shadow-lg hover:bg-indigo-500 transition-all cursor-pointer"
            >
              {scanning ? (
                <RefreshCw className="h-4 w-4 animate-spin" />
              ) : (
                <Play className="h-4 w-4 fill-current text-indigo-200" />
              )}
              Trigger Assessment Scan
            </button>
          )}
        </div>

        {/* Asset Title Block */}
        <div className="rounded-2xl glass p-6 border border-slate-800/80 flex flex-col md:flex-row justify-between items-start md:items-center gap-4">
          <div>
            <div className="flex items-center gap-3">
              <h1 className="text-2xl font-bold text-white">{asset.name}</h1>
              <span className={`inline-flex items-center gap-1 rounded-full px-2.5 py-0.5 text-xs font-medium border ${
                asset.status === "HEALTHY" ? "bg-emerald-500/10 text-emerald-400 border-emerald-500/20" :
                asset.status === "DEFACED" ? "bg-rose-500/10 text-rose-400 border-rose-500/20" :
                asset.status === "VULNERABLE" ? "bg-amber-500/10 text-amber-400 border-amber-500/20" :
                "bg-yellow-500/10 text-yellow-400 border-yellow-500/20"
              }`}>
                {asset.status}
              </span>
            </div>
            <p className="text-xs font-mono text-slate-400 mt-1">{asset.url}</p>
          </div>
          <div className="text-right text-xs text-slate-400">
            <p>Scan Frequency: <strong className="text-white">Every {asset.scan_interval} mins</strong></p>
            <p className="mt-1">Active snapshots: <strong className="text-white">{snapshots.length}</strong></p>
          </div>
        </div>

        {/* Visual Screenshot Side-by-Side Comparison */}
        <div className="rounded-2xl glass p-6 border border-slate-800/80 space-y-4">
          <div>
            <h3 className="font-bold text-white text-base">Visual Defacement Diff Engine</h3>
            <p className="text-xs text-slate-400 mt-1">Comparing visual baselines with latest live crawls (Visual Similarity: <strong className="text-indigo-400">{deface.visual_similarity?.toFixed(2)}%</strong>)</p>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            <div className="border border-slate-800 rounded-xl overflow-hidden bg-slate-950 flex flex-col">
              <span className="text-2xs font-semibold text-slate-400 uppercase tracking-wider bg-slate-900/60 p-2 border-b border-slate-800">
                Baseline Snapshot (Authorized)
              </span>
              <div className="relative aspect-video flex items-center justify-center text-slate-600 bg-slate-900">
                {baselineUrl ? (
                  <img src={baselineUrl} alt="Baseline Snapshot" className="object-cover w-full h-full" />
                ) : (
                  <Globe className="h-10 w-10 animate-pulse" />
                )}
              </div>
            </div>

            <div className="border border-slate-800 rounded-xl overflow-hidden bg-slate-950 flex flex-col">
              <span className="text-2xs font-semibold text-slate-400 uppercase tracking-wider bg-slate-900/60 p-2 border-b border-slate-800 flex justify-between">
                <span>Latest Scan Snapshot</span>
                <span className={deface.is_defaced ? "text-rose-400 animate-pulse font-bold" : "text-emerald-400"}>
                  {deface.is_defaced ? "DEFACEMENT DETECTED" : "Visual Match Stable"}
                </span>
              </span>
              <div className="relative aspect-video flex items-center justify-center text-slate-600 bg-slate-900">
                {latestUrl ? (
                  <img src={latestUrl} alt="Latest Scan" className="object-cover w-full h-full" />
                ) : (
                  <Globe className="h-10 w-10 animate-pulse" />
                )}
              </div>
            </div>
          </div>
        </div>

        {/* Selected Scan Report Breakdown */}
        {selectedScan && (
          <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
            
            {/* Scans Timeline / List (Left Column) */}
            <div className="lg:col-span-1 rounded-2xl glass p-6 border border-slate-800/80 space-y-4 h-fit">
              <div>
                <h3 className="font-bold text-white text-base">Historical Runs</h3>
                <p className="text-xs text-slate-400 mt-1">Select a past scan to analyze vulnerability outputs.</p>
              </div>

              <div className="space-y-2 max-h-96 overflow-y-auto pr-2">
                {scans.map((scan) => (
                  <button
                    key={scan.id}
                    onClick={() => setSelectedScan(scan)}
                    className={`w-full text-left rounded-xl p-3 border transition-all flex flex-col gap-1.5 cursor-pointer ${
                      selectedScan.id === scan.id
                        ? "bg-indigo-600/10 border-indigo-500"
                        : "bg-slate-900/20 border-slate-900 hover:border-slate-800"
                    }`}
                  >
                    <div className="flex justify-between items-center w-full">
                      <span className="text-xs font-mono font-bold text-slate-300">Run #{scan.id}</span>
                      <span className={`inline-flex rounded-full px-2 py-0.25 text-3xs font-semibold ${
                        scan.severity_score >= 7.0 ? "bg-rose-500/10 text-rose-400" :
                        scan.severity_score >= 4.0 ? "bg-amber-500/10 text-amber-400" :
                        "bg-emerald-500/10 text-emerald-400"
                      }`}>
                        Score: {scan.severity_score?.toFixed(1)}
                      </span>
                    </div>
                    <p className="text-3xs text-slate-500">{new Date(scan.created_at).toLocaleString()}</p>
                  </button>
                ))}
              </div>
            </div>

            {/* Assessment Details Panel (Right 2 Columns) */}
            <div className="lg:col-span-2 space-y-6">

              {/* AI Security Analyst Agent (Prominent) */}
              <div className="rounded-2xl border border-indigo-500/30 bg-gradient-to-br from-indigo-950/20 to-purple-950/20 glass p-6 space-y-4">
                <div className="flex justify-between items-center">
                  <div className="flex items-center gap-2">
                    <KeyRound className="h-5 w-5 text-indigo-400 shrink-0" />
                    <div>
                      <h3 className="font-bold text-white text-base">AI Virtual Security Analyst</h3>
                      <p className="text-xs text-slate-400 mt-0.5">Automated assessment parsing and remediation planning.</p>
                    </div>
                  </div>
                  {ai && (
                    <span className={`inline-flex rounded-full px-2.5 py-0.5 text-xs font-bold ${
                      ai.threat_level === "CRITICAL" ? "bg-red-500/20 text-red-300 border border-red-500/40" :
                      ai.threat_level === "HIGH" ? "bg-rose-500/20 text-rose-300 border border-rose-500/40" :
                      ai.threat_level === "MEDIUM" ? "bg-amber-500/20 text-amber-300 border border-amber-500/40" :
                      "bg-emerald-500/20 text-emerald-300 border border-emerald-500/40"
                    }`}>
                      AI Threat: {ai.threat_level}
                    </span>
                  )}
                </div>

                {ai ? (
                  <div className="space-y-4">
                    
                    {/* Risk Prioritization Cards */}
                    <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                      {ai.risk_prioritization?.map((risk: any, idx: number) => (
                        <div key={idx} className="rounded-xl bg-slate-900/60 border border-slate-800 p-3 text-xs">
                          <div className="flex justify-between">
                            <span className="font-bold text-white truncate max-w-xs">{risk.finding}</span>
                            <span className="text-3xs text-indigo-300">{risk.severity}</span>
                          </div>
                          <p className="text-slate-400 text-3xs mt-1">{risk.impact}</p>
                        </div>
                      ))}
                    </div>

                    {/* Step-by-Step Remediation Plan */}
                    <div className="rounded-xl bg-slate-950 border border-slate-850 p-4 font-sans text-xs text-slate-300 space-y-2 overflow-x-auto">
                      <span className="text-2xs font-semibold text-indigo-400 uppercase tracking-wider flex items-center gap-1">
                        <Terminal className="h-3.5 w-3.5" />
                        Remediation Playbook
                      </span>
                      <div className="prose prose-invert prose-xs max-w-none text-slate-300 mt-2">
                        {/* Render simple markdown lines */}
                        {ai.remediation_plan_markdown?.split("\n").map((line: string, i: number) => {
                          if (line.startsWith("###")) {
                            return <h4 key={i} className="text-sm font-bold text-white mt-4 mb-2">{line.replace("###", "").trim()}</h4>;
                          }
                          if (line.startsWith("##")) {
                            return <h3 key={i} className="text-base font-bold text-white mt-6 mb-3 border-b border-slate-800 pb-1">{line.replace("##", "").trim()}</h3>;
                          }
                          if (line.startsWith("- ") || line.startsWith("* ")) {
                            return <li key={i} className="ml-4 list-disc text-slate-300 my-1">{line.substring(2).trim()}</li>;
                          }
                          if (line.startsWith("`") || line.includes("```")) {
                            return <pre key={i} className="bg-slate-900 p-2.5 rounded-lg font-mono text-3xs text-emerald-400 border border-slate-850 my-2 whitespace-pre-wrap">{line.replace(/```[a-z]*/g, "").replace(/`/g, "")}</pre>;
                          }
                          return <p key={i} className="my-1.5 leading-relaxed">{line}</p>;
                        })}
                      </div>
                    </div>
                  </div>
                ) : (
                  <div className="text-center p-6 text-slate-500 text-xs border border-dashed border-slate-800 rounded-xl">
                    Configure your LLM BYOK key (`LLM_API_KEY`) in environment variables to enable security assessment analysis and remediation playbooks.
                  </div>
                )}
              </div>

              {/* Scans Details Panels */}
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
                
                {/* Ports list */}
                <div className="rounded-2xl glass p-5 border border-slate-800/80 space-y-3">
                  <span className="text-2xs font-semibold text-slate-400 uppercase tracking-wider">
                    Port Assessment Scan
                  </span>
                  
                  <div className="space-y-1.5">
                    {ports.open_ports?.map((port: number) => (
                      <div key={port} className="flex justify-between items-center rounded-lg bg-red-950/20 border border-red-500/20 p-2 text-xs">
                        <span className="font-mono text-red-200">Port {port}</span>
                        <span className="text-3xs font-semibold text-red-400 uppercase">Exposed Service</span>
                      </div>
                    ))}
                    {ports.open_ports?.length === 0 && (
                      <div className="flex justify-between items-center rounded-lg bg-emerald-950/15 border border-emerald-500/10 p-2 text-xs">
                        <span className="font-mono text-slate-300">All Scanned Ports Closed</span>
                        <span className="text-3xs font-semibold text-emerald-400 uppercase">Protected</span>
                      </div>
                    )}
                    <p className="text-4xs text-slate-500 pt-1">Ports scanned: {ports.scanned_ports?.join(", ")}</p>
                  </div>
                </div>

                {/* SSL TLS Certificate */}
                <div className="rounded-2xl glass p-5 border border-slate-800/80 space-y-3">
                  <span className="text-2xs font-semibold text-slate-400 uppercase tracking-wider">
                    SSL/TLS Certificate
                  </span>
                  
                  {ssl.status ? (
                    <div className="space-y-2 text-xs">
                      <div className="flex justify-between items-center">
                        <span className="text-slate-400">Issuer:</span>
                        <span className="text-white truncate max-w-[150px]" title={ssl.issuer}>{ssl.issuer}</span>
                      </div>
                      <div className="flex justify-between items-center">
                        <span className="text-slate-400">Common Name:</span>
                        <span className="text-white truncate max-w-[150px]" title={ssl.common_name}>{ssl.common_name}</span>
                      </div>
                      <div className="flex justify-between items-center">
                        <span className="text-slate-400">Status:</span>
                        <span className={`font-semibold ${
                          ssl.status === "healthy" ? "text-emerald-400" : "text-rose-400"
                        }`}>{ssl.status?.toUpperCase()}</span>
                      </div>
                      {ssl.days_remaining !== undefined && (
                        <div className="flex justify-between items-center border-t border-slate-900 pt-1.5 mt-1.5">
                          <span className="text-slate-400">Days Remaining:</span>
                          <span className={`font-bold ${ssl.days_remaining < 15 ? "text-amber-400" : "text-slate-300"}`}>
                            {ssl.days_remaining} days
                          </span>
                        </div>
                      )}
                    </div>
                  ) : (
                    <div className="text-xs text-slate-500">No SSL details scanned.</div>
                  )}
                </div>
              </div>

              {/* HTTP Security Headers */}
              <div className="rounded-2xl glass p-6 border border-slate-800/80 space-y-4">
                <div className="flex justify-between items-center">
                  <span className="text-2xs font-semibold text-slate-400 uppercase tracking-wider">
                    HTTP Security Headers
                  </span>
                  <span className={`rounded px-1.5 py-0.5 text-xs font-bold ${
                    headers.grade === "A" ? "bg-emerald-500/10 text-emerald-400 border border-emerald-500/20" :
                    headers.grade === "B" ? "bg-emerald-500/10 text-emerald-300" :
                    headers.grade === "C" ? "bg-amber-500/10 text-amber-400" :
                    "bg-rose-500/10 text-rose-400 border border-rose-500/20"
                  }`}>
                    Grade: {headers.grade}
                  </span>
                </div>

                <div className="space-y-2">
                  {headers.present?.map((h: any, idx: number) => (
                    <div key={idx} className="flex justify-between items-start rounded-xl bg-slate-900/30 border border-slate-900 p-3 text-xs">
                      <div>
                        <div className="flex items-center gap-1.5">
                          <Check className="h-3.5 w-3.5 text-emerald-400 shrink-0" />
                          <span className="font-bold text-white">{h.header}</span>
                        </div>
                        <p className="text-slate-400 text-3xs mt-1">{h.description}</p>
                      </div>
                      <span className="font-mono text-3xs text-indigo-400 truncate max-w-xs">{h.value}</span>
                    </div>
                  ))}
                  {headers.missing?.map((h: any, idx: number) => (
                    <div key={idx} className="flex justify-between items-start rounded-xl bg-slate-900/30 border border-red-500/10 p-3 text-xs">
                      <div>
                        <div className="flex items-center gap-1.5">
                          <AlertOctagon className="h-3.5 w-3.5 text-red-400 shrink-0" />
                          <span className="font-bold text-slate-200">{h.header}</span>
                        </div>
                        <p className="text-slate-400 text-3xs mt-1">{h.description}</p>
                      </div>
                      <span className={`inline-flex rounded px-1.5 py-0.25 text-3xs font-semibold ${
                        h.severity === "High" ? "bg-red-500/10 text-red-400" :
                        h.severity === "Medium" ? "bg-amber-500/10 text-amber-400" :
                        "bg-slate-800 text-slate-400"
                      }`}>
                        {h.severity}
                      </span>
                    </div>
                  ))}
                </div>
              </div>

              {/* Technologies Fingerprinted */}
              <div className="rounded-2xl glass p-5 border border-slate-800/80 space-y-3">
                <span className="text-2xs font-semibold text-slate-400 uppercase tracking-wider flex items-center gap-1">
                  <Server className="h-3.5 w-3.5 text-slate-400" />
                  Software & Technologies Fingerprint
                </span>
                
                <div className="grid grid-cols-1 sm:grid-cols-2 gap-2">
                  {tech.detected_technologies?.map((t: any, idx: number) => (
                    <div key={idx} className="rounded-xl bg-slate-900/40 border border-slate-900 p-2.5 text-xs flex justify-between">
                      <span className="text-slate-400">{t.source}:</span>
                      <span className="font-mono text-white text-3xs">{t.value}</span>
                    </div>
                  ))}
                  {tech.detected_technologies?.length === 0 && (
                    <p className="text-xs text-slate-500 col-span-2">No technologies exposed in response headers.</p>
                  )}
                </div>
              </div>

            </div>
          </div>
        )}

      </main>
    </div>
  );
}
