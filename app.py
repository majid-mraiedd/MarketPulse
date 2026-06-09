import streamlit as st
import os
import json
import pandas as pd
from src.core.simulator import Simulator

st.set_page_config(page_title="MarketPulse", layout="wide") # Use wide layout for enterprise feel

st.markdown("""
<style>
    /* Sleek space-grey custom styles */
    div[data-testid="stMetricValue"] { font-size: 2rem; font-weight: 700; color: #F4F4F5; }
    div[data-testid="stMetricLabel"] { font-size: 0.9rem; color: #A1A1AA; font-weight: 600; text-transform: uppercase; letter-spacing: 1px; }
    .stDataFrame { border-radius: 8px; overflow: hidden; border: 1px solid #3F3F46; }
    div[data-testid="stExpander"] { border: 1px solid #3F3F46; border-radius: 8px; background-color: #27272A; }
    .header-title { font-size: 2.5rem; font-weight: 800; color: #FFFFFF; margin-bottom: 0px; padding-bottom: 0px;}
    .header-sub { font-size: 1rem; color: #A1A1AA; margin-bottom: 2rem; }
</style>
""", unsafe_allow_html=True)

from src.core.account import Account

sessions_dir = "sessions"
accounts = Account.get_all_account_ids(sessions_dir)

# ---------------------------------------------------------
# SIDEBAR: Navigation & Controls
# ---------------------------------------------------------
with st.sidebar:
    st.markdown("<h2 style='color: white; margin-bottom:0;'>MarketPulse</h2>", unsafe_allow_html=True)
    st.markdown("<p style='color: #A1A1AA; margin-top:0;'>Agentic Trading Engine</p>", unsafe_allow_html=True)
    st.divider()
    
    st.subheader("Navigation")
    view_mode = st.radio("Menu", ["Dashboard", "Deploy New Agent"], label_visibility="collapsed")
    st.divider()
    
    if view_mode == "Dashboard":
        if not accounts:
            st.warning("No sessions found.")
            selected_account = None
        else:
            idx = 0
            if st.session_state.get('active_account') in accounts:
                idx = accounts.index(st.session_state['active_account'])
                
            selected_account = st.selectbox("Active Session", accounts, index=idx)
            st.session_state['active_account'] = selected_account
            
            from datetime import datetime, timedelta
            now = datetime.utcnow()
            next_run = now.replace(hour=(now.hour // 6) * 6, minute=0, second=0, microsecond=0) + timedelta(hours=6)
            delta = next_run - now
            hours, remainder = divmod(delta.seconds, 3600)
            minutes, _ = divmod(remainder, 60)
            
            st.divider()
            st.markdown(f"<p style='font-size: 0.85rem; color: #A1A1AA;'>System Status: 🟢 Online<br>Next Scan: {hours}h {minutes}m</p>", unsafe_allow_html=True)

# ---------------------------------------------------------
# MAIN AREA: Create Session
# ---------------------------------------------------------
if view_mode == "Deploy New Agent":
    st.markdown("<p class='header-title'>Initialize New Session</p>", unsafe_allow_html=True)
    st.markdown("<p class='header-sub'>Deploy a new AI agent with a custom risk profile and capital allocation.</p>", unsafe_allow_html=True)
    
    with st.container(border=True):
        col1, col2 = st.columns([1, 1])
        with col1:
            new_name = st.text_input("Session Identifier", placeholder="e.g. Senior_Fund_01")
            start_money = st.number_input("Capital Allocation ($)", min_value=1000, max_value=1000000, value=10000, step=1000)
        with col2:
            strategy = st.selectbox("Trading Strategy", ["Balanced/Logical", "Dividend/Yield Focus", "Hyper-Aggressive/Impulsive", "Capital Preservation (Save More)"])
            sector = st.selectbox("Sector Focus", ["Diversified (All Markets)", "Technology & AI", "Healthcare & Biology", "Finance & Banking", "Energy & Industrials", "Consumer & Retail"])
            st.write("")
            submit = st.button("Deploy Senior Investor Agent", type="primary", use_container_width=True)
            
        if submit and new_name:
            safe_name = new_name.replace(" ", "_").replace("/", "")
            sim = Simulator()
            metadata = {"strategy": strategy, "sector": sector}
            acc = sim.create_account(safe_name, initial_balance=float(start_money), metadata=metadata)
            
            with st.spinner("Agent running initial market scan & capital allocation..."):
                sim.run_initial_scan(acc)
                
            st.session_state['active_account'] = safe_name
            st.success(f"Agent '{safe_name}' successfully deployed!")
            st.info("👈 Click 'Dashboard' in the sidebar to view your new agent's initial trades!")

# ---------------------------------------------------------
# MAIN AREA: Dashboard
# ---------------------------------------------------------
elif view_mode == "Dashboard" and selected_account:
    acc = Account.load_session(selected_account, sessions_dir)
    data = {
        "balance": acc.balance,
        "starting_capital": acc.starting_capital,
        "positions": acc.positions,
        "trade_history": acc.trade_history,
        "balance_history": getattr(acc, 'balance_history', []),
        "metadata": getattr(acc, 'metadata', {})
    }
        
    st.markdown(f"<p class='header-title'>Session: {selected_account.replace('_', ' ')}</p>", unsafe_allow_html=True)
    st.markdown("<p class='header-sub'>Real-time portfolio metrics and agent activity log.</p>", unsafe_allow_html=True)
    
    # METRICS ROW
    m1, m2 = st.columns(2)
    with m1:
        starting_cap = data.get("starting_capital", data["balance"])
        profit_loss = data["balance"] - starting_cap
        st.metric("Liquid Cash", f"${data['balance']:,.2f}", delta=f"${profit_loss:,.2f}")
    with m2:
        st.metric("Open Positions", len(data.get('positions', {})))
        
    st.write("")
    st.write("")
    
    # CONTENT SPLIT (60% Log, 40% Holdings)
    col_left, col_right = st.columns([6, 4], gap="large")
    
    with col_left:
        st.markdown("### Agent Activity Log")
        history = data.get("trade_history", [])
        if not history:
            st.info("The AI agent is currently scanning the market. No executions yet.")
        else:
            for trade in reversed(history):
                action = trade.get('action', '')
                with st.container(border=True):
                    if action == "SYSTEM":
                        st.markdown(f"**<span style='color:#3B82F6'>[SYSTEM]</span> {trade.get('rationale', '')}**", unsafe_allow_html=True)
                    else:
                        color = "#10B981" if action == "BUY" else ("#EF4444" if action == "SELL" else "#F59E0B")
                        qty_str = f"{trade.get('quantity', 0)}x " if action not in ["HOLD", "SYSTEM"] else ""
                        price_str = f" @ ${trade.get('price', 0.0):,.2f}" if action not in ["HOLD", "SYSTEM"] else ""
                        ticker = trade.get('ticker', '')
                        st.markdown(f"**<span style='color:{color}'>[{action}]</span> {qty_str}{ticker}{price_str}**", unsafe_allow_html=True)
                        st.caption(f"**Rationale:** {trade.get('rationale', '')}")
                        
                    st.markdown(f"<p style='font-size:0.75rem; color:#A1A1AA; margin:0;'>Executed: {trade.get('timestamp', '')}</p>", unsafe_allow_html=True)
                    
    with col_right:
        st.markdown("### Current Holdings")
        if data.get("positions"):
            prices = data.get("metadata", {}).get("last_known_prices", {})
            pos_data = []
            for k, v in data["positions"].items():
                price = prices.get(k, 0.0)
                val = v * price
                pos_data.append({"Ticker": k, "Shares": v, "Current Price": f"${price:.2f}", "Total Value": val})
                
            df = pd.DataFrame(pos_data)
            st.dataframe(df[["Ticker", "Shares", "Current Price"]], hide_index=True, use_container_width=True)
            
            st.write("")
            st.markdown("<p style='font-size:0.85rem; color:#A1A1AA;'>Portfolio Value Distribution ($)</p>", unsafe_allow_html=True)
            st.bar_chart(df.set_index("Ticker")["Total Value"], color="#3B82F6")
        else:
            st.markdown("<p style='color: #A1A1AA;'>No open positions. Capital is fully liquid.</p>", unsafe_allow_html=True)
            
        st.write("")
        st.markdown("<p style='font-size:0.85rem; color:#A1A1AA;'>Total Portfolio Value Over Time</p>", unsafe_allow_html=True)
        hist = data.get("balance_history", [])
        if hist:
            hist_df = pd.DataFrame(hist)
            if not hist_df.empty:
                hist_df = hist_df.set_index("timestamp")
                st.line_chart(hist_df["value"], color="#10B981")
        else:
            st.markdown("<p style='color: #A1A1AA;'>No historical data yet. Awaiting next cycle.</p>", unsafe_allow_html=True)
            
        st.write("")
        st.write("")
        st.markdown("### Market Scanner")
        st.markdown("<p style='font-size:0.85rem; color:#A1A1AA;'>Tracking S&P 500 Movers, Volatility Breakouts, and Active Portfolio positions every 6 hours.</p>", unsafe_allow_html=True)

        st.divider()
        st.markdown("### Session Management")
        c1, c2 = st.columns(2)
        with c1:
            if st.button("🚨 Liquidate All Positions", use_container_width=True):
                sim = Simulator()
                from src.core.account import Account
                acc = Account.load_session(selected_account, sessions_dir)
                with st.spinner("Selling all assets at current market price..."):
                    sim.liquidate_account(acc)
                st.success("All positions liquidated!")
                st.rerun()
        with c2:
            if st.button("🗑️ Delete Session", use_container_width=True):
                Account.delete_session(selected_account, sessions_dir)
                st.session_state.active_account = None
                st.rerun()
