"""
Bon Plan API (central "Bons Plans & ZenCard" content of the OSEOR group), read on the server.

One setting: BONPLAN_URL, the connection link generated in the Bon Plan admin
(Sites -> the site -> Connexion du site), e.g. https://api.example/v1/sites/jcem?key=pk_...
(BONPLAN_API_URL + BONPLAN_KEY + BONPLAN_SITE are still accepted.) When it is unset, or the API
cannot be reached, get_bon_plan() returns None and the page shows its local posters. The page
layout (texts, blocks, columns) is set per site in the admin and comes with the content.
Answers are cached 60 seconds.
"""
import json
import logging
import os
import re
import urllib.parse
import urllib.request

from django.core.cache import cache

logger = logging.getLogger(__name__)

CACHE_SECONDS = 60

# Layout used when the API is off: everything shown, the site's own texts.
DEFAULT_PAGE = {
    'showCounter': True,
    'showZencardButton': True,
    'showCards': True,
    'columns': 4,
    'texts': {
        'heroEyebrow': None,
        'heroTitle': None,
        'heroText': None,
        'buttonLabel': None,
        'sectionEyebrow': None,
        'sectionTitle': None,
    },
}


def _connection():
    link = os.getenv('BONPLAN_URL', '')
    if link:
        u = urllib.parse.urlparse(link)
        m = re.match(r'^(.*)/v1/sites/([^/]+)/?$', u.path)
        if u.scheme in ('http', 'https') and m:
            key = urllib.parse.parse_qs(u.query).get('key', [''])[0]
            return f'{u.scheme}://{u.netloc}{m.group(1)}', urllib.parse.unquote(m.group(2)), key
    return (
        os.getenv('BONPLAN_API_URL', '').rstrip('/'),
        os.getenv('BONPLAN_SITE', 'jcem'),
        os.getenv('BONPLAN_KEY', ''),
    )


def get_bon_plan(locale='fr'):
    base, site, key = _connection()
    if not base or not key:
        return None
    cache_key = f'bonplan:{site}:{locale}'
    cached = cache.get(cache_key)
    if cached is not None:
        return cached
    try:
        items, cursor, page = [], None, DEFAULT_PAGE
        while True:
            query = {'locale': locale, 'limit': '50'}
            if cursor:
                query['cursor'] = cursor
            req = urllib.request.Request(
                f'{base}/v1/sites/{site}/promotions?{urllib.parse.urlencode(query)}',
                headers={'X-BonPlan-Key': key, 'Accept': 'application/json'},
            )
            with urllib.request.urlopen(req, timeout=5) as res:
                data = json.load(res)
            items.extend(data['items'])
            page = data.get('page') or page
            cursor = data.get('nextCursor')
            if not cursor:
                break
    except Exception as exc:  # network, HTTP or JSON error: keep the local content
        logger.warning('Bon Plan API unavailable, showing local content: %s', exc)
        return None
    content = {
        'page': page,
        'posters': [
            {'title': p['title'], 'image': p['image']['url'], 'badge': p.get('badge') or 'ZenCard'}
            for p in items
            if p.get('kind') == 'poster' and p.get('image')
        ],
        'cards': [
            {
                'title': p['title'],
                'text': p.get('excerpt') or '',
                'badge': p.get('badge') or 'Bon Plan',
                'url': p.get('ctaUrl') or '',
            }
            for p in items
            if p.get('kind') == 'card'
        ],
    }
    cache.set(cache_key, content, CACHE_SECONDS)
    return content
