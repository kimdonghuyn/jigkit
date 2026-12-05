import { Suspense } from "react";
import { FunnelStep } from "@/components/FunnelStep";
import { MESSAGES } from "@/lib/sign-in-error";
import { privateMetadata } from "@/lib/site";
import { sendLink } from "./actions";

export const metadata = privateMetadata("Sign in");

type Props = { searchParams: Promise<{ sent?: string; error?: string }> };

// The form is static; only the "sent" / error state depends on the request, so that part sits in <Suspense>
// (Next.js 16 Cache Components: request data outside Suspense blocks the page).
export default function Login({ searchParams }: Props) {
  return (
    <main className="mx-auto w-full max-w-md px-6 py-16">
      <Suspense fallback={<LoginForm />}>
        <LoginState searchParams={searchParams} />
      </Suspense>
    </main>
  );
}

async function LoginState({ searchParams }: Props) {
  const { sent, error } = await searchParams;
  if (sent) {
    return (
      <>
        <FunnelStep event="sign-in.sent" />
        <h1 className="text-2xl font-semibold tracking-tight">Check your email</h1>
        <p className="mt-4 text-zinc-600">
          We sent a sign-in link. Open it in this browser to continue. If you ask again, only the newest link works.
        </p>
      </>
    );
  }
  return <LoginForm error={error} />;
}

function LoginForm({ error }: { error?: string }) {
  return (
    <>
      <FunnelStep event="sign-in.login" />
      <h1 className="text-2xl font-semibold tracking-tight">Sign in</h1>
      <p className="mt-2 text-zinc-600">No password: we email you a link.</p>
      <form action={sendLink} className="mt-8 flex flex-col gap-3">
        <label htmlFor="email" className="text-sm font-medium">
          Email
        </label>
        <input
          id="email"
          name="email"
          type="email"
          required
          autoComplete="email"
          className="min-h-11 rounded border border-zinc-300 px-3"
        />
        <button type="submit" className="min-h-11 rounded bg-zinc-900 px-4 font-medium text-white">
          Send me a link
        </button>
      </form>
      {error ? (
        <p role="alert" className="mt-4 text-sm text-red-700">
          {(MESSAGES as Record<string, string>)[error] ?? "Something went wrong."}
        </p>
      ) : null}
    </>
  );
}
