import { logoutUser } from '@/lib/auth';
import { NextResponse } from 'next/server';

export async function POST() {
  try {
    await logoutUser();
    return NextResponse.json({ success: true, message: 'Logged out successfully' });
  } catch (error) {
    console.error('Logout error:', error);
    return NextResponse.json(
      { success: false, error: 'Internal Server Error' },
      { status: 500 }
    );
  }
}
