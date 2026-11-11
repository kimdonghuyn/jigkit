import { NextResponse } from "next/server";
import { supabaseConfigured, supabaseServer } from "@/server/supabase";

export async function POST(request: Request) {
  const url = new URL(request.url);
  if (supabaseConfigured()) {
    const supabase = await supabaseServer();
    await supabase.auth.signOut();
  }
  return NextResponse.redirect(new URL("/", url.origin), { status: 303 });
}
