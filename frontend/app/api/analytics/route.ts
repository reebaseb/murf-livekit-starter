import { NextResponse } from 'next/server';
import fs from 'fs';
import { DatabaseSync } from 'node:sqlite';
import path from 'path';

export const revalidate = 0;

export async function GET() {
  try {
    const dbPath = path.resolve(process.cwd(), '../backend/seller_memory.db');

    const defaultFailureBreakdown = {
      'User Ended Call': 0,
      'Tool Failure': 0,
      'API Failure': 0,
      'Incomplete Task': 0,
      Unknown: 0,
    };

    if (!fs.existsSync(dbPath)) {
      return NextResponse.json({
        metrics: {
          total_calls: 0,
          successful_calls: 0,
          failed_calls: 0,
          success_rate: 0,
          success_rate_formatted: '0%',
        },
        recent_calls: [],
        failure_breakdown: defaultFailureBreakdown,
      });
    }

    const db = new DatabaseSync(dbPath);

    // Ensure table exists before querying
    db.exec(`
      CREATE TABLE IF NOT EXISTS call_analytics (
        call_id TEXT PRIMARY KEY,
        seller_name TEXT,
        business_name TEXT,
        call_type TEXT,
        outcome TEXT,
        failure_reason TEXT,
        duration INTEGER,
        channel TEXT,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
      );
    `);

    // 1. Calculate KPI Metrics
    const totalStmt = db.prepare(`SELECT COUNT(*) as total FROM call_analytics`);
    const totalRow = totalStmt.get() as { total: number } | undefined;
    const total = totalRow?.total || 0;

    const successStmt = db.prepare(
      `SELECT COUNT(*) as cnt FROM call_analytics WHERE outcome = 'SUCCESS'`
    );
    const successRow = successStmt.get() as { cnt: number } | undefined;
    const successful = successRow?.cnt || 0;

    const failedStmt = db.prepare(
      `SELECT COUNT(*) as cnt FROM call_analytics WHERE outcome = 'FAILED'`
    );
    const failedRow = failedStmt.get() as { cnt: number } | undefined;
    const failed = failedRow?.cnt || 0;

    const success_rate = total > 0 ? Math.round((successful / total) * 100) : 0;

    // 2. Fetch Recent Calls (latest 10, newest first)
    const recentStmt = db.prepare(`
      SELECT 
        call_id,
        seller_name,
        business_name,
        call_type,
        outcome,
        failure_reason,
        duration,
        channel,
        created_at
      FROM call_analytics
      ORDER BY created_at DESC, ROWID DESC
      LIMIT 10;
    `);
    const recent_calls = recentStmt.all();

    // 3. Calculate Failure Breakdown
    const breakdownStmt = db.prepare(`
      SELECT failure_reason, COUNT(*) as count
      FROM call_analytics
      WHERE outcome = 'FAILED'
      GROUP BY failure_reason;
    `);
    const rows = breakdownStmt.all() as { failure_reason: string; count: number }[];

    const failure_breakdown: Record<string, number> = { ...defaultFailureBreakdown };

    for (const r of rows) {
      if (r.failure_reason && r.failure_reason in failure_breakdown) {
        failure_breakdown[r.failure_reason] = Number(r.count);
      } else if (r.failure_reason) {
        failure_breakdown['Unknown'] += Number(r.count);
      }
    }

    db.close();

    return NextResponse.json(
      {
        metrics: {
          total_calls: total,
          successful_calls: successful,
          failed_calls: failed,
          success_rate,
          success_rate_formatted: `${success_rate}%`,
        },
        recent_calls,
        failure_breakdown,
      },
      {
        headers: {
          'Cache-Control': 'no-store, max-age=0',
        },
      }
    );
  } catch (error) {
    console.error('Error fetching analytics:', error);
    return NextResponse.json(
      { error: 'Failed to fetch analytics', details: String(error) },
      { status: 500 }
    );
  }
}
