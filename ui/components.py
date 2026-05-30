# -*- coding: utf-8 -*-
"""
Streamlit 界面组件（仅负责展示，不含计算逻辑）。
"""

import os

import streamlit as st

from core.angle_utils import AngleUtils


def load_css(dark_mode=False):
    """注入自定义 CSS，并设置深色模式 data 属性。"""
    css_path = os.path.join(os.path.dirname(__file__), "styles.css")
    with open(css_path, "r", encoding="utf-8") as f:
        css = f.read()
    theme = "dark" if dark_mode else "light"
    st.markdown(
        u'<style>{0}</style><script>document.documentElement.setAttribute("data-theme","{1}");</script>'.format(
            css, theme
        ),
        unsafe_allow_html=True,
    )


def render_header():
    """页面顶部标题与副标题。"""
    st.markdown(
        u"""
        <div class="app-header">
          <h1>\U0001f4cf \u5bfc\u7ebf\u6d4b\u91cf\u8ba1\u7b97\u52a9\u624b</h1>
          <p class="subtitle">\u7528\u4e8e\u5bfc\u7ebf\u6d4b\u91cf\u3001\u89d2\u5ea6\u5e73\u5dee\u3001\u5750\u6807\u8ba1\u7b97\u4e0e\u6210\u679c\u5bfc\u51fa</p>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_theme_toggle():
    """深色模式开关。"""
    dark = st.toggle(u"\U0001f319 \u6df1\u8272\u6a21\u5f0f", value=st.session_state.get("dark_mode", False), key="dark_toggle")
    st.session_state.dark_mode = dark
    return dark


def metric_card(title, items):
    """
    渲染结果卡片。
    :param title: 卡片标题
    :param items: [(标签, 显示值), ...]
    """
    rows_html = ""
    for label, value in items:
        rows_html += u"""
        <div class="metric-item">
          <label>{0}</label>
          <div class="value">{1}</div>
        </div>
        """.format(label, value)
    st.markdown(
        u'<div class="result-card"><h3>{0}</h3><div class="metric-row">{1}</div></div>'.format(
            title, rows_html
        ),
        unsafe_allow_html=True,
    )


def format_angle(decimal_deg, sec_precision=0):
    """统一角度显示（度分秒）。"""
    return AngleUtils.format_dms(decimal_deg, sec_precision)


def status_badge(is_ok):
    """合格 / 超限徽章 HTML。"""
    if is_ok:
        return u'<span class="badge-ok">\u2705 \u5408\u683c</span>'
    return u'<span class="badge-fail">\u274c \u8d85\u9650</span>'


def init_session_state():
    """初始化跨 Tab 共享的计算结果。"""
    defaults = {
        "two_c": None,
        "measure_dist": None,
        "angle_closure": None,
        "coordinate": None,
        "dark_mode": False,
        "angle_rows": 3,
    }
    for k, v in defaults.items():
        if k not in st.session_state:
            st.session_state[k] = v
