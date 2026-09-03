// middleware.ts

import { auth } from "@/src/auth/auth";
import type { Session } from "next-auth";
import { NextRequest, NextResponse } from "next/server";

type NextAuthRequest = NextRequest & { auth: Session | null };

export default auth((req: NextAuthRequest) => {
  if (!req.auth) {
    return NextResponse.redirect(new URL("/login", req.url));
  }
});
export const config = {
  matcher: [
    "/dashboard/:path*",
    "/wardrobe/:path*",
    "/profile/:path*",
    "/outfits/:path*",
  ],
};
