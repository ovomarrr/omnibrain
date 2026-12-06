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
```

Use only the Supabase anon/public key. **Never put the service-role key in Streamlit secrets or browser code.**

## First use
- Create your account and a private group.
- Share the displayed invite code with friends.
- Each friend creates their own account and joins with that code.
- Everyone starts with 10,000 free BU.
- Bank transfers, daily allowance, games, predictions, and leaderboard data persist in Supabase.

## Included in this starter
Dashboard, Bank (checking/savings/statement/daily free allowance), coin flip, dice, roulette, group sports prediction board, leaderboard, activity feed, profiles, group invite code, and owner group rename.

## Notes
- All credits are fictional and have no real-world value.
- No real-money deposits, withdrawals, purchases, or cash-outs.
- The first version has no live sports feed and does not settle predictions automatically.
- Streamlit app hosting is separate from GitHub. After committing, deploy it on Streamlit Community Cloud and add the Supabase secrets above to get a live URL.
