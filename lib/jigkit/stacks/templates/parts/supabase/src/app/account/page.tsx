import { redirect } from "next/navigation";
import { connection } from "next/server";
import { Suspense } from "react";
import { FunnelStep } from "@/components/FunnelStep";
import { privateMetadata } from "@/lib/site";
import { supabaseConfigured, supabaseServer } from "@/server/supabase";

export const metadata = privateMetadata("Your account");

export default function Account() {
  return (
    <main className="mx-auto w-full max-w-md px-6 py-16">
      <Suspense fallback={<p className="text-zinc-600">Loading…</p>}>
        <AccountBody />
      </Suspense>
    </main>
  );
}

// journeys/sign-in.md: who is signed in is "now" — read from the cookies on every request, never prerendered.
async function AccountBody() {
  await connection();
  if (!supabaseConfigured()) redirect("/login?error=setup");
  const supabase = await supabaseServer();
  const {
    data: { user },
  } = await supabase.auth.getUser();
  if (!user) redirect("/login");
  return (
    <>
      <FunnelStep event="sign-in.account" />
      <h1 className="text-2xl font-semibold tracking-tight">Your account</h1>
      <p className="mt-4 text-zinc-600">Signed in as {user.email}.</p>
      <form action="/auth/signout" method="post" className="mt-8">
        <button type="submit" className="min-h-11 rounded border border-zinc-300 px-4 font-medium">
          Sign out
        </button>
      </form>
    </>
  );
}
