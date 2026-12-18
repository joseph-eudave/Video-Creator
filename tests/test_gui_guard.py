from gui import server

PORT, TOK = 8765, "t0ken"


def allowed(method, **h):
    return server.request_allowed(method, h, PORT, TOK)


GOOD_POST = {"Host": "127.0.0.1:8765", "Origin": "http://127.0.0.1:8765", "Content-Type": "application/json",
             "X-VC-Token": TOK, "Sec-Fetch-Site": "same-origin"}


def test_page_and_api_work_from_the_gui():
    assert allowed("GET", Host="127.0.0.1:8765")[0]
    assert allowed("GET", Host="localhost:8765")[0]
    assert allowed("POST", **GOOD_POST)[0]


def test_dns_rebinding_host_is_refused():
    assert allowed("GET", Host="evil.example:8765")[1] == 421


def test_post_from_another_site_is_refused():
    assert allowed("POST", **{**GOOD_POST, "Origin": "https://evil.example"})[1] == 403
    assert allowed("POST", **{**GOOD_POST, "Origin": "http://localhost:4007"})[1] == 403      # another local app
    assert allowed("POST", **{**GOOD_POST, "Sec-Fetch-Site": "cross-site"})[1] == 403


def test_post_needs_json_and_the_token():
    assert allowed("POST", **{**GOOD_POST, "Content-Type": "text/plain"})[1] == 415
    assert allowed("POST", **{**GOOD_POST, "X-VC-Token": "wrong"})[1] == 403
    no_token = {k: v for k, v in GOOD_POST.items() if k != "X-VC-Token"}
    assert allowed("POST", **no_token)[1] == 403


def test_ids_cannot_leave_topics():
    for bad in (("../x", "l1", "en"), ("C:/Windows", "l1", "en"), ("t", "..", "en"), ("t", "l1", "e/n")):
        try:
            server._ids(*bad)
        except ValueError:
            continue
        raise AssertionError(f"accepted {bad}")
    assert server._ids("fourier", "l01-what-is-a-sine", "es") == ("fourier", "l01-what-is-a-sine", "es")


# ----------------------------------------------------------------------------- Cloudflare Tunnel + Access
REMOTE = ("studio.sinwav.es",)
JWT = "eyJhbGciOi.signed.byaccess"
REMOTE_POST = {"Host": "studio.sinwav.es", "Origin": "https://studio.sinwav.es", "Content-Type": "application/json",
               "X-VC-Token": TOK, "Sec-Fetch-Site": "same-origin", "Cf-Access-Jwt-Assertion": JWT}


def remote(method, **h):
    return server.request_allowed(method, h, PORT, TOK, remote=REMOTE)


def test_the_tunnel_hostname_works_only_through_cloudflare_access():
    assert remote("GET", Host="studio.sinwav.es", **{"Cf-Access-Jwt-Assertion": JWT})[0]
    assert remote("POST", **REMOTE_POST)[0]
    assert remote("GET", Host="studio.sinwav.es")[1] == 403                     # no Access login: refused
    assert remote("POST", **{k: v for k, v in REMOTE_POST.items() if k != "Cf-Access-Jwt-Assertion"})[1] == 403


def test_the_tunnel_hostname_keeps_the_other_checks():
    assert remote("POST", **{**REMOTE_POST, "Origin": "http://127.0.0.1:8765"})[1] == 403   # page must be the tunnel's
    assert remote("POST", **{**REMOTE_POST, "X-VC-Token": "nope"})[1] == 403
    assert remote("GET", Host="other.sinwav.es", **{"Cf-Access-Jwt-Assertion": JWT})[1] == 421


def test_no_remote_hostname_unless_configured():
    h = {"Host": "studio.sinwav.es", "Cf-Access-Jwt-Assertion": JWT}
    assert server.request_allowed("GET", h, PORT, TOK, remote=())[1] == 421
    assert remote("GET", Host="127.0.0.1:8765")[0]                              # this PC still works as before
