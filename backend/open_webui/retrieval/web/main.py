import validators

from typing import Optional
from urllib.parse import urlparse

from pydantic import BaseModel

from open_webui.utils.rocket_safe_fetch import host_allowed


def get_filtered_results(results, filter_list):
    if not filter_list:
        return results
    filtered_results = []
    for result in results:
        url = result.get("url") or result.get("link", "")
        if not validators.url(url):
            continue
        # Own_Fix GHSA-qg3f-8x3j-ggf2: comparação por rótulos inteiros do host.
        if host_allowed(url, filter_list):
            filtered_results.append(result)
    return filtered_results


class SearchResult(BaseModel):
    link: str
    title: Optional[str]
    snippet: Optional[str]
