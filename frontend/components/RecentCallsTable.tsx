'use client';

import { CheckCircle2, Clock, Globe, PhoneCall, User, XCircle } from 'lucide-react';

export interface CallRecord {
  call_id: string;
  seller_name: string;
  business_name: string;
  call_type: string;
  outcome: string;
  failure_reason: string | null;
  duration: number;
  channel: string;
  created_at: string;
}

interface RecentCallsTableProps {
  calls: CallRecord[];
}

export function RecentCallsTable({ calls }: RecentCallsTableProps) {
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

  const formatDuration = (seconds: number) => {
    if (!seconds || seconds <= 0) return '0s';
    const mins = Math.floor(seconds / 60);
    const secs = seconds % 60;
    if (mins > 0) {
      return `${mins}m ${secs}s`;
    }
    return `${secs}s`;
  };

  const getStatusBadge = (outcome: string, reason: string | null) => {
    const isSuccess = (outcome || '').toUpperCase() === 'SUCCESS';
    if (isSuccess) {
      return (
        <span className="inline-flex items-center gap-1.5 rounded-full border border-emerald-200 bg-emerald-50 px-2.5 py-1 text-xs font-semibold text-emerald-700">
          <CheckCircle2 className="h-3.5 w-3.5 text-emerald-600" />
          SUCCESS
        </span>
      );
    }
    return (
      <span
        title={reason ? `Reason: ${reason}` : undefined}
        className="inline-flex items-center gap-1.5 rounded-full border border-red-200 bg-red-50 px-2.5 py-1 text-xs font-semibold text-red-700"
      >
        <XCircle className="h-3.5 w-3.5 text-red-600" />
        FAILED
      </span>
    );
  };

  const getChannelBadge = (channel: string) => {
    const ch = (channel || 'Browser').toLowerCase();
    if (ch === 'outbound') {
      return (
        <span className="inline-flex items-center gap-1 rounded-md border border-purple-200 bg-purple-50 px-2 py-0.5 text-xs font-medium text-purple-700">
          <PhoneCall className="h-3 w-3 text-purple-600" />
          Outbound
        </span>
      );
    }
    return (
      <span className="inline-flex items-center gap-1 rounded-md border border-sky-200 bg-sky-50 px-2 py-0.5 text-xs font-medium text-sky-700">
        <Globe className="h-3 w-3 text-sky-600" />
        Browser
      </span>
    );
  };

  return (
    <div className="overflow-hidden rounded-3xl border border-slate-200/80 bg-white shadow-xs">
      <div className="border-b border-slate-100 px-6 py-4">
        <h2 className="text-lg font-bold text-slate-900">Recent Calls</h2>
        <p className="text-xs text-slate-500">
          Latest completed voice agent conversations (newest first)
        </p>
      </div>

      {calls.length === 0 ? (
        <div className="p-12 text-center text-sm text-slate-500">No calls recorded yet.</div>
      ) : (
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead className="border-b border-slate-100 bg-slate-50/80 text-[11px] font-semibold tracking-wider text-slate-500 uppercase">
              <tr>
                <th className="px-6 py-4">Time</th>
                <th className="px-6 py-4">Seller</th>
                <th className="px-6 py-4">Business</th>
                <th className="px-6 py-4">Call Type</th>
                <th className="px-6 py-4">Channel</th>
                <th className="px-6 py-4">Status</th>
                <th className="px-6 py-4">Duration</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100 font-medium text-slate-700">
              {calls.map((call) => (
                <tr key={call.call_id} className="transition-colors hover:bg-slate-50/60">
                  <td className="px-6 py-4 whitespace-nowrap text-slate-500">
                    <div className="flex items-center gap-1.5">
                      <Clock className="h-3.5 w-3.5 text-slate-400" />
                      <span>{formatDate(call.created_at)}</span>
                    </div>
                  </td>
                  <td className="px-6 py-4">
                    <div className="flex items-center gap-2">
                      <User className="h-3.5 w-3.5 shrink-0 text-slate-400" />
                      <span className="font-semibold text-slate-900">
                        {call.seller_name || 'Unknown'}
                      </span>
                    </div>
                  </td>
                  <td className="px-6 py-4 text-slate-600">{call.business_name || 'Unknown'}</td>
                  <td className="px-6 py-4">
                    <span className="font-semibold text-slate-800">
                      {call.call_type || 'Unknown'}
                    </span>
                  </td>
                  <td className="px-6 py-4">{getChannelBadge(call.channel)}</td>
                  <td className="px-6 py-4">
                    <div className="flex flex-col gap-0.5">
                      {getStatusBadge(call.outcome, call.failure_reason)}
                      {call.outcome?.toUpperCase() === 'FAILED' && call.failure_reason && (
                        <span className="pl-1 text-[10px] font-normal text-slate-400">
                          {call.failure_reason}
                        </span>
                      )}
                    </div>
                  </td>
                  <td className="px-6 py-4 font-mono whitespace-nowrap text-slate-600">
                    {formatDuration(call.duration)}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}
