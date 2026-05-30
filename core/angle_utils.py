# -*- coding: utf-8 -*-
"""
统一角度工具类 AngleUtils。

所有界面显示的角度（2C、平均方向、闭合差、改正数、方位角等）
均通过本类格式化为 度°分′秒″，禁止仅显示秒数。
"""

import re


class AngleUtils(object):
    """度分秒与十进制度互转、格式化显示。"""

    DEG_SYM = u"\xb0"      # °
    MIN_SYM = u"\u2032"    # ′
    SEC_SYM = u"\u2033"    # ″

    @staticmethod
    def dms_to_decimal(degrees, minutes=0, seconds=0):
        """
        度分秒转十进制度。
        :param degrees: 度（可带符号）
        :param minutes: 分
        :param seconds: 秒
        :return: 十进制度 float
        """
        sign = -1.0 if float(degrees) < 0 else 1.0
        abs_d = abs(float(degrees))
        return sign * (abs_d + float(minutes) / 60.0 + float(seconds) / 3600.0)

    @staticmethod
    def decimal_to_dms(decimal_deg):
        """
        十进制度转度分秒元组 (度, 分, 秒)。
        度可为负；分、秒为非负。
        """
        sign = -1 if decimal_deg < 0 else 1
        abs_deg = abs(float(decimal_deg))
        d = int(abs_deg)
        m_float = (abs_deg - d) * 60.0
        m = int(m_float)
        s = (m_float - m) * 60.0
        return sign * d, m, s

    @staticmethod
    def sec_to_decimal(seconds):
        """秒转十进制度。"""
        return float(seconds) / 3600.0

    @staticmethod
    def sec_to_dms(seconds):
        """
        秒转度分秒元组 (度, 分, 秒)。
        用于小角度改正数、2C 等以秒存储时的显示。
        """
        return AngleUtils.decimal_to_dms(AngleUtils.sec_to_decimal(seconds))

    @staticmethod
    def format_dms(decimal_deg, sec_precision=0):
        """
        格式化为测量习惯字符串：xxx°xx′xx″。
        自动处理负号，例如 -0°00′18″、-0°01′25″。
        :param decimal_deg: 十进制度
        :param sec_precision: 秒的小数位数，默认 0（整秒）
        """
        if decimal_deg is None:
            return u""
        val = float(decimal_deg)
        sign = u"-" if val < 0 else u""
        d, m, s = AngleUtils.decimal_to_dms(val)
        ad = abs(int(d))
        am = abs(int(m))
        asec = abs(s)
        if sec_precision <= 0:
            s_str = u"{:02.0f}".format(round(asec))
        else:
            s_str = u"{:0{width}.{prec}f}".format(
                asec, width=sec_precision + 3, prec=sec_precision
            )
        return u"{0}{1}{2}{3:02d}{4}{5}{6}".format(
            sign, ad, AngleUtils.DEG_SYM, am, AngleUtils.MIN_SYM, s_str, AngleUtils.SEC_SYM
        )

    @staticmethod
    def format_from_seconds(seconds, sec_precision=0):
        """将秒值直接格式化为度分秒显示。"""
        return AngleUtils.format_dms(AngleUtils.sec_to_decimal(seconds), sec_precision)

    @staticmethod
    def parse(text):
        """
        解析角度输入字符串。
        支持：120°30′15″、120.30.15、120 30 15、十进制度等。
        :return: 十进制度或 None
        """
        if text is None:
            return None
        text = str(text).strip()
        if not text:
            return None

        try:
            if re.match(r"^-?\d+(\.\d+)?$", text.replace(" ", "")):
                return float(text)
        except ValueError:
            pass

        normalized = (
            text.replace(u"\u5ea6", AngleUtils.DEG_SYM)
            .replace(u"\u5206", AngleUtils.MIN_SYM)
            .replace(u"\u79d2", AngleUtils.SEC_SYM)
            .replace("'", AngleUtils.MIN_SYM)
            .replace('"', AngleUtils.SEC_SYM)
            .replace(":", " ")
            .replace(";", " ")
        )

        m = re.match(
            r"^(-?\d+)\s*" + re.escape(AngleUtils.DEG_SYM) +
            r"\s*(\d+)\s*" + re.escape(AngleUtils.MIN_SYM) +
            r"\s*([\d.]+)\s*" + re.escape(AngleUtils.SEC_SYM) + r"?\s*$",
            normalized,
        )
        if m:
            return AngleUtils.dms_to_decimal(
                float(m.group(1)), float(m.group(2)), float(m.group(3))
            )

        m = re.match(r"^(-?\d+)\.(\d+)\.([\d.]+)$", text.replace(" ", ""))
        if m:
            return AngleUtils.dms_to_decimal(
                float(m.group(1)), float(m.group(2)), float(m.group(3))
            )

        parts = re.split(r"[\s\xb0\u2032\u2033]+", normalized)
        parts = [p for p in parts if p]
        if len(parts) >= 3:
            try:
                return AngleUtils.dms_to_decimal(
                    float(parts[0]), float(parts[1]), float(parts[2])
                )
            except ValueError:
                pass
        if len(parts) == 2:
            try:
                return AngleUtils.dms_to_decimal(float(parts[0]), float(parts[1]), 0)
            except ValueError:
                pass
        return None

    @staticmethod
    def normalize_azimuth(angle):
        """方位角归化到 [0, 360) 度。"""
        a = float(angle) % 360.0
        if a < 0:
            a += 360.0
        return a

    @staticmethod
    def deg_to_sec(decimal_deg):
        """十进制度转秒。"""
        return float(decimal_deg) * 3600.0
