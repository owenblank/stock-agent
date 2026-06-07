"""
API工具类
提供统一的HTTP请求方法和API调用
"""

import requests
import time
import json
import logging
from typing import Dict, Any, Optional, List
from datetime import datetime, timedelta

logger = logging.getLogger(__name__)


class APIUtils:
    """API工具类"""

    def __init__(self, timeout: int = 10, retry_times: int = 3, retry_interval: int = 1):
        """
        初始化API工具

        Args:
            timeout: 请求超时时间（秒）
            retry_times: 失败重试次数
            retry_interval: 重试间隔（秒）
        """
        self.timeout = timeout
        self.retry_times = retry_times
        self.retry_interval = retry_interval

    def request(self, method: str, url: str, **kwargs) -> Optional[Dict[str, Any]]:
        """
        统一HTTP请求方法

        Args:
            method: 请求方法（GET/POST）
            url: 请求URL
            **kwargs: 其他请求参数

        Returns:
            Dict: 响应数据
        """
        for attempt in range(self.retry_times):
            try:
                response = requests.request(
                    method=method,
                    url=url,
                    timeout=self.timeout,
                    **kwargs
                )
                response.raise_for_status()
                return response.json()

            except requests.exceptions.Timeout:
                logger.warning(f"Request timeout (attempt {attempt + 1}/{self.retry_times}): {url}")
                if attempt < self.retry_times - 1:
                    time.sleep(self.retry_interval)
                else:
                    logger.error(f"Request failed after {self.retry_times} attempts: {url}")
                    return None

            except requests.exceptions.RequestException as e:
                logger.warning(f"Request error (attempt {attempt + 1}/{self.retry_times}): {e}")
                if attempt < self.retry_times - 1:
                    time.sleep(self.retry_interval)
                else:
                    logger.error(f"Request failed after {self.retry_times} attempts: {url}")
                    return None

            except json.JSONDecodeError as e:
                logger.error(f"JSON decode error: {e}")
                return None

        return None

    def get(self, url: str, params: Optional[Dict] = None) -> Optional[Dict[str, Any]]:
        """
        GET请求

        Args:
            url: 请求URL
            params: 请求参数

        Returns:
            Dict: 响应数据
        """
        return self.request('GET', url, params=params)

    def post(self, url: str, data: Optional[Dict] = None, json_data: Optional[Dict] = None) -> Optional[Dict[str, Any]]:
        """
        POST请求

        Args:
            url: 请求URL
            data: 表单数据
            json_data: JSON数据

        Returns:
            Dict: 响应数据
        """
        if json_data:
            return self.request('POST', url, json=json_data)
        else:
            return self.request('POST', url, data=data)


class MarketDataAPI(APIUtils):
    """行情数据API"""

    def __init__(self, base_url: str, api_key: str):
        """
        初始化行情数据API

        Args:
            base_url: API基础URL
            api_key: API密钥
        """
        super().__init__(timeout=10, retry_times=3, retry_interval=1)
        self.base_url = base_url.rstrip('/')
        self.api_key = api_key
        self.headers = {
            'Authorization': f'Bearer {api_key}',
            'Content-Type': 'application/json'
        }

    def get_sector_ranking(self, trade_date: str) -> Optional[List[Dict[str, Any]]]:
        """
        获取板块排行数据

        Args:
            trade_date: 交易日期

        Returns:
            List[Dict]: 板块排行数据
        """
        try:
            url = f"{self.base_url}/sector/ranking"
            params = {'date': trade_date}
            response = self.get(url, params)

            if response and response.get('code') == 0:
                data = response.get('data', [])
                logger.info(f"Got {len(data)} sector records")
                return data
            else:
                logger.warning(f"Failed to get sector ranking: {response}")
                return []

        except Exception as e:
            logger.error(f"Error getting sector ranking: {e}")
            return []

    def get_stock_quotes(self, trade_date: str) -> Optional[List[Dict[str, Any]]]:
        """
        获取个股行情数据

        Args:
            trade_date: 交易日期

        Returns:
            List[Dict]: 个股行情数据
        """
        try:
            url = f"{self.base_url}/stock/quotes"
            params = {'date': trade_date}
            response = self.get(url, params)

            if response and response.get('code') == 0:
                data = response.get('data', [])
                logger.info(f"Got {len(data)} stock quote records")
                return data
            else:
                logger.warning(f"Failed to get stock quotes: {response}")
                return []

        except Exception as e:
            logger.error(f"Error getting stock quotes: {e}")
            return []

    def get_kline_data(self, stock_code: str, start_date: str, end_date: str, period: str = 'daily') -> Optional[List[Dict[str, Any]]]:
        """
        获取K线数据

        Args:
            stock_code: 股票代码
            start_date: 开始日期
            end_date: 结束日期
            period: 周期（daily/weekly/monthly）

        Returns:
            List[Dict]: K线数据
        """
        try:
            url = f"{self.base_url}/stock/kline"
            params = {
                'code': stock_code,
                'start': start_date,
                'end': end_date,
                'period': period
            }
            response = self.get(url, params)

            if response and response.get('code') == 0:
                data = response.get('data', [])
                logger.info(f"Got {len(data)} kline records for {stock_code}")
                return data
            else:
                logger.warning(f"Failed to get kline data for {stock_code}: {response}")
                return []

        except Exception as e:
            logger.error(f"Error getting kline data: {e}")
            return []

    def get_tick_data(self, stock_code: str, trade_date: str) -> Optional[List[Dict[str, Any]]]:
        """
        获取分时数据

        Args:
            stock_code: 股票代码
            trade_date: 交易日期

        Returns:
            List[Dict]: 分时数据
        """
        try:
            url = f"{self.base_url}/stock/tick"
            params = {
                'code': stock_code,
                'date': trade_date
            }
            response = self.get(url, params)

            if response and response.get('code') == 0:
                data = response.get('data', [])
                logger.info(f"Got {len(data)} tick records for {stock_code}")
                return data
            else:
                logger.warning(f"Failed to get tick data for {stock_code}: {response}")
                return []

        except Exception as e:
            logger.error(f"Error getting tick data: {e}")
            return []

    def get_announcements(self, stock_code: str, start_date: str, end_date: str) -> Optional[List[Dict[str, Any]]]:
        """
        获取公告数据

        Args:
            stock_code: 股票代码
            start_date: 开始日期
            end_date: 结束日期

        Returns:
            List[Dict]: 公告数据
        """
        try:
            url = f"{self.base_url}/stock/announcement"
            params = {
                'code': stock_code,
                'start': start_date,
                'end': end_date
            }
            response = self.get(url, params)

            if response and response.get('code') == 0:
                data = response.get('data', [])
                logger.info(f"Got {len(data)} announcement records for {stock_code}")
                return data
            else:
                logger.warning(f"Failed to get announcements for {stock_code}: {response}")
                return []

        except Exception as e:
            logger.error(f"Error getting announcements: {e}")
            return []


class WechatAPI(APIUtils):
    """微信公众号API"""

    def __init__(self, appid: str, appsecret: str):
        """
        初始化微信公众号API

        Args:
            appid: 微信公众号AppID
            appsecret: 微信公众号AppSecret
        """
        super().__init__(timeout=10, retry_times=2, retry_interval=1)
        self.appid = appid
        self.appsecret = appsecret
        self.base_url = "https://api.weixin.qq.com/cgi-bin"
        self._access_token = None
        self._token_expire_time = None

    def get_access_token(self) -> Optional[str]:
        """
        获取access_token

        Returns:
            str: access_token
        """
        try:
            # 检查token是否仍然有效
            if self._access_token and self._token_expire_time:
                if datetime.now() < self._token_expire_time:
                    return self._access_token

            # 获取新的token
            url = f"{self.base_url}/token"
            params = {
                'grant_type': 'client_credential',
                'appid': self.appid,
                'secret': self.appsecret
            }

            response = self.get(url, params)
            if response and 'access_token' in response:
                self._access_token = response['access_token']
                expires_in = response.get('expires_in', 7200)
                # 提前5分钟过期
                self._token_expire_time = datetime.now() + timedelta(seconds=expires_in - 300)
                logger.info("Access token obtained successfully")
                return self._access_token
            else:
                logger.error(f"Failed to get access token: {response}")
                return None

        except Exception as e:
            logger.error(f"Error getting access token: {e}")
            return None

    def send_template_message(self, openid: str, template_id: str, data: Dict[str, Any],
                             url: Optional[str] = None) -> bool:
        """
        发送模板消息

        Args:
            openid: 用户OpenID
            template_id: 模板ID
            data: 模板数据
            url: 跳转URL（可选）

        Returns:
            bool: 是否成功
        """
        try:
            access_token = self.get_access_token()
            if not access_token:
                logger.error("No valid access token")
                return False

            api_url = f"{self.base_url}/message/template/send?access_token={access_token}"
            payload = {
                'touser': openid,
                'template_id': template_id,
                'data': data
            }

            if url:
                payload['url'] = url

            response = self.post(api_url, json_data=payload)
            if response and response.get('errcode') == 0:
                logger.info(f"Template message sent successfully to {openid}")
                return True
            else:
                logger.error(f"Failed to send template message: {response}")
                return False

        except Exception as e:
            logger.error(f"Error sending template message: {e}")
            return False

    def send_template_message_batch(self, openids: List[str], template_id: str, data: Dict[str, Any],
                                   url: Optional[str] = None) -> int:
        """
        批量发送模板消息

        Args:
            openids: 用户OpenID列表
            template_id: 模板ID
            data: 模板数据
            url: 跳转URL（可选）

        Returns:
            int: 成功发送的数量
        """
        success_count = 0
        for openid in openids:
            if self.send_template_message(openid, template_id, data, url):
                success_count += 1

        logger.info(f"Sent template messages to {success_count}/{len(openids)} users")
        return success_count


# 模拟数据生成器（用于没有API时的测试）
class MockDataGenerator:
    """模拟数据生成器"""

    @staticmethod
    def generate_sector_ranking(trade_date: str, count: int = 50) -> List[Dict[str, Any]]:
        """
        生成模拟板块排行数据

        Args:
            trade_date: 交易日期
            count: 生成数量

        Returns:
            List[Dict]: 板块排行数据
        """
        import random
        sectors = []

        sector_names = [
            "半导体", "新能源", "医药生物", "人工智能", "高端制造",
            "新材料", "军工", "消费电子", "汽车整车", "电力设备"
        ]

        for i, name in enumerate(sector_names[:count]):
            sectors.append({
                'trade_date': trade_date,
                'sector_name': name,
                'sector_code': f'BK{i+1:03d}',
                'avg_price_change': round(random.uniform(-3, 8), 2),
                'total_volume': random.randint(1000000, 50000000),
                'total_amount': random.randint(100000000, 5000000000),
                'leading_stocks': f"{random.randint(1, 100)}只",
                'rank': i + 1
            })

        return sorted(sectors, key=lambda x: x['avg_price_change'], reverse=True)

    @staticmethod
    def generate_stock_quotes(trade_date: str, count: int = 100) -> List[Dict[str, Any]]:
        """
        生成模拟个股行情数据

        Args:
            trade_date: 交易日期
            count: 生成数量

        Returns:
            List[Dict]: 个股行情数据
        """
        import random

        # 股票代码前缀
        prefixes = ['00', '30', '60', '68']

        stocks = []
        for i in range(count):
            prefix = random.choice(prefixes)
            stock_code = f'{prefix}{random.randint(1000, 9999)}'

            # 生成符合条件的数据（3%-5%涨幅）
            price_change_pct = round(random.uniform(-2, 8), 2)
            volume_ratio = round(random.uniform(0.5, 6.0), 2)
            turnover_rate = round(random.uniform(1.0, 15.0), 2)
            circulating_cap = round(random.uniform(30, 300), 2)

            stocks.append({
                'trade_date': trade_date,
                'stock_code': stock_code,
                'stock_name': f'股票{i+1:03d}',
                'current_price': round(random.uniform(10, 100), 2),
                'price_change': round(random.uniform(-5, 8), 2),
                'price_change_pct': price_change_pct,
                'volume_ratio': volume_ratio,
                'turnover_rate': turnover_rate,
                'circulating_cap': circulating_cap,
                'volume': random.randint(100000, 50000000),
                'amount': random.randint(10000000, 5000000000)
            })

        return stocks

    @staticmethod
    def generate_kline_data(stock_code: str, start_date: str, end_date: str,
                           period: str = 'daily') -> List[Dict[str, Any]]:
        """
        生成模拟K线数据

        Args:
            stock_code: 股票代码
            start_date: 开始日期
            end_date: 结束日期
            period: 周期

        Returns:
            List[Dict]: K线数据
        """
        import random
        from datetime import datetime, timedelta

        start = datetime.strptime(start_date, '%Y-%m-%d')
        end = datetime.strptime(end_date, '%Y-%m-%d')

        klines = []
        current_date = start
        current_price = random.uniform(10, 50)

        while current_date <= end:
            # 跳过周末
            if current_date.weekday() < 5:
                open_price = current_price
                close_price = current_price + random.uniform(-2, 2)
                high_price = max(open_price, close_price) + random.uniform(0, 1)
                low_price = min(open_price, close_price) - random.uniform(0, 1)
                volume = random.randint(1000000, 100000000)

                klines.append({
                    'stock_code': stock_code,
                    'trade_date': current_date.strftime('%Y-%m-%d'),
                    'open': round(open_price, 2),
                    'close': round(close_price, 2),
                    'high': round(high_price, 2),
                    'low': round(low_price, 2),
                    'volume': volume,
                    'amount': round(volume * close_price, 2)
                })

                current_price = close_price

            current_date += timedelta(days=1)

        return klines
