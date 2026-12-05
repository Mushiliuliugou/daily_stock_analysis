from src.services.agent_chat_session_service import _stock_lookup
from src.agent.chat_object_decision import decide_chat_object
import pytest


@pytest.mark.parametrize('message', ['分析理想港股，各项指标指向的趋势。', '分析港股理想', '分析理想汽车', '分析港股理想汽车', '分析02015.HK',
                                     '分析理想汽车（港股02015.HK）', '分析hk2015'])
def test_hk_company_and_qualified_code_share_confirmed_identity(message):
    registry, lookup = _stock_lookup()
    decision = decide_chat_object(message, None, registry, lookup)
    assert decision.kind == 'confirm'
    assert decision.target.identity.canonical_id == 'hk02015'


def test_denied_hk_request_cannot_establish_scope():
    registry, lookup = _stock_lookup()
    decision = decide_chat_object('不要分析理想汽车', None, registry, lookup)
    assert decision.kind != 'confirm'
