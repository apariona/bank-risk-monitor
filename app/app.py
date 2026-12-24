"""Bank Risk Monitor. Run with: python run.py app"""
import streamlit as st

import common

st.set_page_config(page_title="Bank Risk Monitor", layout="wide", initial_sidebar_state="collapsed")
common.style()
page = st.navigation([
    st.Page("views/lookup.py", title="Bank Lookup", url_path="lookup", default=True),
    st.Page("views/compare.py", title="Compare", url_path="compare"),
    st.Page("views/industry.py", title="Industry", url_path="industry"),
    st.Page("views/backtest.py", title="Backtest", url_path="backtest"),
    st.Page("views/methodology.py", title="Methodology", url_path="methodology"),
], position="top")
st.markdown('<div class="brand">Bank Risk Monitor</div><div class="notice">Educational screening tool using public FDIC '
            'data. It is not a failure prediction, an official rating or financial advice.</div>', unsafe_allow_html=True)
page.run()
