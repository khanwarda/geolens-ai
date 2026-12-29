"""Optional Streamlit interface for bilingual questions."""

import streamlit as st
from streamlit.errors import StreamlitSecretNotFoundError

from .answers import answer
from .gemini_service import MAX_QUERY, AskError, parse_intent, settings


def ask_section():
    try:
        key, model = settings(st.secrets)
    except (StreamlitSecretNotFoundError, ValueError, OSError, TypeError):
        key, model = settings()

    title = "Ask GeoLens · English & Roman Urdu"
    if not key:
        title += " · Manual mode"
    with st.expander(title, expanded=bool(key), icon=":material/forum:"):
        st.caption("Include the city, month, year and measure. Questions use their own dates "
                   "and leave the dashboard filters unchanged.")
        st.markdown("• What was Karachi’s average temperature in June 2024?  \n"
                    "• June 2024 mein Lahore mein kitne din 40°C se zyada garmi thi?")
        if not key:
            st.info("Gemini is not configured. You can still use all manual filters below. "
                    "Neeche shehar aur tareekhein chun kar data dekhein.")
            st.text_input("Your question / Aap ka sawal", disabled=True, placeholder="Manual mode")
            return

        st.caption("Only your question is sent to Gemini. Leave out personal details and credentials.")
        with st.form("ask_geolens"):
            question = st.text_input("Your question / Aap ka sawal", max_chars=MAX_QUERY)
            submitted = st.form_submit_button("Ask GeoLens", type="primary")
        if submitted:
            st.session_state.pop("geo_answer", None)
            try:
                with st.spinner("Checking the question and temperature data…"):
                    intent = parse_intent(question, key, model)
                    st.session_state.geo_answer = answer(intent)
            except AskError as exc:
                st.warning(str(exc))
        result = st.session_state.get("geo_answer")
        if result:
            if result.source:
                st.text(result.text)
                origin = "Saved ERA5 · June 2024" if result.source == "saved" else "Open-Meteo archive API · ERA5"
                st.caption(f"{origin} · Asia/Karachi · Calculated in Python")
            else:
                st.info(result.text)
