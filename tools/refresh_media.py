"""Check editorial media and recover public source URLs. Standard library only.

No scraper services, authentication to social networks, or media copies. Secrets
are used exclusively for the configured Supabase API; logs contain counts only.
"""
import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from html.parser import HTMLParser
import json
import os
import re
import urllib.error
import urllib.parse
import urllib.request

DEFAULT_BASE = 'https://pucyscvnmnamsywmycoq.supabase.co'
CDNS = ('cdninstagram.com', 'fbcdn.net', 'telesco.pe', 'telegram-cdn.org')
SOURCE_HOSTS = {'t.me', 'www.instagram.com', 'instagram.com'}
TIMEOUT = 12
PAGE_LIMIT = 2 * 1024 * 1024


def allowed(url, kind='media'):
    try:
        p = urllib.parse.urlsplit(url)
        if p.scheme != 'https' or p.username or p.password or p.port not in (None, 443):
            return False
        host = (p.hostname or '').lower()
        if kind == 'source':
            return host in SOURCE_HOSTS
        return any(host == d or host.endswith('.' + d) for d in CDNS)
    except (TypeError, ValueError):
        return False


class SafeRedirect(urllib.request.HTTPRedirectHandler):
    def __init__(self, kind):
        self.kind = kind

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        if not allowed(newurl, self.kind):
            raise ValueError('Unapproved redirect')
        return super().redirect_request(req, fp, code, msg, headers, newurl)


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args):
        raise ValueError('API redirects are not permitted')


def request(url, kind, method='GET', headers=None):
    if not allowed(url, kind):
        raise ValueError('Unsupported URL')
    req = urllib.request.Request(url, method=method, headers={
        'User-Agent': 'TagTalk-MediaCheck/1.0', **(headers or {})})
    return urllib.request.build_opener(SafeRedirect(kind)).open(req, timeout=TIMEOUT)


def status_name(code):
    if code in (404, 410):
        return 'expired'
    if code in (401, 403):
        return 'blocked'
    if code == 429:
        return 'rate_limited'
    return 'unknown'


def probe(url):
    if not allowed(url):
        return 'unsupported'
    try:
        try:
            response = request(url, 'media', 'HEAD')
        except urllib.error.HTTPError as error:
            if error.code != 405:
                raise
            error.close()
            response = request(url, 'media', headers={'Range': 'bytes=0-0'})
        with response:
            mime = response.headers.get('Content-Type', '').split(';')[0].lower()
            if response.status not in (200, 206):
                return status_name(response.status)
            # HTML challenge/login pages must never count as a working image.
            return 'healthy' if mime.startswith(('image/', 'video/')) else 'unknown'
    except urllib.error.HTTPError as error:
        return status_name(error.code)
    except (OSError, ValueError):
        return 'unknown'


def source_identity(url):
    if not allowed(url, 'source'):
        return None
    u = urllib.parse.urlsplit(url)
    parts = u.path.strip('/').split('/')
    if u.hostname == 't.me':
        if parts and parts[0] == 's':
            parts = parts[1:]
        if len(parts) in (1, 2) and re.fullmatch(r'[A-Za-z0-9_]+', parts[0]):
            if len(parts) == 1 or parts[1].isdigit():
                return ('telegram', parts[0].lower(), *parts[1:])
    else:
        if len(parts) == 2 and parts[0] in ('p', 'reel', 'tv') and re.fullmatch(r'[\w-]+', parts[1], re.ASCII):
            return ('instagram', parts[1])  # shortcodes ARE case-sensitive
        if len(parts) == 1 and re.fullmatch(r'[\w.]+', parts[0], re.ASCII) and parts[0] not in ('accounts', 'explore'):
            return ('instagram-profile', parts[0].lower())
    return None


class SourceParser(HTMLParser):
    def __init__(self, identity):
        super().__init__(convert_charrefs=True)
        self.identity = identity
        self.meta = {}
        self.canonical = None
        self.div_depth = 0
        self.target_depth = None
        self.found = False
        self.images = []
        self.videos = []

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == 'meta':
            self.meta[a.get('property') or a.get('name')] = a.get('content', '')
        if tag == 'link' and a.get('rel') == 'canonical':
            self.canonical = a.get('href')
        if self.identity[0] == 'telegram' and len(self.identity) == 2 and tag == 'a' and 'tgme_action_button' in a.get('class', ''):
            action = urllib.parse.urlsplit(a.get('href', ''))
            domain = urllib.parse.parse_qs(action.query).get('domain', [''])[0]
            if action.scheme == 'tg' and action.netloc == 'resolve' and domain.lower() == self.identity[1]:
                self.found = True
        if tag == 'div':
            self.div_depth += 1
            post = a.get('data-post', '').lower()
            if self.identity[0] == 'telegram' and len(self.identity) == 3 and post == '/'.join(self.identity[1:]):
                self.target_depth = self.div_depth
                self.found = True
        if self.target_depth is None:
            return
        if any(c in a.get('class', '') for c in ('tgme_widget_message_photo_wrap', 'tgme_widget_message_video_thumb')):
            match = re.search(r"background-image:\s*url\(['\"]?(https://[^)'\"]+)", a.get('style', ''))
            if match:
                self.images.append(match[1])
        if tag in ('video', 'source') and a.get('src'):
            self.videos.append(a['src'])

    def handle_endtag(self, tag):
        if tag == 'div':
            if self.div_depth == self.target_depth:
                self.target_depth = None
            self.div_depth -= 1

    def media(self):
        if self.identity[0] == 'telegram' and len(self.identity) == 3:
            found = self.found
            images, videos = self.images, self.videos
        elif self.identity[0] == 'telegram':
            found = self.found
            images, videos = [self.meta.get('og:image', '')] if found else [], []
        else:
            # Reject generic Instagram login metadata and mismatched posts.
            found = source_identity(self.meta.get('og:url') or self.canonical) == self.identity
            images = [self.meta.get('og:image', '')] if found else []
            videos = [self.meta.get('og:video', '')] if found else []
        clean = lambda xs: list(dict.fromkeys(x for x in xs if allowed(x)))
        return clean(images), clean(videos), found


def recover(source):
    identity = source_identity(source)
    if not identity:
        return [], [], 'unsupported'
    if identity[0] == 'telegram' and len(identity) == 3:
        source = 'https://t.me/s/' + '/'.join(identity[1:])
    try:
        with request(source, 'source') as response:
            body = response.read(PAGE_LIMIT + 1)
            if len(body) > PAGE_LIMIT:
                return [], [], 'too_large'
        parser = SourceParser(identity)
        parser.feed(body.decode('utf-8', errors='replace'))
        images, videos, found = parser.media()
        return images, videos, 'matched' if found else 'unavailable'
    except urllib.error.HTTPError as error:
        return [], [], status_name(error.code)
    except (OSError, ValueError):
        return [], [], 'unknown'


class CatalogAPI:
    def __init__(self, base, key):
        base = base.rstrip('/')
        if not re.fullmatch(r'https://[a-z0-9]+\.supabase\.co', base):
            raise ValueError('Expected a hosted Supabase URL')
        self.base, self.key = base, key

    def call(self, path, body=None):
        headers = {'apikey': self.key, 'Content-Type': 'application/json'}
        if not self.key.startswith('sb_'):
            headers['Authorization'] = 'Bearer ' + self.key
        req = urllib.request.Request(self.base + '/rest/v1/' + path,
            data=None if body is None else json.dumps(body).encode(), headers=headers)
        with urllib.request.build_opener(NoRedirect()).open(req, timeout=30) as response:
            return json.load(response)

    def rows(self, table, columns):
        result = []
        for offset in range(0, 100000, 200):
            params = urllib.parse.urlencode(dict(select=columns, published='eq.true', order='id', limit=200, offset=offset))
            chunk = self.call(table + '?' + params)
            result.extend(chunk)
            if len(chunk) < 200:
                return result
        raise ValueError('Catalog pagination limit exceeded')


def build_updates(creators, cases, workers=4):
    urls = {c['avatar_url'] for c in creators if c['avatar_url']}
    urls.update(u for c in cases for k in ('image_urls', 'video_urls') for u in c[k])
    with ThreadPoolExecutor(max_workers=workers) as pool:
        health = dict(zip(sorted(urls), pool.map(probe, sorted(urls))))
    totals = Counter(health.values())
    refreshed = 0
    source_states = Counter()
    blocked_sources = set()

    def fetch(source):
        host = urllib.parse.urlsplit(source).hostname
        # Stop on explicit denial/rate limiting; do not retry through other routes.
        if host in blocked_sources:
            return [], [], 'deferred'
        images, videos, state = recover(source)
        source_states[state] += 1
        if state in ('blocked', 'rate_limited') or (host in ('instagram.com', 'www.instagram.com') and state == 'unavailable'):
            blocked_sources.update(('instagram.com', 'www.instagram.com') if 'instagram.com' in host else (host,))
        for u in images + videos:
            if u not in health:
                health[u] = probe(u)
        return [u for u in images if health[u] == 'healthy'], [u for u in videos if health[u] == 'healthy'], state

    def counts(values):
        return dict(Counter(health[u] for u in values)) if values else {'missing': 1}

    creator_updates, case_updates = [], []
    for c in creators:
        old = c['avatar_url']
        new, state = old, 'not_needed' if old else 'not_available'
        # Do not scrape hundreds of incomplete profiles to invent missing avatars.
        if old and health[old] != 'healthy':
            images, _, state = fetch(c['profile_url'])
            if images:
                new = images[0]
        refreshed += int(old != new)
        creator_updates.append(dict(id=c['id'], profile_url=c['profile_url'], old_avatar=old,
            avatar_url=new, health={'avatar': counts([new] if new else []), 'source': state}))
    for c in cases:
        old_images, old_videos = c['image_urls'], c['video_urls']
        images, videos, state = old_images, old_videos, 'not_needed'
        if not old_images or any(health[u] != 'healthy' for u in old_images + old_videos):
            new_images, new_videos, state = fetch(c['source_url'])
            # Preserve working gallery items, including media from additional sources.
            # Replace failed links only if a verified alternative was discovered.
            def merge(old, new):
                if not new:
                    return old
                return list(dict.fromkeys([u for u in old if health[u] == 'healthy'] + new))
            images, videos = merge(old_images, new_images), merge(old_videos, new_videos)
        refreshed += int(images != old_images or videos != old_videos)
        case_updates.append(dict(id=c['id'], source_url=c['source_url'],
            old_images=old_images, old_videos=old_videos, image_urls=images, video_urls=videos,
            health={'images': counts(images), 'videos': counts(videos), 'source': state}))
    report = dict(creators=len(creators), cases=len(cases), checked_urls=len(urls),
        initial_statuses=dict(totals), refreshed_records=refreshed, source_checks=dict(source_states),
        final_statuses=dict(Counter(health[u] for u in
            {x['avatar_url'] for x in creator_updates if x['avatar_url']} |
            {u for x in case_updates for k in ('image_urls', 'video_urls') for u in x[k]})))
    return {'p_creators': creator_updates, 'p_integrations': case_updates}, report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--apply', action='store_true')
    parser.add_argument('--output', help='Optional private JSON payload path (never commit)')
    args = parser.parse_args()
    key = os.environ.get('SUPABASE_SERVICE_ROLE_KEY' if args.apply else 'SUPABASE_PUBLISHABLE_KEY')
    if not key:
        raise SystemExit('Required Supabase key is missing')
    api = CatalogAPI(os.environ.get('SUPABASE_URL', DEFAULT_BASE), key)
    try:
        creators = api.rows('catalog_creators', 'id,profile_url,avatar_url')
        cases = api.rows('catalog_integrations', 'id,source_url,image_urls,video_urls')
        payload, report = build_updates(creators, cases)
        if args.apply:
            report['applied'] = api.call('rpc/refresh_catalog_media', payload)
        if args.output:
            with open(args.output, 'w', encoding='utf-8') as f:
                json.dump(payload, f, ensure_ascii=False)
        print(json.dumps(report, ensure_ascii=False, indent=2))
        if args.apply and report['applied']['conflicts']:
            raise SystemExit('Concurrent edits skipped; retry on the next run')
    except urllib.error.HTTPError as error:
        raise SystemExit('Supabase API returned HTTP ' + str(error.code)) from None
    except (OSError, ValueError) as error:
        raise SystemExit('Media check could not complete: ' + type(error).__name__) from None


if __name__ == '__main__':
    main()
