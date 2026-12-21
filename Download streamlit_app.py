import re
from datetime import datetime, timezone
from difflib import SequenceMatcher

import requests
from bs4 import BeautifulSoup
import streamlit as st

NSE_PORTAL = "https://data.nseindia.com/investor-ipo"
NSE_ISSUES = "https://www.nseindia.com/market-data/all-upcoming-issues-ipo"
SEBI_FILINGS = "https://www.sebi.gov.in/filings/public-issues.html"

st.set_page_config(page_title="IPO Pulse", page_icon="📊", layout="centered")
st.title("📊 IPO Pulse")
st.caption("IPO research from verifiable sources. No grey-market premiums.")
st.write("Enter only an IPO company name. IPO Pulse will try to look up published information automatically.")


def normalize(text):
    text = re.sub(r"[^a-z0-9 ]", " ", str(text).lower())
    text = re.sub(r"\b(limited|ltd|india|private|pvt|ipo)\b", " ", text)
    return " ".join(text.split())


@st.cache_data(ttl=900, show_spinner=False)
def load_ipo_rows():
    """Best-effort public-page lookup, not an official exchange API or licensed feed."""
    response = requests.get(
        NSE_PORTAL,
        headers={"User-Agent": "Mozilla/5.0 (compatible; IPO-Pulse/0.2)"},
        timeout=12,
    )
    response.raise_for_status()
    soup = BeautifulSoup(response.text, "html.parser")
    extracted = []
    for table in soup.find_all("table"):
        trs = table.find_all("tr")
        if not trs:
            continue
        headings = [re.sub(r"\s+", " ", x.get_text(" ", strip=True)).lower() for x in trs[0].find_all(["th", "td"])]
        if not headings or not any("company name" in h for h in headings):
            continue
        for tr in trs[1:]:
            cells = tr.find_all(["th", "td"], recursive=False)
            if len(cells) != len(headings):
                continue
            record = {headings[i]: cells[i].get_text(" ", strip=True) for i in range(len(cells))}
            if record.get("company name"):
                extracted.append(record)
    return extracted


with st.form("search_form"):
    name = st.text_input("IPO company name", placeholder="e.g. Carlsberg India", max_chars=120)
    search = st.form_submit_button("Analyse IPO", use_container_width=True)

if search:
    name = name.strip()
    if not name:
        st.warning("Please enter an IPO company name.")
    else:
        st.subheader(name)
        with st.spinner("Checking the NSE IPO information page…"):
            try:
                items = load_ipo_rows()
                data_error = None
            except (requests.RequestException, ValueError) as exc:
                items, data_error = [], type(exc).__name__
        matches = []
        target = normalize(name)
        for row in items:
            company = row.get("company name", "")
            candidate = normalize(company)
            if target and candidate:
                ratio = SequenceMatcher(None, target, candidate).ratio()
                if target == candidate or (len(target) >= 5 and ratio >= 0.78):
                    matches.append((ratio, row))
        matches.sort(key=lambda pair: pair[0], reverse=True)
        if matches:
            best_score, best = matches[0]
            st.success("A possible IPO listing was found in the published NSE portal page.")
            st.write("**Matched company:**", best.get("company name"))
            for k, v in best.items():
                if k != "company name" and v:
                    st.write(f"**{k.title()}:** {v}")
            if best_score < 0.999:
                st.warning("The company name is an approximate match. Verify it before relying on the information.")
            st.caption("Source: NSE Investor IPO portal. Values reflect what its web page returned when checked, not guaranteed current prices or consolidated exchange bids.")
        else:
            st.warning("No verified company match was retrieved automatically.")
            if data_error:
                st.caption(f"The official page could not be read by this app ({data_error}).")
            elif not items:
                st.caption("The page did not provide a readable IPO table. It may load data dynamically or restrict automated requests.")
            else:
                st.caption("The company was not in the table returned by the NSE page. This does not mean the IPO does not exist.")
        st.info("Institutional, HNI and retail demand scoring is not connected or validated yet. Missing data is never estimated.")
        st.link_button("Check official NSE IPO portal", NSE_PORTAL)
        st.link_button("Check NSE current IPO listings", NSE_ISSUES)
        st.link_button("Check SEBI prospectuses", SEBI_FILINGS)
        st.caption(f"Page lookup attempted: {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M UTC')}. Cached results may be up to 15 minutes old.")

st.divider()
st.caption("Experimental, informational prototype. Not GMP, a listing-price prediction, or investment advice. Confirm source permissions before public/commercial data reuse.")
