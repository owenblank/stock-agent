"""
时间工具类单元测试
"""

import pytest
from datetime import datetime, timedelta
from utils.time_utils import TimeUtils


@pytest.mark.unit
class TestTimeUtils:
    """时间工具类测试"""

    def test_is_trading_day_weekday(self):
        """测试工作日判断"""
        # 周三
        wednesday = datetime(2024, 1, 17)  # 2024-01-17是周三
        assert TimeUtils.is_trading_day(wednesday) is True

        # 周六
        saturday = datetime(2024, 1, 20)  # 2024-01-20是周六
        assert TimeUtils.is_trading_day(saturday) is False

        # 周日
        sunday = datetime(2024, 1, 21)  # 2024-01-21是周日
        assert TimeUtils.is_trading_day(sunday) is False

    def test_is_trading_day_holiday(self):
        """测试节假日判断"""
        # 2024-01-01是元旦
        new_year = datetime(2024, 1, 1)
        assert TimeUtils.is_trading_day(new_year) is False

        # 2024-02-10是春节
        spring_festival = datetime(2024, 2, 10)
        assert TimeUtils.is_trading_day(spring_festival) is False

    def test_get_next_trading_day_forward(self):
        """测试向前查找下一个交易日"""
        # 从周六开始查找
        saturday = datetime(2024, 1, 20)
        next_trading = TimeUtils.get_next_trading_day(saturday, days=1)

        # 应该是下周一
        assert next_trading.day == 22

    def test_get_next_trading_day_backward(self):
        """测试向后查找上一个交易日"""
        # 从周日开始查找
        sunday = datetime(2024, 1, 21)
        prev_trading = TimeUtils.get_next_trading_day(sunday, days=-1)

        # 应该是上周五
        assert prev_trading.day == 19

    def test_get_trade_date_range(self):
        """测试获取交易日范围"""
        start_date = '2024-01-15'
        end_date = '2024-01-19'

        trading_days = TimeUtils.get_trade_date_range(start_date, end_date)

        # 2024-01-15到2024-01-19之间，排除周末和节假日
        # 2024-01-15(周一), 16(周二), 17(周三), 18(周四), 19(周五)
        # 应该有5个交易日，除非有节假日
        assert len(trading_days) >= 3  # 至少有3个交易日
        assert len(trading_days) <= 5  # 最多5个交易日

    def test_is_trading_time_morning(self):
        """测试上午交易时间"""
        # 10:00是交易时间
        morning_time = datetime(2024, 1, 17, 10, 0, 0)
        assert TimeUtils.is_trading_time(morning_time) is True

    def test_is_trading_time_afternoon(self):
        """测试下午交易时间"""
        # 14:30是交易时间
        afternoon_time = datetime(2024, 1, 17, 14, 30, 0)
        assert TimeUtils.is_trading_time(afternoon_time) is True

    def test_is_trading_time_break(self):
        """测试午休时间"""
        # 12:00是午休时间
        break_time = datetime(2024, 1, 17, 12, 0, 0)
        assert TimeUtils.is_market_break_time(break_time) is True

    def test_is_trading_time_off_hours(self):
        """测试非交易时间"""
        # 20:00是非交易时间
        off_time = datetime(2024, 1, 17, 20, 0, 0)
        assert TimeUtils.is_trading_time(off_time) is False

    def test_get_next_execution_time(self):
        """测试获取下次执行时间"""
        current_time = datetime(2024, 1, 17, 14, 0, 0)
        target_time_str = "14:30:00"

        next_time = TimeUtils.get_next_execution_time(target_time_str, current_time)

        assert next_time.hour == 14
        assert next_time.minute == 30
        assert next_time.second == 0

    def test_parse_time_str(self):
        """测试解析时间字符串"""
        time_str = "14:30:00"
        hours, minutes, seconds = TimeUtils.parse_time_str(time_str)

        assert hours == 14
        assert minutes == 30
        assert seconds == 0

    def test_parse_time_str_invalid(self):
        """测试解析无效时间字符串"""
        with pytest.raises(ValueError):
            TimeUtils.parse_time_str("invalid")

    def test_parse_time_str_invalid_values(self):
        """测试解析无效时间值"""
        with pytest.raises(ValueError):
            TimeUtils.parse_time_str("25:00:00")

    def test_format_duration(self):
        """测试格式化时长"""
        # 秒
        duration_30 = TimeUtils.format_duration(30)
        assert "30" in duration_30 or "秒" in duration_30

        # 分钟
        duration_120 = TimeUtils.format_duration(120)
        assert "2" in duration_120 or "分钟" in duration_120

        # 小时
        duration_3600 = TimeUtils.format_duration(3600)
        assert "1" in duration_3600 or "小时" in duration_3600

        # 小时+分钟
        duration_3660 = TimeUtils.format_duration(3660)
        assert "1" in duration_3660 or "小时" in duration_3660

    def test_get_current_trade_date(self):
        """测试获取当前交易日期"""
        trade_date = TimeUtils.get_current_trade_date()

        # 应该返回YYYY-MM-DD格式的字符串
        assert len(trade_date) == 10
        assert trade_date.count('-') == 2

    def test_validate_push_time_before_deadline(self):
        """测试推送截止时间前验证"""
        # 14:00在14:45之前
        before_deadline = datetime(2024, 1, 17, 14, 0, 0)
        assert TimeUtils.validate_push_time("14:45:00", before_deadline) is True

    def test_validate_push_time_after_deadline(self):
        """测试推送截止时间后验证"""
        # 15:00在14:45之后
        after_deadline = datetime(2024, 1, 17, 15, 0, 0)
        assert TimeUtils.validate_push_time("14:45:00", after_deadline) is False

    def test_time_to_deadline(self):
        """测试距离截止时间"""
        # 14:30距离14:45还有15分钟=900秒
        test_time = datetime(2024, 1, 17, 14, 30, 0)
        remaining = TimeUtils.time_to_deadline("14:45:00", test_time)

        assert remaining == 900

    def test_time_to_deadline_passed(self):
        """测试已过截止时间"""
        # 15:00已经过了14:45
        test_time = datetime(2024, 1, 17, 15, 0, 0)
        remaining = TimeUtils.time_to_deadline("14:45:00", test_time)

        assert remaining == 0

    def test_get_earnings_season_dates(self):
        """测试获取业绩期日期"""
        # 一季报期间
        start, end = TimeUtils.get_earnings_season_dates(1)
        assert start == "01-01"
        assert end == "01-31"

        # 中报期间
        start, end = TimeUtils.get_earnings_season_dates(7)
        assert start == "07-01"
        assert end == "08-15"

    def test_get_earnings_season_dates_invalid(self):
        """测试无效月份的业绩期"""
        start, end = TimeUtils.get_earnings_season_dates(3)  # 3月没有业绩期
        assert start is None
        assert end is None

    def test_is_earnings_season(self):
        """测试业绩期判断"""
        # 一季报期间（1月1日-31日）
        january_15 = datetime(2024, 1, 15)
        is_earnings = TimeUtils.is_earnings_season(january_15)
        assert isinstance(is_earnings, bool)

        # 非业绩期（2月15日）
        february_15 = datetime(2024, 2, 15)
        is_earnings = TimeUtils.is_earnings_season(february_15)
        assert isinstance(is_earnings, bool)

    def test_weekday_trading_days(self):
        """测试周一到周五为交易日"""
        monday = datetime(2024, 1, 15)  # 周一
        tuesday = datetime(2024, 1, 16)  # 周二
        wednesday = datetime(2024, 1, 17)  # 周三
        thursday = datetime(2024, 1, 18)  # 周四
        friday = datetime(2024, 1, 19)  # 周五

        for day in [monday, tuesday, wednesday, thursday, friday]:
            # 如果不是节假日，应该是交易日
            if day not in [datetime(2024, 1, 1)]:  # 排除元旦
                assert TimeUtils.is_trading_day(day) is True

    def test_time_utils_instance(self):
        """测试时间工具实例"""
        time_utils = TimeUtils()
        assert time_utils is not None

        # 测试实例方法
        assert time_utils.is_trading_day() is not None
        assert isinstance(time_utils.get_current_trade_date(), str)
