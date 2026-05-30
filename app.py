# -*- coding: utf-8 -*-
"""
导线测量计算助手 — Streamlit 网页版入口。

运行（需 Python 3.8+）：
  streamlit run app.py

云服务器部署示例：
  streamlit run app.py --server.address 0.0.0.0 --server.port 8501
"""

import sys
import os

if sys.version_info < (3, 8):
    sys.stderr.write(
        u"\u9519\u8bef\uff1a\u672c\u7a0b\u5e8f\u9700\u8981 Python 3.8 \u6216\u66f4\u9ad8\u7248\u672c\u3002"
        u"\u5f53\u524d\u7248\u672c: {0}\n".format(sys.version)
    )
    sys.exit(1)

# 将项目根目录加入路径，便于部署与本地运行
_ROOT = os.path.dirname(os.path.abspath(__file__))
if _ROOT not in sys.path:
    sys.path.insert(0, _ROOT)

import streamlit as st

from core.angle_utils import AngleUtils
from core.calculations import (
    compute_2c,
    compute_angle_closure,
    compute_coordinate_traverse,
    compute_horizontal_distance,
)
from export.excel_export import build_excel_bytes
from export.pdf_export import build_pdf_bytes
from ui.components import (
    format_angle,
    init_session_state,
    load_css,
    metric_card,
    render_header,
    render_theme_toggle,
    status_badge,
)


def _rerun():
    """兼容不同 Streamlit 版本的重跑 API。"""
    if hasattr(st, "rerun"):
        st.rerun()
    else:
        st.experimental_rerun()


# ---------- 页面配置（移动端友好） ----------
st.set_page_config(
    page_title=u"\u5bfc\u7ebf\u6d4b\u91cf\u8ba1\u7b97\u52a9\u624b",
    page_icon=u"\U0001f4cf",
    layout="wide",
    initial_sidebar_state="collapsed",
)

init_session_state()
render_header()
dark = render_theme_toggle()
load_css(dark_mode=dark)


# ---------- Tab ① 测量计算 ----------
def tab_measure():
    st.markdown(
        u'<p class="section-hint">\u8f93\u5165\u76d8\u5de6\u3001\u76d8\u53f3\u89d2\u4e0e\u659c\u8ddd\u3001\u7ad6\u76f4\u89d2\uff0c\u81ea\u52a8\u8ba1\u7b972C\u3001\u5e73\u5747\u65b9\u5411\u4e0e\u6c34\u5e73\u8ddd\u79bb\u3002</p>',
        unsafe_allow_html=True,
    )

    c1, c2 = st.columns(2)
    with c1:
        left_str = st.text_input(
            u"\u76d8\u5de6\u89d2\uff08\u5ea6\u5206\u79d2\uff09",
            placeholder=u"120\xb030\u203215\u2033",
            key="inp_left",
        )
        slope = st.number_input(
            u"\u659c\u8ddd S\uff08\u7c73\uff09",
            min_value=0.0,
            value=100.0,
            step=0.001,
            format="%.4f",
            key="inp_slope",
        )
    with c2:
        right_str = st.text_input(
            u"\u76d8\u53f3\u89d2\uff08\u5ea6\u5206\u79d2\uff09",
            placeholder=u"300\xb030\u203215\u2033",
            key="inp_right",
        )
        vert_str = st.text_input(
            u"\u7ad6\u76f4\u89d2\uff08\u5ea6\u5206\u79d2\uff09",
            placeholder=u"90\xb000\u203200\u2033",
            key="inp_vert",
        )

    if st.button(u"\u8ba1\u7b97\u6d4b\u91cf\u6210\u679c", type="primary", use_container_width=True):
        left = AngleUtils.parse(left_str)
        right = AngleUtils.parse(right_str)
        vert = AngleUtils.parse(vert_str)
        if left is None or right is None:
            st.error(u"\u8bf7\u8f93\u5165\u6709\u6548\u7684\u76d8\u5de6\u3001\u76d8\u53f3\u89d2")
            return
        st.session_state.two_c = compute_2c(left, right)
        if vert is not None and slope > 0:
            st.session_state.measure_dist = compute_horizontal_distance(slope, vert)
        else:
            st.session_state.measure_dist = None
            if vert is None:
                st.warning(u"\u672a\u8f93\u5165\u7ad6\u76f4\u89d2\uff0c\u4ec5\u8ba1\u7b972C\u4e0e\u5e73\u5747\u65b9\u5411")

    if st.session_state.two_c:
        tc = st.session_state.two_c
        metric_card(u"2C \u4e0e\u5e73\u5747\u65b9\u5411", [
            (u"\u76d8\u5de6", format_angle(tc.left_deg)),
            (u"\u76d8\u53f3", format_angle(tc.right_deg)),
            (u"2C", format_angle(tc.two_c_deg)),
            (u"\u5e73\u5747\u65b9\u5411", format_angle(tc.avg_direction_deg)),
            (u"\u8ba1\u7b97\u8bf4\u660e", tc.formula_note),
        ])

    if st.session_state.measure_dist:
        hd = st.session_state.measure_dist
        metric_card(u"\u6c34\u5e73\u8ddd\u79bb D = S \xd7 cos(\u7ad6\u76f4\u89d2)", [
            (u"\u659c\u8ddd S", u"{0:.4f} m".format(hd.slope_dist)),
            (u"\u7ad6\u76f4\u89d2", format_angle(hd.vertical_angle_deg)),
            (u"\u6c34\u5e73\u8ddd\u79bb D", u"{0:.4f} m".format(hd.horizontal_dist)),
        ])


# ---------- Tab ② 角度闭合差 ----------
def tab_angle_closure():
    st.markdown(
        u'<p class="section-hint">f\u03b2 = \u03a3\u03b2 \u2212 (n\u22122)\xd7180\xb0\uff1b\u5141\u8bb8\u8bef\u5dee \xb140\u221an \u79d2\uff1bV\u03b2 = \u2212f\u03b2/n\u3002</p>',
        unsafe_allow_html=True,
    )

    col_a, col_b, col_c = st.columns([1, 1, 2])
    with col_a:
        if st.button(u"\u2795 \u589e\u52a0\u6d4b\u7ad9"):
            st.session_state.angle_rows += 1
            _rerun()
    with col_b:
        if st.button(u"\u2796 \u5220\u9664\u6d4b\u7ad9") and st.session_state.angle_rows > 3:
            st.session_state.angle_rows -= 1
            _rerun()

    n = st.session_state.angle_rows
    angle_inputs = []
    cols = st.columns(min(n, 3))
    for i in range(n):
        with cols[i % len(cols)]:
            val = st.text_input(
                u"\u6d4b\u7ad9 {0} \u5185\u89d2".format(i + 1),
                key="angle_in_{0}".format(i),
                placeholder=u"90\xb000\u203200\u2033",
            )
            angle_inputs.append(val)

    if st.button(u"\u8ba1\u7b97\u89d2\u5ea6\u95ed\u5408\u5dee\u4e0e\u5e73\u5dee", type="primary", use_container_width=True):
        angles = []
        for i, s in enumerate(angle_inputs):
            a = AngleUtils.parse(s)
            if a is None:
                st.error(u"\u6d4b\u7ad9 {0} \u89d2\u5ea6\u683c\u5f0f\u65e0\u6548".format(i + 1))
                return
            angles.append(a)
        if len(angles) < 3:
            st.error(u"\u81f3\u5c11 3 \u4e2a\u5185\u89d2")
            return
        try:
            st.session_state.angle_closure = compute_angle_closure(angles)
        except ValueError as e:
            st.error(str(e))
            return

    ac = st.session_state.angle_closure
    if ac:
        st.markdown(status_badge(not ac.is_exceeded), unsafe_allow_html=True)
        metric_card(u"\u95ed\u5408\u5dee\u6458\u8981", [
            (u"\u03a3\u03b2", format_angle(ac.sum_beta_deg)),
            (u"(n\u22122)\xd7180\xb0", format_angle(ac.theoretical_sum_deg)),
            (u"f\u03b2", format_angle(ac.f_beta_deg)),
            (u"\u5141\u8bb8\u95ed\u5408\u5dee", u"\xb1" + AngleUtils.format_from_seconds(ac.allowed_sec)),
            (u"V\u03b2\uff08\u6bcf\u89d2\uff09", format_angle(ac.v_beta_deg_each)),
        ])

        table_rows = []
        for i, (obs, adj) in enumerate(zip(ac.angles_deg, ac.adjusted_angles_deg), 1):
            table_rows.append({
                u"\u6d4b\u7ad9": i,
                u"\u89c2\u6d4b\u5185\u89d2": format_angle(obs),
                u"V\u03b2": format_angle(ac.v_beta_deg_each),
                u"\u5e73\u5dee\u540e\u5185\u89d2": format_angle(adj),
            })
        st.dataframe(table_rows, use_container_width=True, hide_index=True)


# ---------- Tab ③ 坐标计算 ----------
def tab_coordinate():
    st.markdown(
        u'<p class="section-hint">\u7531\u8d77\u59cb\u65b9\u4f4d\u89d2\u3001\u5e73\u5dee\u540e\u5185\u89d2\u4e0e\u8fb9\u957f\u63a8\u7b97\u5750\u6807\uff0c\u5e76\u6309\u8fb9\u957f\u5206\u914d\u5750\u6807\u95ed\u5408\u5dee\u3002</p>',
        unsafe_allow_html=True,
    )

    az0_str = st.text_input(
        u"\u8d77\u59cb\u65b9\u4f4d\u89d2",
        placeholder=u"45\xb000\u203200\u2033",
        key="inp_az0",
    )

    if st.session_state.angle_closure:
        if st.button(u"\u4ece\u89d2\u5ea6\u5e73\u5dee\u5bfc\u5165\u5185\u89d2"):
            lines = [format_angle(a) for a in st.session_state.angle_closure.adjusted_angles_deg]
            st.session_state.coord_betas_text = "\n".join(lines)
            _rerun()

    beta_default = st.session_state.get("coord_betas_text", "")
    dist_default = st.session_state.get("coord_dist_text", "")

    c1, c2 = st.columns(2)
    with c1:
        beta_text = st.text_area(
            u"\u6539\u6b63\u540e\u5185\u89d2\uff08\u6bcf\u884c\u4e00\u4e2a\uff09",
            value=beta_default,
            height=160,
            key="coord_betas_area",
        )
    with c2:
        dist_text = st.text_area(
            u"\u8fb9\u957f\uff08\u7c73\uff0c\u6bcf\u884c\u4e00\u4e2a\uff09",
            value=dist_default,
            height=160,
            key="coord_dist_area",
        )

    if st.button(u"\u8ba1\u7b97\u5750\u6807\u63a8\u7b97", type="primary", use_container_width=True):
        az0 = AngleUtils.parse(az0_str)
        if az0 is None:
            st.error(u"\u8d77\u59cb\u65b9\u4f4d\u89d2\u65e0\u6548")
            return
        betas = []
        for line in beta_text.strip().splitlines():
            line = line.strip()
            if not line:
                continue
            b = AngleUtils.parse(line)
            if b is None:
                st.error(u"\u5185\u89d2\u65e0\u6548: {0}".format(line))
                return
            betas.append(b)
        try:
            dists = [float(x.strip()) for x in dist_text.strip().splitlines() if x.strip()]
        except ValueError:
            st.error(u"\u8fb9\u957f\u987b\u4e3a\u6570\u5b57")
            return
        if len(betas) != len(dists):
            st.error(u"\u5185\u89d2\u884c\u6570\u987b\u4e0e\u8fb9\u957f\u884c\u6570\u76f8\u540c")
            return
        try:
            st.session_state.coordinate = compute_coordinate_traverse(az0, betas, dists)
        except ValueError as e:
            st.error(str(e))
            return

    cr = st.session_state.coordinate
    if cr:
        k_str = u"1/{0}".format(int(round(1 / cr.k))) if cr.k > 1e-12 else u"\u2014"
        metric_card(u"\u5750\u6807\u95ed\u5408\u5dee", [
            (u"fx", u"{0:.4f} m".format(cr.fx)),
            (u"fy", u"{0:.4f} m".format(cr.fy)),
            (u"\u5168\u957f\u95ed\u5408\u5dee f", u"{0:.4f} m".format(cr.f)),
            (u"\u03a3D", u"{0:.4f} m".format(cr.sum_d)),
            (u"\u76f8\u5bf9\u95ed\u5408\u5dee K", k_str),
        ])

        rows = []
        for leg in cr.legs:
            rows.append({
                u"\u8fb9\u53f7": leg.station,
                u"\u5185\u89d2\u03b2": format_angle(leg.interior_angle_deg),
                u"\u8fb9\u957fD(m)": round(leg.distance, 4),
                u"\u65b9\u4f4d\u89d2\u03b1": format_angle(leg.azimuth_deg),
                u"\u0394X": round(leg.delta_x, 4),
                u"\u0394Y": round(leg.delta_y, 4),
                u"V\u0394X": round(leg.v_delta_x, 4),
                u"V\u0394Y": round(leg.v_delta_y, 4),
                u"\u6539\u6b63\u540e\u0394X": round(leg.adj_delta_x, 4),
                u"\u6539\u6b63\u540e\u0394Y": round(leg.adj_delta_y, 4),
            })
        st.dataframe(rows, use_container_width=True, hide_index=True)


# ---------- Tab ④ 成果导出 ----------
def tab_export():
    st.markdown(
        u'<p class="section-hint">\u5c06\u5df2\u8ba1\u7b97\u6210\u679c\u5bfc\u51fa\u4e3a Excel \u6216 PDF\uff0c\u4e0b\u8f7d\u5230\u672c\u5730\u3002</p>',
        unsafe_allow_html=True,
    )

    has_any = any([
        st.session_state.two_c,
        st.session_state.measure_dist,
        st.session_state.angle_closure,
        st.session_state.coordinate,
    ])
    if not has_any:
        st.info(u"\u8bf7\u5148\u5728\u524d\u9762\u6807\u7b7e\u9875\u5b8c\u6210\u81f3\u5c11\u4e00\u9879\u8ba1\u7b97")
        return

    st.markdown(u"**已缓存成果：**")
    items = []
    if st.session_state.two_c:
        items.append(u"2C / \u5e73\u5747\u65b9\u5411")
    if st.session_state.measure_dist:
        items.append(u"\u6c34\u5e73\u8ddd\u79bb")
    if st.session_state.angle_closure:
        items.append(u"\u89d2\u5ea6\u95ed\u5408\u5dee")
    if st.session_state.coordinate:
        items.append(u"\u5750\u6807\u63a8\u7b97")
    st.markdown(u"\u3001".join(items))

    c1, c2 = st.columns(2)
    kwargs = dict(
        two_c=st.session_state.two_c,
        measure_dist=st.session_state.measure_dist,
        angle_closure=st.session_state.angle_closure,
        coordinate=st.session_state.coordinate,
    )

    with c1:
        try:
            xlsx = build_excel_bytes(**kwargs)
            st.download_button(
                label=u"\U0001f4e5 \u4e0b\u8f7d Excel",
                data=xlsx,
                file_name=u"\u5bfc\u7ebf\u6d4b\u91cf\u6210\u679c.xlsx",
                mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                use_container_width=True,
            )
        except Exception as e:
            st.error(u"Excel: {0}".format(e))

    with c2:
        try:
            pdf = build_pdf_bytes(**kwargs)
            st.download_button(
                label=u"\U0001f4e5 \u4e0b\u8f7d PDF",
                data=pdf,
                file_name=u"\u5bfc\u7ebf\u6d4b\u91cf\u6210\u679c.pdf",
                mime="application/pdf",
                use_container_width=True,
            )
        except Exception as e:
            st.error(u"PDF: {0}".format(e))


# ---------- 主 Tab 导航 ----------
tab1, tab2, tab3, tab4 = st.tabs([
    u"\u2460 \u6d4b\u91cf\u8ba1\u7b97",
    u"\u2461 \u89d2\u5ea6\u95ed\u5408\u5dee",
    u"\u2462 \u5750\u6807\u8ba1\u7b97",
    u"\u2463 \u6210\u679c\u5bfc\u51fa",
])

with tab1:
    tab_measure()
with tab2:
    tab_angle_closure()
with tab3:
    tab_coordinate()
with tab4:
    tab_export()
