"""Property 4: the host filter equals the label-based reference model.

Bug 1.7 (GHSA-qg3f): ``WEB_FETCH_FILTER_LIST`` is matched against the whole
``netloc`` with ``str.endswith``. It ignores label boundaries (``notexample.com``
matches ``example.com``), is fooled by credentials and ports in the URL, and
has no support for blocking entries prefixed with ``!``.

Reference model (written here): split the host into labels. An entry covers a
host when the entry labels are a suffix of the host labels, so ``example.com``
covers ``example.com`` and ``a.example.com`` but never ``example.com.mal.net``
nor ``notexample.com``. Entries prefixed with ``!`` block. A host is allowed
when no blocking entry covers it and (there is no allow entry, or some allow
entry covers it). Path, query, port and credentials never change the result.

Adapter: uses ``open_webui.utils.rocket_safe_fetch.host_allowed`` when it
exists (task 9). Until then it wraps the current ``get_filtered_results``,
called with the full URL, as the search engines do.

EXPECTED TO FAIL on the current code (xfail strict). Task 9 removes the marker.

**Validates: Requirements 2.7**
"""
import pytest
from hypothesis import given, settings, strategies as st


# ---------------------------------------------------------------------------
# Adapter
# ---------------------------------------------------------------------------


def host_allowed(url, filter_list):
    try:
        from open_webui.utils import rocket_safe_fetch
    except ImportError:
        rocket_safe_fetch = None
    if rocket_safe_fetch is not None:
        return rocket_safe_fetch.host_allowed(url, filter_list)

    from open_webui.retrieval.web.main import get_filtered_results

    return bool(get_filtered_results([{"url": url}], filter_list))


# ---------------------------------------------------------------------------
# Reference model
# ---------------------------------------------------------------------------


def _covers(entry, host):
    e, h = entry.lower().split("."), host.lower().split(".")
    return len(h) >= len(e) and h[len(h) - len(e):] == e


def model_allowed(host, filter_list):
    allow = [x for x in filter_list if not x.startswith("!")]
    block = [x[1:] for x in filter_list if x.startswith("!")]
    if any(_covers(b, host) for b in block):
        return False
    return not allow or any(_covers(a, host) for a in allow)


# ---------------------------------------------------------------------------
# Strategies: a small label pool makes suffix, prefix and near-miss collisions
# frequent.
# ---------------------------------------------------------------------------

LABELS = ["example", "notexample", "exampleb", "com", "org", "net", "mal", "a", "b", "test"]
label = st.sampled_from(LABELS)
domain = st.lists(label, min_size=1, max_size=4).map(".".join)
entry = st.tuples(st.booleans(), domain).map(lambda t: ("!" if t[0] else "") + t[1])
filter_lists = st.lists(entry, min_size=1, max_size=4)

# Parts of the URL that must not matter.
userinfo = st.sampled_from(["", "user@", "user:pw@", "example.com@", "example.com:80@"])
port = st.sampled_from(["", ":80", ":8080"])
path = st.sampled_from(["", "/", "/a/b", "/example.com", "/x?next=example.com", "/?q=a.example.com#f"])


@pytest.mark.xfail(strict=True, reason="bug 1.7 (GHSA-qg3f): fixed by task 9")
@settings(max_examples=200, deadline=None)
@given(host=domain, flt=filter_lists, user=userinfo, prt=port, p=path)
def test_host_filter_matches_label_model(webui_app, host, flt, user, prt, p):
    url = f"https://{user}{host}{prt}{p}"
    assert host_allowed(url, flt) == model_allowed(host, flt), (url, flt)
