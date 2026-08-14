'use client';

import { useEffect, useState } from 'react';
import Link from 'next/link';
import {
  AlertTriangle,
  ArrowLeft,
  CheckCircle2,
  Clock,
  Info,
  RefreshCw,
  ShieldAlert,
  Store,
  Tag,
  User,
} from 'lucide-react';

interface Escalation {
  reference_id: string;
  seller_name: string;
  business_name: string;
  issue_type: string;
  summary: string;
  urgency: string;
  language: string;
  preferred_followup: string;
  status: string;
  created_at: string;
}

export default function EscalationsPage() {
  const [escalations, setEscalations] = useState<Escalation[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const fetchEscalations = async () => {
    setLoading(true);
    setError(null);
    try {
      const res = await fetch('/api/escalations');
      if (!res.ok) {
        throw new Error('Failed to fetch escalations');
      }
      const data = await res.json();
      setEscalations(data.escalations || []);
    } catch (err) {
      console.error('Error fetching escalations:', err);
      setError('Unable to load escalation records. Please try again.');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchEscalations();
  }, []);

  const formatDate = (isoStr: string) => {
    if (!isoStr) return '-';
    try {
      const d = new Date(isoStr);
      return d.toLocaleString('en-IN', {
        day: '2-digit',
        month: 'short',
        year: 'numeric',
        hour: '2-digit',
        minute: '2-digit',
        hour12: true,
      });
    } catch {
      return isoStr;
    }
  };

  const getUrgencyBadge = (urgency: string) => {
    const level = (urgency || '').toLowerCase();
    if (level === 'high') {
      return (
        <span className="inline-flex items-center gap-1.5 rounded-full border border-red-200 bg-red-50 px-2.5 py-1 text-xs font-semibold text-red-700">
          <AlertTriangle className="h-3.5 w-3.5 text-red-600" />
          High
        </span>
      );
    }
    if (level === 'medium') {
      return (
        <span className="inline-flex items-center gap-1.5 rounded-full border border-amber-200 bg-amber-50 px-2.5 py-1 text-xs font-semibold text-amber-700">
          <Info className="h-3.5 w-3.5 text-amber-600" />
          Medium
        </span>
      );
    }
    return (
      <span className="inline-flex items-center gap-1.5 rounded-full border border-slate-200 bg-slate-100 px-2.5 py-1 text-xs font-semibold text-slate-600">
        <Info className="h-3.5 w-3.5 text-slate-500" />
        {urgency || 'Low'}
      </span>
    );
  };

  const getStatusBadge = (status: string) => {
    const st = (status || 'Open').toLowerCase();
    if (st === 'open') {
      return (
        <span className="inline-flex items-center gap-1.5 rounded-full border border-emerald-200 bg-emerald-50 px-2.5 py-1 text-xs font-semibold text-emerald-700">
          <span className="h-2 w-2 animate-pulse rounded-full bg-emerald-600" />
          Open
        </span>
      );
    }
    return (
      <span className="inline-flex items-center gap-1.5 rounded-full border border-slate-200 bg-slate-100 px-2.5 py-1 text-xs font-semibold text-slate-700">
        <CheckCircle2 className="h-3.5 w-3.5 text-slate-500" />
        {status}
      </span>
    );
  };

  return (
    <main className="min-h-screen bg-[#FAFAF7] px-4 py-8 text-slate-900 sm:px-6 lg:px-8">
      <div className="mx-auto max-w-7xl">
        {/* Navigation & Header */}
        <div className="mb-8 flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
          <div>
            <Link
              href="/"
              className="mb-3 inline-flex items-center gap-2 rounded-xl border border-slate-200 bg-white px-3 py-1.5 text-xs font-semibold text-slate-700 shadow-2xs transition-colors hover:bg-slate-50"
            >
              <ArrowLeft className="h-4 w-4 text-[#2E7D32]" />
              <span>Back to Voice Assistant</span>
            </Link>
            <h1 className="text-3xl font-bold tracking-tight text-slate-900 sm:text-4xl">
              Escalation Dashboard
            </h1>
            <p className="mt-1 text-sm text-slate-600">
              Manage requests requiring human support for payment and order disputes.
            </p>
          </div>

          <div className="flex items-center gap-3">
            <button
              onClick={fetchEscalations}
              disabled={loading}
              className="inline-flex cursor-pointer items-center gap-2 rounded-xl border border-slate-200 bg-white px-4 py-2.5 text-xs font-semibold text-slate-700 shadow-2xs transition-colors hover:bg-slate-50 disabled:opacity-50"
            >
              <RefreshCw className={`h-4 w-4 text-[#2E7D32] ${loading ? 'animate-spin' : ''}`} />
              <span>Refresh</span>
            </button>
          </div>
        </div>

        {/* Stats Cards */}
        <div className="mb-8 grid gap-4 sm:grid-cols-3">
          <div className="rounded-2xl border border-slate-200/80 bg-white p-5 shadow-2xs">
            <div className="flex items-center justify-between">
              <span className="text-xs font-medium text-slate-500">Total Escalations</span>
              <div className="rounded-xl bg-[#2E7D32]/10 p-2 text-[#2E7D32]">
                <ShieldAlert className="h-5 w-5" />
              </div>
            </div>
            <p className="mt-2 text-3xl font-bold text-slate-900">{escalations.length}</p>
          </div>

          <div className="rounded-2xl border border-slate-200/80 bg-white p-5 shadow-2xs">
            <div className="flex items-center justify-between">
              <span className="text-xs font-medium text-slate-500">Open Disputes</span>
              <div className="rounded-xl bg-emerald-500/10 p-2 text-emerald-700">
                <CheckCircle2 className="h-5 w-5" />
              </div>
            </div>
            <p className="mt-2 text-3xl font-bold text-slate-900">
              {escalations.filter((e) => e.status?.toLowerCase() === 'open').length}
            </p>
          </div>

          <div className="rounded-2xl border border-slate-200/80 bg-white p-5 shadow-2xs">
            <div className="flex items-center justify-between">
              <span className="text-xs font-medium text-slate-500">High Urgency</span>
              <div className="rounded-xl bg-red-500/10 p-2 text-red-600">
                <AlertTriangle className="h-5 w-5" />
              </div>
            </div>
            <p className="mt-2 text-3xl font-bold text-slate-900">
              {escalations.filter((e) => e.urgency?.toLowerCase() === 'high').length}
            </p>
          </div>
        </div>

        {/* Table Container */}
        <div className="overflow-hidden rounded-3xl border border-slate-200/80 bg-white shadow-xs">
          {error ? (
            <div className="p-8 text-center text-sm text-red-600">{error}</div>
          ) : loading && escalations.length === 0 ? (
            <div className="flex items-center justify-center p-12 text-sm text-slate-500">
              <RefreshCw className="mr-2 h-5 w-5 animate-spin text-[#2E7D32]" />
              Loading escalations...
            </div>
          ) : escalations.length === 0 ? (
            <div className="p-12 text-center">
              <div className="mx-auto mb-3 inline-flex rounded-full bg-[#2E7D32]/10 p-4 text-[#2E7D32]">
                <ShieldAlert className="h-8 w-8" />
              </div>
              <h3 className="text-base font-semibold text-slate-900">No Escalation Requests</h3>
              <p className="mt-1 text-xs text-slate-500">
                All seller requests are currently being handled by the assistant.
              </p>
            </div>
          ) : (
            <div className="overflow-x-auto">
              <table className="w-full text-left text-xs">
                <thead className="border-b border-slate-100 bg-slate-50/80 text-[11px] font-semibold tracking-wider text-slate-500 uppercase">
                  <tr>
                    <th className="px-6 py-4">Reference ID</th>
                    <th className="px-6 py-4">Seller & Business</th>
                    <th className="px-6 py-4">Issue Type</th>
                    <th className="px-6 py-4">Urgency</th>
                    <th className="px-6 py-4">Status</th>
                    <th className="px-6 py-4">Follow-up & Lang</th>
                    <th className="px-6 py-4">Summary</th>
                    <th className="px-6 py-4">Created Time</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100 font-medium text-slate-700">
                  {escalations.map((item) => (
                    <tr key={item.reference_id} className="transition-colors hover:bg-slate-50/60">
                      <td className="px-6 py-4 font-mono font-bold text-slate-900">
                        {item.reference_id}
                      </td>
                      <td className="px-6 py-4">
                        <div className="flex items-center gap-2">
                          <User className="h-4 w-4 shrink-0 text-slate-400" />
                          <div>
                            <p className="font-semibold text-slate-900">{item.seller_name}</p>
                            <p className="text-[11px] text-slate-500">{item.business_name}</p>
                          </div>
                        </div>
                      </td>
                      <td className="px-6 py-4">
                        <span className="inline-flex items-center gap-1 font-semibold text-slate-800">
                          <Tag className="h-3.5 w-3.5 text-[#2E7D32]" />
                          {item.issue_type}
                        </span>
                      </td>
                      <td className="px-6 py-4">{getUrgencyBadge(item.urgency)}</td>
                      <td className="px-6 py-4">{getStatusBadge(item.status)}</td>
                      <td className="px-6 py-4">
                        <div>
                          <p className="text-slate-800">{item.preferred_followup || 'Phone'}</p>
                          <p className="text-[11px] text-slate-400">{item.language || 'English'}</p>
                        </div>
                      </td>
                      <td className="max-w-xs px-6 py-4">
                        <p className="line-clamp-2 leading-relaxed text-slate-600">
                          {item.summary || 'No summary provided.'}
                        </p>
                      </td>
                      <td className="px-6 py-4 whitespace-nowrap text-slate-500">
                        <div className="flex items-center gap-1.5">
                          <Clock className="h-3.5 w-3.5 text-slate-400" />
                          <span>{formatDate(item.created_at)}</span>
                        </div>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </div>
      </div>
    </main>
  );
}
