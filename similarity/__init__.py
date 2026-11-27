"""初中数学：相似三角形的计算、判定与练习纸生成。"""

from .geometry import (
    aa_similar,
    area_ratio,
    format_number,
    missing_side,
    perimeter_ratio,
    sas_similar,
    scale_sides,
    sss_similar,
    third_angle,
    validate_sides,
    volume_ratio,
)
from .questions import Question, TriangleFigure, make_questions
from .render import render_demo, render_sheet, render_triangle

__version__ = "0.1.0"

__all__ = [
    "__version__",
    "Question",
    "TriangleFigure",
    "aa_similar",
    "area_ratio",
    "format_number",
    "make_questions",
    "missing_side",
    "perimeter_ratio",
    "render_demo",
    "render_sheet",
    "render_triangle",
    "sas_similar",
    "scale_sides",
    "sss_similar",
    "third_angle",
    "validate_sides",
    "volume_ratio",
]
