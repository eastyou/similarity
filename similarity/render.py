"""相似三角形的 HTML / SVG 渲染。"""

import html
import math
from typing import List, Sequence, Tuple

from .geometry import format_number, validate_sides
from .questions import Question, TriangleFigure, angle_labels

_KIND_LABELS = {
    "missing": "求对应边",
    "judge": "判断相似",
    "ratio": "周长比与面积比",
    "scale": "相似比缩放",
}

_SHEET_STYLE = """
@page { size: A4; margin: 14mm; }
* { box-sizing: border-box; }
body {
  margin: 0 auto;
  max-width: 780px;
  padding: 18px 20px 40px;
  font-family: "Songti SC", "Noto Serif CJK SC", "Microsoft YaHei", serif;
  color: #1c2733;
  background: #ffffff;
  line-height: 1.7;
}
header { border-bottom: 2px solid #2c5f8a; padding-bottom: 8px; margin-bottom: 18px; }
h1 { font-size: 22px; margin: 0 0 6px; color: #1d3f5c; }
.meta { margin: 0; font-size: 13px; color: #5a6b7b; }
.question {
  page-break-inside: avoid;
  break-inside: avoid;
  margin-bottom: 16px;
  padding: 12px 14px;
  border: 1px solid #cfdae4;
  border-radius: 6px;
  background: #fcfdff;
}
.question h2 { font-size: 15px; margin: 0 0 6px; color: #1d3f5c; }
.kind { font-size: 12px; color: #2c5f8a; font-weight: normal; margin-left: 6px; }
.prompt { margin: 0 0 6px; font-size: 14px; }
.figures { display: flex; flex-wrap: wrap; gap: 8px; margin: 4px 0 6px; }
.figure { flex: 1 1 240px; min-width: 220px; }
.lines div { height: 26px; border-bottom: 1px dashed #b6c3cf; }
.answers { margin-top: 26px; padding-top: 10px; border-top: 2px dashed #2c5f8a; }
.answers h2 { font-size: 18px; color: #1d3f5c; }
.answers ol { margin: 0; padding-left: 22px; font-size: 14px; }
.answers li { margin-bottom: 8px; }
.steps { color: #4a5a68; font-size: 13px; }
footer { margin-top: 24px; font-size: 12px; color: #7a8896; text-align: center; }
@media print {
  body { padding: 0; max-width: none; }
  .question { background: #ffffff; border-color: #aab8c5; }
}
"""

_DEMO_STYLE = """
* { box-sizing: border-box; }
body {
  margin: 0 auto;
  max-width: 960px;
  padding: 24px 20px 48px;
  font-family: "Songti SC", "Noto Serif CJK SC", "Microsoft YaHei", serif;
  color: #1c2733;
  background: #f3f6f9;
  line-height: 1.7;
}
h1 { font-size: 24px; color: #1d3f5c; margin: 0 0 8px; }
.lead { color: #55677a; margin: 0 0 20px; font-size: 14px; }
.cards { display: grid; grid-template-columns: repeat(auto-fit, minmax(260px, 1fr)); gap: 14px; }
.card {
  background: #ffffff;
  border: 1px solid #cfdae4;
  border-radius: 8px;
  padding: 14px 16px;
  page-break-inside: avoid;
}
.card h2 { font-size: 17px; color: #1d3f5c; margin: 0 0 6px; }
.card p { margin: 0 0 8px; font-size: 14px; }
.example {
  margin-top: 22px;
  background: #ffffff;
  border: 1px solid #cfdae4;
  border-radius: 8px;
  padding: 16px 18px;
}
.example h2 { font-size: 18px; color: #1d3f5c; margin: 0 0 8px; }
.proportion { font-size: 18px; color: #b5522f; margin: 8px 0; }
.example ol { margin: 0; padding-left: 22px; }
.example li { margin-bottom: 6px; }
.figures { display: flex; flex-wrap: wrap; gap: 12px; }
@media print {
  body { background: #ffffff; padding: 0; }
  .card, .example { border-color: #aab8c5; }
}
"""


def _escape(value: object) -> str:
    return html.escape(str(value), quote=True)


def _normalize(dx: float, dy: float) -> Tuple[float, float]:
    length = math.sqrt(dx * dx + dy * dy)
    if length <= 1e-9:
        return 0.0, -1.0
    return dx / length, dy / length


def render_triangle(figure: TriangleFigure, width: int = 300, height: int = 180) -> str:
    """把一组三边画成带边长与角标注的 SVG。"""
    if not isinstance(figure, TriangleFigure):
        raise ValueError("figure 必须是 TriangleFigure 对象")
    if isinstance(width, bool) or not isinstance(width, int) or width < 120:
        raise ValueError("SVG 宽度必须是至少 120 的整数")
    if isinstance(height, bool) or not isinstance(height, int) or height < 80:
        raise ValueError("SVG 高度必须是至少 80 的整数")
    sides = validate_sides(figure.sides)
    if figure.side_labels and len(figure.side_labels) != 3:
        raise ValueError("边长标注必须为空或恰好 3 个")
    if figure.angle_labels and len(figure.angle_labels) != 3:
        raise ValueError("角标注必须为空或恰好 3 个")

    first, second, third = sides
    x = (second * second + third * third - first * first) / (2.0 * third)
    y = math.sqrt(max(second * second - x * x, 0.0))
    points: List[Tuple[float, float]] = [(0.0, 0.0), (third, 0.0), (x, y)]

    xs = [point[0] for point in points]
    ys = [point[1] for point in points]
    min_x, max_x = min(xs), max(xs)
    min_y, max_y = min(ys), max(ys)
    span_x = max_x - min_x
    span_y = max_y - min_y
    if span_x <= 0 or span_y <= 0:
        raise ValueError("三角形退化，无法绘制")

    pad_x = 54.0
    pad_y = 32.0
    scale = min((width - 2.0 * pad_x) / span_x, (height - 2.0 * pad_y) / span_y)
    if scale <= 0:
        raise ValueError("画布尺寸过小，无法绘制三角形")

    def map_point(px: float, py: float) -> Tuple[float, float]:
        return (pad_x + (px - min_x) * scale, height - pad_y - (py - min_y) * scale)

    mapped = [map_point(point[0], point[1]) for point in points]
    center_x = sum(point[0] for point in mapped) / 3.0
    center_y = sum(point[1] for point in mapped) / 3.0

    polygon = " ".join("%.2f,%.2f" % point for point in mapped)
    parts: List[str] = [
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 %d %d" width="%d" height="%d"'
        ' role="img" aria-label="%s">' % (width, height, width, height, _escape("相似三角形示意图")),
        "<title>%s</title>" % _escape("相似三角形示意图"),
        '<polygon points="%s" fill="#eaf3fb" stroke="#2c5f8a" stroke-width="1.6" />' % polygon,
    ]

    if figure.side_labels:
        edge_indexes = [(1, 2), (2, 0), (0, 1)]
        for index, (left, right) in enumerate(edge_indexes):
            mid_x = (mapped[left][0] + mapped[right][0]) / 2.0
            mid_y = (mapped[left][1] + mapped[right][1]) / 2.0
            dx, dy = _normalize(mid_x - center_x, mid_y - center_y)
            text_x = mid_x + dx * 16.0
            text_y = mid_y + dy * 16.0
            parts.append(
                '<text x="%.2f" y="%.2f" text-anchor="middle" dominant-baseline="middle"'
                ' font-size="12" fill="#1d3f5c">%s</text>'
                % (text_x, text_y, _escape(figure.side_labels[index]))
            )

    vertex_names = ["A", "B", "C"]
    for index, (px, py) in enumerate(mapped):
        dx, dy = _normalize(px - center_x, py - center_y)
        if figure.angle_labels:
            label = figure.angle_labels[index]
        else:
            label = vertex_names[index]
        if label == "":
            continue
        text_x = px + dx * 22.0
        text_y = py + dy * 22.0
        parts.append(
            '<text x="%.2f" y="%.2f" text-anchor="middle" dominant-baseline="middle"'
            ' font-size="12" fill="#b5522f">%s</text>' % (text_x, text_y, _escape(label))
        )

    parts.append("</svg>")
    return "\n".join(parts)


def render_sheet(questions: Sequence[Question], answers: bool) -> str:
    """渲染 A4 练习纸，可选附答案页。"""
    if questions is None:
        raise ValueError("题目列表不能为空")
    if isinstance(questions, (str, bytes)):
        raise ValueError("题目列表必须是 Question 序列")
    try:
        items = list(questions)
    except TypeError:
        raise ValueError("题目列表必须是 Question 序列") from None
    if not isinstance(answers, bool):
        raise ValueError("answers 必须是布尔值")

    blocks: List[str] = []
    for index, question in enumerate(items):
        if not isinstance(question, Question):
            raise ValueError("第 %d 项不是 Question 对象" % (index + 1))
        kind_label = _KIND_LABELS.get(question.kind, question.kind)
        figures = "".join(
            '<div class="figure">%s</div>' % render_triangle(figure)
            for figure in question.figures
        )
        figures_block = '<div class="figures">%s</div>' % figures if figures else ""
        blocks.append(
            '<section class="question">'
            "<h2>%s. <span class=\"kind\">%s</span></h2>"
            '<p class="prompt">%s</p>'
            "%s"
            '<div class="lines"><div></div><div></div><div></div></div>'
            "</section>"
            % (index + 1, _escape(kind_label), _escape(question.prompt), figures_block)
        )

    answer_block = ""
    if answers and items:
        answer_items: List[str] = []
        for index, question in enumerate(items):
            steps = "；".join(question.steps)
            step_html = '<div class="steps">%s</div>' % _escape(steps) if steps else ""
            answer_items.append(
                "<li><strong>%d.</strong> %s%s</li>"
                % (index + 1, _escape(question.answer), step_html)
            )
        answer_block = (
            '<section class="answers"><h2>参考答案</h2><ol>%s</ol></section>'
            % "".join(answer_items)
        )

    return (
        "<!DOCTYPE html>\n"
        '<html lang="zh-CN">\n'
        "<head>\n"
        '<meta charset="utf-8" />\n'
        '<meta name="viewport" content="width=device-width, initial-scale=1" />\n'
        "<title>%s</title>\n"
        "<style>%s</style>\n"
        "</head>\n"
        "<body>\n"
        "<header>\n"
        "<h1>%s</h1>\n"
        '<p class="meta">共 %d 题　　姓名：______　　班级：______　　用时：______</p>\n'
        "</header>\n"
        "<main>\n%s\n</main>\n"
        "%s\n"
        "<footer>%s</footer>\n"
        "</body>\n"
        "</html>\n"
        % (
            _escape("相似三角形练习纸"),
            _SHEET_STYLE,
            _escape("相似三角形练习纸"),
            len(items),
            "\n".join(blocks),
            answer_block,
            _escape("相似三角形 · 初中数学练习"),
        )
    )


def _figure_from_angles(angles: Sequence[float], labels: Sequence[str]) -> TriangleFigure:
    sine = [math.sin(math.radians(angle)) for angle in angles]
    return TriangleFigure(
        sides=[value * 10.0 for value in sine],
        side_labels=[],
        angle_labels=[str(label) for label in labels],
    )


def render_demo() -> str:
    """渲染 AA / SAS / SSS 判定卡片与一个完整例题。"""
    aa_figure = _figure_from_angles(
        [50.0, 60.0, 70.0],
        ["∠A=50°", "∠B=60°", "∠C=70°"],
    )
    sas_sides = [3.0, 5.0, math.sqrt(19.0)]
    sas_figure = TriangleFigure(
        sides=sas_sides,
        side_labels=["3", "5", "√19"],
        angle_labels=["", "", "60°"],
    )
    sss_first = TriangleFigure(
        sides=[3.0, 4.0, 5.0],
        side_labels=["3", "4", "5"],
        angle_labels=angle_labels([3.0, 4.0, 5.0]),
    )
    sss_second = TriangleFigure(
        sides=[6.0, 8.0, 10.0],
        side_labels=["6", "8", "10"],
        angle_labels=angle_labels([6.0, 8.0, 10.0]),
    )
    example_first = TriangleFigure(
        sides=[3.0, 4.0, 5.0],
        side_labels=["a=3", "b=4", "c=5"],
        angle_labels=angle_labels([3.0, 4.0, 5.0]),
    )
    example_second = TriangleFigure(
        sides=[6.0, 8.0, 10.0],
        side_labels=["a′=6", "b′=?", "c′=?"],
        angle_labels=["A′", "B′", "C′"],
    )

    return (
        "<!DOCTYPE html>\n"
        '<html lang="zh-CN">\n'
        "<head>\n"
        '<meta charset="utf-8" />\n'
        '<meta name="viewport" content="width=device-width, initial-scale=1" />\n'
        "<title>%s</title>\n"
        "<style>%s</style>\n"
        "</head>\n"
        "<body>\n"
        "<h1>%s</h1>\n"
        '<p class="lead">%s</p>\n'
        '<div class="cards">\n'
        '<section class="card"><h2>AA 判定</h2><p>%s</p>%s</section>\n'
        '<section class="card"><h2>SAS 判定</h2><p>%s</p>%s</section>\n'
        '<section class="card"><h2>SSS 判定</h2><p>%s</p>%s%s</section>\n'
        "</div>\n"
        '<section class="example">\n'
        "<h2>%s</h2>\n"
        "<p>%s</p>\n"
        '<p class="proportion">%s</p>\n'
        '<div class="figures">%s%s</div>\n'
        "<ol>%s</ol>\n"
        "</section>\n"
        "</body>\n"
        "</html>\n"
        % (
            _escape("相似三角形判定与例题"),
            _DEMO_STYLE,
            _escape("相似三角形判定与例题"),
            _escape("三个判定方法各用一张卡片说明，最后给出一个求对应边的完整例题。"),
            _escape("两个角分别对应相等，则两个三角形相似。第三个角由内角和自动补足。"),
            render_triangle(aa_figure, 260, 170),
            _escape("两边对应成比例，且夹角相等，则两个三角形相似。"),
            render_triangle(sas_figure, 260, 170),
            _escape("三边对应成比例，则两个三角形相似。比较前先把三边排序。"),
            render_triangle(sss_first, 230, 160),
            render_triangle(sss_second, 230, 160),
            _escape("例题：已知 △ABC ∽ △A′B′C′，a = 3，b = 4，a′ = 6，求 b′。"),
            _escape("相似三角形对应边成比例，把已知量代入比例式即可求解。"),
            _escape("3 : 6 = 4 : b′"),
            render_triangle(example_first, 260, 170),
            render_triangle(example_second, 260, 170),
            "<li>%s</li><li>%s</li><li>%s</li>"
            % (
                _escape("写出比例式：a : a′ = b : b′。"),
                _escape("代入数据：3 : 6 = 4 : b′。"),
                _escape("交叉相乘得 3 × b′ = 24，所以 b′ = %s。" % format_number(8.0)),
            ),
        )
    )
