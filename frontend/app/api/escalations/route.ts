import { NextResponse } from 'next/server';
import { DatabaseSync } from 'node:sqlite';
import path from 'path';
import fs from 'fs';

export const revalidate = 0;

export async function GET() {
  try {
    // Resolve path to backend SQLite database file
    const dbPath = path.resolve(process.cwd(), '../backend/seller_memory.db');

    if (!fs.existsSync(dbPath)) {
      return NextResponse.json({ escalations: [] });
    }

    const db = new DatabaseSync(dbPath);
    
    // Ensure table exists before querying
    db.exec(`
      CREATE TABLE IF NOT EXISTS escalations (
        reference_id TEXT PRIMARY KEY,
        seller_name TEXT NOT NULL,
        business_name TEXT NOT NULL,
        issue_type TEXT NOT NULL,
        summary TEXT,
        urgency TEXT NOT NULL,
        language TEXT,
        preferred_followup TEXT,
        status TEXT DEFAULT 'Open',
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
      );
    `);

    const query = db.prepare(`
      SELECT 
        reference_id,
        seller_name,
        business_name,
        issue_type,
        summary,
        urgency,
        language,
        preferred_followup,
        status,
        created_at
      FROM escalations
      ORDER BY created_at DESC, ROWID DESC;
    `);

    const escalations = query.all();
    db.close();

    return NextResponse.json(
      { escalations },
      {
        headers: {
          'Cache-Control': 'no-store, max-age=0',
        },
      }
    );
  } catch (error) {
    console.error('Error fetching escalations:', error);
    return NextResponse.json(
      { error: 'Failed to fetch escalations', details: String(error) },
      { status: 500 }
    );
  }
}
