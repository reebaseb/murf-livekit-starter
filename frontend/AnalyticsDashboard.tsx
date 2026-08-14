'use client';

import { useCallback, useEffect, useRef, useState } from 'react';
import Link from 'next/link';
import { AlertCircle, ArrowLeft, BarChart2, RefreshCw, ShieldAlert } from 'lucide-react';
import { AnalyticsCards } from '@/components/AnalyticsCards';
import { FailureBreakdown } from '@/components/FailureBreakdown';
import { CallRecord, RecentCallsTable } from '@/components/RecentCallsTable';

interface Metrics {
  total_calls: number;
  successful_calls: number;
  failed_calls: number;
  success_rate: number;
  success_rate_formatted: string;
}

interface AnalyticsData {
  metrics: Metrics;
  recent_calls: CallRecord[];
  failure_breakdown: Record<string, number>;
}

export function AnalyticsDashboard() {
  const [data, setData] = useState<AnalyticsData>({
    metrics: {
      total_calls: 0,
      successful_calls: 0,
      failed_calls: 0,
      success_rate: 0,
      success_rate_formatted: '0%',
    },
    recent_calls: [],
    failure_breakdown: {
      'User Ended Call': 0,
      'Tool Failure': 0,
      'API Failure': 0,
      'Incomplete Task': 0,
      Unknown: 0,
    },
  });

  const [initialLoading, setInitialLoading] = useState<boolean>(true);
  const [refreshing, setRefreshing] = useState<boolean>(false);
  const [error, setError] = useState<string | null>(null);

  const hasLoadedRef = useRef<boolean>(false);

  const fetchAnalytics = useCallback(async (isManualRefresh = false) => {
    if (isManualRefresh) {
      setRefreshing(true);
    }
    setError(null);
    try {
      const res = await fetch('/api/analytics', {
        cache: 'no-store',
      });
      if (!res.ok) {
        throw new Error(`Server returned ${res.status}`);
      }
      const json = await res.json();
      // Ensure all sections update together atomically
      if (json && json.metrics) {
        setData(json);
      }
      hasLoadedRef.current = true;
    } catch (err) {
      console.error('Error fetching analytics data:', err);
      setError('Backend temporarily unavailable. Retrying automatically...');
      // Keep existing data on error per requirements
    } finally {
      setInitialLoading(false);
      setRefreshing(false);
    }
  }, []);

  useEffect(() => {
    // 1. Initial fetch on mount
    fetchAnalytics(false);

    // 2. Automatic polling every 5 seconds while dashboard is open
    const interval = setInterval(() => {
      fetchAnalytics(false);
    }, 5000);

    return () => clearInterval(interval);
  }, [fetchAnalytics]);

  return (
    <main className="min-h-screen bg-[#FAFAF7] px-4 py-8 text-slate-900 sm:px-6 lg:px-8">
      <div className="mx-auto max-w-7xl space-y-8">
        {/* Navigation & Header */}
        <div className="flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
          <div>
            <div className="mb-3 flex items-center gap-2">
              <Link
                href="/"
                className="inline-flex items-center gap-2 rounded-xl border border-slate-200 bg-white px-3 py-1.5 text-xs font-semibold text-slate-700 shadow-2xs transition-colors hover:bg-slate-50"
              >
                <ArrowLeft className="h-4 w-4 text-[#2E7D32]" />
                <span>Back to Voice Assistant</span>
              </Link>
              <Link
                href="/escalations"
                className="inline-flex items-center gap-2 rounded-xl border border-slate-200 bg-white px-3 py-1.5 text-xs font-semibold text-slate-700 shadow-2xs transition-colors hover:bg-slate-50"
              >
                <ShieldAlert className="h-4 w-4 text-[#2E7D32]" />
                <span>Escalation Dashboard</span>
              </Link>
            </div>
            <div className="flex items-center gap-3">
              <div className="rounded-2xl bg-[#2E7D32]/10 p-2.5 text-[#2E7D32]">
                <BarChart2 className="h-7 w-7" />
              </div>
              <div>
                <h1 className="text-3xl font-bold tracking-tight text-slate-900 sm:text-4xl">
                  Call Analytics Dashboard
                </h1>
                <p className="mt-0.5 text-sm text-slate-600">
                  Real-time call outcome logging and performance metrics for Vyapaar Voice Assistant
                </p>
              </div>
            </div>
          </div>

          <div className="flex items-center gap-3">
            <button
              onClick={() => fetchAnalytics(true)}
              disabled={refreshing || initialLoading}
              className="inline-flex cursor-pointer items-center gap-2 rounded-xl border border-slate-200 bg-white px-4 py-2.5 text-xs font-semibold text-slate-700 shadow-2xs transition-colors hover:bg-slate-50 disabled:opacity-50"
            >
              <RefreshCw className={`h-4 w-4 text-[#2E7D32] ${refreshing ? 'animate-spin' : ''}`} />
              <span>Refresh</span>
            </button>
          </div>
        </div>

        {/* Non-blocking error banner preserving existing data */}
        {error && (
          <div className="flex items-center gap-2.5 rounded-2xl border border-amber-200/90 bg-amber-50/90 px-4 py-3 text-xs font-medium text-amber-800 shadow-2xs">
            <AlertCircle className="h-4 w-4 shrink-0 text-amber-600" />
            <span>{error}</span>
          </div>
        )}

        {/* Show full loading spinner ONLY during initial load */}
        {initialLoading && !hasLoadedRef.current ? (
          <div className="flex flex-col items-center justify-center py-24 text-center">
            <RefreshCw className="h-8 w-8 animate-spin text-[#2E7D32]" />
            <p className="mt-3 text-sm font-medium text-slate-600">
              Loading call analytics data...
            </p>
          </div>
        ) : (
          <>
            {/* SECTION 1: Analytics Overview (KPI Cards) */}
            <section>
              <AnalyticsCards metrics={data.metrics} />
            </section>

            {/* SECTION 2: Recent Calls Table */}
            <section>
              <RecentCallsTable calls={data.recent_calls} />
            </section>

            {/* SECTION 3: Failure Breakdown */}
            <section>
              <FailureBreakdown breakdown={data.failure_breakdown} />
            </section>
          </>
        )}
      </div>
    </main>
  );
}

export default AnalyticsDashboard;
