import { NextResponse } from 'next/server';
import type { NextRequest } from 'next/server';
import { jwtVerify } from 'jose';

const JWT_SECRET = new TextEncoder().encode(
  process.env.JWT_SECRET || 'nexusflow-super-secret-key-change-in-production'
);

export async function middleware(request: NextRequest) {
  const { pathname } = request.nextUrl;
  const token = request.cookies.get('session')?.value;

  let isValid = false;
  if (token) {
    try {
      await jwtVerify(token, JWT_SECRET, {
        algorithms: ['HS256'],
      });
      isValid = true;
    } catch (e) {
      isValid = false;
    }
  }

  // Protect /workspace routes
  if (pathname.startsWith('/workspace') && !isValid) {
    const loginUrl = new URL('/auth/login', request.url);
    // Keep track of redirect target
    loginUrl.searchParams.set('callbackUrl', pathname);
    return NextResponse.redirect(loginUrl);
  }

  // Protect /auth routes (prevent logged-in users from seeing login/register)
  if (pathname.startsWith('/auth') && isValid) {
    return NextResponse.redirect(new URL('/workspace', request.url));
  }

  // If hitting root and logged in, jump straight to workspace dashboard
  if (pathname === '/' && isValid) {
    return NextResponse.redirect(new URL('/workspace', request.url));
  }

  return NextResponse.next();
}

export const config = {
  // Run middleware on workspace routes, auth routes, and root
  matcher: ['/workspace/:path*', '/auth/:path*', '/'],
};
