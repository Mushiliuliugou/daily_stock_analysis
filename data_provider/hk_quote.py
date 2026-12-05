"""Dated HK single-security Eastmoney quote; retain provider missing values."""
from datetime import datetime
import math
from zoneinfo import ZoneInfo

from data_provider.realtime_types import RealtimeSource, UnifiedRealtimeQuote

_FIELDS = {'price':'f43', 'high':'f44', 'low':'f45', 'open_price':'f46',
           'volume':'f47', 'amount':'f48', 'pre_close':'f60', 'volume_ratio':'f50',
           'total_mv':'f116', 'circ_mv':'f117', 'pe_ratio':'f162', 'pb_ratio':'f167',
           'turnover_rate':'f168', 'change_amount':'f169', 'change_pct':'f170', 'amplitude':'f171'}


def parse_hk_quote(data, code):
    normalized = str(code).upper().removeprefix('HK').removesuffix('.HK').zfill(5)
    if not isinstance(data, dict) or data.get('f57') != normalized:
        raise ValueError('HK quote identity mismatch')
    timestamp = data.get('f86')
    if isinstance(timestamp, bool) or not isinstance(timestamp, (int, float)) or not math.isfinite(timestamp):
        raise ValueError('Provider quote timestamp missing')
    stamp = datetime.fromtimestamp(timestamp, ZoneInfo('Asia/Hong_Kong'))
    values = {}
    for key, field in _FIELDS.items():
        raw = data.get(field)
        if isinstance(raw, bool):
            continue
        try:
            value = float(raw)
        except (ValueError, TypeError):
            continue
        if math.isfinite(value):
            values[key] = value
    if values.get('price', 0) <= 0:
        raise ValueError('HK quote price missing')
    for key in ('total_mv', 'circ_mv'):
        if values.get(key, 0) <= 0:
            values.pop(key, None)
    provenance = {key: {'source':'eastmoney_single_quote', 'field':_FIELDS[key],
                         'provider_timestamp':stamp.isoformat()} for key in values}
    provenance['pe_ratio'] = {'source':'eastmoney_single_quote', 'field':'f162', 'basis':'provider_dynamic_pe', 'available':'pe_ratio' in values, 'provider_timestamp':stamp.isoformat()}
    if 'amplitude' not in values and values.get('pre_close', 0) > 0 and values.get('high', 0) >= values.get('low', 1):
        values['amplitude'] = (values['high'] - values['low']) / values['pre_close'] * 100
        provenance['amplitude'] = {'source':'computed', 'formula':'(high-low)/pre_close*100', 'provider_timestamp':stamp.isoformat()}
    return UnifiedRealtimeQuote(code=code, name=str(data.get('f58') or ''), source=RealtimeSource.AKSHARE_EM,
        market='hk', currency='HKD', quote_date=stamp.date().isoformat(), provider_timestamp=stamp.isoformat(),
        field_provenance=provenance, **values)


def fetch_hk_quote(code):
    from curl_cffi import requests
    normalized = str(code).upper().removeprefix('HK').removesuffix('.HK').zfill(5)
    if len(normalized) != 5 or not normalized.isdigit():
        raise ValueError('Invalid HK security code')
    response = requests.get('https://push2.eastmoney.com/api/qt/stock/get',
        params={'secid':'116.' + normalized, 'fields':','.join(list(_FIELDS.values()) + ['f57','f58','f86']),
                'fltt':'2', 'invt':'2'}, impersonate='chrome', timeout=8, allow_redirects=False)
    response.raise_for_status()
    return parse_hk_quote(response.json().get('data'), code)
