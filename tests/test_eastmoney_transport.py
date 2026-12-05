from unittest.mock import patch, Mock
from types import SimpleNamespace
import pytest
from data_provider.eastmoney_transport import call_eastmoney_adapter, browser_get

requests=SimpleNamespace(get=lambda *a, **k: 'original')


def adapter(symbol='test'):
    return requests.get('https://push2his.eastmoney.com/api/qt/stock/kline/get',params={'symbol':symbol})


def test_adapter_transport_is_isolated_and_algorithm_unchanged():
    with patch('data_provider.eastmoney_transport.browser_get', return_value='recovered') as get:
        assert call_eastmoney_adapter(adapter,symbol='000002') == 'recovered'
        assert get.call_args.kwargs['params'] == {'symbol':'000002'}
        assert adapter() == 'original'
    with pytest.raises(TypeError):call_eastmoney_adapter(Mock())


def test_transport_is_bounded_verified_https_and_restricted():
    with patch('curl_cffi.requests.get') as get:
        browser_get('https://33.push2his.eastmoney.com/api/qt/stock/kline/get',timeout=999)
        assert get.call_args.kwargs['timeout'] == 8
        assert get.call_args.kwargs['allow_redirects'] is False
        assert get.call_args.kwargs.get('verify',True) is True
    for url in ['http://push2his.eastmoney.com/x','https://eastmoney.com.evil.test/x']:
        with pytest.raises(ValueError):browser_get(url)


def test_stale_daily_input_marks_both_daily_and_technical_blocks():
    from src.services.analysis_context_builder import AnalysisContextBuilder, PipelineAnalysisArtifacts
    a=PipelineAnalysisArtifacts(code='HK02015',stock_name='Li Auto',market='hk',
        phase={'effective_daily_bar_date':'2026-11-30'},base_context={'today':{'date':'2026-11-27','close':48.36}},
        enhanced_context={'today':{'date':'2026-11-27','close':48.36}},
        realtime_quote=None,trend_result={'ma5':44},chip_data=None,
        fundamental_context=None,news_context=None,news_result_count=None,metadata={})
    pack=AnalysisContextBuilder.build(a)
    assert pack.blocks['daily_bars'].status.value == 'stale'
    assert pack.blocks['technical'].status.value == 'stale'
