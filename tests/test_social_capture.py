"""Phase 5 (partial): free social-capture parsers — no network."""

from src.analyzer.social_capture import (
    extract_tg_username, parse_tg_members, extract_domain, parse_whois_creation,
)


def test_extract_tg_username():
    assert extract_tg_username("https://t.me/CupsemSOL") == "CupsemSOL"
    assert extract_tg_username("https://telegram.me/s/some_chan") == "some_chan"
    assert extract_tg_username("@my_channel") == "my_channel"
    assert extract_tg_username("my_channel") == "my_channel"
    assert extract_tg_username("https://x.com/foo") is None
    assert extract_tg_username(None) is None


def test_parse_tg_members():
    # t.me preview uses non-breaking / narrow spaces as thousands separators
    assert parse_tg_members('<div class="tgme_page_extra">12 345 subscribers</div>') == 12345
    assert parse_tg_members("1,234 members, 56 online") == 1234
    assert parse_tg_members("890 subscribers") == 890
    assert parse_tg_members("no count here") is None


def test_extract_domain():
    assert extract_domain("https://www.example.com/path") == "example.com"
    assert extract_domain("http://Foo.IO") == "foo.io"
    assert extract_domain("example.xyz") == "example.xyz"
    assert extract_domain(None) is None


def test_parse_whois_creation():
    import time
    text = "Domain Name: EXAMPLE.COM\nCreation Date: 2020-01-15T00:00:00Z\n"
    age = parse_whois_creation(text)
    assert age is not None
    expected = int((time.time() - time.mktime(time.strptime("2020-01-15", "%Y-%m-%d"))) / 86400)
    assert abs(age - expected) <= 1
    assert parse_whois_creation("Registered on: 15.01.2020") is not None
    assert parse_whois_creation("no date") is None


# ── self-hosted vs platform link (NEGATIVE_RESULTS #29) ──────────────────────

def test_platform_links_are_not_self_hosted():
    """A 'website' pointing at a social platform is a link, not a site the team built.
    WHOIS on it returns the PLATFORM's age — x.com reads 33 years — which is why
    website_domain_age_days was useless as a costly signal."""
    from src.analyzer.social_capture import is_self_hosted
    for host in ("x.com", "twitter.com", "t.me", "tiktok.com", "instagram.com",
                 "youtube.com", "linktr.ee", "github.com", "pump.fun"):
        assert is_self_hosted(host) is False, host


def test_subdomains_of_platforms_are_also_excluded():
    from src.analyzer.social_capture import is_self_hosted
    assert is_self_hosted("myproject.notion.site") is False
    assert is_self_hosted("gist.github.com") is False


def test_a_teams_own_domain_is_self_hosted():
    from src.analyzer.social_capture import is_self_hosted
    assert is_self_hosted("eloncoin.fun") is True
    assert is_self_hosted("solanacoinpump.top") is True


def test_missing_domain_is_not_self_hosted():
    from src.analyzer.social_capture import is_self_hosted
    assert is_self_hosted(None) is False
    assert is_self_hosted("") is False
