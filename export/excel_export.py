# -*- coding: utf-8 -*-
"""Excel 成果导出（内存字节流，供 Streamlit 下载）。"""

import io
from datetime import datetime

try:
    from openpyxl import Workbook
    from openpyxl.styles import Alignment, Font
except ImportError:
    Workbook = None

from core.angle_utils import AngleUtils


def _style_header(ws, row, cols):
    for c in range(1, cols + 1):
        cell = ws.cell(row=row, column=c)
        cell.font = Font(bold=True)
        cell.alignment = Alignment(horizontal="center")


def build_excel_bytes(
    two_c=None,
    measure_dist=None,
    angle_closure=None,
    coordinate=None,
):
    """
    生成 Excel 文件字节流。
    :return: bytes
    """
    if Workbook is None:
        raise ImportError(u"\u8bf7\u5b89\u88c5 openpyxl: pip install openpyxl")

    wb = Workbook()
    if hasattr(wb, "remove"):
        wb.remove(wb.active)
    elif hasattr(wb, "remove_sheet") and wb.active:
        wb.remove_sheet(wb.active)

    ws0 = wb.create_sheet(u"\u8bf4\u660e", 0)
    ws0.append([u"\u5bfc\u7ebf\u6d4b\u91cf\u8ba1\u7b97\u52a9\u624b \u2014 \u6210\u679c\u62a5\u544a"])
    ws0.append([u"\u5bfc\u51fa\u65f6\u95f4", datetime.now().strftime("%Y-%m-%d %H:%M:%S")])

    if two_c:
        ws = wb.create_sheet("2C")
        ws.append([u"\u9879\u76ee", u"\u6570\u503c", u"\u8bf4\u660e"])
        _style_header(ws, 1, 3)
        ws.append([u"\u76d8\u5de6", AngleUtils.format_dms(two_c.left_deg), ""])
        ws.append([u"\u76d8\u53f3", AngleUtils.format_dms(two_c.right_deg), ""])
        ws.append([u"2C", AngleUtils.format_dms(two_c.two_c_deg), two_c.formula_note])
        ws.append([u"\u5e73\u5747\u65b9\u5411", AngleUtils.format_dms(two_c.avg_direction_deg), ""])

    if measure_dist:
        ws = wb.create_sheet(u"\u6c34\u5e73\u8ddd\u79bb")
        ws.append([u"\u659c\u8dddS(m)", u"\u7ad6\u76f4\u89d2", u"\u6c34\u5e73\u8ddd\u79bbD(m)"])
        _style_header(ws, 1, 3)
        ws.append([
            measure_dist.slope_dist,
            AngleUtils.format_dms(measure_dist.vertical_angle_deg),
            round(measure_dist.horizontal_dist, 4),
        ])

    if angle_closure:
        ac = angle_closure
        ws = wb.create_sheet(u"\u89d2\u5ea6\u95ed\u5408")
        ws.append([u"\u6d4b\u7ad9", u"\u89c2\u6d4b\u5185\u89d2", u"V\u03b2", u"\u5e73\u5dee\u540e\u5185\u89d2"])
        _style_header(ws, 1, 4)
        for i, (o, adj) in enumerate(zip(ac.angles_deg, ac.adjusted_angles_deg), 1):
            ws.append([
                i,
                AngleUtils.format_dms(o),
                AngleUtils.format_dms(ac.v_beta_deg_each),
                AngleUtils.format_dms(adj),
            ])
        ws.append([])
        ws.append([u"f\u03b2", AngleUtils.format_dms(ac.f_beta_deg)])
        ws.append([u"\u5141\u8bb8\u95ed\u5408\u5dee", AngleUtils.format_from_seconds(ac.allowed_sec)])
        ws.append([u"\u5224\u5b9a", u"\u8d85\u9650" if ac.is_exceeded else u"\u5408\u683c"])

    if coordinate:
        cr = coordinate
        ws = wb.create_sheet(u"\u5750\u6807\u63a8\u7b97")
        ws.append([
            u"\u8fb9\u53f7", u"\u5185\u89d2", u"D(m)", u"\u65b9\u4f4d\u89d2",
            u"\u0394X", u"\u0394Y", u"V\u0394X", u"V\u0394Y",
            u"\u6539\u6b63\u540e\u0394X", u"\u6539\u6b63\u540e\u0394Y",
        ])
        _style_header(ws, 1, 10)
        for i, leg in enumerate(cr.legs, 1):
            ws.append([
                i,
                AngleUtils.format_dms(leg.interior_angle_deg),
                leg.distance,
                AngleUtils.format_dms(leg.azimuth_deg),
                round(leg.delta_x, 4),
                round(leg.delta_y, 4),
                round(leg.v_delta_x, 4),
                round(leg.v_delta_y, 4),
                round(leg.adj_delta_x, 4),
                round(leg.adj_delta_y, 4),
            ])
        ws.append([])
        ws.append([u"fx", round(cr.fx, 4)])
        ws.append([u"fy", round(cr.fy, 4)])
        ws.append([u"f", round(cr.f, 4)])
        k_txt = "1/{0}".format(int(round(1 / cr.k))) if cr.k > 1e-12 else u"\u2014"
        ws.append([u"K", k_txt])

    buf = io.BytesIO()
    wb.save(buf)
    buf.seek(0)
    return buf.getvalue()
