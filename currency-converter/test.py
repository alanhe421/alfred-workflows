"""Exercise the packaged Script Filter commands without running Alfred or changing its clipboard."""
from concurrent.futures import ThreadPoolExecutor
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path
import datetime
import json
import os
import plistlib
import subprocess
import tempfile
import time
import zipfile

root = Path(__file__).resolve().parent
codes = 'AUD BRL CAD CHF CNY CZK DKK EUR GBP HKD HUF IDR ILS INR ISK JPY KRW MXN MYR NOK NZD PHP PLN RON SEK SGD THB TRY USD ZAR'.split()
quotes = dict.fromkeys(codes, 1)
quotes.update(CNY=7, USD=1.2, JPY=160, HKD=8, GBP=0.8)
today = datetime.date.today().isoformat()
rows = [dict(base='EUR', quote=code, date=today, rate=rate) for code, rate in quotes.items()]

with tempfile.TemporaryDirectory() as folder:
    work = Path(folder)
    with zipfile.ZipFile(root / 'Currency Converter.alfredworkflow') as archive:
        assert archive.testzip() is None
        assert sorted(archive.namelist()) == ['convert.rb', 'icon.png', 'info.plist', 'lookup.sh']
        archive.extractall(work)
    config = plistlib.loads((work / 'info.plist').read_bytes())
    assert config['bundleid'] == 'cn.alanhe.currencyconverter'
    entries = {o['config']['keyword']: o for o in config['objects'] if 'keyword' in o['config']}
    clip, = [o for o in config['objects'] if o['type'].endswith('clipboard')]
    assert clip['config']['autopaste'] is False and clip['config']['clipboardtext'] == '{query}'
    assert sorted(entries) == list('0123456789')
    for obj in entries.values():
        cfg = obj['config']
        assert cfg['scriptargtype'] == 1 and not cfg['withspace'] and not cfg['alfredfiltersresults']
        assert not any(cfg[key] for key in ('title', 'subtext', 'runningsubtext'))
        edge, = config['connections'][obj['uid']]
        assert edge['destinationuid'] == clip['uid'] and edge['modifiers'] == 0

    cache = work / 'cache'
    def run(query, targets=''):
        proc = subprocess.run(['/bin/bash', '-c', entries[query[0]]['config']['script'], '--', query[1:]],
                              cwd=work, env={**os.environ, 'alfred_workflow_cache': str(cache), 'targets': targets},
                              capture_output=True, text=True, check=True)
        return json.loads(proc.stdout)['items']

    for text in ['1000', '1000+20', '2026-12-28', '3 movies', '1,23USD', '1e3USD', '1.', '12. CNY',
                 '1000ABC', '1000US', '100USD to ZZ', '0USD to CNY;open', '10 USD to CHFX']:
        assert run(text) == [], text
    assert not cache.exists()
    cache.mkdir()
    rates = cache / 'ecb.json'
    rates.write_text(json.dumps(rows))
    for digit in entries:
        raw = digit + '01.25'
        item, = run(raw + 'eur to cny')
        assert Decimal(item['arg']) == Decimal(raw)*7
    for source in ('usd', 'CNY'):
        base = '1000' + source
        for suffix in (' to', ' to ', '   TO   ', 'to'):
            assert run(base + suffix) == run(base)
        assert run(base + ' to J') == run(base + ' to JPY')
        assert run(base + ' to ') == run(base)
    listing = run('1000CNY')
    assert [i['title'].split()[-1] for i in listing] == 'USD HKD JPY EUR GBP SGD'.split()
    assert [i['title'].split()[-1] for i in run('1000 usd', 'JPY,XXX,GBP,JPY HKD')] == ['JPY','GBP','HKD']
    for source, target, raw, decimals in [('CNY','JPY','1000',0), ('USD','CNY','1000',2),
                                         ('GBP','EUR','0.004',2), ('HKD','GBP','1,234.56',2),
                                         ('CHF','KRW','0.5',0), ('SGD','ISK','1.5',0),
                                         ('EUR','CHF','1.005',2), ('JPY','USD','1000',2)]:
        item, = run(raw + ' ' + source.lower() + ' TO ' + target.lower())
        expected = Decimal(raw.replace(',','')) * Decimal(str(quotes[target])) / Decimal(str(quotes[source]))
        assert item['arg'] == format(expected.quantize(Decimal(1).scaleb(-decimals), rounding=ROUND_HALF_UP), 'f')
    assert [i['title'].split()[-1] for i in run('1000CNY to J')] == ['JPY']
    assert len(run('1000CNY to CH')) == 1
    assert run('1USD to USD')[0]['arg'] == '1.00'

    # Force curl to fail locally via a closed proxy. Never touch system networking.
    os.environ.update(https_proxy='http://127.0.0.1:1', HTTPS_PROXY='http://127.0.0.1:1', no_proxy='', NO_PROXY='')
    old = time.time() - 86400
    os.utime(rates, (old, old))
    with ThreadPoolExecutor(4) as pool:
        assert all('离线缓存' in items[0]['subtitle'] for items in pool.map(run, ['10EUR to CHF']*4))
    for bad in ['{}', 'invalid', '[]', json.dumps(rows[:-1]), json.dumps(rows + rows[:1]),
                json.dumps([dict(row, rate=-1) for row in rows]),
                json.dumps([dict(row, date='2099-01-01') for row in rows])]:
        rates.write_text(bad)
        item, = run('1 USD to JPY')
        assert item['valid'] is False and 'arg' not in item
    rates.unlink()
    item, = run('1 USD to JPY')
    assert not item['valid']
print('Passed packaged entry points 0–9, input rejection, ordering, precision, cache/offline, validation and clipboard wiring.')
