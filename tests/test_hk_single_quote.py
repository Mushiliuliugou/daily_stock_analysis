from datetime import datetime
from zoneinfo import ZoneInfo
from unittest.mock import patch

import pandas as pd
import pytest

from data_provider.hk_quote import parse_hk_quote
from data_provider.base import DataFetcherManager


def payload():
    return {'f57':'02015', 'f58':'理想汽车-W', 'f86':datetime(2026,11,30,11,20,tzinfo=ZoneInfo('Asia/Hong_Kong')).timestamp(),
            'f43':48.6, 'f44':48.96, 'f45':47.6, 'f46':48.28, 'f60':48.36,
            'f50':.77, 'f168':.37, 'f167':1.35, 'f162':'-', 'f116':100000000000,
            'f117':83000000000, 'f171':2.81, 'f47':6000000, 'f48':290000000}


def test_rich_hk_fields_units_date_and_missing_pe():
    q=parse_hk_quote(payload(),'HK02015')
    assert q.volume_ratio == .77 and q.turnover_rate == .37
    assert q.pb_ratio == 1.35 and q.total_mv == 100000000000
    assert q.pe_ratio is None
    assert q.quote_date == '2026-11-30' and q.currency == 'HKD'
    assert q.open_price == 48.28 and q.pre_close == 48.36
    assert not DataFetcherManager._quote_needs_supplement(q)


def test_identity_timestamp_and_invalid_values_rejected():
    p=payload();p['f57']='00700'
    with pytest.raises(ValueError):parse_hk_quote(p,'HK02015')
    p=payload();p.pop('f86')
    with pytest.raises(ValueError):parse_hk_quote(p,'HK02015')
    p=payload();p['f167']='nan';p['f162']=-20
    q=parse_hk_quote(p,'02015.HK');assert q.pb_ratio is None and q.pe_ratio == -20
    p=payload();p.pop('f171')
    assert parse_hk_quote(p,'HK02015').amplitude == pytest.approx((48.96-47.6)/48.36*100)


def test_chat_60_sessions_uses_prior_unique_sessions_not_current_partial_bar():
    from src.agent.tools import data_tools
    q=parse_hk_quote(payload(),'HK02015')
    days=pd.bdate_range(end='2026-11-30',periods=62)
    df=pd.DataFrame({'date':days,'close':[40.0]*61+[9999.0]})
    with patch.object(data_tools,'_get_fetcher_manager') as manager, patch.object(data_tools,'get_tool_analysis_target',return_value=None), patch('src.services.history_loader.load_history_df',return_value=(df,'fixture')):
        manager.return_value.get_realtime_quote.return_value=q
        result=data_tools._handle_get_realtime_quote('HK02015')
    assert result['change_60d'] == pytest.approx(21.5)
    assert result['field_provenance']['change_60d']['baseline_date'] == str(days[1].date())
    assert result['provider_timestamp'].endswith('+08:00')


def test_rich_source_failure_preserves_legacy_fallback():
    from data_provider.akshare_fetcher import AkshareFetcher
    from unittest.mock import MagicMock
    import sys
    frame=pd.DataFrame([{'代码':'02015','名称':'理想汽车-W','最新价':48.6,'今开':48.28,'最高':48.96,'最低':47.6,'昨收':48.36}])
    ak=MagicMock();ak.stock_hk_spot_em.return_value=frame
    fetcher=AkshareFetcher()
    with patch('data_provider.hk_quote.fetch_hk_quote',side_effect=RuntimeError('offline')), patch.dict(sys.modules,{'akshare':ak}), patch('data_provider.akshare_fetcher._hk_realtime_cache',{'data':None,'timestamp':0,'ttl':1200,'failure_ttl':0,'last_result':None}), patch.object(fetcher,'_enforce_rate_limit'):
        result=fetcher._get_hk_realtime_quote('HK02015')
    assert result.price == 48.6 and result.high == 48.96 and result.pre_close == 48.36
