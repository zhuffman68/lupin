"""Explicit destinations for automated database traffic. No arbitrary web crawling."""
import re
from urllib.parse import urlsplit

# Each entry is a reviewed public data export or a Lupin-owned file. New
# providers require a separate terms check and tests before enabling them.
OSMS = 'osmsdataexplorer.com'
WIKI = 'classicmaple.wiki'
GITHUB = 'github.com'
RAW = 'raw.githubusercontent.com'
ASSETS = 'release-assets.githubusercontent.com'
OSMS_FILES = frozenset({
    '/data/api/v1/'+name+'.json' for name in (
        'meta','items','cash_shop','monsters','skills','maps','quests','npcs','recipes')
} | {'/data/current/'+name+'.json' for name in ('items','cash_shop','portals','map_manifest')})
WIKI_FILES = {'/data/items.json','/data/monsters.json','/data/shops.json','/data/npcs.json','/data/maps.json'}
ARCHIVES = {'/zhuffman68/lupin/releases/download/market-data/lupin-market-'+k+'v1.json.gz'
            for k in ('','previous-')}


class SourceDisabled(PermissionError):
    """A request was stopped locally, before any connection could be made."""


def provider(url, redirect_from=None):
    u=urlsplit(url)
    host=u.hostname
    if (u.scheme!='https' or not host or u.netloc!=host or u.fragment or
            any(c.isspace() or ord(c)<32 for c in url) or '\\' in url):
        raise SourceDisabled('Unsupported public data URL')
    if (host==ASSETS and redirect_from=='github' and
            re.fullmatch(r'/github-production-release-asset/[0-9]+/[a-zA-Z0-9-]+',u.path)):
        return 'github'
    if u.query:
        raise SourceDisabled('Unsupported data request')
    if host==OSMS and (u.path in OSMS_FILES or re.fullmatch(
            r'/data/(?:maps/[0-9a-f]{32}\.webp|current/images/maps/[0-9]{1,10}\.png)',u.path)):
        group='osms'
    elif host==WIKI and u.path in WIKI_FILES:
        group='classicmaple'
    elif host==GITHUB and u.path in ARCHIVES:
        group='github'
    elif host==RAW and (u.path=='/zhuffman68/lupin/main/price_lens/resources/classic-drop-pack-v1.json'
           or re.fullmatch(r'/zhuffman68/lupin/database-data/(?:manifest|files/[a-f0-9]{64})\.json',u.path)):
        group='github'
    else:
        raise SourceDisabled('This data source has not been approved for automatic requests.')
    if redirect_from and redirect_from!=group:
        raise SourceDisabled('Cross-provider redirect blocked')
    return group
