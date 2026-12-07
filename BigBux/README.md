# BIG BUX

Private friend-group virtual-credit arcade and bank.

## Stack
- Streamlit app
- Supabase Auth for multiple accounts
- Supabase Postgres for shared, persistent balances and history
- Row-level security + database RPCs for atomic Bux changes

## Setup
1. Create a free Supabase project.
2. Open **SQL Editor**, paste and run `supabase/schema.sql`.
3. In Supabase **Authentication → Providers → Email**, enable email/password. For a private friend group, you may turn off email confirmation while testing, or leave it on for verified accounts.
4. In Streamlit Community Cloud, create a new app from this repository and set **Main file path** to `BigBux/app.py`.
5. Add these secrets to the Streamlit app settings:

```toml
SUPABASE_URL = "https://YOUR-PROJECT.supabase.co"
SUPABASE_ANON_KEY = "YOUR-SUPABASE-ANON-PUBLIC-KEY"
ODDS_API_KEY = "YOUR-THE-ODDS-API-KEY"
```

Use only the Supabase anon/public key. **Never put the service-role key in Streamlit secrets or browser code.**

## First use
- Create your account and a private group.
- Share the displayed invite code with friends.
- Each friend creates their own account and joins with that code.
- Everyone starts with 10,000 free BU.
- Bank transfers, daily allowance, games, predictions, and leaderboard data persist in Supabase.

## Included in this starter
Main-board tile navigation, Bank (checking/savings/statement/daily free allowance), coin flip, dice high/low, roulette, odd/even, lucky number, live scoreboard and virtual sports tickets, leaderboard, activity feed, profiles, group invite code, and owner group rename/virtual-ticket settlement.

## Notes
- All credits are fictional and have no real-world value.
- No real-money deposits, withdrawals, purchases, or cash-outs.
- Real bookmaker h2h odds for NBA, NFL, and UEFA Champions League use The Odds API. Add `ODDS_API_KEY` to Streamlit Secrets.
- All three leagues are queried together and cached for 6 hours by default to stay within the listed free-tier quota of 500 credits/month. Manual refresh consumes additional credits. Faster automatic updates require substantially more API quota.
- Odds are snapshots and can move or be suspended before a virtual pick is placed. The group owner manually settles tickets after checking the final score.
- After updating the app, rerun the full `supabase/schema.sql` in the Supabase SQL Editor to add virtual ticket fields, game types, and secure bet/settlement RPCs. Existing balances and records are preserved by the `IF NOT EXISTS`/`CREATE OR REPLACE` migration statements.
- Streamlit app hosting is separate from GitHub. After committing, deploy it on Streamlit Community Cloud and add the Supabase secrets above to get a live URL.
