"""Read-only external checks on trusted pushes and scheduled runs."""
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from html import unescape
import ipaddress
import re
import socket
import subprocess
import time
from urllib.error import HTTPError
from urllib.parse import quote, urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener


def public_url(url):
    parts = urlsplit(url)
    if (parts.scheme not in ('http', 'https') or not parts.hostname or
            parts.username is not None or parts.port not in (None, 80, 443)):
        raise ValueError('not a public web URL')
    for _, _, _, _, addr in socket.getaddrinfo(parts.hostname, parts.port or 443):
        ip = ipaddress.ip_address(addr[0])
        if not ip.is_global or ip.is_multicast:
            raise ValueError('non-public destination')
    return parts._replace(netloc=parts.netloc.encode('idna').decode(),
                          path=quote(parts.path, safe="/%~;@:=$&!*(),'+-"),
                          query=quote(parts.query, safe="/%~;?@:=$&!*(),'+[]-")).geturl()


class PublicRedirects(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return super().redirect_request(req, fp, code, msg, headers, public_url(newurl))


def status(url):
    try:
        req = Request(public_url(url), headers={'User-Agent': 'Hiroki-Ishizaka-site-link-check/1.0'})
        with build_opener(PublicRedirects()).open(req, timeout=12) as response:
            return response.status
    except HTTPError as exc:
        exc.close()
        return exc.code
    except (OSError, ValueError) as exc:
        return type(exc).__name__


def probe(url):
    first = status(url)
    if first in (404, 410):
        time.sleep(1)
        second = status(url)
        return second, second in (404, 410)
    return first, False


def changed_urls(links, before):
    if not before or not re.fullmatch('[0-9a-f]{40}', before) or before == '0' * 40:
        return links
    # Fall back to a full check if a previous commit is no longer available.
    diff = subprocess.run(['git', 'diff', '--no-ext-diff', '-U0', before, 'HEAD', '--',
                           '*.html', '*.css', '*-details.txt', '.github/scripts/check_external.py'],
                          stdout=subprocess.PIPE, encoding='utf-8', errors='replace')
    if diff.returncode or '+++ b/.github/scripts/check_external.py' in diff.stdout:
        return links
    added = unescape('\n'.join(line for line in diff.stdout.splitlines() if line.startswith('+')))
    return {url: refs for url, refs in links.items() if urlsplit(url).netloc in added
            and url.split('://', 1)[-1] in added}


def check(links, errors, warnings, before=None):
    links = changed_urls(links, before)
    groups = defaultdict(list)
    for url in links:
        groups[urlsplit(url).hostname].append(url)

    def per_host(urls):
        results = []
        for i, url in enumerate(urls):
            if i:
                time.sleep(0.5)
            results.append((url, *probe(url)))
        return results

    uncertain = []
    failed = 0
    with ThreadPoolExecutor(max_workers=8) as pool:
        for results in pool.map(per_host, sorted(groups.values(), key=len, reverse=True)):
            for url, code, broken in results:
                message = f'{links[url][0]}: {url} ({code})'
                if broken:
                    failed += 1
                    errors.append(message + ' on two attempts')
                elif code not in (200, 204, 206):
                    uncertain.append(message)
    if uncertain:
        warnings.append(f'{len(uncertain)} external responses inconclusive. See the log for sources.')
        for message in uncertain:
            print('Unconfirmed:', ascii(message))
    print(f'External checks: {len(links)} URLs, {failed} broken, {len(uncertain)} inconclusive')
