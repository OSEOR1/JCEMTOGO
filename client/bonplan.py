"""
Bon Plan API (central "Bons Plans & ZenCard" content of the OSEOR group), read on the server.

Switched on by BONPLAN_API_URL and BONPLAN_KEY (a publishable key, pk_..., created in the Bon Plan
admin for this site). When they are unset, or the API cannot be reached, get_bon_plan() returns
None and the page shows its local posters. Answers are cached 60 seconds.
"""
import json
import logging
import os
import urllib.parse
import urllib.request

from django.core.cache import cache

logger = logging.getLogger(__name__)

CACHE_SECONDS = 60


def get_bon_plan(locale='fr'):
    base = os.getenv('BONPLAN_API_URL', '').rstrip('/')
    key = os.getenv('BONPLAN_KEY', '')
    site = os.getenv('BONPLAN_SITE', 'jcem')
    if not base or not key:
        return None
    cache_key = f'bonplan:{site}:{locale}'
    cached = cache.get(cache_key)
    if cached is not None:
        return cached
    try:
        items, cursor = [], None
        while True:
            query = {'locale': locale, 'limit': '50'}
            if cursor:
                query['cursor'] = cursor
            req = urllib.request.Request(
                f'{base}/v1/sites/{site}/promotions?{urllib.parse.urlencode(query)}',
                headers={'X-BonPlan-Key': key, 'Accept': 'application/json'},
            )
            with urllib.request.urlopen(req, timeout=5) as res:
                page = json.load(res)
            items.extend(page['items'])
            cursor = page.get('nextCursor')
            if not cursor:
                break
    except Exception as exc:  # network, HTTP or JSON error: keep the local content
        logger.warning('Bon Plan API unavailable, showing local content: %s', exc)
        return None
    content = {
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
