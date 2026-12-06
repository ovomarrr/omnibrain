import os
import secrets
from datetime import datetime, timezone
import streamlit as st
from supabase import create_client, Client

st.set_page_config(page_title="BIG BUX", page_icon="💸", layout="wide", initial_sidebar_state="expanded")

CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700&family=Space+Grotesk:wght@500;600;700&display=swap');
:root { --gold:#e7c46b; --gold2:#b99137; --ink:#0c0d10; --panel:#15171c; --muted:#9297a2; }
.stApp { background:radial-gradient(ellipse at 80% 0%, #292316 0%, #111216 40%, #0c0d10 78%); color:#f4f2eb; }
html, body, [class*="css"] { font-family:'DM Sans',sans-serif; }
h1,h2,h3,.brand { font-family:'Space Grotesk',sans-serif !important; }
.block-container { max-width:1250px; padding-top:2rem; }
.brand { font-size:2rem; font-weight:700; letter-spacing:.12em; color:var(--gold); }
.brand span { color:#fff; }
.hero { border:1px solid #3c3422; background:linear-gradient(135deg,rgba(231,196,107,.12),rgba(20,21,25,.92)); padding:26px 30px; border-radius:20px; }
.eyebrow { color:var(--gold); letter-spacing:.15em; font-size:.75rem; font-weight:700; }
.balance { font-family:'Space Grotesk'; font-size:clamp(2.5rem,5vw,4.4rem); line-height:1.1; font-weight:700; color:#f4d88b; margin:8px 0; }
.subtle { color:var(--muted); }
.card { border:1px solid #292b31; background:rgba(21,23,28,.88); border-radius:16px; padding:18px; height:100%; }
.game-icon { font-size:1.8rem; }
div[data-testid="stMetric"] { background:#15171c; border:1px solid #292b31; padding:15px 18px; border-radius:14px; }
.stButton>button[kind="primary"] { background:linear-gradient(135deg,#e7c46b,#b99137); color:#141414; border:0; font-weight:700; }
.stButton>button { border-radius:10px; }
section[data-testid="stSidebar"] { background:#101115; border-right:1px solid #292b31; }
.smallcaps { color:#a7a9b0; font-size:.75rem; letter-spacing:.1em; }
div[data-testid="stDataFrame"] { border:1px solid #292b31; border-radius:12px; }
</style>
"""
st.markdown(CSS, unsafe_allow_html=True)

def get_config():
    try:
        url = st.secrets.get("SUPABASE_URL", "")
        key = st.secrets.get("SUPABASE_ANON_KEY", "")
    except Exception:
        url, key = os.getenv("SUPABASE_URL", ""), os.getenv("SUPABASE_ANON_KEY", "")
    return url, key

url, anon_key = get_config()
if not url or not anon_key:
    st.markdown('<div class="brand">BIG <span>BUX</span></div>', unsafe_allow_html=True)
    st.title("Your private virtual casino.")
    st.warning("Connect Supabase to turn on real multi-account sign-in and persistent shared balances.")
    st.markdown("Create a free Supabase project, run the SQL in `supabase/schema.sql`, then add these values to Streamlit secrets:")
    st.code('SUPABASE_URL = "https://YOUR-PROJECT.supabase.co"\nSUPABASE_ANON_KEY = "YOUR-ANON-PUBLIC-KEY"')
    st.info("Deployment: Streamlit Community Cloud → New app → choose this repository → set Main file path to BigBux/app.py → add the two secrets above.")
    st.stop()

@st.cache_resource
def supabase_client(u, k):
    return create_client(u, k)

supabase: Client = supabase_client(url, anon_key)

def call_rpc(name, params=None):
    return supabase.rpc(name, params or {}).execute().data

def fmt(value):
    return f"{int(value or 0):,} BU"

def get_membership(user_id):
    return supabase.table("memberships").select("group_id,role,groups(id,name,invite_code,owner_id)").eq("user_id", user_id).limit(1).execute().data

def sign_out():
    st.session_state.pop("bb_session", None)
    st.session_state.pop("bb_user", None)
    st.rerun()

# Restore session only within this browser session. Supabase validates all database access.
session = st.session_state.get("bb_session")
if session:
    try:
        supabase.auth.set_session(session["access_token"], session["refresh_token"])
    except Exception:
        st.session_state.pop("bb_session", None)
        st.session_state.pop("bb_user", None)

user = st.session_state.get("bb_user")
if not user:
    left, right = st.columns([1.15, .85], gap="large")
    with left:
        st.markdown('<div class="brand">BIG <span>BUX</span></div>', unsafe_allow_html=True)
        st.markdown('<div class="hero"><div class="eyebrow">PRIVATE FRIEND-GROUP ECONOMY</div><div class="balance">Play. Bank. Compete.</div><p class="subtle">A fictional-credit arcade for your crew. No deposits, cash-outs, or real-money value.</p></div>', unsafe_allow_html=True)
        st.markdown("### Your friends are the competition.")
        st.markdown("Sports predictions · Cards · Dice · Bank · Leaderboards")
    with right:
        st.markdown("### Welcome back")
        mode = st.segmented_control("Account", ["Sign in", "Create account"], default="Sign in")
        email = st.text_input("Email", key="auth_email")
        password = st.text_input("Password", type="password", key="auth_password")
        display_name = st.text_input("Display name", key="auth_name") if mode == "Create account" else ""
        if st.button("Continue", type="primary", use_container_width=True):
            try:
                if mode == "Create account":
                    if not display_name.strip():
                        st.error("Choose a display name.")
                        st.stop()
                    result = supabase.auth.sign_up({"email": email.strip(), "password": password, "options":{"data":{"display_name":display_name.strip()}}})
                    if result.session:
                        st.session_state.bb_session = {"access_token":result.session.access_token,"refresh_token":result.session.refresh_token}
                        st.session_state.bb_user = result.user.model_dump()
                        st.rerun()
                    st.success("Account created. If email confirmation is enabled, confirm your email and then sign in.")
                else:
                    result = supabase.auth.sign_in_with_password({"email":email.strip(),"password":password})
                    st.session_state.bb_session = {"access_token":result.session.access_token,"refresh_token":result.session.refresh_token}
                    st.session_state.bb_user = result.user.model_dump()
                    st.rerun()
            except Exception as e:
                st.error("Could not authenticate. Check your email/password and Supabase Auth settings.")
                st.caption(str(e))
        st.caption("Accounts are separate. Balances and game history are stored in Supabase, not just in your browser.")

user = st.session_state.get("bb_user")
if not user:
    st.stop()
uid = user.get("id")
email = user.get("email","")
meta = user.get("user_metadata") or {}
display_name = meta.get("display_name") or email.split("@")[0] or "Player"

try:
    membership_rows = get_membership(uid)
except Exception as e:
    st.error("Could not load your group. Confirm the SQL setup was completed.")
    st.exception(e)
    st.stop()

if not membership_rows:
    st.markdown('<div class="brand">BIG <span>BUX</span></div>', unsafe_allow_html=True)
    st.title("Join your crew")
    create_tab, join_tab = st.tabs(["Create a group", "Join with invite code"])
    with create_tab:
        group_name = st.text_input("Group name", value="The Bux Club")
        if st.button("Create private group", type="primary"):
            try:
                call_rpc("create_bux_group", {"p_name":group_name.strip()})
                st.success("Group created. Your starting balance is ready.")
                st.rerun()
            except Exception as e:
                st.error(str(e))
    with join_tab:
        invite = st.text_input("Invite code").strip().upper()
        if st.button("Join group", type="primary"):
            try:
                call_rpc("join_bux_group", {"p_invite_code":invite})
                st.success("You're in.")
                st.rerun()
            except Exception as e:
                st.error("Invite code not found or group is unavailable.")
                st.caption(str(e))
    with st.sidebar:
        st.markdown('<div class="brand">BIG <span>BUX</span></div>', unsafe_allow_html=True)
        st.write(display_name)
        if st.button("Sign out"): sign_out()
    st.stop()

membership = membership_rows[0]
group = membership.get("groups") or {}
group_id = membership["group_id"]
role = membership.get("role","member")

try:
    profile = supabase.table("profiles").select("display_name").eq("id",uid).single().execute().data
    if profile and profile.get("display_name"): display_name = profile["display_name"]
    account = supabase.table("accounts").select("*").eq("group_id",group_id).eq("user_id",uid).single().execute().data
    leaderboard = supabase.table("group_leaderboard").select("*").eq("group_id",group_id).order("net_worth",desc=True).execute().data
    transactions = supabase.table("transactions").select("id,created_at,kind,amount,description").eq("group_id",group_id).eq("user_id",uid).order("created_at",desc=True).limit(30).execute().data
except Exception as e:
    st.error("Your group data couldn't load. Make sure the SQL schema and RLS policies are installed.")
    st.exception(e)
    st.stop()

checking = int(account.get("checking",0))
savings = int(account.get("savings",0))
networth = checking + savings

with st.sidebar:
    st.markdown('<div class="brand">BIG <span>BUX</span></div>', unsafe_allow_html=True)
    st.caption(group.get("name","Private Bux Group"))
    st.markdown(f"**{display_name}**")
    st.caption(f"{fmt(networth)} net worth")
    page = st.radio("NAVIGATION", ["Dashboard","The Bank","Games","Sportsbook","Competition","Bux Wire","My Profile","Group settings"])
    st.divider()
    st.caption(f"Invite code: **{group.get('invite_code','—')}**")
    if st.button("Copy invite code"):
        st.code(group.get("invite_code",""))
    if st.button("Sign out"): sign_out()

st.markdown('<div class="brand">BIG <span>BUX</span></div>', unsafe_allow_html=True)
st.caption("PRIVATE VIRTUAL-CREDIT CLUB  ·  NO REAL MONEY")
st.markdown(f"### {page} <span class='subtle' style='font-size:1rem'>/ {group.get('name','Your group')}</span>", unsafe_allow_html=True)

def refresh():
    st.rerun()

def transaction_table(rows):
    if not rows:
        st.info("No transactions yet.")
        return
    import pandas as pd
    df = pd.DataFrame(rows)
    df["created_at"] = pd.to_datetime(df["created_at"], errors="coerce").dt.strftime("%b %d, %I:%M %p")
    df["amount"] = df["amount"].apply(lambda x: f"{int(x):+,} BU")
    df = df.rename(columns={"created_at":"Time","kind":"Type","amount":"Amount","description":"Details"})
    st.dataframe(df[["Time","Type","Amount","Details"]], use_container_width=True, hide_index=True)

if page == "Dashboard":
    st.markdown(f'<div class="hero"><div class="eyebrow">YOUR TOTAL NET WORTH</div><div class="balance">{fmt(networth)}</div><div class="subtle">Checking {fmt(checking)} &nbsp; · &nbsp; Savings {fmt(savings)}</div></div>', unsafe_allow_html=True)
    c1,c2,c3 = st.columns(3)
    c1.metric("Group members", len(leaderboard))
    c2.metric("Your rank", next((f"#{i+1}" for i,x in enumerate(leaderboard) if x.get("user_id")==uid),"—"))
    c3.metric("Group", group.get("name","Bux Club"))
    st.subheader("Top players")
    for i,row in enumerate(leaderboard[:5]):
        cols=st.columns([.5,2,1.5])
        cols[0].write(["🥇","🥈","🥉","4","5"][i])
        cols[1].write(row.get("display_name","Player"))
        cols[2].markdown(f"**{fmt(row.get('net_worth',0))}**")
    st.subheader("Recent bank activity")
    transaction_table(transactions[:8])

elif page == "The Bank":
    st.markdown(f'<div class="hero"><div class="eyebrow">BIG BUX NATIONAL BANK</div><div class="balance">{fmt(networth)}</div><div class="subtle">Total account value</div></div>', unsafe_allow_html=True)
    c1,c2=st.columns(2)
    c1.metric("Checking",fmt(checking))
    c2.metric("Savings",fmt(savings))
    st.subheader("Move money")
    with st.form("bank_transfer"):
        direction=st.radio("Transfer",["Checking → Savings","Savings → Checking"],horizontal=True)
        amount=st.number_input("Amount (BU)",min_value=1,max_value=max(1,networth),value=min(1000,max(1,networth)),step=100)
        submitted=st.form_submit_button("Transfer",type="primary")
        if submitted:
            try:
                call_rpc("transfer_bux",{"p_amount":int(amount),"p_to_savings":direction=="Checking → Savings"})
                st.success("Transfer complete.")
                refresh()
            except Exception as e: st.error(str(e))
    st.subheader("Daily allowance")
    st.write("Claim a free virtual allowance once per day.")
    if st.button("Claim 1,000 daily Bux",type="primary"):
        try:
            call_rpc("claim_daily_bux")
            st.success("1,000 BU added to checking.")
            refresh()
        except Exception as e: st.error("Daily allowance already claimed or unavailable.")
    st.subheader("Statement")
    transaction_table(transactions)

elif page == "Games":
    st.markdown("Play with checking balance. All outcomes use virtual credits only.")
    game = st.selectbox("Game",["Coin Flip","Dice","Roulette"])
    st.caption({"Coin Flip":"Pick heads or tails. Correct guess pays 2× stake including stake.","Dice":"Roll high (4–6) or low (1–3). Correct guess pays 2× stake including stake.","Roulette":"Choose red or black. Win pays 2× stake."}[game])
    with st.form("game_form"):
        stake=st.number_input("Stake (BU)",min_value=100,max_value=max(100,checking),value=min(1000,max(100,checking)),step=100)
        if game=="Coin Flip": choice=st.radio("Your pick",["Heads","Tails"],horizontal=True)
        elif game=="Dice": choice=st.radio("Guess",["High (4–6)","Low (1–3)"],horizontal=True)
        else: choice=st.radio("Color",["Red","Black"],horizontal=True)
        play=st.form_submit_button("Play round",type="primary")
        if play:
            try:
                result=call_rpc("play_bux_game",{"p_game":game.lower().replace(" ","_"),"p_stake":int(stake),"p_choice":choice.lower().split(" ")[0]})
                st.success(result.get("message","Round settled.")) if isinstance(result,dict) and result.get("won") else st.warning(result.get("message","Round settled."))
                refresh()
            except Exception as e: st.error("Round couldn't be placed. Check your checking balance.")
    st.subheader("Recent results")
    transaction_table([x for x in transactions if x.get("kind")=="game"][:10])

elif page == "Sportsbook":
    st.subheader("Friend-group sports predictions")
    st.info("Create a friendly prediction contest for real match results. This starter version records free predictions; no live odds or real-money betting.")
    with st.form("prediction"):
        event=st.text_input("Match / event",placeholder="Example: Team A vs Team B")
        pick=st.text_input("Your prediction",placeholder="Example: Team A wins")
        points=st.selectbox("Competition points", [100,250,500,1000])
        submit=st.form_submit_button("Save prediction",type="primary")
        if submit:
            if not event.strip() or not pick.strip(): st.error("Enter the event and your pick.")
            else:
                try:
                    call_rpc("save_bux_prediction",{"p_event":event.strip(),"p_pick":pick.strip(),"p_points":int(points)})
                    st.success("Prediction saved.")
                    refresh()
                except Exception as e: st.error(str(e))
    try:
        preds=supabase.table("predictions").select("created_at,event,pick,points,status,user_id").eq("group_id",group_id).order("created_at",desc=True).limit(50).execute().data
        st.subheader("Group predictions")
        if preds:
            names={x["user_id"]:x["display_name"] for x in leaderboard}
            import pandas as pd
            st.dataframe(pd.DataFrame([{"Player":names.get(x["user_id"],"Player"),"Event":x["event"],"Pick":x["pick"],"Points":x["points"],"Status":x["status"],"Date":x["created_at"]} for x in preds]),use_container_width=True,hide_index=True)
        else: st.caption("No predictions yet.")
    except Exception: st.caption("Prediction board will appear after the database setup.")

elif page == "Competition":
    st.subheader("Group leaderboard")
    import pandas as pd
    st.dataframe(pd.DataFrame([{"Rank":i+1,"Player":x.get("display_name"),"Checking":fmt(x.get("checking")),"Savings":fmt(x.get("savings")),"Net worth":fmt(x.get("net_worth"))} for i,x in enumerate(leaderboard)]),use_container_width=True,hide_index=True)
    st.subheader("Weekly challenge")
    st.write("Compete to grow your net worth the most this week. Weekly results can be reviewed by the group owner.")

elif page == "Bux Wire":
    st.subheader("Group activity")
    try:
        feed=supabase.table("group_feed").select("created_at,display_name,kind,amount,description").eq("group_id",group_id).order("created_at",desc=True).limit(40).execute().data
        for item in feed:
            st.markdown(f'<div class="card"><span class="eyebrow">{item.get("kind","ACTIVITY").upper()}</span><br><b>{item.get("display_name","Player")}</b> · {item.get("description","Activity")}<br><span class="subtle">{fmt(item.get("amount",0))} · {item.get("created_at","")}</span></div>',unsafe_allow_html=True)
            st.write("")
    except Exception: st.info("Activity appears here after the first game or bank transaction.")

elif page == "My Profile":
    st.subheader(display_name)
    st.caption(email)
    c1,c2,c3=st.columns(3)
    c1.metric("Net worth",fmt(networth))
    c2.metric("Checking",fmt(checking))
    c3.metric("Savings",fmt(savings))
    new_name=st.text_input("Display name",value=display_name)
    if st.button("Update profile",type="primary"):
        try:
            supabase.table("profiles").update({"display_name":new_name.strip()}).eq("id",uid).execute()
            st.success("Profile updated.")
            refresh()
        except Exception as e: st.error(str(e))
    st.subheader("Your transaction history")
    transaction_table(transactions)

elif page == "Group settings":
    st.subheader("Private group")
    st.write(f"**Name:** {group.get('name','')}")
    st.write(f"**Invite code:** {group.get('invite_code','')}")
    st.caption("Share the invite code only with your friends. Accounts must sign up separately.")
    if role=="owner":
        st.subheader("Owner controls")
        st.info("Owner-only account approval and group administration can be expanded from this protected owner role. Never share your Supabase service-role key in the app.")
        new_group_name=st.text_input("Group name",value=group.get("name",""))
        if st.button("Save group name"):
            try:
                call_rpc("rename_bux_group",{"p_name":new_group_name.strip()})
                st.success("Group updated.")
                refresh()
            except Exception as e: st.error(str(e))
    else:
        st.caption("Only the group owner can change group settings.")

st.divider()
st.caption("BIG BUX · Fictional credits only · No real-money deposits, withdrawals, or cash-outs.")
