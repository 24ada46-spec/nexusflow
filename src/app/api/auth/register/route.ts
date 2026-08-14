import { db } from '@/lib/db';
import { hashPassword, createSessionToken } from '@/lib/auth';
import { NextResponse } from 'next/server';
import { cookies } from 'next/headers';
import { z } from 'zod';

const registerSchema = z.object({
  name: z.string().min(2, 'Name must be at least 2 characters'),
  email: z.string().email('Invalid email address'),
  password: z.string().min(6, 'Password must be at least 6 characters'),
  inviteCode: z.string().optional(),
});

export async function POST(request: Request) {
  try {
    const body = await request.json();
    const result = registerSchema.safeParse(body);

    if (!result.success) {
      return NextResponse.json(
        { success: false, error: result.error.errors[0].message },
        { status: 400 }
      );
    }

    const { name, email, password, inviteCode } = result.data;

    // Check if email already exists
    const existingUser = await db.user.findUnique({
      where: { email: email.toLowerCase() },
    });

    if (existingUser) {
      return NextResponse.json(
        { success: false, error: 'Email already registered' },
        { status: 409 }
      );
    }

    // Create user
    const passwordHash = hashPassword(password);
    const user = await db.user.create({
      data: {
        name,
        email: email.toLowerCase(),
        passwordHash,
        status: 'ACTIVE',
      },
    });

    let workspaceId = '';

    if (inviteCode) {
      // Find workspace by invite code
      const workspace = await db.workspace.findUnique({
        where: { inviteCode },
      });

      if (!workspace) {
        return NextResponse.json(
          { success: false, error: 'Invalid invite code' },
          { status: 400 }
        );
      }

      workspaceId = workspace.id;

      // Add user to workspace as member
      await db.workspaceMember.create({
        data: {
          workspaceId,
          userId: user.id,
          role: 'MEMBER',
          department: 'Engineering',
        },
      });

      // Log activity
      await db.activityLog.create({
        data: {
          description: `${user.name} joined workspace via invite code`,
          actionType: 'AUTH',
          userId: user.id,
          workspaceId,
        },
      });
    } else {
      // Create new organization and workspace for the user
      const org = await db.organization.create({
        data: {
          name: `${name}'s Corp`,
        },
      });

      const randomInvite = Math.random().toString(36).substring(2, 8).toUpperCase();
      const workspace = await db.workspace.create({
        data: {
          name: `${name}'s Workspace`,
          inviteCode: `NEXUS-${randomInvite}`,
          organizationId: org.id,
        },
      });

      workspaceId = workspace.id;

      // Add user to workspace as OWNER
      await db.workspaceMember.create({
        data: {
          workspaceId,
          userId: user.id,
          role: 'OWNER',
          department: 'Management',
        },
      });

      // Create default chat channel
      await db.message.create({
        data: {
          content: `Welcome to ${workspace.name}! Get started by planning sprints or creating tasks.`,
          channelName: 'general',
          senderId: user.id,
          workspaceId,
        },
      });

      // Log activity
      await db.activityLog.create({
        data: {
          description: `${user.name} registered and created workspace "${workspace.name}"`,
          actionType: 'AUTH',
          userId: user.id,
          workspaceId,
        },
      });
    }

    // Sign JWT and set cookie
    const token = await createSessionToken({
      userId: user.id,
      email: user.email,
      name: user.name,
    });

    const cookieStore = await cookies();
    cookieStore.set('session', token, {
      httpOnly: true,
      secure: process.env.NODE_ENV === 'production',
      sameSite: 'lax',
      path: '/',
      maxAge: 60 * 60 * 24 * 7, // 7 days
    });

    return NextResponse.json({
      success: true,
      data: {
        id: user.id,
        name: user.name,
        email: user.email,
        workspaceId,
      },
    });
  } catch (error) {
    console.error('Registration error:', error);
    return NextResponse.json(
      { success: false, error: 'Internal Server Error' },
      { status: 500 }
    );
  }
}
