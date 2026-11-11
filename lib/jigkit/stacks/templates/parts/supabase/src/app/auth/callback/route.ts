import { NextResponse } from "next/server";
import { supabaseConfigured, supabaseServer } from "@/server/supabase";

// The magic link lands here with a one-time code; exchanging it sets the session cookies.
export async function GET(request: Request) {
  const url = new URL(request.url);
  const code = url.searchParams.get("code");
  if (!code || !supabaseConfigured()) return NextResponse.redirect(new URL("/login?error=send", url.origin));
  const supabase = await supabaseServer();
  const { error } = await supabase.auth.exchangeCodeForSession(code);
  if (error) return NextResponse.redirect(new URL("/login?error=send", url.origin));
  return NextResponse.redirect(new URL("/account", url.origin));
}
