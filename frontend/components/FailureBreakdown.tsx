'use client';

import { AlertTriangle, FileQuestion, HelpCircle, PhoneOff, Wrench } from 'lucide-react';

interface FailureBreakdownProps {
  breakdown: Record<string, number>;
}

export function FailureBreakdown({ breakdown }: FailureBreakdownProps) {
  const categories = [
    {
      key: 'User Ended Call',
      label: 'User Ended Call',
      icon: PhoneOff,
      color: 'text-amber-600',
      bg: 'bg-amber-500/10',
      border: 'border-amber-100',
    },
    {
      key: 'Tool Failure',
      label: 'Tool Failure',
      icon: Wrench,
      color: 'text-red-600',
      bg: 'bg-red-500/10',
      border: 'border-red-100',
    },
    {
      key: 'API Failure',
      label: 'API Failure',
      icon: AlertTriangle,
      color: 'text-rose-600',
      bg: 'bg-rose-500/10',
      border: 'border-rose-100',
    },
    {
      key: 'Incomplete Task',
      label: 'Incomplete Task',
      icon: FileQuestion,
      color: 'text-orange-600',
      bg: 'bg-orange-500/10',
      border: 'border-orange-100',
    },
    {
      key: 'Unknown',
      label: 'Unknown',
      icon: HelpCircle,
      color: 'text-slate-600',
      bg: 'bg-slate-500/10',
      border: 'border-slate-100',
    },
  ];

  return (
    <div className="rounded-3xl border border-slate-200/80 bg-white p-6 shadow-xs">
      <div className="mb-4">
        <h2 className="text-lg font-bold text-slate-900">Failure Breakdown</h2>
        <p className="text-xs text-slate-500">
          Categorized breakdown of unsuccessful conversation logs from SQLite
        </p>
      </div>

      <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-5">
        {categories.map((cat) => {
          const Icon = cat.icon;
          const count = breakdown?.[cat.key] ?? 0;
          return (
            <div
              key={cat.key}
              className={`flex flex-col justify-between rounded-2xl border ${cat.border} bg-white p-4 shadow-2xs transition-colors hover:bg-slate-50/50`}
            >
              <div className="flex items-center justify-between">
                <span className="text-xs font-semibold text-slate-600">{cat.label}</span>
                <div className={`rounded-xl ${cat.bg} p-1.5 ${cat.color}`}>
                  <Icon className="h-4 w-4" />
                </div>
              </div>
              <p className="mt-3 text-2xl font-bold text-slate-900">{count}</p>
            </div>
          );
        })}
      </div>
    </div>
  );
}
