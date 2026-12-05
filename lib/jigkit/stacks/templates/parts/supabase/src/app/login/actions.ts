"use server";

import { redirect } from "next/navigation";
import { supabaseConfigured, supabaseServer } from "@/server/supabase";
import { sendError } from "@/lib/sign-in-error";
import { site } from "@/lib/site";

// Magic-link sign-in: the person types an email, Supabase mails a link, the link lands on /auth/callback.
export async function sendLink(formData: FormData) {
  const email = String(formData.get("email") ?? "").trim();
  if (!email.includes("@")) redirect("/login?error=email");
  if (!supabaseConfigured()) redirect("/login?error=setup");
  const supabase = await supabaseServer();
  const { error } = await supabase.auth.signInWithOtp({
    email,
    options: { emailRedirectTo: `${site.url}/auth/callback` },
  });
  if (error) redirect(`/login?error=${sendError(error)}`);
  redirect("/login?sent=1");
}
