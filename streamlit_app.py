import re
from difflib import SequenceMatcher
import requests
import streamlit as st

BASE = "https://ipos.markets/api/v1/subscription"
st.set_page_config(page_title="IPO Pulse", page_icon="📊", layout="centered")
st.title("📊 IPO Pulse")
st.caption("Experimental IPO subscription lookup. Enter only a company name.")


def key(name):
    name = re.sub(r"[^a-z0-9 ]+", " ", str(name).lower())
    return " ".join(w for w in name.split() if w not in {"limited", "ltd", "india", "ipo", "private", "pvt"})


@st.cache_data(ttl=300)
def catalog():
    response = requests.get(BASE, timeout=20)
    response.raise_for_status()
    data = response.json()
    if not isinstance(data, dict) or not isinstance(data.get("issues"), list):
        raise ValueError("Unexpected API catalog format")
    return data["issues"]


@st.cache_data(ttl=300)
def detail(identifier):
    response = requests.get(BASE, params={"symbol": identifier}, timeout=15)
    response.raise_for_status()
    data = response.json()
    if not isinstance(data, dict):
        raise ValueError("Unexpected IPO response format")
    return data


with st.form("lookup"):
    company = st.text_input("IPO company name", placeholder="e.g. Atomberg Technologies", max_chars=120)
    submitted = st.form_submit_button("Analyse IPO", use_container_width=True)

if submitted:
    name = company.strip()
    if not name:
        st.warning("Enter an IPO company name.")
    else:
        try:
            with st.spinner("Looking up published IPO subscription records..."):
                issues = catalog()
                lookup = key(name)
                ranked = []
                for entry in issues:
                    candidate = key(entry.get("name", ""))
                    score = SequenceMatcher(None, lookup, candidate).ratio() if lookup and candidate else 0
                    if lookup == candidate or (len(lookup) >= 5 and score >= 0.83):
                        ranked.append((score, entry))
                ranked.sort(key=lambda x: x[0], reverse=True)
                if not ranked:
                    st.warning("No matching IPO found in this source. Try the full registered company name.")
                else:
                    score, record = ranked[0]
                    identifier = record.get("symbol") or record.get("slug") or record.get("bse")
                    ipo = detail(identifier) if identifier else {}
                    st.subheader(str(ipo.get("name") or record.get("name") or name))
                    if score < 0.999:
                        st.warning("Approximate company-name match. Verify the company before using this record.")
                    st.write("**Status:**", ipo.get("status") or record.get("status") or "Not stated")
                    st.write("**Board:**", ipo.get("board") or record.get("board") or "Not stated")
                    st.write("**Data timestamp:**", ipo.get("as_of") or record.get("as_of") or "Not stated")
                    basis = ipo.get("basis") or record.get("basis")
                    st.write("**Subscription data basis:**", basis or "Unknown")
                    total = ipo.get("total_times")
                    if basis == "exact" and isinstance(total, (float, int)):
                        st.metric("Reported overall subscription", f"{total:.2f}x")
                    elif basis == "lower_bound" and isinstance(ipo.get("lower_bound_times"), (float, int)):
                        st.metric("Subscription lower bound (not exact)", f"At least {ipo['lower_bound_times']:.2f}x")
                    else:
                        st.info("A reliable overall subscription multiple is not provided.")
                    cats = ipo.get("categories") or {}
                    labels = {"QIB": "Institutional (QIB)", "NII": "Non-institutional (NII / HNI)", "RII": "Retail (RII)"}
                    for code, label in labels.items():
                        category = cats.get(code) or {}
                        times = category.get("times") if isinstance(category, dict) else None
                        st.write(f"**{label}:** {times:.2f}x" if isinstance(times, (float, int)) else f"**{label}:** Not available")
                    st.caption("Source: ipos.markets public subscription API, which describes its inputs as exchange-derived. This is a third-party source, not an official NSE/BSE API. Independently verify important figures.")
                    st.caption("Demand score, valuation analysis and listing prediction have not been implemented or validated.")
        except (requests.RequestException, ValueError) as exc:
            st.error(f"The data provider could not be reached or returned unsupported data ({type(exc).__name__}). Please retry later.")
        st.link_button("Check official NSE IPO records", "https://www.nseindia.in/market-data/all-upcoming-issues-ipo")

st.divider()
st.caption("Initial research prototype only. No GMP, listing-return forecast or investment recommendation. Third-party API availability and commercial-reuse rights require verification before broader publication.")
