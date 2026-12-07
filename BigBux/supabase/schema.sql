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
  invite_code text not null unique default upper(substr(replace(gen_random_uuid()::text,'-',''),1,8)),
  created_at timestamptz not null default now()
);
alter table public.groups alter column invite_code set default upper(substr(replace(gen_random_uuid()::text,'-',''),1,8));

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
alter table public.predictions add column if not exists event_id text;
alter table public.predictions add column if not exists home_team text;
alter table public.predictions add column if not exists away_team text;
alter table public.predictions add column if not exists odds numeric(6,2) not null default 1.90;
alter table public.predictions add column if not exists stake bigint not null default 0;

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
drop policy if exists "transactions group read" on public.transactions;
create policy "transactions group read" on public.transactions for select to authenticated using(public.is_group_member(group_id));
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
  inv:=upper(substr(replace(gen_random_uuid()::text,'-',''),1,8));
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
  if p_game not in ('coin_flip','dice','roulette','odd_even','lucky_number') then raise exception 'Unsupported game'; end if;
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
  elsif p_game='roulette' then
    outcome:=case when random()<0.5 then 'red' else 'black' end;
    won:=lower(p_choice)=outcome;
  elsif p_game='odd_even' then
    outcome:=case when roll%2=0 then 'even' else 'odd' end;
    won:=lower(p_choice)=outcome;
  else
    outcome:=roll::text;
    won:=lower(p_choice)=outcome;
  end if;
  net:=case when won then (case when p_game='lucky_number' then p_stake*5 else p_stake end) else -p_stake end;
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

create or replace function public.place_bux_sports_bet(
  p_event_id text,p_event text,p_home_team text,p_away_team text,p_pick text,p_stake bigint,p_decimal_odds numeric
)
returns jsonb language plpgsql security definer set search_path=public
as $$
declare gid uuid; a accounts%rowtype; new_id bigint;
begin
  if auth.uid() is null then raise exception 'Sign in required'; end if;
  if p_stake<100 or p_stake>1000000 then raise exception 'Stake must be 100–1,000,000 BU'; end if;
  if p_decimal_odds<1.10 or p_decimal_odds>10 then raise exception 'Invalid virtual odds'; end if;
  if coalesce(trim(p_event_id),'')='' or coalesce(trim(p_event),'')='' then raise exception 'Event required'; end if;
  if p_pick not in (p_home_team,p_away_team) and lower(trim(p_pick))<>'draw' then raise exception 'Pick must be a listed outcome'; end if;
  select group_id into gid from memberships where user_id=auth.uid() limit 1;
  if gid is null then raise exception 'Join a group first'; end if;
  if exists(select 1 from predictions where group_id=gid and user_id=auth.uid() and event_id=p_event_id and status='open') then
    raise exception 'You already have an open pick on this event';
  end if;
  select * into a from accounts where group_id=gid and user_id=auth.uid() for update;
  if a.checking<p_stake then raise exception 'Not enough checking Bux'; end if;
  update accounts set checking=checking-p_stake,updated_at=now() where group_id=gid and user_id=auth.uid();
  insert into predictions(group_id,user_id,event,pick,points,status,event_id,home_team,away_team,odds,stake)
  values(gid,auth.uid(),trim(p_event),trim(p_pick),least(p_stake,10000),'open',trim(p_event_id),trim(p_home_team),trim(p_away_team),p_decimal_odds,p_stake)
  returning id into new_id;
  insert into transactions(group_id,user_id,kind,amount,description)
  values(gid,auth.uid(),'sports_bet',-p_stake,'Virtual sports pick: '||trim(p_event)||' — '||trim(p_pick));
  return jsonb_build_object('success',true,'prediction_id',new_id);
end; $$;

create or replace function public.settle_bux_sports_bet(p_prediction_id bigint,p_result text)
returns jsonb language plpgsql security definer set search_path=public
as $$
declare p predictions%rowtype; gid uuid; payout bigint:=0; final_status text;
begin
  if auth.uid() is null then raise exception 'Sign in required'; end if;
  select * into p from predictions where id=p_prediction_id for update;
  if p.id is null then raise exception 'Ticket not found'; end if;
  gid:=p.group_id;
  if not exists(select 1 from memberships where group_id=gid and user_id=auth.uid() and role='owner') then
    raise exception 'Group owner only';
  end if;
  if p.status<>'open' then raise exception 'Ticket already settled'; end if;
  if p_result not in ('home','away','draw','void') then raise exception 'Invalid result'; end if;
  if p_result='void' then
    payout:=p.stake; final_status:='void';
  elsif (p_result='draw' and lower(p.pick)='draw') or (p_result='home' and p.pick=p.home_team) or (p_result='away' and p.pick=p.away_team) then
    payout:=floor(p.stake*p.odds); final_status:='won';
  else
    payout:=0; final_status:='lost';
  end if;
  if payout>0 then
    update accounts set checking=checking+payout,updated_at=now() where group_id=gid and user_id=p.user_id;
  end if;
  update predictions set status=final_status where id=p.id;
  insert into transactions(group_id,user_id,kind,amount,description)
  values(gid,p.user_id,'sports_settlement',payout,'Sports ticket '||final_status||': '||p.event);
  return jsonb_build_object('success',true,'status',final_status,'payout',payout);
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
grant execute on function public.create_bux_group(text),public.join_bux_group(text),public.transfer_bux(bigint,boolean),public.claim_daily_bux(),public.play_bux_game(text,bigint,text),public.save_bux_prediction(text,text,integer),public.place_bux_sports_bet(text,text,text,text,text,bigint,numeric),public.settle_bux_sports_bet(bigint,text),public.rename_bux_group(text),public.is_group_member(uuid),public.is_group_owner(uuid) to authenticated;
