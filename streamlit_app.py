import streamlit as st

st.set_page_config(page_title="IPO Pulse", page_icon="📊", layout="centered")
st.title("📊 IPO Pulse")
st.caption("Independent IPO research, without unofficial GMP")
st.write("Enter just the IPO company name. This first version sets up the search interface; automatic data connections and scoring will be added after validating sources and permissions.")

with st.form("ipo_search"):
    company = st.text_input("IPO company name", placeholder="e.g., Carlsberg India", max_chars=120)
    submitted = st.form_submit_button("Analyse IPO", use_container_width=True)

if submitted:
    company = company.strip()
    if not company:
        st.warning("Please enter an IPO company name.")
    else:
        st.subheader(company)
        st.info("The IPO data connector is not configured yet. No values or scores have been invented.")
        st.markdown("**Planned automatic report**")
        for label in ["IPO price band and dates", "QIB / NII / Retail bids", "Prospectus financials", "Peer valuation", "Demand score and model confidence"]:
            st.write(f"• {label}: Not connected")
        st.markdown("**Official sources to connect**")
        st.link_button("NSE IPO listings", "https://www.nseindia.com/market-data/all-upcoming-issues-ipo")
        st.link_button("BSE public issues", "https://www.bseindia.com/markets/PublicIssues/IPOIssues_new.aspx")
        st.link_button("SEBI offer documents", "https://www.sebi.gov.in/filings/public-issues.html")

st.divider()
st.caption("Informational prototype. No GMP, investment recommendations, or forecasts are provided.")
