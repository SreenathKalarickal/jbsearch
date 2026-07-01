from jb_search.models import ResumeProfile, JobListing, AppliedJob, WorkdayCredentials


def test_resume_profile_defaults():
    p = ResumeProfile(name="Jane Doe", email="jane@example.com", phone="9999999999")
    assert p.skills == []
    assert p.experience_years == 0.0


def test_job_listing_portal_literal():
    j = JobListing(title="SWE", company="Acme", location="Remote", url="https://x.com", portal="linkedin")
    assert j.portal == "linkedin"


def test_applied_job_default_status():
    a = AppliedJob(company="Acme", role="SWE", portal="naukri", job_url="https://x.com")
    assert a.status == "applied"


def test_workday_credentials_secret():
    creds = WorkdayCredentials(job_url="https://wd.com", username="u@x.com", password="secret123")
    assert creds.password.get_secret_value() == "secret123"
    assert "secret123" not in str(creds)  # SecretStr hides the value
