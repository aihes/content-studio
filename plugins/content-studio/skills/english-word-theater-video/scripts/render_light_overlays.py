#!/usr/bin/env python3
"""Render light dialogue subtitles and a final vocabulary word card."""

from __future__ import annotations

import argparse
import json
import textwrap
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont


FONT_REG = "/System/Library/Fonts/Supplemental/Arial Unicode.ttf"
FONT_BOLD = "/System/Library/Fonts/Supplemental/Arial Bold.ttf"
FONT_CN = "/System/Library/Fonts/STHeiti Medium.ttc"


def load_font(path: str, size: int) -> ImageFont.FreeTypeFont:
    try:
        return ImageFont.truetype(path, size)
    except OSError:
        return ImageFont.load_default()


def wrap_text(text: str, width: int) -> str:
    lines: list[str] = []
    for part in text.splitlines():
        if len(part) <= width:
            lines.append(part)
        else:
            lines.extend(textwrap.wrap(part, width=width))
    return "\n".join(lines)


def caption_overlay(path: Path, text: str, width: int, height: int, y: int) -> None:
    img = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    shadow = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    draw_shadow = ImageDraw.Draw(shadow)
    draw = ImageDraw.Draw(img)

    wrapped = wrap_text(text, 24)
    font_size = 40 if "\n" in wrapped or len(text) > 30 else 44
    caption_font = load_font(FONT_BOLD, font_size)
    bbox = draw.multiline_textbbox((0, 0), wrapped, font=caption_font, spacing=12, align="center")
    text_width = bbox[2] - bbox[0]
    x = (width - text_width) / 2

    draw_shadow.multiline_text(
        (x + 3, y + 5),
        wrapped,
        font=caption_font,
        fill=(0, 0, 0, 165),
        spacing=12,
        align="center",
        stroke_width=5,
        stroke_fill=(0, 0, 0, 105),
    )
    img.alpha_composite(shadow.filter(ImageFilter.GaussianBlur(2.4)))
    draw.multiline_text(
        (x, y),
        wrapped,
        font=caption_font,
        fill=(255, 250, 238, 245),
        spacing=12,
        align="center",
        stroke_width=2,
        stroke_fill=(34, 30, 26, 135),
    )
    img.save(path)


def word_card(
    path: Path,
    width: int,
    height: int,
    word: str,
    pronounce: str,
    ipa: str,
    meaning_cn: str,
    meaning_en: str,
) -> None:
    img = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)

    word_text = word.upper()
    word_lines = "\n".join(textwrap.wrap(word_text, width=13)) if len(word_text) > 14 else word_text
    is_phrase = len(word_text) > 14 or len(pronounce) > 22
    small = load_font(FONT_REG, 28)
    ipa_font = load_font(FONT_REG, 30 if is_phrase else 34)
    cn_font = load_font(FONT_CN, 31)
    word_font = load_font(FONT_BOLD, 48 if "\n" in word_lines else 58)
    phonetic_font = load_font(FONT_BOLD, 34 if is_phrase else 42)

    card_x, card_y = 38, int(height * (0.53 if is_phrase else 0.56875))
    card_w, card_h = width - 76, 500 if is_phrase else 402
    draw.rounded_rectangle(
        (card_x, card_y, card_x + card_w, card_y + card_h),
        radius=34,
        fill=(255, 252, 242, 232),
        outline=(35, 32, 28, 48),
        width=2,
    )
    draw.text((card_x + 38, card_y + 32), "Today's word", font=small, fill=(119, 88, 61, 245))
    draw.multiline_text((card_x + 38, card_y + 74), word_lines, font=word_font, fill=(34, 33, 31, 255), spacing=2)
    pronunciation_y = card_y + (186 if "\n" in word_lines else 154)
    pron_lines = wrap_text(f"pronounce: {pronounce}", 27 if is_phrase else 40)
    draw.multiline_text((card_x + 40, pronunciation_y), pron_lines, font=phonetic_font, fill=(222, 91, 52, 255), spacing=4)
    pron_bbox = draw.multiline_textbbox((card_x + 40, pronunciation_y), pron_lines, font=phonetic_font, spacing=4)
    ipa_y = pron_bbox[3] + 18
    draw.text((card_x + 42, ipa_y), f"IPA: {ipa}", font=ipa_font, fill=(72, 69, 63, 255))
    meaning_y = ipa_y + 60
    draw.rounded_rectangle((card_x + 38, meaning_y, card_x + card_w - 38, meaning_y + 72), radius=24, fill=(244, 236, 219, 236))
    draw.text((card_x + 66, meaning_y + 18), meaning_cn, font=cn_font, fill=(46, 42, 37, 255))
    draw.text((card_x + 66, meaning_y + 74), meaning_en, font=small, fill=(112, 96, 77, 255))
    img.save(path)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--out-dir", required=True)
    parser.add_argument("--dialogue-json", required=True, help='JSON list: [{"name":"dialog_01.png","text":"...","y":1040}]')
    parser.add_argument("--word", required=True)
    parser.add_argument("--pronounce", required=True)
    parser.add_argument("--ipa", required=True)
    parser.add_argument("--meaning-cn", required=True)
    parser.add_argument("--meaning-en", required=True)
    parser.add_argument("--width", type=int, default=720)
    parser.add_argument("--height", type=int, default=1280)
    args = parser.parse_args()

    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    dialogues = json.loads(args.dialogue_json)
    for item in dialogues:
        caption_overlay(out_dir / item["name"], item["text"], args.width, args.height, int(item.get("y", 1040)))

    word_card(
        out_dir / "word_card.png",
        args.width,
        args.height,
        args.word,
        args.pronounce,
        args.ipa,
        args.meaning_cn,
        args.meaning_en,
    )
    print(json.dumps({"ok": True, "out_dir": str(out_dir)}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
