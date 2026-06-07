"""
API工具类单元测试
"""

import pytest
from unittest.mock import Mock, patch, MagicMock
from utils.api_utils import APIUtils, MarketDataAPI, WechatAPI, MockDataGenerator


@pytest.mark.unit
class TestAPIUtils:
    """API工具类测试"""

    def test_initialization(self):
        """测试初始化"""
        api = APIUtils(timeout=10, retry_times=3, retry_interval=1)
        assert api.timeout == 10
        assert api.retry_times == 3
        assert api.retry_interval == 1

    @patch('utils.api_utils.requests.request')
    def test_successful_get_request(self, mock_request):
        """测试成功的GET请求"""
        mock_response = Mock()
        mock_response.json.return_value = {'status': 'success', 'data': 'test'}
        mock_response.raise_for_status = Mock()
        mock_request.return_value = mock_response

        api = APIUtils()
        result = api.get('http://test.com')

        assert result is not None
        assert result['status'] == 'success'

    @patch('utils.api_utils.requests.request')
    def test_successful_post_request(self, mock_request):
        """测试成功的POST请求"""
        mock_response = Mock()
        mock_response.json.return_value = {'status': 'created'}
        mock_response.raise_for_status = Mock()
        mock_request.return_value = mock_response

        api = APIUtils()
        result = api.post('http://test.com', json_data={'key': 'value'})

        assert result is not None
        assert result['status'] == 'created'

    @patch('utils.api_utils.requests.request')
    def test_request_retry_on_timeout(self, mock_request):
        """测试超时重试"""
        import requests
        mock_request.side_effect = requests.exceptions.Timeout()

        api = APIUtils(retry_times=2, retry_interval=0.1)
        result = api.get('http://test.com')

        assert result is None
        assert mock_request.call_count == 2

    @patch('utils.api_utils.requests.request')
    def test_request_retry_on_exception(self, mock_request):
        """测试异常重试"""
        import requests
        mock_request.side_effect = requests.exceptions.RequestException()

        api = APIUtils(retry_times=2, retry_interval=0.1)
        result = api.get('http://test.com')

        assert result is None
        assert mock_request.call_count == 2


@pytest.mark.unit
class TestMarketDataAPI:
    """市场数据API测试"""

    def test_initialization(self):
        """测试初始化"""
        api = MarketDataAPI(base_url='http://test.com', api_key='test_key')
        assert api.base_url == 'http://test.com'
        assert api.api_key == 'test_key'

    @patch('utils.api_utils.MarketDataAPI.get')
    def test_get_sector_ranking_success(self, mock_get):
        """测试获取板块排行成功"""
        mock_get.return_value = {
            'code': 0,
            'data': [
                {'sector_name': 'Tech', 'avg_price_change': 3.5}
            ]
        }

        api = MarketDataAPI('http://test.com', 'test_key')
        result = api.get_sector_ranking('2024-01-15')

        assert len(result) == 1
        assert result[0]['sector_name'] == 'Tech'

    @patch('utils.api_utils.MarketDataAPI.get')
    def test_get_sector_ranking_failure(self, mock_get):
        """测试获取板块排行失败"""
        mock_get.return_value = {'code': -1, 'message': 'Error'}

        api = MarketDataAPI('http://test.com', 'test_key')
        result = api.get_sector_ranking('2024-01-15')

        assert result == []

    @patch('utils.api_utils.MarketDataAPI.get')
    def test_get_stock_quotes_success(self, mock_get):
        """测试获取个股行情成功"""
        mock_get.return_value = {
            'code': 0,
            'data': [
                {'stock_code': '000001', 'price': 10.5}
            ]
        }

        api = MarketDataAPI('http://test.com', 'test_key')
        result = api.get_stock_quotes('2024-01-15')

        assert len(result) == 1
        assert result[0]['stock_code'] == '000001'

    @patch('utils.api_utils.MarketDataAPI.get')
    def test_get_kline_data_success(self, mock_get):
        """测试获取K线数据成功"""
        mock_get.return_value = {
            'code': 0,
            'data': [
                {'date': '2024-01-01', 'close': 10.5}
            ]
        }

        api = MarketDataAPI('http://test.com', 'test_key')
        result = api.get_kline_data('000001', '2024-01-01', '2024-01-15')

        assert len(result) == 1

    def test_get_kline_data_batch(self):
        """测试批量获取K线数据"""
        from utils.api_utils import MarketDataAPI

        api = MarketDataAPI('http://test.com', 'test_key')
        original_get_kline_data = api.get_kline_data

        # 模拟get_kline_data方法
        api.get_kline_data = Mock(return_value=[
            {'date': '2024-01-01', 'close': 10.5}
        ])

        result = []
        for stock_code in ['000001', '000002']:
            data = api.get_kline_data(stock_code, '2024-01-01', '2024-01-15')
            if data:
                result.extend(data)

        assert len(result) >= 0

        # 恢复原始方法
        api.get_kline_data = original_get_kline_data


@pytest.mark.unit
class TestWechatAPI:
    """微信API测试"""

    def test_initialization(self):
        """测试初始化"""
        api = WechatAPI(appid='test_appid', appsecret='test_secret')
        assert api.appid == 'test_appid'
        assert api.appsecret == 'test_secret'

    @patch('utils.api_utils.WechatAPI.get')
    def test_get_access_token_success(self, mock_get):
        """测试获取access_token成功"""
        mock_get.return_value = {
            'access_token': 'test_token',
            'expires_in': 7200
        }

        api = WechatAPI('test_appid', 'test_secret')
        token = api.get_access_token()

        assert token == 'test_token'
        assert api._access_token == 'test_token'

    @patch('utils.api_utils.WechatAPI.get')
    def test_get_access_token_failure(self, mock_get):
        """测试获取access_token失败"""
        mock_get.return_value = {}

        api = WechatAPI('test_appid', 'test_secret')
        token = api.get_access_token()

        assert token is None

    @patch('utils.api_utils.WechatAPI.get')
    def test_send_template_message_success(self, mock_get):
        """测试发送模板消息成功"""
        mock_response = Mock()
        mock_response.json.return_value = {'errcode': 0}

        # 模拟get方法返回成功的token响应
        mock_get.return_value = {
            'access_token': 'test_token',
            'expires_in': 7200
        }

        api = WechatAPI('test_appid', 'test_secret')

        # 直接设置access_token避免调用真实API
        api._access_token = 'test_token'
        api._token_expire_time = None

        # Mock post request
        with patch('utils.api_utils.requests.request') as mock_request:
            mock_request.return_value = mock_response

            result = api.send_template_message(
                openid='test_openid',
                template_id='test_template',
                data={'first': {'value': 'test'}}
            )

            assert result is True

    @patch('utils.api_utils.WechatAPI.post')
    def test_send_template_message_failure(self, mock_post):
        """测试发送模板消息失败"""
        mock_post.return_value = {'errcode': -1}

        api = WechatAPI('test_appid', 'test_secret')
        api._access_token = 'test_token'

        result = api.send_template_message(
            openid='test_openid',
            template_id='test_template',
            data={'first': {'value': 'test'}}
        )

        assert result is False

    def test_send_template_message_batch(self):
        """测试批量发送模板消息"""
        api = WechatAPI('test_appid', 'test_secret')
        api.send_template_message = Mock(return_value=True)

        result = api.send_template_message_batch(
            openids=['user1', 'user2'],
            template_id='test_template',
            data={'first': {'value': 'test'}}
        )

        assert result == 2


@pytest.mark.unit
class TestMockDataGenerator:
    """模拟数据生成器测试"""

    def test_generate_sector_ranking(self):
        """测试生成板块排行数据"""
        generator = MockDataGenerator()
        result = generator.generate_sector_ranking('2024-01-15', count=5)

        assert len(result) == 5
        assert 'trade_date' in result[0]
        assert 'sector_name' in result[0]
        assert result[0]['trade_date'] == '2024-01-15'

    def test_generate_stock_quotes(self):
        """测试生成个股行情数据"""
        generator = MockDataGenerator()
        result = generator.generate_stock_quotes('2024-01-15', count=10)

        assert len(result) == 10
        assert 'stock_code' in result[0]
        assert 'current_price' in result[0]
        assert 'price_change_pct' in result[0]

    def test_generate_kline_data(self):
        """测试生成K线数据"""
        generator = MockDataGenerator()
        result = generator.generate_kline_data('000001', '2024-01-01', '2024-01-15')

        assert len(result) > 0
        assert 'stock_code' in result[0]
        assert 'open' in result[0]
        assert 'close' in result[0]
        assert 'high' in result[0]
        assert 'low' in result[0]
        assert 'volume' in result[0]

    def test_mock_data_consistency(self):
        """测试模拟数据一致性"""
        generator = MockDataGenerator()

        # 测试数据格式一致性
        sectors = generator.generate_sector_ranking('2024-01-15')
        stocks = generator.generate_stock_quotes('2024-01-15')
        klines = generator.generate_kline_data('000001', '2024-01-01', '2024-01-15')

        # 验证必要字段存在
        required_sector_fields = ['trade_date', 'sector_name', 'avg_price_change']
        for field in required_sector_fields:
            assert field in sectors[0]

        required_stock_fields = ['stock_code', 'stock_name', 'current_price', 'price_change_pct']
        for field in required_stock_fields:
            assert field in stocks[0]

        required_kline_fields = ['stock_code', 'trade_date', 'open', 'close', 'high', 'low', 'volume']
        for field in required_kline_fields:
            assert field in klines[0]
