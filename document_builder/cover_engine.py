from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal
from pathlib import Path
from typing import Iterable

from docx import Document
from docx.enum.section import WD_ORIENT
from docx.shared import Cm
from PIL import Image, ImageDraw, ImageFont

try:
    from django.utils import timezone
except Exception:  # pragma: no cover
    timezone = None


# -----------------------------------------------------------------------------
# SLS Stage 4.1 — Universal Cover Engine v7
# -----------------------------------------------------------------------------
# Єдиний корпоративний стандарт обкладинки SLS.
# Один рушій, один дизайн, різний набір блоків залежно від типу об'єкта:
# судова справа, разова послуга, досьє клієнта, договір, консультація.
# -----------------------------------------------------------------------------


@dataclass
class CoverBlock:
    title: str
    rows: list[tuple[str, str]] = field(default_factory=list)


@dataclass
class CoverData:
    document_kind: str
    main_number: str = ""
    left_title: str = "ДОСЬЄ"
    left_value: str = ""
    right_title: str = "ДОГОВІР"
    right_number: str = ""
    right_date: str = ""
    left_block_title: str = "ВІДОМОСТІ ПРО ДОГОВІР"
    left_block_rows: list[tuple[str, str]] = field(default_factory=list)
    right_block_title: str = "ДОСЬЄ КЛІЄНТА"
    right_block_rows: list[tuple[str, str]] = field(default_factory=list)
    main_block: CoverBlock = field(default_factory=lambda: CoverBlock("ОСНОВНІ ВІДОМОСТІ"))
    parties: list[tuple[str, str]] = field(default_factory=list)
    appeal: list[tuple[str, str]] = field(default_factory=list)
    cassation: list[tuple[str, str]] = field(default_factory=list)
    other_participants: list[tuple[str, str]] = field(default_factory=list)
    notes: str = ""
    is_case: bool = True
    output_folder_name: str = "00_Обкладинка"
    output_file_prefix: str = "Обкладинка"


class UniversalCoverEngine:
    W = 1654
    H = 2339

    WHITE = (255, 255, 255)
    BLACK = (0, 0, 0)
    DARK = (14, 14, 14)
    GRID = (120, 120, 120)
    LIGHT = (248, 248, 248)

    FOOTER_LINES = [
        "80300, Львівська обл., м. Жовква,",
        "площа Вічева, 15/2",
        "☎ +38 (093) 64 65 607",
        "✉ stankolawyer@gmail.com",
    ]

    KIND_LABELS = {
        "case": "СУДОВА СПРАВА",
        "court_case": "СУДОВА СПРАВА",
        "single_service": "РАЗОВА ПОСЛУГА",
        "service": "РАЗОВА ПОСЛУГА",
        "client": "ДОСЬЄ КЛІЄНТА",
        "contract": "ДОГОВІР",
        "consultation": "КОНСУЛЬТАЦІЯ",
    }

    def __init__(self) -> None:
        self.img = Image.new("RGB", (self.W, self.H), self.WHITE)
        self.drawer = ImageDraw.Draw(self.img)

    # ------------------------------ fonts ----------------------------------
    @staticmethod
    def _try_font(paths: Iterable[str], size: int) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
        for path in paths:
            try:
                return ImageFont.truetype(path, size)
            except Exception:
                continue
        return ImageFont.load_default()

    def font(self, size: int, bold: bool = False, serif: bool = True):
        if serif:
            paths = [
                "C:/Windows/Fonts/timesbd.ttf" if bold else "C:/Windows/Fonts/times.ttf",
                "C:/Windows/Fonts/georgiab.ttf" if bold else "C:/Windows/Fonts/georgia.ttf",
                "/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf" if bold else "/usr/share/fonts/truetype/dejavu/DejaVuSerif.ttf",
            ]
        else:
            paths = [
                "C:/Windows/Fonts/arialbd.ttf" if bold else "C:/Windows/Fonts/arial.ttf",
                "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
            ]
        return self._try_font(paths, size)

    # ------------------------------ helpers --------------------------------
    @staticmethod
    def safe(value, default: str = "") -> str:
        if value is None:
            return default
        text = str(value).strip()
        return text if text else default

    @staticmethod
    def date(value) -> str:
        if not value:
            return ""
        try:
            return value.strftime("%d.%m.%Y")
        except Exception:
            return str(value)

    @staticmethod
    def money(value) -> str:
        if value is None or value == "":
            return ""
        try:
            amount = Decimal(value)
            if amount == amount.to_integral():
                return f"{int(amount)} грн"
            return f"{amount:.2f}".replace(".", ",") + " грн"
        except Exception:
            return f"{value} грн"

    def bbox(self, text: str, font):
        return self.drawer.textbbox((0, 0), str(text), font=font)

    def text_width(self, text: str, font) -> int:
        b = self.bbox(text, font)
        return b[2] - b[0]

    def text_height(self, text: str, font) -> int:
        b = self.bbox(text, font)
        return b[3] - b[1]

    def truncate(self, text: str, max_width: int, font) -> str:
        text = self.safe(text, "–")
        if self.text_width(text, font) <= max_width:
            return text
        while text and self.text_width(text + "…", font) > max_width:
            text = text[:-1]
        return (text + "…") if text else "…"

    def wrap_lines(self, text: str, font, max_width: int, max_lines: int = 2) -> list[str]:
        text = self.safe(text, "–").replace("\n", " ")
        words = text.split()
        lines: list[str] = []
        cur = ""
        for word in words:
            cand = f"{cur} {word}".strip()
            if self.text_width(cand, font) <= max_width:
                cur = cand
            else:
                if cur:
                    lines.append(cur)
                cur = word
                if len(lines) >= max_lines:
                    break
        if cur and len(lines) < max_lines:
            lines.append(cur)
        if not lines:
            lines = ["–"]
        if len(lines) == max_lines and " ".join(lines) != " ".join(words):
            lines[-1] = self.truncate(lines[-1], max_width, font)
        return lines[:max_lines]

    # ------------------------------ drawing primitives ---------------------
    def rect(self, x1, y1, x2, y2, outline=None, width=2, fill=None):
        self.drawer.rectangle([x1, y1, x2, y2], outline=outline or self.BLACK, width=width, fill=fill)

    def center_text(self, text: str, box, font, fill=None, line_gap=8):
        fill = fill or self.BLACK
        x1, y1, x2, y2 = box
        lines = str(text or "").split("\n")
        heights = [self.text_height(line, font) for line in lines]
        widths = [self.text_width(line, font) for line in lines]
        total_h = sum(heights) + max(0, len(lines) - 1) * line_gap
        y = y1 + ((y2 - y1) - total_h) / 2
        for line, w, h in zip(lines, widths, heights):
            x = x1 + ((x2 - x1) - w) / 2
            self.drawer.text((x, y), line, font=font, fill=fill)
            y += h + line_gap

    def left_text(self, text: str, xy, font, fill=None):
        self.drawer.text(xy, str(text or ""), font=font, fill=fill or self.BLACK)

    def title_bar(self, title: str, x: int, y: int, w: int, h: int = 50):
        self.rect(x, y, x + w, y + h, outline=self.BLACK, fill=self.BLACK, width=2)
        self.center_text(title, (x, y, x + w, y + h), self.font(28, True), self.WHITE)
        return y + h

    def draw_scales_icon(self, cx: int, cy: int, size: int, color=None, width: int | None = None):
        """Draw a compact vector Themis scales icon without relying on emoji fonts."""
        color = color or self.BLACK
        width = width or max(2, size // 22)
        top_y = cy - size // 2
        base_y = cy + size // 2
        beam_y = top_y + int(size * 0.26)
        stem_bottom = base_y - int(size * 0.18)
        pan_y = beam_y + int(size * 0.38)
        arm = int(size * 0.38)
        pan_w = int(size * 0.23)
        pan_h = int(size * 0.08)

        self.drawer.line([cx, top_y, cx, stem_bottom], fill=color, width=width)
        self.drawer.line([cx - arm, beam_y, cx + arm, beam_y], fill=color, width=width)
        self.drawer.ellipse([cx - width * 2, beam_y - width * 2, cx + width * 2, beam_y + width * 2], outline=color, width=width)
        self.drawer.line([cx - arm, beam_y, cx - arm - pan_w // 2, pan_y], fill=color, width=max(1, width - 1))
        self.drawer.line([cx - arm, beam_y, cx - arm + pan_w // 2, pan_y], fill=color, width=max(1, width - 1))
        self.drawer.arc([cx - arm - pan_w // 2, pan_y - pan_h, cx - arm + pan_w // 2, pan_y + pan_h], 0, 180, fill=color, width=width)
        self.drawer.line([cx + arm, beam_y, cx + arm - pan_w // 2, pan_y], fill=color, width=max(1, width - 1))
        self.drawer.line([cx + arm, beam_y, cx + arm + pan_w // 2, pan_y], fill=color, width=max(1, width - 1))
        self.drawer.arc([cx + arm - pan_w // 2, pan_y - pan_h, cx + arm + pan_w // 2, pan_y + pan_h], 0, 180, fill=color, width=width)
        self.drawer.line([cx - int(size * 0.18), stem_bottom, cx + int(size * 0.18), stem_bottom], fill=color, width=width)
        self.drawer.line([cx - int(size * 0.28), base_y, cx + int(size * 0.28), base_y], fill=color, width=width)

    def draw_document_icon(self, x: int, y: int, size: int, color=None, width: int | None = None):
        """Draw a simple vector document icon without relying on emoji fonts."""
        color = color or self.BLACK
        width = width or max(2, size // 18)
        fold = int(size * 0.28)
        self.drawer.rectangle([x, y, x + size, y + size], outline=color, width=width)
        self.drawer.line([x + size - fold, y, x + size, y + fold], fill=color, width=width)
        self.drawer.line([x + size - fold, y, x + size - fold, y + fold], fill=color, width=width)
        self.drawer.line([x + size - fold, y + fold, x + size, y + fold], fill=color, width=width)
        for i in range(3):
            yy = y + int(size * (0.38 + i * 0.16))
            self.drawer.line([x + int(size * 0.20), yy, x + int(size * 0.78), yy], fill=color, width=max(1, width - 1))

    def draw_logo_box(self, x: int, y: int, w: int, h: int):
        self.rect(x, y, x + w, y + h, outline=self.BLACK, fill=self.BLACK, width=2)
        cx = x + w // 2
        self.draw_scales_icon(cx, y + 62, 105, color=self.WHITE, width=5)
        self.center_text("SLS", (x + 12, y + 112, x + w - 12, y + 176), self.font(54, True), self.WHITE)
        self.center_text("- Stanko Legal System -", (x + 12, y + 172, x + w - 12, y + 218), self.font(20, True, serif=False), self.WHITE)
        self.center_text("LAW FIRM OF\nYURIY STANKO", (x + 12, y + h - 118, x + w - 12, y + h - 26), self.font(30, True, serif=False), self.WHITE, line_gap=4)

    def draw_title_icon(self, kind_key: str, cx: int, cy: int, size: int):
        kind_key = (kind_key or "").lower()
        if kind_key in {"case", "court_case"}:
            self.draw_scales_icon(cx, cy, size, color=self.BLACK, width=max(3, size // 18))
        elif kind_key in {"single_service", "service", "consultation", "contract"}:
            self.draw_document_icon(cx - size // 2, cy - size // 2, size, color=self.BLACK, width=max(3, size // 18))
        else:
            self.drawer.ellipse([cx - size // 3, cy - size // 2, cx + size // 3, cy + size // 6], outline=self.BLACK, width=max(3, size // 18))
            self.drawer.arc([cx - size // 2, cy - size // 10, cx + size // 2, cy + size // 2], 200, -20, fill=self.BLACK, width=max(3, size // 18))

    def draw_main_title(self, data: CoverData, box):
        x1, y1, x2, y2 = box
        raw_key = self.safe(data.document_kind).lower()
        kind = self._kind_text(data.document_kind)
        main = self.safe(data.main_number, "")
        f_kind = self.font(72, True)
        f_num = self.font(58, True)
        icon_size = 64
        gap = 18
        kind_w = self.text_width(kind, f_kind)
        kind_h = self.text_height(kind, f_kind)
        total_w = icon_size + gap + kind_w
        num_h = self.text_height(main, f_num) if main else 0
        total_h = max(icon_size, kind_h) + (18 + num_h if main else 0)
        top = y1 + ((y2 - y1) - total_h) / 2
        line_y = top + max(icon_size, kind_h) / 2
        start_x = x1 + ((x2 - x1) - total_w) / 2
        self.draw_title_icon(raw_key, int(start_x + icon_size / 2), int(line_y), icon_size)
        self.left_text(kind, (start_x + icon_size + gap, line_y - kind_h / 2 - 8), f_kind)
        if main:
            num_w = self.text_width(main, f_num)
            self.left_text(main, (x1 + ((x2 - x1) - num_w) / 2, top + max(icon_size, kind_h) + 12), f_num)

    def table_two_col(self, rows: list[tuple[str, str]], x: int, y: int, w: int, row_h: int, label_w: int, max_rows: int, value_lines: int = 3):
        """Draw a two-column information table with real row auto-height.

        v6: row height is calculated from BOTH the label and the value, so long
        labels/values are not clipped. Filled values are slightly larger and
        wrapped into 2–4 lines depending on the calling block.
        """
        f_label = self.font(24, True)
        f_value = self.font(28, False)
        label_step = 31
        value_step = 35
        for i in range(max_rows):
            label, value = rows[i] if i < len(rows) else ("", "")
            label_lines = self.wrap_lines(label or "", f_label, label_w - 30, 3) if label else []
            value_wrapped = self.wrap_lines(value, f_value, w - label_w - 44, value_lines)
            effective_h = max(
                row_h,
                24 + max(len(label_lines) * label_step, len(value_wrapped) * value_step),
            )
            y1 = y
            y2 = y1 + effective_h
            self.rect(x, y1, x + w, y2, outline=self.GRID, width=1, fill=self.WHITE)
            self.drawer.line([x + label_w, y1, x + label_w, y2], fill=self.GRID, width=1)
            if label_lines:
                ly = y1 + max(12, (effective_h - len(label_lines) * label_step) // 2)
                for line in label_lines:
                    self.left_text(line, (x + 20, ly), f_label)
                    ly += label_step
            start_y = y1 + max(10, (effective_h - len(value_wrapped) * value_step) // 2 - 2)
            for line in value_wrapped:
                self.left_text(line, (x + label_w + 22, start_y), f_value)
                start_y += value_step
            y = y2
        return y

    def header_value_box(self, x: int, y: int, w: int, h: int, title: str, rows: list[tuple[str, str]]):
        """Draw an upper summary box.

        v7: three-line service blocks are compacted so the client name remains
        inside the block and does not fall into the next section header.
        """
        self.title_bar(title, x, y, w, 52)
        body_y = y + 52
        self.rect(x, body_y, x + w, y + h, outline=self.BLACK, fill=self.WHITE, width=2)
        rows = rows[:3]
        compact = len(rows) >= 3
        f_l = self.font(21 if compact else 24)
        f_v = self.font(28 if compact else 33, True)
        top = body_y + (8 if compact else 18)
        usable_h = h - 52 - (16 if compact else 12)
        slot_h = max(68 if compact else 86, usable_h // max(1, len(rows) or 1))
        for idx, (label, value) in enumerate(rows):
            yy = top + idx * slot_h
            self.left_text(label, (x + 28, yy + (2 if compact else 0)), f_l)
            value_lines = self.wrap_lines(value or "–", f_v, w - 58, 1 if compact else 2)
            vy = yy + (27 if compact else 32)
            for line in value_lines:
                self.left_text(line, (x + 28, vy), f_v)
                vy += 32 if compact else 38
            if idx < len(rows) - 1:
                self.drawer.line([x + 28, yy + slot_h - 8, x + w - 28, yy + slot_h - 8], fill=self.GRID, width=1)

    def mini_stage_table(self, title: str, rows: list[tuple[str, str]], x: int, y: int, w: int, h: int = 154):
        """Draw appeal/cassation block.

        v7: includes the court name as the first column.
        """
        self.title_bar(title, x, y, w, 50)
        y += 50
        heads = [label for label, _ in rows] or ["Суд", "Дата подання", "Дата відкриття", "Дата рішення", "Результат"]
        values = [value for _, value in rows]
        if len(heads) < 5:
            # Backward compatibility for older data adapters.
            heads = ["Суд", "Дата подання", "Дата відкриття", "Дата рішення", "Результат"]
            values = ["–"] + values[:4]
        heads = heads[:5]
        values = (values + ["–"] * 5)[:5]
        widths = [int(w * 0.30), int(w * 0.17), int(w * 0.17), int(w * 0.17)]
        widths.append(w - sum(widths))
        f_head = self.font(20, True)
        f_val = self.font(23)
        xx = x
        for head, ww in zip(heads, widths):
            self.rect(xx, y, xx + ww, y + 40, outline=self.GRID, fill=self.WHITE, width=1)
            self.center_text(head, (xx, y, xx + ww, y + 40), f_head)
            xx += ww
        xx = x
        for value, ww in zip(values, widths):
            self.rect(xx, y + 40, xx + ww, y + 104, outline=self.GRID, fill=self.WHITE, width=1)
            max_lines = 2 if ww >= int(w * 0.25) else 1
            wrapped = self.wrap_lines(value or "–", f_val, ww - 12, max_lines)
            self.center_text("\n".join(wrapped), (xx + 5, y + 40, xx + ww - 5, y + 104), f_val, line_gap=2)
            xx += ww

    def participants_table(self, title: str, rows: list[tuple[str, str]], x: int, y: int, w: int, max_rows: int = 3, numbered: bool = False):
        self.title_bar(title, x, y, w, 50)
        y += 50
        row_h = 54
        if numbered:
            col1 = 80
            col2 = int(w * 0.62)
            headers = [("№", col1), ("Учасник", col2), ("Статус", w - col1 - col2)]
            f_head = self.font(22, True)
            f_text = self.font(25)
            xx = x
            for label, ww in headers:
                self.rect(xx, y, xx + ww, y + row_h, outline=self.GRID, fill=self.WHITE, width=1)
                self.center_text(label, (xx, y, xx + ww, y + row_h), f_head)
                xx += ww
            y += row_h
            for i in range(max_rows):
                name, status = rows[i] if i < len(rows) else ("", "")
                xx = x
                for j, (value, ww) in enumerate([(str(i + 1), col1), (name, col2), (status, w - col1 - col2)]):
                    self.rect(xx, y, xx + ww, y + row_h, outline=self.GRID, fill=self.WHITE, width=1)
                    if j == 0:
                        self.center_text(value, (xx, y, xx + ww, y + row_h), f_text)
                    else:
                        wrapped = self.wrap_lines(value or "–", f_text, ww - 24, 3)
                        ty = y + max(8, (row_h - len(wrapped) * 31) // 2)
                        for line in wrapped:
                            self.left_text(line, (xx + 12, ty), f_text)
                            ty += 31
                    xx += ww
                y += row_h
        else:
            label_w = 465
            return self.table_two_col(rows, x, y, w, row_h, label_w, max_rows, value_lines=3)
        return y

    def _kind_text(self, value: str) -> str:
        raw = self.safe(value).strip()
        key = raw.lower()
        return self.KIND_LABELS.get(key, raw if raw else "СУДОВА СПРАВА")

    def draw(self, data: CoverData) -> Image.Image:
        W, H = self.W, self.H
        M = 66
        full_w = W - 2 * M
        self.rect(16, 16, W - 16, H - 16, outline=self.BLACK, width=4)

        # Header
        self.drawer.line([M, 80, M + 210, 80], fill=self.BLACK, width=4)
        self.drawer.line([W - M - 210, 80, W - M, 80], fill=self.BLACK, width=4)
        self.center_text("АДВОКАТСЬКЕ БЮРО ЮРІЯ СТАНЬКА", (M + 215, 40, W - M - 215, 105), self.font(44, True))

        # Top composition: logo + dynamic title
        top_y = 135
        logo_w = 365
        title_x = M + logo_w + 24
        title_w = W - M - title_x
        top_h = 340
        self.draw_logo_box(M, top_y, logo_w, top_h)
        self.rect(title_x, top_y, title_x + title_w, top_y + top_h, outline=self.BLACK, fill=self.WHITE, width=4)
        self.draw_main_title(data, (title_x + 20, top_y + 20, title_x + title_w - 20, top_y + top_h - 20))

        # Two upper info blocks
        y = top_y + top_h + 34
        gap = 28
        half = (full_w - gap) // 2
        self.header_value_box(M, y, half, 285, data.left_block_title, data.left_block_rows)
        self.header_value_box(M + half + gap, y, half, 285, data.right_block_title, data.right_block_rows)

        # Main details
        y += 305
        self.title_bar(data.main_block.title, M, y, full_w, 52)
        y += 52
        main_rows = data.main_block.rows
        main_count = 9 if data.is_case else 7
        main_row_h = 58 if data.is_case else 64
        y = self.table_two_col(main_rows, M, y, full_w, main_row_h, 475, main_count, value_lines=3)
        y += 22

        if data.is_case:
            y = self.participants_table("СТОРОНИ СПРАВИ", data.parties, M, y, full_w, max_rows=3, numbered=False) + 22
            self.mini_stage_table("АПЕЛЯЦІЯ", data.appeal, M, y, full_w)
            y += 154 + 20
            self.mini_stage_table("КАСАЦІЯ", data.cassation, M, y, full_w)
            y += 154 + 18
        else:
            y = self.participants_table("УЧАСНИКИ", data.parties, M, y, full_w, max_rows=3, numbered=True) + 22
            self.title_bar("ПРИМІТКИ", M, y, full_w, 50)
            y += 50
            f_note = self.font(27)
            note_lines = self.wrap_lines(data.notes or "–", f_note, full_w - 48, 7)
            note_h = max(170, 30 + len(note_lines) * 35)
            self.rect(M, y, M + full_w, y + note_h, outline=self.GRID, fill=self.WHITE, width=1)
            for i, line in enumerate(note_lines):
                self.left_text(line, (M + 22, y + 18 + i * 35), f_note)
            y += note_h + 20

        # Footer only, no generation date
        footer_top = H - 170
        self.drawer.line([M, footer_top, W - M, footer_top], fill=self.BLACK, width=3)
        f_footer = self.font(21, True, serif=False)
        footer_text = "   |   ".join(self.FOOTER_LINES)
        self.center_text(footer_text, (M, footer_top + 18, W - M, H - 38), f_footer)
        return self.img

    def save_docx(self, image: Image.Image, output_path: Path) -> Path:
        image_path = output_path.with_suffix(".png")
        image.save(image_path, quality=96)
        doc = Document()
        section = doc.sections[0]
        section.orientation = WD_ORIENT.PORTRAIT
        section.page_width = Cm(21)
        section.page_height = Cm(29.7)
        section.top_margin = Cm(0)
        section.bottom_margin = Cm(0)
        section.left_margin = Cm(0)
        section.right_margin = Cm(0)
        paragraph = doc.add_paragraph()
        paragraph.paragraph_format.space_before = 0
        paragraph.paragraph_format.space_after = 0
        paragraph.alignment = 1
        paragraph.add_run().add_picture(str(image_path), width=Cm(21.0))
        doc.save(output_path)
        return output_path

    def render_docx(self, data: CoverData, folder_path: str | Path, code: str) -> Path:
        output_folder = Path(folder_path) / data.output_folder_name
        output_folder.mkdir(parents=True, exist_ok=True)
        safe_code = self.safe(code, "document").replace("/", "-").replace("\\", "-").replace(":", "-")
        output_path = output_folder / f"{data.output_file_prefix} {safe_code}.docx"
        image = self.draw(data)
        return self.save_docx(image, output_path)


# -----------------------------------------------------------------------------
# Data adapters
# -----------------------------------------------------------------------------


def _client_subject_name(client) -> str:
    if not client:
        return ""
    try:
        return client.subject_name()
    except Exception:
        return f"{getattr(client, 'last_name', '')} {getattr(client, 'first_name', '')} {getattr(client, 'middle_name', '')}".strip() or str(client)


def _intake_person_name(intake) -> str:
    try:
        return intake.person_full_name()
    except Exception:
        return f"{getattr(intake, 'last_name', '')} {getattr(intake, 'first_name', '')} {getattr(intake, 'middle_name', '')}".strip() or str(intake)


def _display(obj, method: str, field: str = "") -> str:
    try:
        return getattr(obj, method)()
    except Exception:
        return UniversalCoverEngine.safe(getattr(obj, field, ""))


def _contract_code(contract) -> str:
    if not contract:
        return ""
    for method in ("contract_code", "code"):
        try:
            return getattr(contract, method)()
        except Exception:
            pass
    return str(contract)


def _dossier_number(client) -> str:
    if not client:
        return ""
    try:
        return client.dossier_number()
    except Exception:
        return UniversalCoverEngine.safe(getattr(client, "client_number", ""))


def _participant_rows(case):
    rows = []
    try:
        qs = case.participants.all()
        for participant in qs:
            try:
                name = participant.participant_name()
            except Exception:
                name = str(participant)
            try:
                status = participant.procedural_status_display()
            except Exception:
                status = ""
            rows.append((name, status))
    except Exception:
        pass
    return rows


def _split_participants(participants: list[tuple[str, str]]):
    main_statuses = {"позивач", "відповідач", "третя особа", "заявник", "боржник", "стягувач", "скаржник", "потерпілий"}
    parties: list[tuple[str, str]] = []
    others: list[tuple[str, str]] = []
    for name, status in participants:
        s = (status or "").lower()
        if any(ms in s for ms in main_statuses) and len(parties) < 3:
            parties.append((status or "Учасник", name))
        else:
            others.append((name, status))
    return parties, others


def build_case_cover_data(case) -> CoverData:
    engine = UniversalCoverEngine
    client = getattr(case, "client", None)
    intake = getattr(case, "intake", None)
    contract = getattr(case, "contract", None)
    client_name = _client_subject_name(client) or _intake_person_name(intake)
    dossier = _dossier_number(client)
    contract_code = _contract_code(contract)
    contract_date = engine.date(getattr(contract, "contract_date", None)) if contract else ""
    service_code = ""
    service_date = ""
    if getattr(case, "case_type", "contract") == "service" and intake:
        try:
            service_code = intake.code()
        except Exception:
            service_code = str(intake)
        service_date = engine.date(getattr(intake, "date", None))

    participants = _participant_rows(case)
    parties, others = _split_participants(participants)
    if not parties and client_name:
        parties = [(_display(case, "get_status_display", "status") or "Клієнт", client_name)]

    category = _display(case, "get_category_display", "category")
    if category and not category.lower().endswith("справа"):
        category = f"{category} справа"

    return CoverData(
        document_kind="case",
        main_number=case.case_code() if hasattr(case, "case_code") else str(case),
        left_title="ДОСЬЄ",
        left_value=dossier,
        right_title="ДОГОВІР" if contract else "РАЗОВА ПОСЛУГА",
        right_number=contract_code or service_code,
        right_date=contract_date or service_date,
        left_block_title="ВІДОМОСТІ ПРО ДОГОВІР" if contract else "ВІДОМОСТІ ПРО РАЗОВУ ПОСЛУГУ",
        left_block_rows=[
            ("№ договору" if contract else "№ послуги", contract_code or service_code),
            ("Дата договору" if contract else "Дата послуги", contract_date or service_date),
        ],
        right_block_title="ДОСЬЄ КЛІЄНТА",
        right_block_rows=[
            ("№ досьє", dossier),
            ("Клієнт", client_name),
        ],
        main_block=CoverBlock(
            "ОСНОВНІ ВІДОМОСТІ",
            [
                ("Категорія справи", category),
                ("Номер судової справи", getattr(case, "court_case_number", "")),
                ("Предмет спору", getattr(case, "subject", "")),
                ("Суд", getattr(case, "court_name", "")),
                ("Суддя", getattr(case, "judge_name", "")),
                ("Дата ухвалення рішення", engine.date(getattr(case, "deadline", None))),
                ("Результат", _display(case, "get_result_display", "result") if getattr(case, "result", None) else ""),
                ("Дата завершення", engine.date(getattr(case, "date_closed", None))),
                ("Статус", _display(case, "get_archive_status_display", "archive_status")),
            ],
        ),
        parties=parties[:3],
        appeal=[
            ("Суд", getattr(case, "appeal_court_name", "")),
            ("Дата подання", engine.date(getattr(case, "appeal_filed_date", None))),
            ("Дата відкриття", engine.date(getattr(case, "appeal_open_date", None))),
            ("Дата рішення", engine.date(getattr(case, "appeal_review_date", None))),
            ("Результат", _display(case, "get_appeal_result_display", "appeal_result") if getattr(case, "appeal_result", None) else ""),
        ],
        cassation=[
            ("Суд", getattr(case, "cassation_court_name", "")),
            ("Дата подання", engine.date(getattr(case, "cassation_filed_date", None))),
            ("Дата відкриття", engine.date(getattr(case, "cassation_open_date", None))),
            ("Дата рішення", engine.date(getattr(case, "cassation_review_date", None))),
            ("Результат", _display(case, "get_cassation_result_display", "cassation_result") if getattr(case, "cassation_result", None) else ""),
        ],
        other_participants=others[:3],
        is_case=True,
        output_file_prefix="Обкладинка судової справи",
    )


def build_intake_cover_data(intake) -> CoverData:
    engine = UniversalCoverEngine
    client = getattr(intake, "client", None)
    client_name = _client_subject_name(client) or _intake_person_name(intake)
    dossier = _dossier_number(client)
    try:
        service_code = intake.code()
    except Exception:
        service_code = str(intake)
    service_date = engine.date(getattr(intake, "date", None))
    title = getattr(intake, "title", "") or getattr(intake, "description", "") or getattr(intake, "subject", "")
    contract = getattr(intake, "contract", None)
    contract_code = _contract_code(contract)
    contract_date = engine.date(getattr(contract, "contract_date", None)) if contract else ""

    return CoverData(
        document_kind="single_service",
        main_number=service_code,
        left_title="ПОСЛУГА",
        left_value=service_code,
        right_title="РАЗОВА ПОСЛУГА",
        right_number=service_code,
        right_date=service_date,
        left_block_title="ВІДОМОСТІ ПРО ДОГОВІР" if contract else "РАЗОВА ПОСЛУГА",
        left_block_rows=[
            ("№ договору" if contract else "№ послуги", contract_code or service_code),
            ("Дата договору" if contract else "Дата послуги", contract_date or service_date),
        ],
        right_block_title="РАЗОВА ПОСЛУГА",
        right_block_rows=[
            ("№ послуги", service_code),
            ("Вид послуги", _display(intake, "intake_type_display_extended", "intake_type")),
            ("Клієнт", client_name),
        ],
        main_block=CoverBlock(
            "ОСНОВНІ ВІДОМОСТІ",
            [
                ("Категорія", _display(intake, "intake_type_display_extended", "intake_type")),
                ("Предмет послуги", title),
                ("Виконавець", getattr(intake, "lawyer", "Юрій Станько")),
                ("Дата створення", service_date),
                ("Дата завершення", engine.date(getattr(intake, "date_closed", None) or getattr(intake, "completed_at", None))),
                ("Результат", _display(intake, "get_result_display", "result")),
                ("Статус", _display(intake, "get_status_display", "status")),
            ],
        ),
        parties=[
            (client_name, "Клієнт"),
        ],
        notes=getattr(intake, "note", "") or getattr(intake, "description", ""),
        is_case=False,
        output_file_prefix="Обкладинка разової послуги",
    )


def generate_case_cover(case, request=None):
    if not getattr(case, "folder_path", ""):
        raise ValueError("У судової справи немає папки")
    data = build_case_cover_data(case)
    code = case.case_code() if hasattr(case, "case_code") else str(case.pk)
    return UniversalCoverEngine().render_docx(data, case.folder_path, code)


def generate_intake_cover(intake, request=None):
    if not getattr(intake, "folder_path", ""):
        raise ValueError("У звернення немає папки")
    data = build_intake_cover_data(intake)
    code = intake.code() if hasattr(intake, "code") else str(intake.pk)
    return UniversalCoverEngine().render_docx(data, intake.folder_path, code)
