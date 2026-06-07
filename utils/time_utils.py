"""
时间工具类
提供交易日判断和时间格式转换功能
"""

import time
from datetime import datetime, timedelta
from typing import List, Optional, Tuple
import logging

logger = logging.getLogger(__name__)


class TimeUtils:
    """时间工具类"""

    # 中国节假日列表（示例数据，实际应用需要从API或文件读取）
    HOLIDAYS = [
        # 2024年节假日
        '2024-01-01', '2024-02-10', '2024-02-11', '2024-02-12',
        '2024-04-04', '2024-04-05', '2024-04-06',
        '2024-05-01', '2024-05-02', '2024-05-03',
        '2024-06-10',
        '2024-09-15', '2024-09-16', '2024-09-17',
        '2024-10-01', '2024-10-02', '2024-10-03', '2024-10-04',
        '2024-10-05', '2024-10-06', '2024-10-07'
    ]

    @staticmethod
    def is_trading_day(date: Optional[datetime] = None) -> bool:
        """
        判断是否为交易日

        Args:
            date: 待判断的日期，默认为当前日期

        Returns:
            bool: 是否为交易日
        """
        if date is None:
            date = datetime.now()

        # 检查是否为周末
        if date.weekday() >= 5:  # 5=周六, 6=周日
            return False

        # 检查是否为节假日
        date_str = date.strftime('%Y-%m-%d')
        if date_str in TimeUtils.HOLIDAYS:
            return False

        return True

    @staticmethod
    def get_next_trading_day(date: Optional[datetime] = None, days: int = 1) -> datetime:
        """
        获取下一个交易日

        Args:
            date: 起始日期，默认为当前日期
            days: 向前/向后查找的天数

        Returns:
            datetime: 下一个交易日
        """
        if date is None:
            date = datetime.now()

        target_date = date + timedelta(days=1 if days > 0 else -1)
        search_days = abs(days)

        while search_days > 0:
            if days > 0:
                target_date += timedelta(days=1)
            else:
                target_date -= timedelta(days=1)

            if TimeUtils.is_trading_day(target_date):
                search_days -= 1

        return target_date

    @staticmethod
    def get_trade_date_range(start_date: str, end_date: str) -> List[str]:
        """
        获取日期范围内的所有交易日

        Args:
            start_date: 开始日期（YYYY-MM-DD）
            end_date: 结束日期（YYYY-MM-DD）

        Returns:
            List[str]: 交易日列表
        """
        trading_days = []
        current = datetime.strptime(start_date, '%Y-%m-%d')
        end = datetime.strptime(end_date, '%Y-%m-%d')

        while current <= end:
            if TimeUtils.is_trading_day(current):
                trading_days.append(current.strftime('%Y-%m-%d'))
            current += timedelta(days=1)

        return trading_days

    @staticmethod
    def is_trading_time(current_time: Optional[datetime] = None) -> bool:
        """
        判断是否在交易时间段内

        Args:
            current_time: 当前时间，默认为当前时间

        Returns:
            bool: 是否在交易时间内
        """
        if current_time is None:
            current_time = datetime.now()

        # A股交易时间段
        morning_start = current_time.replace(hour=9, minute=30, second=0, microsecond=0)
        morning_end = current_time.replace(hour=11, minute=30, second=0, microsecond=0)
        afternoon_start = current_time.replace(hour=13, minute=0, second=0, microsecond=0)
        afternoon_end = current_time.replace(hour=15, minute=0, second=0, microsecond=0)

        return (morning_start <= current_time <= morning_end or
                afternoon_start <= current_time <= afternoon_end)

    @staticmethod
    def is_market_break_time(current_time: Optional[datetime] = None) -> bool:
        """
        判断是否在午休时间

        Args:
            current_time: 当前时间，默认为当前时间

        Returns:
            bool: 是否在午休时间
        """
        if current_time is None:
            current_time = datetime.now()

        break_start = current_time.replace(hour=11, minute=30, second=0, microsecond=0)
        break_end = current_time.replace(hour=13, minute=0, second=0, microsecond=0)

        return break_start <= current_time < break_end

    @staticmethod
    def get_next_execution_time(time_str: str, current_time: Optional[datetime] = None) -> datetime:
        """
        获取下一个执行时间

        Args:
            time_str: 时间字符串（HH:MM:SS）
            current_time: 当前时间，默认为当前时间

        Returns:
            datetime: 下一个执行时间
        """
        if current_time is None:
            current_time = datetime.now()

        hours, minutes, seconds = map(int, time_str.split(':'))
        target_time = current_time.replace(
            hour=hours,
            minute=minutes,
            second=seconds,
            microsecond=0
        )

        # 如果目标时间已过，则设置为下一个交易日
        if target_time <= current_time:
            target_time = TimeUtils.get_next_trading_day(target_time, 1)
            target_time = target_time.replace(
                hour=hours,
                minute=minutes,
                second=seconds,
                microsecond=0
            )

        # 如果不是交易日，继续查找下一个交易日
        while not TimeUtils.is_trading_day(target_time):
            target_time = TimeUtils.get_next_trading_day(target_time, 1)
            target_time = target_time.replace(
                hour=hours,
                minute=minutes,
                second=seconds,
                microsecond=0
            )

        return target_time

    @staticmethod
    def parse_time_str(time_str: str) -> Tuple[int, int, int]:
        """
        解析时间字符串

        Args:
            time_str: 时间字符串（HH:MM:SS）

        Returns:
            Tuple[int, int, int]: (小时, 分钟, 秒)
        """
        parts = time_str.split(':')
        if len(parts) != 3:
            raise ValueError(f"Invalid time format: {time_str}")

        hours = int(parts[0])
        minutes = int(parts[1])
        seconds = int(parts[2])

        if not (0 <= hours <= 23 and 0 <= minutes <= 59 and 0 <= seconds <= 59):
            raise ValueError(f"Invalid time values: {time_str}")

        return hours, minutes, seconds

    @staticmethod
    def format_duration(seconds: int) -> str:
        """
        格式化时长

        Args:
            seconds: 秒数

        Returns:
            str: 格式化的时长字符串
        """
        if seconds < 60:
            return f"{seconds}秒"
        elif seconds < 3600:
            minutes = seconds // 60
            return f"{minutes}分钟"
        else:
            hours = seconds // 3600
            minutes = (seconds % 3600) // 60
            return f"{hours}小时{minutes}分钟"

    @staticmethod
    def wait_until_time(target_time: datetime, check_interval: int = 60):
        """
        等待直到指定时间

        Args:
            target_time: 目标时间
            check_interval: 检查间隔（秒）
        """
        now = datetime.now()
        if target_time <= now:
            logger.warning(f"Target time {target_time} is in the past")
            return

        wait_seconds = int((target_time - now).total_seconds())
        wait_str = TimeUtils.format_duration(wait_seconds)

        logger.info(f"Waiting {wait_str} until {target_time.strftime('%Y-%m-%d %H:%M:%S')}")

        while datetime.now() < target_time:
            time.sleep(check_interval)

            # 检查是否已经到达目标时间
            remaining = int((target_time - datetime.now()).total_seconds())
            if remaining <= 0:
                break

            # 每分钟输出一次剩余时间
            if remaining % 60 == 0 and remaining > 0:
                logger.info(f"Remaining: {TimeUtils.format_duration(remaining)}")

        logger.info(f"Reached target time: {target_time.strftime('%Y-%m-%d %H:%M:%S')}")

    @staticmethod
    def get_current_trade_date() -> str:
        """
        获取当前交易日期

        Returns:
            str: 当前交易日期（YYYY-MM-DD）
        """
        now = datetime.now()

        # 如果是周末或节假日，返回前一个交易日
        if not TimeUtils.is_trading_day(now):
            last_trading_day = TimeUtils.get_next_trading_day(now, -1)
            return last_trading_day.strftime('%Y-%m-%d')

        # 如果在交易时间之前，返回前一个交易日
        if now.hour < 9:
            last_trading_day = TimeUtils.get_next_trading_day(now, -1)
            return last_trading_day.strftime('%Y-%m-%d')

        return now.strftime('%Y-%m-%d')

    @staticmethod
    def validate_push_time(push_deadline: str = "14:45:00",
                         current_time: Optional[datetime] = None) -> bool:
        """
        验证是否在推送截止时间之前

        Args:
            push_deadline: 推送截止时间（HH:MM:SS）
            current_time: 当前时间，默认为当前时间

        Returns:
            bool: 是否在截止时间之前
        """
        if current_time is None:
            current_time = datetime.now()

        try:
            hours, minutes, seconds = TimeUtils.parse_time_str(push_deadline)
            deadline = current_time.replace(
                hour=hours,
                minute=minutes,
                second=seconds,
                microsecond=0
            )

            return current_time < deadline

        except ValueError as e:
            logger.error(f"Invalid push deadline format: {e}")
            return False

    @staticmethod
    def time_to_deadline(push_deadline: str = "14:45:00",
                        current_time: Optional[datetime] = None) -> int:
        """
        计算距离推送截止时间的剩余秒数

        Args:
            push_deadline: 推送截止时间（HH:MM:SS）
            current_time: 当前时间，默认为当前时间

        Returns:
            int: 剩余秒数，如果已超时则返回0
        """
        if current_time is None:
            current_time = datetime.now()

        try:
            hours, minutes, seconds = TimeUtils.parse_time_str(push_deadline)
            deadline = current_time.replace(
                hour=hours,
                minute=minutes,
                second=seconds,
                microsecond=0
            )

            if current_time >= deadline:
                return 0

            return int((deadline - current_time).total_seconds())

        except ValueError as e:
            logger.error(f"Invalid push deadline format: {e}")
            return 0

    @staticmethod
    def get_earnings_season_dates(month: int) -> Tuple[str, str]:
        """
        获取业绩期日期范围

        Args:
            month: 月份（1-12）

        Returns:
            Tuple[str, str]: (开始日期, 结束日期)
        """
        earnings_schedule = {
            1: ('01-01', '01-31'),    # 一季报
            4: ('04-01', '04-30'),    # 年报+一季报
            7: ('07-01', '08-15'),    # 中报
            8: ('07-01', '08-15'),    # 中报延续
            10: ('10-01', '10-31')    # 三季报
        }

        if month not in earnings_schedule:
            return None, None

        return earnings_schedule[month]

    @staticmethod
    def is_earnings_season(current_time: Optional[datetime] = None) -> bool:
        """
        判断是否在业绩期

        Args:
            current_time: 当前时间，默认为当前时间

        Returns:
            bool: 是否在业绩期
        """
        if current_time is None:
            current_time = datetime.now()

        start_end = TimeUtils.get_earnings_season_dates(current_time.month)
        if not start_end or start_end[0] is None:
            return False

        start_str, end_str = start_end
        start_date = current_time.replace(
            month=current_time.month,
            day=int(start_str.split('-')[1])
        )
        end_date = current_time.replace(
            month=current_time.month,
            day=int(end_str.split('-')[1])
        )

        # 处理跨月情况
        if start_str.split('-')[0] != end_str.split('-')[0]:
            if end_date < start_date:
                # 跨到下个月
                if current_time.month == 12:
                    end_date = end_date.replace(year=current_time.year + 1, month=1)
                else:
                    end_date = end_date.replace(month=current_time.month + 1)

        return start_date <= current_time <= end_date


# 全局时间工具实例
time_utils = TimeUtils()
