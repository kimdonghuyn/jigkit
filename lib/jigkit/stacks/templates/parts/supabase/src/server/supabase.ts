import "server-only";
import { cookies } from "next/headers";
import { createServerClient } from "@supabase/ssr";

// The server-side Supabase client: reads and refreshes the signed-in user's session from cookies.
// Only the public URL and the anon (publishable) key are used here. The service-role key must never
// be in this app: it bypasses every row-level security rule.
export function supabaseConfigured() {
  return Boolean(process.env.NEXT_PUBLIC_SUPABASE_URL && process.env.NEXT_PUBLIC_SUPABASE_ANON_KEY);
}

export async function supabaseServer() {
  if (!supabaseConfigured()) {
    throw new Error("Supabase is not set up: add NEXT_PUBLIC_SUPABASE_URL and NEXT_PUBLIC_SUPABASE_ANON_KEY to .env.local");
  }
  const cookieStore = await cookies();
  return createServerClient(process.env.NEXT_PUBLIC_SUPABASE_URL!, process.env.NEXT_PUBLIC_SUPABASE_ANON_KEY!, {
    cookies: {
      getAll() {
        return cookieStore.getAll();
      },
      setAll(toSet) {
        try {
          for (const { name, value, options } of toSet) cookieStore.set(name, value, options);
        } catch {
          // Called from a Server Component: cookies cannot be written there. The route handlers and
          // Server Actions that sign in and out do the writing.
        }
      },
    },
  });
}
