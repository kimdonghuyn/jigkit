-- One row per signed-in person, created on first sign-in. Run this in the Supabase SQL editor
-- (Dashboard → SQL) or with the Supabase CLI. Every table this app adds should follow the same shape:
-- row-level security on, and a policy that says who may read or write each row.

create table if not exists public.profiles (
  id uuid primary key references auth.users (id) on delete cascade,
  email text,
  created_at timestamptz not null default now()
);

alter table public.profiles enable row level security;

create policy "people read their own profile"
  on public.profiles for select
  using (auth.uid() = id);

create policy "people update their own profile"
  on public.profiles for update
  using (auth.uid() = id);

-- Create the profile row the moment a person signs up.
create or replace function public.handle_new_user()
returns trigger
language plpgsql
security definer set search_path = public
as $$
begin
  insert into public.profiles (id, email) values (new.id, new.email)
  on conflict (id) do nothing;
  return new;
end;
$$;

drop trigger if exists on_auth_user_created on auth.users;
create trigger on_auth_user_created
  after insert on auth.users
  for each row execute function public.handle_new_user();
