import { createBrowserClient } from "@supabase/ssr";

// The browser-side client, for client components that need live data or realtime. Uses the same
// public keys as the server client; row-level security decides what this user may see.
export function supabaseBrowser() {
  return createBrowserClient(process.env.NEXT_PUBLIC_SUPABASE_URL!, process.env.NEXT_PUBLIC_SUPABASE_ANON_KEY!);
}
