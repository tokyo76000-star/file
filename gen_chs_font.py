#!/usr/bin/env python3
# -*- coding: utf-8 -*-
import os, subprocess
from PIL import Image, ImageDraw, ImageFont

def find_cjk_font():
    try:
        out = subprocess.check_output(["fc-list", ":lang=zh", "file"], text=True)
        for line in out.splitlines():
            p = line.split(":")[0].strip()
            if os.path.exists(p):
                return p
    except Exception:
        pass
    for root, _, files in os.walk("/usr/share/fonts"):
        for f in files:
            if any(k in f.lower() for k in ["wqy", "noto", "cjk", "droid", "zenhei"]):
                return os.path.join(root, f)
    raise FileNotFoundError("No CJK font found")

def measure_ref(font):
    min_l, min_t, max_r, max_b = 32, 32, 0, 0
    for ch in "国默盘永":
        tmp = Image.new("1", (32, 32), 0)
        ImageDraw.Draw(tmp).text((8, 8), ch, fill=1, font=font)
        bb = tmp.getbbox()
        if bb:
            min_l = min(min_l, bb[0])
            min_t = min(min_t, bb[1])
            max_r = max(max_r, bb[2])
            max_b = max(max_b, bb[3])
    if max_b <= min_t:
        return (0, 0, 14, 14)
    return (min_l - 8, min_t - 8, max_r - 8, max_b - 8)

def pick_font_and_offset(font_path):
    for size in (14, 13, 12):
        font = ImageFont.truetype(font_path, size)
        ref_l, ref_t, ref_r, ref_b = measure_ref(font)
        ref_w = ref_r - ref_l
        ref_h = ref_b - ref_t
        if ref_h <= 15 and ref_w <= 15:
            base_x = (16 - ref_w) // 2 - ref_l
            base_y = (16 - ref_h) // 2 - ref_t
            return font, base_x, base_y, size
    font = ImageFont.truetype(font_path, 12)
    ref_l, ref_t, ref_r, ref_b = measure_ref(font)
    base_x = (16 - (ref_r - ref_l)) // 2 - ref_l
    base_y = (16 - (ref_b - ref_t)) // 2 - ref_t
    return font, base_x, base_y, 12

def render_char(font, ch, base_x, base_y):
    tmp = Image.new("1", (32, 32), 0)
    ImageDraw.Draw(tmp).text((8, 8), ch, fill=1, font=font)
    bb = tmp.getbbox()
    if not bb:
        return [0] * 32

    dx = base_x - 8
    dy = base_y - 8

    # 兜底防裁切：确保每个字的真实像素完整落在 16x16 范围内
    if bb[3] + dy > 16:
        dy = 16 - bb[3]
    if bb[1] + dy < 0 and (bb[3] - bb[1]) <= 16:
        dy = -bb[1]
    if bb[2] + dx > 16:
        dx = 16 - bb[2]
    if bb[0] + dx < 0 and (bb[2] - bb[0]) <= 16:
        dx = -bb[0]

    pix = tmp.load()
    data = []
    for y in range(16):
        sy = y - dy
        b0, b1 = 0, 0
        if 0 <= sy < 32:
            for x in range(8):
                sx0 = x - dx
                if 0 <= sx0 < 32 and pix[sx0, sy]:
                    b0 |= (0x80 >> x)
                sx1 = x + 8 - dx
                if 0 <= sx1 < 32 and pix[sx1, sy]:
                    b1 |= (0x80 >> x)
        data.extend([b0, b1])
    return data

def dump_range(f, name, s_cp, e_cp, font, base_x, base_y):
    f.write(f"const unsigned char {name}[{(e_cp - s_cp + 1) * 32}] = {{\n")
    for cp in range(s_cp, e_cp + 1):
        raw = render_char(font, chr(cp), base_x, base_y)
        f.write("  " + ",".join(f"0x{b:02X}" for b in raw) + ",\n")
    f.write("};\n\n")

def main():
    font_path = find_cjk_font()
    font, base_x, base_y, size = pick_font_and_offset(font_path)
    print(f"Using font: {font_path}, size={size}, base_offset=({base_x}, {base_y})")
    out_path = os.path.join("src", "font_chs.c")
    with open(out_path, "w", encoding="utf-8") as f:
        dump_range(f, "chs_sym_glyphs", 0x3000, 0x30FF, font, base_x, base_y)
        dump_range(f, "chs_fw_glyphs", 0xFF00, 0xFF5E, font, base_x, base_y)
        dump_range(f, "chs_cjk_glyphs", 0x4E00, 0x9FA5, font, base_x, base_y)
        f.write("""const unsigned char* get_chs_glyph(unsigned int cp) {
    if (cp >= 0x4E00 && cp <= 0x9FA5) return &chs_cjk_glyphs[(cp - 0x4E00) * 32];
    if (cp >= 0x3000 && cp <= 0x30FF) return &chs_sym_glyphs[(cp - 0x3000) * 32];
    if (cp >= 0xFF00 && cp <= 0xFF5E) return &chs_fw_glyphs[(cp - 0xFF00) * 32];
    return 0;
}
""")
    print(f"Generated {out_path} successfully!")

if __name__ == "__main__":
    main()
