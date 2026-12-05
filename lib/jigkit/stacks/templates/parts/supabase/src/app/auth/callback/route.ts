import { NextResponse } from "next/server";
import { callbackError } from "@/lib/sign-in-error";
import { supabaseConfigured, supabaseServer } from "@/server/supabase";

// The magic link lands here with a one-time code; exchanging it sets the session cookies.
export async function GET(request: Request) {
  const url = new URL(request.url);
  const code = url.searchParams.get("code");
  if (!supabaseConfigured()) return NextResponse.redirect(new URL("/login?error=setup", url.origin));
  // no code: Supabase refused the link itself (old, or already used) and says why on the address
  if (!code) return NextResponse.redirect(new URL(`/login?error=${callbackError(url.searchParams)}`, url.origin));
  const supabase = await supabaseServer();
  const { error } = await supabase.auth.exchangeCodeForSession(code);
  // the code only works in the browser that asked, and only for the newest link
  if (error) return NextResponse.redirect(new URL("/login?error=link", url.origin));
  return NextResponse.redirect(new URL("/account", url.origin));
}
