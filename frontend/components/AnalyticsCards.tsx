'use client';

import { CheckCircle, PhoneCall, TrendingUp, XCircle } from 'lucide-react';

interface Metrics {
  total_calls: number;
  successful_calls: number;
  failed_calls: number;
  success_rate: number;
  success_rate_formatted: string;
}

interface AnalyticsCardsProps {
  metrics: Metrics;
}

export function AnalyticsCards({ metrics }: AnalyticsCardsProps) {
  return (
    <div className="grid items-stretch gap-4 sm:grid-cols-2 lg:grid-cols-4">
      {/* Card 1: Total Calls */}
      <div className="flex flex-col justify-between rounded-2xl border border-slate-200/80 bg-white p-5 shadow-2xs">
        <div className="flex items-center justify-between">
          <span className="text-xs font-semibold tracking-wider text-slate-500 uppercase">
            Total Calls
          </span>
          <div className="rounded-xl bg-[#2E7D32]/10 p-2 text-[#2E7D32]">
            <PhoneCall className="h-5 w-5" />
          </div>
        </div>
        <p className="mt-4 text-3xl font-bold text-slate-900">{metrics.total_calls}</p>
      </div>

      {/* Card 2: Successful Calls */}
      <div className="flex flex-col justify-between rounded-2xl border border-slate-200/80 bg-white p-5 shadow-2xs">
        <div className="flex items-center justify-between">
          <span className="text-xs font-semibold tracking-wider text-slate-500 uppercase">
            Successful Calls
          </span>
          <div className="rounded-xl bg-emerald-500/10 p-2 text-emerald-700">
            <CheckCircle className="h-5 w-5" />
          </div>
        </div>
        <p className="mt-4 text-3xl font-bold text-slate-900">{metrics.successful_calls}</p>
      </div>

      {/* Card 3: Failed Calls */}
      <div className="flex flex-col justify-between rounded-2xl border border-slate-200/80 bg-white p-5 shadow-2xs">
        <div className="flex items-center justify-between">
          <span className="text-xs font-semibold tracking-wider text-slate-500 uppercase">
            Failed Calls
          </span>
          <div className="rounded-xl bg-red-500/10 p-2 text-red-600">
            <XCircle className="h-5 w-5" />
          </div>
        </div>
        <p className="mt-4 text-3xl font-bold text-slate-900">{metrics.failed_calls}</p>
      </div>

      {/* Card 4: Success Rate (Largest / Featured Card) */}
      <div className="flex flex-col justify-between rounded-2xl border-2 border-[#2E7D32]/30 bg-gradient-to-br from-emerald-50/70 via-white to-white p-6 shadow-xs sm:col-span-2 lg:col-span-1">
        <div className="flex items-center justify-between">
          <span className="text-xs font-bold tracking-wider text-[#2E7D32] uppercase">
            Success Rate
          </span>
          <div className="rounded-xl bg-[#2E7D32] p-2 text-white shadow-xs">
            <TrendingUp className="h-5 w-5" />
          </div>
        </div>
        <div className="mt-3">
          <p className="text-4xl font-extrabold text-slate-900 sm:text-5xl">
            {metrics.success_rate_formatted || `${metrics.success_rate}%`}
          </p>
          <p className="mt-1 text-xs text-slate-500">
            Percentage of calls reaching business objectives
          </p>
        </div>
      </div>
    </div>
  );
}
