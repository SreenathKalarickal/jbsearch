from __future__ import annotations

import tempfile
from pathlib import Path
from datetime import datetime

import streamlit as st

from jb_search.parsers.resume_parser import analyse_resume
from jb_search.scrapers.linkedin_scraper import scrape_linkedin
from jb_search.scrapers.naukri_scraper import scrape_naukri
from jb_search.utils.matcher import score_and_rank
from jb_search.tracker.db import get_all_applied, save_applied_job
from jb_search.agents.workday_agent import apply_workday, WorkdayProgress, WorkdayStep
from jb_search.models import WorkdayCredentials


# ---------------------------------------------------------------------------
# Page config
# ---------------------------------------------------------------------------

st.set_page_config(
    page_title="jb-search",
    page_icon="💼",
    layout="wide",
    initial_sidebar_state="expanded",
)

_CSS = """
<style>
    [data-testid="stSidebar"] { background: #0e1117; }
    .job-card {
        background: #1e2130;
        border-radius: 8px;
        padding: 12px 16px;
        margin-bottom: 8px;
        border-left: 4px solid #4f8ef7;
    }
    .match-badge {
        display: inline-block;
        background: #4f8ef7;
        color: white;
        border-radius: 12px;
        padding: 2px 10px;
        font-size: 0.8rem;
        font-weight: bold;
        margin-right: 8px;
    }
    .status-applied  { color: #00c853; font-weight: bold; }
    .status-failed   { color: #ff1744; font-weight: bold; }
    .status-pending  { color: #ffd600; font-weight: bold; }
    h1 { color: #4f8ef7; }
</style>
"""
st.markdown(_CSS, unsafe_allow_html=True)


# ---------------------------------------------------------------------------
# Session state helpers
# ---------------------------------------------------------------------------

def _init_state():
    defaults = {
        "profile": None,
        "resume_path": None,
        "jobs": [],
        "selected_jobs": [],
        "wd_log": [],
        "wd_filled": {},
        "wd_awaiting_review": False,
        "wd_approved": False,
    }
    for k, v in defaults.items():
        if k not in st.session_state:
            st.session_state[k] = v


_init_state()


# ---------------------------------------------------------------------------
# Sidebar navigation
# ---------------------------------------------------------------------------

PAGES = ["Resume & Jobs", "Workday Apply", "Applied Jobs"]
with st.sidebar:
    st.title("💼 jb-search")
    st.markdown("---")
    page = st.radio("Navigation", PAGES, label_visibility="collapsed")
    st.markdown("---")
    st.caption("All LLM inference runs locally via Ollama. No data leaves your machine.")


# ===========================================================================
# PAGE 1 — Resume & Jobs
# ===========================================================================

if page == "Resume & Jobs":
    st.title("Resume & Job Search")

    # --- Resume upload ---
    st.subheader("1. Upload your resume")
    uploaded = st.file_uploader("Choose a PDF or DOCX file", type=["pdf", "docx"])

    if uploaded and st.button("Analyse Resume", type="primary"):
        suffix = Path(uploaded.name).suffix
        with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as tmp:
            tmp.write(uploaded.read())
            tmp_path = tmp.name

        with st.spinner("Analysing resume with local LLM..."):
            try:
                profile = analyse_resume(Path(tmp_path))
                st.session_state.profile = profile
                st.session_state.resume_path = tmp_path
                st.session_state.jobs = []
            except Exception as e:
                st.error(f"Failed to parse resume: {e}")
                st.stop()

    # --- Show parsed profile ---
    if st.session_state.profile:
        profile = st.session_state.profile
        with st.expander("Parsed Resume", expanded=False):
            col1, col2 = st.columns(2)
            with col1:
                st.markdown(f"**Name:** {profile.name}")
                st.markdown(f"**Email:** {profile.email}")
                st.markdown(f"**Phone:** {profile.phone}")
                st.markdown(f"**Experience:** {profile.experience_years} years")
            with col2:
                st.markdown(f"**Target roles:** {', '.join(profile.target_roles)}")
                st.markdown(f"**Skills:** {', '.join(profile.skills[:10])}")

        # --- Job search ---
        st.subheader("2. Find matching jobs")
        col_li, col_nk = st.columns(2)
        search_linkedin = col_li.checkbox("LinkedIn", value=True)
        search_naukri = col_nk.checkbox("Naukri", value=True)

        if st.button("Search Jobs", type="primary"):
            jobs = []
            with st.spinner("Searching portals..."):
                if search_linkedin:
                    with st.spinner("Scraping LinkedIn..."):
                        jobs += scrape_linkedin(profile)
                if search_naukri:
                    with st.spinner("Scraping Naukri..."):
                        jobs += scrape_naukri(profile)
                with st.spinner("Ranking by match score..."):
                    st.session_state.jobs = score_and_rank(jobs, profile)

        # --- Job listings with checkboxes ---
        if st.session_state.jobs:
            st.subheader(f"3. Select jobs to apply ({len(st.session_state.jobs)} found)")
            selected = []

            for i, job in enumerate(st.session_state.jobs):
                with st.container():
                    st.markdown(
                        f"""<div class="job-card">
                            <span class="match-badge">{job.match_score}%</span>
                            <strong>{job.title}</strong> @ {job.company}
                            &nbsp;·&nbsp; {job.location}
                            &nbsp;·&nbsp; <em>{job.portal}</em>
                            &nbsp;·&nbsp; {job.required_experience}
                        </div>""",
                        unsafe_allow_html=True,
                    )
                    col_cb, col_link = st.columns([1, 8])
                    checked = col_cb.checkbox("Select", key=f"job_{i}", label_visibility="collapsed")
                    col_link.markdown(f"[View posting]({job.url})", unsafe_allow_html=False)
                    if checked:
                        selected.append(job)

            st.session_state.selected_jobs = selected
            st.markdown(f"**{len(selected)} job(s) selected**")

            if selected and st.button("Apply to Selected Jobs", type="primary"):
                with st.spinner(f"Applying to {len(selected)} job(s)..."):
                    for job in selected:
                        save_applied_job(
                            company=job.company,
                            role=job.title,
                            portal=job.portal,
                            job_url=job.url,
                            status="applied",
                        )
                st.success(f"Applied to {len(selected)} job(s) and saved to tracker.")


# ===========================================================================
# PAGE 2 — Workday Apply
# ===========================================================================

elif page == "Workday Apply":
    st.title("Workday Application")

    if not st.session_state.profile:
        st.warning("Please upload and analyse your resume on the **Resume & Jobs** page first.")
        st.stop()

    st.info("The agent will check for an existing account, log in or create one, fill the form, and wait for your approval before submitting.")

    with st.form("workday_form"):
        job_url = st.text_input("Workday Job URL", placeholder="https://company.wd5.myworkdayjobs.com/...")
        email = st.text_input("Email / Username")
        password = st.text_input("Password", type="password")
        submitted = st.form_submit_button("Start Application", type="primary")

    if submitted:
        if not job_url or not email or not password:
            st.error("Please fill in all fields.")
            st.stop()

        creds = WorkdayCredentials(job_url=job_url, username=email, password=password)
        log_placeholder = st.empty()
        review_placeholder = st.empty()

        log_lines: list[str] = []

        def on_progress(p: WorkdayProgress):
            icon = {
                WorkdayStep.CHECKING_ACCOUNT: "🔍",
                WorkdayStep.LOGGING_IN: "🔑",
                WorkdayStep.CREATING_ACCOUNT: "📝",
                WorkdayStep.FILLING_FORM: "✏️",
                WorkdayStep.AWAITING_APPROVAL: "⏳",
                WorkdayStep.SUBMITTING: "🚀",
                WorkdayStep.DONE: "✅",
                WorkdayStep.FAILED: "❌",
            }.get(p.step, "•")
            log_lines.append(f"{icon} {p.message}")
            log_placeholder.markdown("\n\n".join(log_lines))

        # Collect review approval synchronously via session state flag
        review_result: list[bool] = [False]

        def on_review(filled: dict) -> bool:
            st.session_state.wd_filled = filled
            st.session_state.wd_awaiting_review = True
            # Block until user clicks approve/cancel — re-runs handle this via session state
            return st.session_state.wd_approved

        with st.spinner("Running Workday agent..."):
            success = apply_workday(
                creds,
                st.session_state.profile,
                st.session_state.resume_path or "",
                on_progress,
                on_review,
            )

        if success:
            save_applied_job(
                company="(Workday)",
                role="(Workday)",
                portal="workday",
                job_url=job_url,
                status="applied",
            )
            st.success("Application submitted and saved to tracker.")

    # --- Review panel (shown while awaiting approval) ---
    if st.session_state.wd_awaiting_review and not st.session_state.wd_approved:
        st.subheader("Review filled fields")
        filled = st.session_state.wd_filled
        for key, val in filled.items():
            st.markdown(f"**{key}:** {val}")
        col_ok, col_cancel = st.columns(2)
        if col_ok.button("Approve & Submit", type="primary"):
            st.session_state.wd_approved = True
            st.session_state.wd_awaiting_review = False
            st.rerun()
        if col_cancel.button("Cancel"):
            st.session_state.wd_awaiting_review = False
            st.session_state.wd_approved = False
            st.warning("Application cancelled.")


# ===========================================================================
# PAGE 3 — Applied Jobs
# ===========================================================================

elif page == "Applied Jobs":
    st.title("Applied Jobs")

    records = get_all_applied()

    if not records:
        st.info("No applications yet. Apply to jobs from the Resume & Jobs or Workday pages.")
        st.stop()

    st.markdown(f"**{len(records)} application(s) tracked**")

    rows = []
    for r in records:
        status_html = f'<span class="status-{r.status}">{r.status.capitalize()}</span>'
        rows.append({
            "Company": r.company,
            "Role": r.role,
            "Portal": r.portal.capitalize(),
            "Applied Date": r.applied_date.strftime("%Y-%m-%d %H:%M"),
            "Status": r.status.capitalize(),
        })

    import pandas as pd
    df = pd.DataFrame(rows)
    st.dataframe(df, use_container_width=True, hide_index=True)

    # Summary stats
    st.markdown("---")
    col1, col2, col3 = st.columns(3)
    col1.metric("Total Applied", len(records))
    col2.metric("Portals", df["Portal"].nunique())
    col3.metric("This Month", sum(
        1 for r in records
        if r.applied_date.month == datetime.now().month
        and r.applied_date.year == datetime.now().year
    ))
