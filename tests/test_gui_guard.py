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
