import os
import html
import secrets
import json
import urllib.request
from datetime import datetime, timezone
import streamlit as st
from streamlit_autorefresh import st_autorefresh
from supabase import create_client, Client

st.set_page_config(page_title="BIG BUX", page_icon="💸", layout="wide", initial_sidebar_state="collapsed")

CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Manrope:wght@400;500;600;700;800&family=Space+Grotesk:wght@500;600;700&display=swap');
:root{--bg:#070b14;--glass:rgba(18,25,40,.78);--line:rgba(183,207,255,.12);--txt:#f4f7ff;--muted:#8e9bb5;--lime:#d8ff5f;--cyan:#6be7ff;--violet:#8b7cff}
.stApp{background:radial-gradient(ellipse at 82% 0%,rgba(107,231,255,.13),transparent 32%),radial-gradient(ellipse at 8% 22%,rgba(139,124,255,.14),transparent 35%),radial-gradient(ellipse at 48% 100%,rgba(216,255,95,.055),transparent 35%),var(--bg);color:var(--txt)}
html,body,[class*="css"]{font-family:'Manrope',sans-serif}
h1,h2,h3,h4,.brand,.balance{font-family:'Space Grotesk',sans-serif!important;letter-spacing:-.04em}
.block-container{max-width:1480px;padding-top:1.3rem;padding-bottom:3.4rem}
header[data-testid="stHeader"]{background:rgba(7,11,20,.72);backdrop-filter:blur(18px)}
.brand{font-size:1.55rem;font-weight:800;letter-spacing:.16em;color:var(--lime);line-height:1.05;margin-bottom:.35rem}
.brand span{color:#f8fbff}
.hero{position:relative;isolation:isolate;overflow:hidden;border:1px solid rgba(216,255,95,.24);background:linear-gradient(115deg,rgba(216,255,95,.12),rgba(30,44,66,.84) 43%,rgba(13,20,34,.94));padding:clamp(25px,4vw,46px);border-radius:28px;box-shadow:inset 0 1px 0 rgba(255,255,255,.13),0 24px 75px rgba(0,0,0,.36);backdrop-filter:blur(24px)}
.hero:before{content:"";position:absolute;z-index:-1;width:360px;height:360px;right:-90px;top:-150px;border-radius:50%;background:radial-gradient(circle,rgba(107,231,255,.24),rgba(139,124,255,.09) 42%,transparent 68%);filter:blur(4px)}
.hero:after{content:"";position:absolute;z-index:-1;width:220px;height:220px;right:8%;bottom:-170px;border-radius:50%;border:1px solid rgba(216,255,95,.22);box-shadow:0 0 0 24px rgba(216,255,95,.025),0 0 0 48px rgba(216,255,95,.02)}
.eyebrow{color:var(--lime);letter-spacing:.18em;font-size:.68rem;font-weight:800;text-transform:uppercase}
.balance{font-size:clamp(2.5rem,5.7vw,4.9rem);line-height:1.02;font-weight:700;color:#f4ffb8;margin:13px 0 10px;text-shadow:0 0 42px rgba(216,255,95,.13)}
.subtle{color:var(--muted)}
.card{border:1px solid var(--line);background:linear-gradient(145deg,rgba(25,36,57,.83),rgba(12,18,30,.91));border-radius:22px;padding:22px;height:100%;box-shadow:inset 0 1px 0 rgba(255,255,255,.055),0 18px 42px rgba(0,0,0,.19);backdrop-filter:blur(18px);transition:transform .2s,border-color .2s,box-shadow .2s}
.card:hover{transform:translateY(-3px);border-color:rgba(107,231,255,.26);box-shadow:inset 0 1px 0 rgba(255,255,255,.08),0 24px 52px rgba(0,0,0,.28)}
.game-icon{font-size:2rem}
div[data-testid="stMetric"]{background:linear-gradient(145deg,rgba(25,36,57,.92),rgba(12,18,30,.92));border:1px solid var(--line);padding:18px 20px;border-radius:19px;box-shadow:inset 0 1px 0 rgba(255,255,255,.06),0 12px 30px rgba(0,0,0,.18)}
div[data-testid="stMetricLabel"]{color:#9aa9c3;font-size:.72rem;letter-spacing:.1em;text-transform:uppercase;font-weight:700}
div[data-testid="stMetricValue"]{font-family:'Space Grotesk',sans-serif;font-weight:700;color:var(--cyan)}
.stButton>button[kind="primary"],button[kind="primary"],.stFormSubmitButton>button{background:linear-gradient(115deg,var(--lime),#b8f56a)!important;color:#10180a!important;border:1px solid rgba(255,255,255,.32)!important;font-weight:800!important;box-shadow:0 7px 25px rgba(216,255,95,.14),inset 0 1px 0 rgba(255,255,255,.5)}
.stButton>button[kind="primary"]:hover,.stFormSubmitButton>button:hover{filter:brightness(1.08);transform:translateY(-2px);box-shadow:0 12px 30px rgba(216,255,95,.22)}
.stButton>button,button{border-radius:13px!important;transition:all .18s ease}
.stButton>button:not([kind="primary"]){background:rgba(25,36,57,.65);border:1px solid var(--line);color:#eaf0ff}
section[data-testid="stSidebar"]{display:none!important} [data-testid="stSidebar"]{display:none!important} .board-tile{border:1px solid rgba(107,231,255,.22);background:linear-gradient(145deg,rgba(28,43,66,.96),rgba(10,16,28,.98));border-radius:22px;padding:22px;min-height:125px;box-shadow:inset 0 1px 0 rgba(255,255,255,.08),0 16px 40px rgba(0,0,0,.22)}
section[data-testid="stSidebar"] .block-container{padding-top:1.3rem}
section[data-testid="stSidebar"] div[role="radiogroup"] label{padding:10px 13px;border-radius:13px;transition:all .16s;border:1px solid transparent}
section[data-testid="stSidebar"] div[role="radiogroup"] label:hover{background:rgba(107,231,255,.07);border-color:rgba(107,231,255,.12)}
section[data-testid="stSidebar"] div[role="radiogroup"] label[data-checked="true"]{background:linear-gradient(110deg,rgba(216,255,95,.13),rgba(107,231,255,.06));border-color:rgba(216,255,95,.2)}
div[data-testid="stDataFrame"],div[data-testid="stTable"]{border:1px solid var(--line);border-radius:16px;overflow:hidden}
div[data-testid="stTextInput"] input,div[data-testid="stNumberInput"] input,div[data-testid="stTextArea"] textarea{background:rgba(14,21,35,.95)!important;border:1px solid rgba(183,207,255,.14)!important;border-radius:13px!important;color:#f4f7ff!important}
div[data-testid="stTextInput"] input:focus,div[data-testid="stNumberInput"] input:focus{border-color:rgba(107,231,255,.55)!important;box-shadow:0 0 0 1px rgba(107,231,255,.16)!important}
div[data-testid="stSelectbox"] div[data-baseweb="select"]>div,div[data-testid="stMultiSelect"] div[data-baseweb="select"]>div{background:#111a2a;border-color:var(--line);border-radius:13px}
div[data-testid="stTabs"] button[role="tab"]{color:#aab6cc;font-weight:700}
div[data-testid="stTabs"] button[role="tab"][aria-selected="true"]{color:var(--lime);border-bottom-color:var(--lime)}
div[data-testid="stAlert"]{border-radius:15px}
.game-roll{display:inline-block;padding:12px 18px;border:1px solid rgba(107,231,255,.3);border-radius:16px;background:rgba(107,231,255,.08);font-weight:800;animation:bb-roll .65s ease-in-out infinite alternate;transform-origin:center}@keyframes bb-roll{from{transform:rotate(-7deg) scale(.96);filter:brightness(.9)}to{transform:rotate(7deg) scale(1.04);filter:brightness(1.25)}}
hr{border-color:var(--line)!important}
h1{font-size:2.35rem!important}h2{font-size:1.6rem!important}h3{font-size:1.25rem!important}
p,li{line-height:1.7}
@media(max-width:700px){.block-container{padding-left:1rem;padding-right:1rem}.hero{border-radius:22px}.balance{font-size:2.65rem}}
</style>
"""
st.markdown(CSS, unsafe_allow_html=True)

# High-contrast neon-glass override (kept after the base stylesheet)
st.markdown("""
<style>
html,body,[data-testid="stAppViewContainer"],[data-testid="stApp"],.stApp,
[data-testid="stMain"],[data-testid="stMainBlockContainer"]{
 background-color:#070b14!important;color:#f4f7ff!important;
}
[data-testid="stAppViewContainer"]{
 background-image:radial-gradient(ellipse at 78% 2%,rgba(107,231,255,.19),transparent 34%),
 radial-gradient(ellipse at 8% 18%,rgba(139,124,255,.18),transparent 35%)!important;
}
.hero{background:linear-gradient(120deg,rgba(216,255,95,.16),rgba(24,42,65,.96) 42%,rgba(9,16,29,.98))!important;
 border:1px solid rgba(216,255,95,.42)!important;box-shadow:inset 0 1px 0 rgba(255,255,255,.22),0 26px 80px rgba(0,0,0,.55)!important}
div[data-testid="stMetric"]{background:linear-gradient(145deg,#1a2940,#0d1422)!important;border:1px solid rgba(107,231,255,.24)!important}
div[data-testid="stMetricValue"]{color:#6be7ff!important}
.stButton>button[kind="primary"],.stFormSubmitButton>button{background:linear-gradient(115deg,#d8ff5f,#b6f36c)!important;color:#10180a!important}
.card{background:linear-gradient(145deg,rgba(27,43,67,.95),rgba(10,16,28,.98))!important;border:1px solid rgba(183,207,255,.17)!important}
</style>
""",unsafe_allow_html=True)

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

def navigate_to(target):
    st.session_state["nav_page"] = target

page = st.session_state.get("nav_page","Dashboard")
st.markdown('<div class="brand">BIG <span>BUX</span></div>', unsafe_allow_html=True)
top_a,top_b,top_c=st.columns([2,1,1])
with top_a: st.caption(f"PRIVATE CLUB  ·  {group.get('name','Your group')}  ·  {display_name}")
with top_b:
    if st.button("⌂  Main board",use_container_width=True,on_click=navigate_to,args=("Dashboard",)): pass
with top_c:
    if st.button("⇥  Sign out",use_container_width=True): sign_out()
st.caption("FICTIONAL CREDITS ONLY  ·  NO REAL-MONEY DEPOSITS OR CASH-OUTS")
if page!="Dashboard":
    st.markdown(f"### {page} <span class='subtle' style='font-size:1rem'>/ {group.get('name','Your group')}</span>", unsafe_allow_html=True)
    st.button("← Back to main board",on_click=navigate_to,args=("Dashboard",))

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
    rank = next((f"#{i+1}" for i,x in enumerate(leaderboard) if x.get("user_id")==uid),"—")
    st.markdown(f'<div class="hero"><div class="eyebrow">✦ YOUR BUXX PORTFOLIO</div><div style="display:flex;align-items:center;gap:12px;flex-wrap:wrap"><div class="balance">{fmt(networth)}</div><span style="border:1px solid rgba(216,255,95,.28);background:rgba(216,255,95,.09);color:#eaff9b;border-radius:999px;padding:7px 12px;font-size:.76rem;font-weight:800">● LIVE BALANCE</span></div><div style="color:#a6b4ca;font-size:.94rem">Your private crew economy. Stack it, save it, climb the board.</div><div style="display:flex;gap:10px;flex-wrap:wrap;margin-top:23px"><span style="background:rgba(255,255,255,.055);border:1px solid rgba(255,255,255,.09);padding:9px 13px;border-radius:12px;color:#d7e0f2">◈ Checking&nbsp; <b style="color:#f4ffb8">{fmt(checking)}</b></span><span style="background:rgba(255,255,255,.055);border:1px solid rgba(255,255,255,.09);padding:9px 13px;border-radius:12px;color:#d7e0f2">◉ Savings&nbsp; <b style="color:#6be7ff">{fmt(savings)}</b></span></div></div>', unsafe_allow_html=True)
    st.write("")
    st.markdown("## Main board")
    st.caption("Tap a destination to open it. Your board is the home base.")
    board1=st.columns(3,gap="medium")
    board_tiles=[("🏦","THE VAULT","Bank, savings & daily Bux","The Bank"),("🎮","ARCADE","Play games & earn","Games"),("🏟️","SPORTS LIVE","Real matchups & virtual picks","Sportsbook")]
    for col,(emoji,title,desc,target) in zip(board1,board_tiles):
        with col:
            st.markdown(f'<div class="board-tile"><div style="font-size:2rem">{emoji}</div><div style="font-weight:900;letter-spacing:.08em;margin:8px 0">{title}</div><div class="subtle" style="font-size:.84rem">{desc}</div></div>',unsafe_allow_html=True)
            st.button(f"Open {title.title()}",key="board_"+target,use_container_width=True,on_click=navigate_to,args=(target,))
    board2=st.columns(3,gap="medium")
    board_tiles2=[("🏆","LEADERBOARD","Ranks & crew competition","Competition"),("📡","BUX WIRE","Latest group activity","Bux Wire"),("👤","MY PROFILE","Stats & account history","My Profile")]
    for col,(emoji,title,desc,target) in zip(board2,board_tiles2):
        with col:
            st.markdown(f'<div class="board-tile"><div style="font-size:2rem">{emoji}</div><div style="font-weight:900;letter-spacing:.08em;margin:8px 0">{title}</div><div class="subtle" style="font-size:.84rem">{desc}</div></div>',unsafe_allow_html=True)
            st.button(f"Open {title.title()}",key="board_"+target,use_container_width=True,on_click=navigate_to,args=(target,))
    settings_col=st.columns(3,gap="medium")[0]
    with settings_col:
        st.markdown('<div class="board-tile"><div style="font-size:2rem">⚙️</div><div style="font-weight:900;letter-spacing:.08em;margin:8px 0">GROUP SETTINGS</div><div class="subtle" style="font-size:.84rem">Invite code & club controls</div></div>',unsafe_allow_html=True)
        st.button("Open Group Settings",key="board_group_settings",use_container_width=True,on_click=navigate_to,args=("Group settings",))
    st.write("")
    m1,m2,m3=st.columns(3)
    m1.metric("Crew members",len(leaderboard))
    m2.metric("Your leaderboard spot",rank)
    m3.metric("Group vault",group.get("name","Bux Club"))
    st.write("")
    left,right=st.columns([1.15,.85],gap="large")
    with left:
        st.markdown("### 🏆  The top stackers")
        st.caption("Your crew's net worth leaderboard")
        if leaderboard:
            top=leaderboard[:3]
            podium_cols=st.columns(3)
            medals=["✦ 1ST","✧ 2ND","✦ 3RD"]
            for i,row in enumerate(top):
                with podium_cols[i]:
                    nm=html.escape(str(row.get("display_name","Player")))
                    st.markdown(f'<div class="card" style="text-align:center;padding:19px 12px"><div style="font-size:1.6rem;margin-bottom:9px">{["👑","⚡","✧"][i]}</div><div class="eyebrow">{medals[i]}</div><div style="font-weight:800;font-size:1rem;margin:9px 0;overflow-wrap:anywhere">{nm}</div><div style="color:#d8ff5f;font-family:Space Grotesk;font-size:1.08rem;font-weight:700">{fmt(row.get("net_worth",0))}</div></div>',unsafe_allow_html=True)
            for i,row in enumerate(leaderboard[3:8],start=4):
                cols=st.columns([.45,2,1])
                cols[0].markdown(f'<span style="color:#8291ab;font-weight:800">#{i}</span>',unsafe_allow_html=True)
                cols[1].write(row.get("display_name","Player"))
                cols[2].markdown(f'<span style="color:#6be7ff;font-weight:700">{fmt(row.get("net_worth",0))}</span>',unsafe_allow_html=True)
    with right:
        st.markdown("### ✨  Quick stats")
        st.markdown(f'<div class="card"><div class="eyebrow">SAVINGS RATE</div><div style="font-family:Space Grotesk;font-size:2rem;font-weight:700;color:#6be7ff;margin:7px 0">{(savings/networth*100) if networth else 0:.0f}%</div><div style="height:8px;background:#263147;border-radius:20px;overflow:hidden"><div style="height:100%;width:{(savings/networth*100) if networth else 0:.1f}%;background:linear-gradient(90deg,#6be7ff,#d8ff5f);border-radius:20px"></div></div><p style="color:#8e9bb5;font-size:.82rem;margin-top:12px">of your total balance is tucked away in savings</p><div style="height:1px;background:rgba(183,207,255,.1);margin:16px 0"></div><div class="eyebrow">CREW STATUS</div><div style="font-size:1.25rem;font-weight:800;margin-top:8px">Private club <span style="color:#d8ff5f">●</span></div><div style="color:#8e9bb5;font-size:.82rem;margin-top:5px">Invite-only · Fictional credits</div></div>',unsafe_allow_html=True)
        st.markdown("### 🎮  Jump back in")
        g1,g2=st.columns(2)
        with g1:
            st.button("Coin flip",use_container_width=True,on_click=navigate_to,args=("Games",))
        with g2:
            st.button("Bux Wire",use_container_width=True,on_click=navigate_to,args=("Bux Wire",))
    st.write("")
    st.markdown("###  Recent activity")
    st.caption("Your latest account moves")
    transaction_table(transactions[:8])

elif page == "The Bank":
    st.markdown(f'<div class="hero"><div class="eyebrow">BIG BUX NATIONAL BANK</div><div class="balance">{fmt(networth)}</div><div class="subtle">Total account value · move your virtual credits with a live preview</div></div>', unsafe_allow_html=True)
    c1,c2=st.columns(2)
    c1.metric("Checking",fmt(checking))
    c2.metric("Savings",fmt(savings))
    st.markdown("### ↔️ Move Bux")
    st.caption("Choose a direction, then slide to set the transfer. Your balances preview instantly.")
    transfer_dir=st.session_state.get("bb_transfer_dir","Checking → Savings")
    d1,d2=st.columns(2)
    with d1:
        if st.button("▣  Checking → Savings",use_container_width=True,type="primary" if transfer_dir=="Checking → Savings" else "secondary"):
            st.session_state["bb_transfer_dir"]="Checking → Savings"
            st.rerun()
    with d2:
        if st.button("◉  Savings → Checking",use_container_width=True,type="primary" if transfer_dir=="Savings → Checking" else "secondary"):
            st.session_state["bb_transfer_dir"]="Savings → Checking"
            st.rerun()
    transfer_dir=st.session_state.get("bb_transfer_dir","Checking → Savings")
    source_balance=checking if transfer_dir=="Checking → Savings" else savings
    transfer_cap=max(1,int(source_balance))
    transfer_amount=st.slider("Transfer amount (BU)",min_value=1,max_value=transfer_cap,value=min(1000,transfer_cap),step=max(1,min(100,transfer_cap)),key="bb_transfer_amount")
    if transfer_dir=="Checking → Savings":
        new_checking=checking-transfer_amount; new_savings=savings+transfer_amount
    else:
        new_checking=checking+transfer_amount; new_savings=savings-transfer_amount
    p1,p2=st.columns(2)
    p1.markdown(f'<div class="card"><div class="eyebrow">CHECKING AFTER</div><div class="balance" style="font-size:2rem">{fmt(new_checking)}</div></div>',unsafe_allow_html=True)
    p2.markdown(f'<div class="card"><div class="eyebrow">SAVINGS AFTER</div><div class="balance" style="font-size:2rem;color:#6be7ff">{fmt(new_savings)}</div></div>',unsafe_allow_html=True)
    if st.button(f"Move {fmt(transfer_amount)} now",type="primary",use_container_width=True,disabled=source_balance<1):
        try:
            call_rpc("transfer_bux",{"p_amount":int(transfer_amount),"p_to_savings":transfer_dir=="Checking → Savings"})
            st.toast("Transfer complete!",icon="✨")
            refresh()
        except Exception as e: st.error(str(e))
    st.markdown("### 🎁 Daily allowance")
    st.markdown('<div class="card"><div class="eyebrow">DAILY DROP</div><h3>Claim 1,000 free Bux</h3><p class="subtle">One claim per day. Added directly to checking.</p></div>',unsafe_allow_html=True)
    if st.button("Claim daily Bux",type="primary"):
        try:
            call_rpc("claim_daily_bux")
            st.success("1,000 BU added to checking.")
            refresh()
        except Exception: st.error("Daily allowance already claimed or unavailable.")
    st.subheader("Statement")
    transaction_table(transactions)

elif page == "Games":
    st.markdown('<div class="hero"><div class="eyebrow">THE BIG BUX ARCADE</div><div class="balance" style="font-size:2.8rem">Pick your game.</div><div class="subtle">Tap a game tile, choose your play, set your stake, and hit play. Virtual credits only.</div></div>',unsafe_allow_html=True)
    game_options=[
        ("🪙","Coin Flip","2× return","coin_flip"),
        ("🎲","Dice","2× return","dice"),
        ("🎡","Roulette","2× return","roulette"),
        ("⚡","Odd / Even","2× return","odd_even"),
        ("🍀","Lucky Number","6× return","lucky_number")
    ]
    if "bb_selected_game" not in st.session_state: st.session_state["bb_selected_game"]="Coin Flip"
    game=st.session_state["bb_selected_game"]
    game_cols=st.columns(5)
    for i,(emoji,label,mult,game_key) in enumerate(game_options):
        with game_cols[i]:
            if st.button(f"{emoji}\\n{label}\\n{mult}",key=f"bb_game_tile_{game_key}",use_container_width=True,type="primary" if game==label else "secondary"):
                st.session_state["bb_selected_game"]=label
                st.rerun()
    game_descriptions={"Coin Flip":"Call heads or tails. A correct call returns 2× your stake.","Dice":"Choose high (4–6) or low (1–3).","Roulette":"Choose red or black.","Odd / Even":"Guess whether the die lands odd or even.","Lucky Number":"Pick the exact face for a 6× return."}
    st.markdown(f'<div class="card"><div class="eyebrow">NOW PLAYING</div><h2>{game}</h2><p class="subtle">{game_descriptions[game]}</p></div>',unsafe_allow_html=True)
    if game=="Coin Flip": choices=["Heads","Tails"]
    elif game=="Dice": choices=["High (4–6)","Low (1–3)"]
    elif game=="Roulette": choices=["Red","Black"]
    elif game=="Odd / Even": choices=["Odd","Even"]
    else: choices=["1","2","3","4","5","6"]
    choice_key=f"bb_choice_{game}"
    if choice_key not in st.session_state or st.session_state[choice_key] not in choices: st.session_state[choice_key]=choices[0]
    st.markdown("#### Make your pick")
    pick_cols=st.columns(len(choices))
    choice=st.session_state[choice_key]
    for i,opt in enumerate(choices):
        with pick_cols[i]:
            label=("🎯 " if game=="Lucky Number" else "✦ ")+opt
            if st.button(label,key=f"bb_pick_{game}_{i}",use_container_width=True,type="primary" if choice==opt else "secondary"):
                st.session_state[choice_key]=opt
                st.rerun()
    choice=st.session_state[choice_key]
    max_stake=max(100,min(1000000,int(checking)))
    stake=st.slider("Your stake (BU)",min_value=100,max_value=max_stake,value=min(1000,max_stake),step=100,key=f"bb_stake_{game}")
    multiplier=6 if game=="Lucky Number" else 2
    potential=int(stake*multiplier)
    st.markdown(f'<div class="card"><div class="eyebrow">YOUR PLAY</div><div style="display:flex;justify-content:space-between;gap:12px;flex-wrap:wrap"><div><div class="subtle">Pick</div><h3>{choice}</h3></div><div><div class="subtle">Stake</div><h3>{fmt(stake)}</h3></div><div><div class="subtle">Potential return</div><h3 style="color:#d8ff5f">{fmt(potential)}</h3></div></div></div>',unsafe_allow_html=True)
    if st.button(f"▶  Play {fmt(stake)}",type="primary",use_container_width=True,disabled=checking<100):
        try:
            st.markdown('<div class="game-roll">🎲 Rolling…</div>',unsafe_allow_html=True)
            result=call_rpc("play_bux_game",{"p_game":{"Coin Flip":"coin_flip","Dice":"dice","Roulette":"roulette","Odd / Even":"odd_even","Lucky Number":"lucky_number"}[game],"p_stake":int(stake),"p_choice":str(choice).lower().split(" ")[0]})
            if isinstance(result,dict) and result.get("won"):
                st.success("✨ "+result.get("message","You won!"))
            else:
                st.warning(result.get("message","Round settled."))
            refresh()
        except Exception as e: st.error("Round couldn't be placed. Check your checking balance.")
    st.subheader("Recent results")
    transaction_table([x for x in transactions if x.get("kind")=="game"][:10])

elif page == "Sportsbook":
    st.markdown('<div class="hero"><div class="eyebrow">REAL BOOKMAKER ODDS · VIRTUAL BU</div><div class="balance" style="font-size:2.8rem">Sports Live</div><div class="subtle">NBA · NFL · UEFA Champions League</div></div>',unsafe_allow_html=True)
    st.caption("Real odds aggregated from available US-region sportsbooks. Big Bux wagers use fictional credits only. No real-money deposits or payouts.")

    try:
        odds_api_key=st.secrets.get("ODDS_API_KEY","")
    except Exception:
        odds_api_key=""
    if not odds_api_key:
        st.warning("Connect The Odds API to load real bookmaker prices.")
        st.markdown("1. Create a free API account at [The Odds API](https://the-odds-api.com/).\n2. Copy your API key.\n3. In Streamlit → Manage app → Settings → Secrets, add:")
        st.code('ODDS_API_KEY = "paste_your_api_key_here"',language="toml")
        st.caption("Free quota is limited. The free-safe auto-update interval is 6 hours for all three leagues together. You can refresh manually, but every refresh uses API quota.")
    else:
        league_options={
            "NBA":"basketball_nba",
            "NFL":"americanfootball_nfl",
            "UEFA Champions League":"soccer_uefa_champs_league"
        }
        @st.cache_data(ttl=21540,show_spinner=False)
        def fetch_real_odds(sport_key,api_key):
            url="https://api.the-odds-api.com/v4/sports/"+sport_key+"/odds?regions=us&markets=h2h&oddsFormat=decimal&dateFormat=iso&apiKey="+api_key
            req=urllib.request.Request(url,headers={"Accept":"application/json","User-Agent":"BigBux-Friends-App/1.0"})
            try:
                with urllib.request.urlopen(req,timeout=15) as response:
                    body=response.read().decode("utf-8")
                    data=json.loads(body)
                    remaining=response.headers.get("x-requests-remaining","")
                    used=response.headers.get("x-requests-used","")
                return {"events":data if isinstance(data,list) else [],"error":"","remaining":remaining,"used":used,"fetched_at":datetime.now(timezone.utc).isoformat()}
            except Exception as exc:
                message=str(exc)
                try:
                    if hasattr(exc,"read"):
                        message=exc.read().decode("utf-8")[:500]
                except Exception:
                    pass
                return {"events":[],"error":message,"remaining":"","used":"","fetched_at":datetime.now(timezone.utc).isoformat()}

        auto_update=st.checkbox("Auto-update all three leagues every 6 hours (free-quota friendly)",value=True,key="odds_auto_6h")
        if auto_update:
            st_autorefresh(interval=21600_000,key="bigbux_real_odds_6h")
        refresh_col,quota_col=st.columns([1,2])
        with refresh_col:
            refresh_odds=st.button("↻  Refresh real odds now",type="primary",use_container_width=True)
        if refresh_odds:
            fetch_real_odds.clear()
            st.session_state["bigbux_force_odds_refresh"]=True
        elif "bigbux_force_odds_refresh" not in st.session_state:
            st.session_state["bigbux_force_odds_refresh"]=False

        league_tabs=st.tabs(list(league_options.keys()))
        all_odds={}
        for tab,(league,sport_key) in zip(league_tabs,league_options.items()):
            with tab:
                with st.spinner("Fetching latest bookmaker prices…"):
                    result=fetch_real_odds(sport_key,odds_api_key)
                all_odds[league]=result
                if result["error"]:
                    st.error("Odds feed error: "+str(result["error"])[:350])
                    st.caption("Check your API key, remaining quota, and whether this league is currently covered.")
                    continue
                events=result["events"]
                st.caption("Odds snapshot: "+result["fetched_at"][:19].replace("T"," UTC ")+" · Credits remaining this month: "+(result["remaining"] or "not reported"))
                if not events:
                    st.info("No games with available bookmaker odds right now. This is normal between league schedules.")
                    continue
                event_labels={}
                for ev in events:
                    commence=ev.get("commence_time","")
                    event_labels[ev.get("id","")]=ev.get("away_team","Away")+" @ "+ev.get("home_team","Home")+" · "+commence.replace("T"," ")[:16]+" UTC"
                selected_event_id=st.selectbox("Game / event",list(event_labels.keys()),format_func=lambda x:event_labels[x],key="real_odds_event_"+sport_key)
                event=next((x for x in events if x.get("id")==selected_event_id),events[0])
                home=event.get("home_team","Home")
                away=event.get("away_team","Away")
                commence=event.get("commence_time","")
                st.markdown(f'<div class="card"><div class="eyebrow">REAL MARKET · HEAD TO HEAD</div><h3>{html.escape(away)} @ {html.escape(home)}</h3><div class="subtle">Start: {html.escape(commence.replace("T"," ")[:16])} UTC</div></div>',unsafe_allow_html=True)
                prices=[]
                for book in event.get("bookmakers",[]):
                    market=next((m for m in book.get("markets",[]) if m.get("key")=="h2h"),None)
                    if not market: continue
                    for outcome in market.get("outcomes",[]):
                        try:
                            price=float(outcome.get("price",0))
                        except Exception:
                            continue
                        if price>1:
                            prices.append({"book":book.get("title",book.get("key","Bookmaker")),"team":outcome.get("name",""),"price":price,"updated":market.get("last_update","")})
                if not prices:
                    st.warning("The event is listed but no head-to-head prices are currently available.")
                    continue
                home_prices=[x for x in prices if x["team"]==home]
                away_prices=[x for x in prices if x["team"]==away]
                best_home=max(home_prices,key=lambda x:x["price"]) if home_prices else None
                best_away=max(away_prices,key=lambda x:x["price"]) if away_prices else None
                best1,best2=st.columns(2)
                with best1:
                    st.metric("Best price · "+home, f'{best_home["price"]:.2f}' if best_home else "—",best_home["book"] if best_home else None)
                with best2:
                    st.metric("Best price · "+away, f'{best_away["price"]:.2f}' if best_away else "—",best_away["book"] if best_away else None)
                import pandas as pd
                st.dataframe(pd.DataFrame([{"Sportsbook":x["book"],"Outcome":x["team"],"Decimal odds":x["price"],"Market updated":x["updated"]} for x in prices]),use_container_width=True,hide_index=True)
                st.markdown("### Place a virtual Bux pick")
                available_outcomes=[away,home]+(["Draw"] if any(x["team"].lower()=="draw" for x in prices) else [])
                pick=st.radio("Choose outcome",available_outcomes,horizontal=True,key="real_odds_pick_"+sport_key)
                pick_prices=[x for x in prices if x["team"]==pick]
                if not pick_prices:
                    st.warning("No bookmaker price found for that outcome.")
                    continue
                pick_prices=sorted(pick_prices,key=lambda x:x["price"],reverse=True)
                book_labels={f'{x["book"]} · {x["price"]:.2f}':x for x in pick_prices}
                chosen_price_label=st.selectbox("Bookmaker price",list(book_labels.keys()),key="real_odds_book_"+sport_key)
                chosen_price=book_labels[chosen_price_label]
                max_stake=min(1000000,max(100,checking))
                stake=st.number_input("Virtual Bux stake",min_value=100,max_value=max_stake,value=min(500,max_stake),step=100,key="real_odds_stake_"+sport_key)
                st.caption(f'Potential total return: {int(stake*chosen_price["price"]):,} BU · Price last updated {chosen_price["updated"] or "not supplied"}')
                if st.button("Place virtual pick",type="primary",key="real_odds_place_"+sport_key):
                    try:
                        call_rpc("place_bux_sports_bet",{"p_event_id":str(event.get("id","")),"p_event":league+" · "+away+" @ "+home,"p_home_team":home,"p_away_team":away,"p_pick":pick,"p_stake":int(stake),"p_decimal_odds":float(chosen_price["price"])})
                        st.success("Virtual ticket placed at "+str(chosen_price["price"])+" decimal odds.")
                        refresh()
                    except Exception:
                        st.error("Pick could not be placed. Check your balance, event status, and database migration.")
        st.caption("Prices are real bookmaker snapshots supplied by The Odds API, not guaranteed to remain available at placement. The feed is polled every 6 hours by default to protect the free quota; manual refresh uses additional credits.")

    try:
        preds=supabase.table("predictions").select("id,created_at,event,pick,points,status,user_id,stake,odds,home_team,away_team,event_id").eq("group_id",group_id).order("created_at",desc=True).limit(50).execute().data
        st.markdown("### Crew tickets")
        if preds:
            names={x["user_id"]:x["display_name"] for x in leaderboard}
            import pandas as pd
            st.dataframe(pd.DataFrame([{"Player":names.get(x["user_id"],"Player"),"Event":x["event"],"Pick":x["pick"],"Stake":fmt(x.get("stake",0)),"Odds":x.get("odds","—"),"Potential return":fmt(int((x.get("stake",0) or 0)*(x.get("odds",1.9) or 1.9))),"Status":x["status"],"Date":x["created_at"]} for x in preds]),use_container_width=True,hide_index=True)
        else: st.caption("No tickets yet.")
        if role=="owner":
            open_tickets=[x for x in preds if x.get("status")=="open" and x.get("home_team") and x.get("away_team")]
            if open_tickets:
                st.markdown("### Owner · Settle finished games")
                ticket_labels={str(x["id"])+" · "+x["event"]+" · "+x["pick"]:x for x in open_tickets}
                ticket_label=st.selectbox("Open ticket",list(ticket_labels.keys()))
                ticket=ticket_labels[ticket_label]
                result_options=["Home team won","Away team won"]+(["Draw"] if "Champions League" in ticket.get("event","") else [])+["Void / postponed"]
                result_label=st.radio("Final result",result_options,horizontal=True)
                result_code={"Home team won":"home","Away team won":"away","Draw":"draw","Void / postponed":"void"}[result_label]
                st.caption("Home: "+ticket["home_team"]+" · Away: "+ticket["away_team"]+". Verify the final score before settling.")
                if st.button("Settle ticket",type="primary"):
                    try:
                        settled=call_rpc("settle_bux_sports_bet",{"p_prediction_id":int(ticket["id"]),"p_result":result_code})
                        st.success("Settled: "+str(settled.get("status","complete"))+" · Payout "+fmt(settled.get("payout",0)))
                        refresh()
                    except Exception: st.error("Settlement failed. Confirm schema migration and owner access.")
    except Exception: st.caption("Sports tickets will appear after the database migration is applied.")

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
