"""Main Streamlit application entry point.

Launch with: streamlit run dashboard/app.py
"""

import streamlit as st


def main():
    st.set_page_config(
        page_title="Survival Analysis Dashboard — Sweden",
        page_icon="📊",
        layout="wide",
    )
    st.title("Survival Analysis Dashboard — Sweden")
    st.info("Dashboard under construction. Pages will be added incrementally.")


if __name__ == "__main__":
    main()
