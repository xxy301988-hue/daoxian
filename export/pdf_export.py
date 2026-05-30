# -*- coding: utf-8 -*-
"""PDF 成果导出（内存字节流）。"""

import io
from datetime import datetime

try:
    from reportlab.lib import colors
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
    from reportlab.lib.units import mm
    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.ttfonts import TTFont
    from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle
    HAS_REPORTLAB = True
except ImportError:
    HAS_REPORTLAB = False

from core.angle_utils import AngleUtils


def _register_chinese_font():
    """尝试注册系统中文字体，失败则使用 Helvetica。"""
    font_name = "Helvetica"
    candidates = [
        (r"C:\Windows\Fonts\msyh.ttc", "MSYaHei"),
        (r"C:\Windows\Fonts\simhei.ttf", "SimHei"),
        (r"C:\Windows\Fonts\simsun.ttc", "SimSun"),
        ("/usr/share/fonts/truetype/wqy/wqy-microhei.ttc", "WQY"),
        ("/System/Library/Fonts/PingFang.ttc", "PingFang"),
    ]
    for path, name in candidates:
        try:
            pdfmetrics.registerFont(TTFont(name, path))
            return name
        except Exception:
            continue
    return font_name


def build_pdf_bytes(
    two_c=None,
    measure_dist=None,
    angle_closure=None,
    coordinate=None,
):
    """
    生成 PDF 字节流。
    :return: bytes
    """
    if not HAS_REPORTLAB:
        raise ImportError(u"\u8bf7\u5b89\u88c5 reportlab: pip install reportlab")

    buf = io.BytesIO()
    font = _register_chinese_font()
    doc = SimpleDocTemplate(
        buf,
        pagesize=A4,
        leftMargin=18 * mm,
        rightMargin=18 * mm,
        topMargin=18 * mm,
        bottomMargin=18 * mm,
    )
    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        "TitleCN",
        parent=styles["Heading1"],
        fontName=font,
        fontSize=16,
        spaceAfter=8,
    )
    body_style = ParagraphStyle(
        "BodyCN",
        parent=styles["Normal"],
        fontName=font,
        fontSize=10,
        leading=14,
    )

    story = []
    story.append(Paragraph(u"\u5bfc\u7ebf\u6d4b\u91cf\u8ba1\u7b97\u52a9\u624b \u2014 \u6210\u679c\u62a5\u544a", title_style))
    story.append(Paragraph(
        u"\u5bfc\u51fa\u65f6\u95f4\uff1a{0}".format(datetime.now().strftime("%Y-%m-%d %H:%M:%S")),
        body_style,
    ))
    story.append(Spacer(1, 8))

    def add_table(title, rows):
        story.append(Paragraph(title, body_style))
        t = Table(rows, hAlign="LEFT")
        t.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#DFF2FC")),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.HexColor("#1a1a1a")),
            ("FONTNAME", (0, 0), (-1, -1), font),
            ("FONTSIZE", (0, 0), (-1, -1), 9),
            ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F7F9FC")]),
        ]))
        story.append(t)
        story.append(Spacer(1, 12))

    if two_c:
        add_table(u"\u2460 \u6d4b\u91cf\u8ba1\u7b97 / 2C", [
            [u"\u9879\u76ee", u"\u6570\u503c"],
            [u"\u76d8\u5de6", AngleUtils.format_dms(two_c.left_deg)],
            [u"\u76d8\u53f3", AngleUtils.format_dms(two_c.right_deg)],
            [u"2C", AngleUtils.format_dms(two_c.two_c_deg)],
            [u"\u5e73\u5747\u65b9\u5411", AngleUtils.format_dms(two_c.avg_direction_deg)],
        ])

    if measure_dist:
        add_table(u"\u2460 \u6c34\u5e73\u8ddd\u79bb", [
            [u"\u659c\u8ddd(m)", u"\u7ad6\u76f4\u89d2", u"D(m)"],
            [
                "{0:.4f}".format(measure_dist.slope_dist),
                AngleUtils.format_dms(measure_dist.vertical_angle_deg),
                "{0:.4f}".format(measure_dist.horizontal_dist),
            ],
        ])

    if angle_closure:
        ac = angle_closure
        rows = [[u"\u6d4b\u7ad9", u"\u89c2\u6d4b\u5185\u89d2", u"V\u03b2", u"\u5e73\u5dee\u540e"]]
        for i, (o, adj) in enumerate(zip(ac.angles_deg, ac.adjusted_angles_deg), 1):
            rows.append([
                str(i),
                AngleUtils.format_dms(o),
                AngleUtils.format_dms(ac.v_beta_deg_each),
                AngleUtils.format_dms(adj),
            ])
        rows.append([u"f\u03b2", AngleUtils.format_dms(ac.f_beta_deg), "", ""])
        rows.append([u"\u5224\u5b9a", u"\u8d85\u9650" if ac.is_exceeded else u"\u5408\u683c", "", ""])
        add_table(u"\u2461 \u89d2\u5ea6\u95ed\u5408\u5dee", rows)

    if coordinate:
        cr = coordinate
        rows = [[u"\u8fb9", u"\u03b1", u"D", u"\u0394X", u"\u0394Y"]]
        for i, leg in enumerate(cr.legs, 1):
            rows.append([
                str(i),
                AngleUtils.format_dms(leg.azimuth_deg),
                "{0:.3f}".format(leg.distance),
                "{0:.3f}".format(leg.adj_delta_x),
                "{0:.3f}".format(leg.adj_delta_y),
            ])
        k_txt = "1/{0}".format(int(round(1 / cr.k))) if cr.k > 1e-12 else u"\u2014"
        rows.append([u"fx/fy/f", "{0:.3f}".format(cr.fx), "{0:.3f}".format(cr.fy), "{0:.3f}".format(cr.f)])
        rows.append([u"K", k_txt, "", "", ""])
        add_table(u"\u2462 \u5750\u6807\u8ba1\u7b97", rows)

    doc.build(story)
    buf.seek(0)
    return buf.getvalue()
