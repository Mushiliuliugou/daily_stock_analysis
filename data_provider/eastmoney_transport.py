"""Run existing AKShare read-only Eastmoney adapters with bounded browser TLS.

Clone the Python function globals instead of patching requests process-wide;
concurrent providers retain their original network clients and algorithms.
"""
from types import FunctionType, SimpleNamespace
from urllib.parse import urlparse


def browser_get(url, **kwargs):
    from curl_cffi import requests
    parsed = urlparse(url)
    if parsed.scheme != 'https' or not (parsed.hostname or '').endswith('.eastmoney.com'):
        raise ValueError('Only HTTPS Eastmoney reads are permitted')
    kwargs['timeout'] = 8
    kwargs['allow_redirects'] = False
    kwargs['impersonate'] = 'chrome'
    response = requests.get(url, **kwargs)
    response.raise_for_status()
    return response


def call_eastmoney_adapter(function, **kwargs):
    if not isinstance(function, FunctionType) or 'requests' not in function.__globals__:
        raise TypeError('Unsupported AKShare adapter shape')
    namespace = dict(function.__globals__)
    namespace['requests'] = SimpleNamespace(get=browser_get)
    adapter = FunctionType(function.__code__, namespace, function.__name__, function.__defaults__, function.__closure__)
    adapter.__kwdefaults__ = function.__kwdefaults__
    return adapter(**kwargs)
