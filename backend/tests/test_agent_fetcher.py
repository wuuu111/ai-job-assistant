from app.services.agent_fetcher import company_from_url, extract_job_text


def test_extract_job_text_from_html() -> None:
    html = """
    <html><head><title>Backend Intern - Acme</title></head>
    <body><h1>Backend Intern</h1><script>ignore()</script>
    <p>Required Python and SQL. Build APIs and collaborate with product teams.</p>
    <p>Preferred Docker and Redis experience.</p></body></html>
    """
    result = extract_job_text(html)
    assert result["title"] == "Backend Intern"
    assert "Required Python" in result["raw_jd"]
    assert "ignore" not in result["raw_jd"]


def test_company_from_url() -> None:
    assert company_from_url("https://jobs.acme-example.com/role") == "Jobs"
