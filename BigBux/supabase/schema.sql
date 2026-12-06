-- BIG BUX Supabase setup
-- Paste this entire file into Supabase SQL Editor and run it.
-- Uses Supabase Auth + row-level security + database RPCs for atomic balance changes.

create extension if not exists pgcrypto;

create table if not exists public.profiles (
  id uuid primary key references auth.users(id) on delete cascade,
  display_name text not null default 'Player',
  created_at timestamptz not null default now()
);
create table if not exists public.groups (
  id uuid primary key default gen_random_uuid(),
  name text not null,
  owner_id uuid not null references auth.users(id) on delete cascade,
  invite_code text not null unique default upper(substr(encode(gen_random_bytes(8),'hex'),1,8)),
  created_at timestamptz not null default now()
);
create table if not exists public.memberships (
  group_id uuid not null references public.groups(id) on delete cascade,
  user_id uuid not null references auth.users(id) on delete cascade,
  role text not null default 'member' check (role in ('owner','member')),
  created_at timestamptz not null default now(),
  primary key(group_id,user_id)
);
create table if not exists public.accounts (
  group_id uuid not null references public.groups(id) on delete cascade,
  user_id uuid not null references auth.users(id) on delete cascade,
  checking bigint not null default 10000 check(checking >= 0),
  savings bigint not null default 0 check(savings >= 0),
  daily_claim_at timestamptz,
  updated_at timestamptz not null default now(),
  primary key(group_id,user_id)
);
create table if not exists public.transactions (
  id bigint generated always as identity primary key,
  group_id uuid not null references public.groups(id) on delete cascade,
  user_id uuid not null references auth.users(id) on delete cascade,
  kind text not null,
  amount bigint not null,
  description text not null,
  created_at timestamptz not null default now()
);
create table if not exists public.predictions (
  id bigint generated always as identity primary key,
  group_id uuid not null references public.groups(id) on delete cascade,
  user_id uuid not null references auth.users(id) on delete cascade,
  event text not null,
  pick text not null,
  points integer not null default 100 check(points between 1 and 10000),
  status text not null default 'open' check(status in ('open','won','lost','void')),
  created_at timestamptz not null default now()
);
create table if not exists public.game_rounds (
  id bigint generated always as identity primary key,
  group_id uuid not null references public.groups(id) on delete cascade,
  user_id uuid not null references auth.users(id) on delete cascade,
  game text not null,
  stake bigint not null,
  choice text not null,
  outcome text not null,
  won boolean not null,
  net bigint not null,
  created_at timestamptz not null default now()
);

create or replace function public.is_group_member(gid uuid)
returns boolean language sql stable security definer set search_path=public
as $$ select exists(select 1 from public.memberships m where m.group_id=gid and m.user_id=auth.uid()); $$;
create or replace function public.is_group_owner(gid uuid)
returns boolean language sql stable security definer set search_path=public
as $$ select exists(select 1 from public.memberships m where m.group_id=gid and m.user_id=auth.uid() and m.role='owner'); $$;

alter table public.profiles enable row level security;
alter table public.groups enable row level security;
alter table public.memberships enable row level security;
alter table public.accounts enable row level security;
alter table public.transactions enable row level security;
alter table public.predictions enable row level security;
alter table public.game_rounds enable row level security;

drop policy if exists "profile self read" on public.profiles;
create policy "profile self read" on public.profiles for select to authenticated using(id=auth.uid());
drop policy if exists "profile group read" on public.profiles;
create policy "profile group read" on public.profiles for select to authenticated using(exists(select 1 from memberships a join memberships b on a.group_id=b.group_id where a.user_id=auth.uid() and b.user_id=profiles.id));
drop policy if exists "profile self update" on public.profiles;
create policy "profile self update" on public.profiles for update to authenticated using(id=auth.uid()) with check(id=auth.uid());
drop policy if exists "groups member read" on public.groups;
create policy "groups member read" on public.groups for select to authenticated using(public.is_group_member(id));
drop policy if exists "memberships group read" on public.memberships;
create policy "memberships group read" on public.memberships for select to authenticated using(public.is_group_member(group_id));
drop policy if exists "accounts group read" on public.accounts;
create policy "accounts group read" on public.accounts for select to authenticated using(public.is_group_member(group_id));
drop policy if exists "transactions self read" on public.transactions;
create policy "transactions self read" on public.transactions for select to authenticated using(user_id=auth.uid() and public.is_group_member(group_id));\ndrop policy if exists "transactions group read" on public.transactions;\ncreate policy "transactions group read" on public.transactions for select to authenticated using(public.is_group_member(group_id));
drop policy if exists "predictions group read" on public.predictions;
create policy "predictions group read" on public.predictions for select to authenticated using(public.is_group_member(group_id));
drop policy if exists "rounds group read" on public.game_rounds;
create policy "rounds group read" on public.game_rounds for select to authenticated using(public.is_group_member(group_id));

create or replace function public.handle_new_user()
returns trigger language plpgsql security definer set search_path=public
as $$
begin
  insert into public.profiles(id,display_name)
  values(new.id,coalesce(nullif(new.raw_user_meta_data->>'display_name',''),split_part(new.email,'@',1),'Player'))
  on conflict(id) do nothing;
  return new;
end; $$;
drop trigger if exists on_auth_user_created_bux on auth.users;
create trigger on_auth_user_created_bux after insert on auth.users for each row execute procedure public.handle_new_user();

create or replace function public.create_bux_group(p_name text)
returns jsonb language plpgsql security definer set search_path=public
as $$
declare gid uuid; inv text;
begin
  if auth.uid() is null then raise exception 'Sign in required'; end if;
  if exists(select 1 from memberships where user_id=auth.uid()) then raise exception 'You already belong to a group'; end if;
  if length(trim(p_name))<2 then raise exception 'Group name is too short'; end if;
  inv:=upper(substr(encode(gen_random_bytes(6),'hex'),1,8));
  insert into groups(name,owner_id,invite_code) values(trim(p_name),auth.uid(),inv) returning id into gid;
  insert into memberships(group_id,user_id,role) values(gid,auth.uid(),'owner');
  insert into accounts(group_id,user_id,checking) values(gid,auth.uid(),10000);
  return jsonb_build_object('group_id',gid,'invite_code',inv);
end; $$;

create or replace function public.join_bux_group(p_invite_code text)
returns jsonb language plpgsql security definer set search_path=public
as $$
declare g groups%rowtype;
begin
  if auth.uid() is null then raise exception 'Sign in required'; end if;
  if exists(select 1 from memberships where user_id=auth.uid()) then raise exception 'Already in a group'; end if;
  select * into g from groups where invite_code=upper(trim(p_invite_code));
  if g.id is null then raise exception 'Invalid invite'; end if;
  insert into memberships(group_id,user_id,role) values(g.id,auth.uid(),'member');
  insert into accounts(group_id,user_id,checking) values(g.id,auth.uid(),10000);
  return jsonb_build_object('group_id',g.id,'starting_bux',10000);
end; $$;

create or replace function public.transfer_bux(p_amount bigint,p_to_savings boolean)
returns jsonb language plpgsql security definer set search_path=public
as $$
declare gid uuid; a accounts%rowtype;
begin
  if p_amount<=0 or p_amount>100000000 then raise exception 'Invalid amount'; end if;
  select group_id into gid from memberships where user_id=auth.uid() limit 1;
  if gid is null then raise exception 'Join a group first'; end if;
  select * into a from accounts where group_id=gid and user_id=auth.uid() for update;
  if p_to_savings then
    if a.checking<p_amount then raise exception 'Insufficient checking balance'; end if;
    update accounts set checking=checking-p_amount,savings=savings+p_amount,updated_at=now() where group_id=gid and user_id=auth.uid();
  else
    if a.savings<p_amount then raise exception 'Insufficient savings balance'; end if;
    update accounts set savings=savings-p_amount,checking=checking+p_amount,updated_at=now() where group_id=gid and user_id=auth.uid();
  end if;
  insert into transactions(group_id,user_id,kind,amount,description) values(gid,auth.uid(),'transfer',p_amount,case when p_to_savings then 'Checking to savings' else 'Savings to checking' end);
  return jsonb_build_object('success',true);
end; $$;

create or replace function public.claim_daily_bux()
returns jsonb language plpgsql security definer set search_path=public
as $$
declare gid uuid; a accounts%rowtype;
begin
  select group_id into gid from memberships where user_id=auth.uid() limit 1;
  if gid is null then raise exception 'Join a group first'; end if;
  select * into a from accounts where group_id=gid and user_id=auth.uid() for update;
  if a.daily_claim_at is not null and a.daily_claim_at>now()-interval '24 hours' then raise exception 'Already claimed'; end if;
  update accounts set checking=checking+1000,daily_claim_at=now(),updated_at=now() where group_id=gid and user_id=auth.uid();
  insert into transactions(group_id,user_id,kind,amount,description) values(gid,auth.uid(),'allowance',1000,'Daily free Bux');
  return jsonb_build_object('amount',1000);
end; $$;

create or replace function public.play_bux_game(p_game text,p_stake bigint,p_choice text)
returns jsonb language plpgsql security definer set search_path=public
as $$
declare gid uuid; a accounts%rowtype; roll integer; won boolean; outcome text; net bigint; allowed text;
begin
  if auth.uid() is null then raise exception 'Sign in required'; end if;
  if p_stake<100 or p_stake>1000000 then raise exception 'Stake must be 100–1,000,000 BU'; end if;
  if p_game not in ('coin_flip','dice','roulette') then raise exception 'Unsupported game'; end if;
  select group_id into gid from memberships where user_id=auth.uid() limit 1;
  select * into a from accounts where group_id=gid and user_id=auth.uid() for update;
  if a.checking<p_stake then raise exception 'Not enough checking Bux'; end if;
  roll:=floor(random()*6)::integer+1;
  if p_game='coin_flip' then
    outcome:=case when random()<0.5 then 'heads' else 'tails' end;
    won:=lower(p_choice)=outcome;
  elsif p_game='dice' then
    outcome:=case when roll>=4 then 'high' else 'low' end;
    won:=lower(p_choice)=outcome;
    -- Guessing 4/5/6: exact face pays 6x; lower chance is balanced by the exact outcome.
  else
    outcome:=case when random()<0.5 then 'red' else 'black' end;
    won:=lower(p_choice)=outcome;
  end if;
  net:=case when won then p_stake else -p_stake end;
  update accounts set checking=checking+net,updated_at=now() where group_id=gid and user_id=auth.uid();
  insert into game_rounds(group_id,user_id,game,stake,choice,outcome,won,net) values(gid,auth.uid(),p_game,p_stake,p_choice,outcome,won,net);
  insert into transactions(group_id,user_id,kind,amount,description) values(gid,auth.uid(),'game',net,p_game||': chose '||p_choice||', result '||outcome);
  return jsonb_build_object('won',won,'outcome',outcome,'net',net,'message',case when won then 'You won '||net||' BU!' else 'You lost '||p_stake||' BU. Result: '||outcome end);
end; $$;

create or replace function public.save_bux_prediction(p_event text,p_pick text,p_points integer)
returns jsonb language plpgsql security definer set search_path=public
as $$
declare gid uuid;
begin
  select group_id into gid from memberships where user_id=auth.uid() limit 1;
  if gid is null then raise exception 'Join a group first'; end if;
  if length(trim(p_event))<2 or length(trim(p_pick))<1 then raise exception 'Enter event and pick'; end if;
  if p_points not between 1 and 10000 then raise exception 'Invalid points'; end if;
  insert into predictions(group_id,user_id,event,pick,points) values(gid,auth.uid(),trim(p_event),trim(p_pick),p_points);
  return jsonb_build_object('success',true);
end; $$;

create or replace function public.rename_bux_group(p_name text)
returns jsonb language plpgsql security definer set search_path=public
as $$
declare gid uuid;
begin
  select group_id into gid from memberships where user_id=auth.uid() and role='owner' limit 1;
  if gid is null then raise exception 'Owner only'; end if;
  if length(trim(p_name))<2 then raise exception 'Group name too short'; end if;
  update groups set name=trim(p_name) where id=gid;
  return jsonb_build_object('success',true);
end; $$;

create or replace view public.group_leaderboard with (security_invoker=true) as
select m.group_id,m.user_id,p.display_name,a.checking,a.savings,(a.checking+a.savings) as net_worth
from memberships m join profiles p on p.id=m.user_id join accounts a on a.group_id=m.group_id and a.user_id=m.user_id;

create or replace view public.group_feed with (security_invoker=true) as
select t.group_id,t.user_id,p.display_name,t.kind,t.amount,t.description,t.created_at
from transactions t join profiles p on p.id=t.user_id;

grant select on public.profiles,public.groups,public.memberships,public.accounts,public.transactions,public.predictions,public.game_rounds to authenticated;
grant select on public.group_leaderboard,public.group_feed to authenticated;
grant execute on function public.create_bux_group(text),public.join_bux_group(text),public.transfer_bux(bigint,boolean),public.claim_daily_bux(),public.play_bux_game(text,bigint,text),public.save_bux_prediction(text,text,integer),public.rename_bux_group(text),public.is_group_member(uuid),public.is_group_owner(uuid) to authenticated;
