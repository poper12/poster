#!/usr/bin/env python3
"""
Banner Generator 10K Edition — Tags Polished (2025‑07‑03)

Adds:
  • Transparent pill tags with white outline & text
  • Smooth circular ends
  • Automatic wrapping when tags exceed panel width
  • All previous features (mode, ratio, crop, metadata…)

Run:
python banner_versatile.py \
  --cover "cover.jpg" \
  --title "Jujutsu Kaisen S2" \
  --synopsis "Yuji Itadori…" \
  --tags "Action, Shounen, MAPPA, 2024, Supernatural, Dark Fantasy" \
  --mode anime --ratio 16:9 --out banner.png
"""
import io, os, argparse, json
from urllib.parse import urlparse
from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageOps, ImageStat
import requests

# ─── Defaults & presets ────────────────────────────────────────────────────
MODES_DEFAULT_LOGO = {
    "anime":  "ANIME YUGEN",
    "manga":  "MANHWA WEEBS",
    "movie":  "MOVIE YUGEN",
    "game":   "GAME YUGEN",
    "novel":  "NOVEL YUGEN",
    "m18":    "Manhwa18cc",
    "kdrama": "Drama Heaven"
}
RATIOS          = {"16:9": (1920,1080), "4:5": (1440,1800), "1:1": (1080,1080), "2k": (2560,1440), "4k": (3840,2160)}

MARGIN_PCT      = 0.04     # outer margin ~4 %
GAP_PCT         = 0.02     # gap between panel & cover
LEFT_W_PCT      = 0.55     # text panel width
RADIUS          = 36
BLUR            = 25

TAG_FONT_SIZE   = 32
TITLE_FONT_SIZE = 72
SYN_FONT_SIZE   = 30

FONTS_DIR = "fonts"
GF = {
    "Poppins-Bold"    : "https://github.com/google/fonts/raw/main/ofl/poppins/Poppins-Bold.ttf",
    "Poppins-SemiBold": "https://github.com/google/fonts/raw/main/ofl/poppins/Poppins-SemiBold.ttf",
    "Poppins-Medium"  : "https://github.com/google/fonts/raw/main/ofl/poppins/Poppins-Medium.ttf",
}

# ─── Font helpers ───────────────────────────────────────────────────────────
def _ensure_fonts():
    os.makedirs(FONTS_DIR, exist_ok=True)
    for n, url in GF.items():
        path = os.path.join(FONTS_DIR, f"{n}.ttf")
        if not os.path.exists(path):
            try:
                print(f"↓ downloading font {n}")
                r = requests.get(url, timeout=20)
                r.raise_for_status()
                open(path, "wb").write(r.content)
            except Exception as e:
                print(f"⚠️  font {n} failed: {e}")

def _font(name: str, size: int):
    path = os.path.join(FONTS_DIR, f"{name}.ttf")
    return ImageFont.truetype(path, size) if os.path.exists(path) else ImageFont.load_default()

# ─── I/O ────────────────────────────────────────────────────────────────────
def _load_image(src: str):
    if urlparse(src).scheme in ("http", "https"):
        r = requests.get(src, headers={"User-Agent": "Mozilla/5.0"}, timeout=30)
        r.raise_for_status()
        return Image.open(io.BytesIO(r.content)).convert("RGBA")
    return Image.open(src).convert("RGBA")

# ─── Colour helpers ─────────────────────────────────────────────────────────
def _palette(img, k=4):
    small = img.resize((120, 120)).convert("RGB")
    pal = small.quantize(colors=k).getpalette()[: k * 3]
    cols = [(pal[i], pal[i+1], pal[i+2]) for i in range(0, len(pal), 3)]
    luma = sum(ImageStat.Stat(small).mean) / 3
    return cols, luma

# ─── Text utilities ─────────────────────────────────────────────────────────
def _wrap(draw, txt, font, max_w):
    words, lines, line = txt.split(), [], ""
    for w in words:
        t = f"{line} {w}".strip()
        if draw.textlength(t, font=font) <= max_w:
            line = t
        else:
            lines.append(line)
            line = w
    lines.append(line)
    return lines

def _fit_lines(draw, txt_paragraphs, font_name, pt, max_w, max_lines):
    f = _font(font_name, pt)
    lines = []
    for para in txt_paragraphs:
        if not para:
            lines.append("")
            continue
        lines.extend(_wrap(draw, para, f, max_w))
    if len(lines) > max_lines:
        lines = lines[:max_lines]
        if lines[-1] and not lines[-1].endswith("…"):
            lines[-1] = lines[-1][:-1] + "…"
    return lines, f

# ─── Drawing helpers ────────────────────────────────────────────────────────
def _shadow(img, box, radius, blur=8, spread=6, alpha=140):
    x0,y0,x1,y1 = map(int, box)
    w,h = x1-x0+spread*2, y1-y0+spread*2
    sh = Image.new("RGBA", (w,h), (0,0,0,0))
    d = ImageDraw.Draw(sh)
    d.rounded_rectangle((spread,spread,w-spread,h-spread), radius, fill=(0,0,0,alpha))
    sh = sh.filter(ImageFilter.GaussianBlur(blur))
    img.paste(sh, (x0-spread, y0-spread), sh)

def _blur_panel(img, box, radius, blur_amount=15):
    x0,y0,x1,y1 = map(int, box)
    area = img.crop((x0, y0, x1, y1))
    blurred = area.filter(ImageFilter.GaussianBlur(blur_amount))
    mask = Image.new("L", (x1-x0, y1-y0), 0)
    ImageDraw.Draw(mask).rounded_rectangle((0,0,mask.width,mask.height), radius, 255)
    img.paste(blurred, (x0, y0), mask)

def _draw_tags(draw, tags, x0, y0, font, max_w,
               pad_x=18, pad_y=8, gap=14, stroke=2):
    """
    Draws comma‑separated tags as transparent pills with white outline + text.
    Auto‑wraps to next line if tag exceeds max_w.
    Returns y‑coordinate just *after* the last tag row.
    """
    txt_color = (255,255,255)
    line_h    = font.getbbox("Ay")[3] + pad_y*2
    x, y = x0, y0
    for tag in tags:
        if not tag: continue
        bbox   = draw.textbbox((0,0), tag, font=font)
        tag_w  = bbox[2]-bbox[0] + pad_x*2
        tag_h  = line_h
        # Wrap if this tag would spill
        if x + tag_w > x0 + max_w:
            x  = x0
            y += line_h + gap
        tag_box = (x, y, x+tag_w, y+tag_h)
        radius  = tag_h // 2
        # Transparent fill, white outline
        draw.rounded_rectangle(tag_box, radius=radius,
                               outline=txt_color, width=stroke, fill=None)
        draw.text((x+pad_x, y+pad_y//2), tag, font=font, fill=txt_color)
        x += tag_w + gap
    return y + line_h

# ─── Core render ────────────────────────────────────────────────────────────
def render(cover_src, title, synopsis, out_file,
           tags=None, mode="manga", logo=None,
           ratio="4k", crop_mode="center", rating=None, chapter=None):

    # Normalize ratio to lowercase and handle variations
    ratio = ratio.lower().strip()
    
    # Handle common variations
    if ratio not in RATIOS:
        # Try to find close match
        if ratio in ["4k", "4096", "uhd"]:
            ratio = "4k"
        elif ratio in ["2k", "2560", "qhd"]:
            ratio = "2k"
        elif ratio in ["16:9", "1920x1080", "1920", "hd", "fhd"]:
            ratio = "16:9"
        elif ratio in ["1:1", "1080", "square"]:
            ratio = "1:1"
        elif ratio in ["4:5", "1440", "portrait"]:
            ratio = "4:5"
        else:
            # Default to 4k if unknown
            print(f"⚠️  Unknown ratio '{ratio}', defaulting to 4k")
            ratio = "4k"
    
    # Derived layout
    W,H      = RATIOS[ratio]
    MARGIN   = int(W*MARGIN_PCT)
    GAP      = int(W*GAP_PCT)
    LEFT_W   = int(W*LEFT_W_PCT)
    RIGHT_W  = W - LEFT_W - 2*MARGIN - GAP
    CONT_H   = H - 2*MARGIN
    PANEL_BOX= (MARGIN, MARGIN, MARGIN+LEFT_W, MARGIN+CONT_H)
    COVER_BOX= (MARGIN+LEFT_W+GAP, MARGIN, MARGIN+LEFT_W+GAP+RIGHT_W, MARGIN+CONT_H)
    PADDING  = int(W*0.02)

    synopsis = synopsis.strip()[:900] + ("…" if len(synopsis)>900 else "")
    cover    = _load_image(cover_src)
    _ensure_fonts()

    # Background
    pal,lum  = _palette(cover)
    accent   = pal[0]
    bg       = ImageOps.fit(cover, (W,H), Image.LANCZOS)
    bg       = bg.filter(ImageFilter.GaussianBlur(BLUR)).convert("RGBA")
    canvas   = Image.alpha_composite(bg, Image.new("RGBA",(W,H),(0,0,0,100)))

    # Cover
    cw,ch = COVER_BOX[2]-COVER_BOX[0], COVER_BOX[3]-COVER_BOX[1]
    fit   = ImageOps.fit(cover, (cw,ch), Image.LANCZOS,
                         centering=(0.5,0.3 if crop_mode=="top" else 0.5))
    _shadow(canvas, COVER_BOX, RADIUS)
    mask  = Image.new("L",(cw,ch),0)
    ImageDraw.Draw(mask).rounded_rectangle((0,0,cw,ch), RADIUS, 255)
    canvas.paste(fit, COVER_BOX[:2], mask)

    # Text panel
    _shadow(canvas, PANEL_BOX, RADIUS, blur=10, spread=6, alpha=110)
    _blur_panel(canvas, PANEL_BOX, RADIUS, blur_amount=20)
    draw = ImageDraw.Draw(canvas)

    inner_w = LEFT_W - 2*PADDING
    y = PANEL_BOX[1] + PADDING

    # Logo (with rating and chapter on right for kdrama)
    logo_text = logo or MODES_DEFAULT_LOGO.get(mode, "YUGEN")
    font_logo = _font("Poppins-SemiBold", 44)
    
    # Draw the main logo first
    logo_x = PANEL_BOX[0] + PADDING
    draw.text((logo_x + 2, y + 2), logo_text, font=font_logo, fill=(0, 0, 0, 180))
    draw.text((logo_x, y), logo_text, font=font_logo, fill=accent)
    
    y += font_logo.getbbox("Ay")[3] + 10  # Move down after logo with smaller gap
    
    # For ALL modes, add rating and chapter BELOW the logo (if provided)
    if rating or chapter:
        extra_info = []
        has_star = False
        
        if rating:
            extra_info.append(rating)  # Just the rating number
            has_star = True
        if chapter:
            extra_info.append(chapter)
        
        if extra_info:
            # Join with bullet separator
            info_text = " • ".join(extra_info)
            font_info = _font("Poppins-Medium", 36)
            
            # Draw on new line below logo
            info_x = PANEL_BOX[0] + PADDING
            
            # If there's a rating, draw a custom star before it
            if has_star:
                # Draw a 5-point star using polygon
                star_size = 28  # Star size in pixels
                star_x = info_x
                star_y = y + 8  # Vertically center with text
                
                # Calculate 5-point star coordinates
                import math
                def star_points(cx, cy, size):
                    """Generate points for a 5-point star"""
                    points = []
                    for i in range(10):
                        angle = math.pi / 2 + (2 * math.pi * i / 10)  # Start from top
                        r = size if i % 2 == 0 else size * 0.4  # Alternate between outer and inner radius
                        x = cx + r * math.cos(angle)
                        y = cy - r * math.sin(angle)
                        points.append((x, y))
                    return points
                
                star_coords = star_points(star_x + star_size/2, star_y + star_size/2, star_size/2)
                
                # Draw star with shadow
                shadow_coords = [(x + 2, y + 2) for x, y in star_coords]
                draw.polygon(shadow_coords, fill=(0, 0, 0, 100))
                
                # Draw star in gold/yellow color
                draw.polygon(star_coords, fill=(255, 215, 0))  # Gold color
                
                # Adjust text position to be after the star
                info_x = star_x + star_size + 8
            
            # Draw the rating/chapter text
            draw.text((info_x + 2, y + 2), info_text, font=font_info, fill=(0, 0, 0, 180))
            draw.text((info_x, y), info_text, font=font_info, fill=(255, 255, 255))
            
            y += font_info.getbbox("Ay")[3] + 16
    else:
        y += 26

    # Title
    title_lines, font_title = _fit_lines(draw, [title], "Poppins-Bold",
                                         TITLE_FONT_SIZE, inner_w, 3)
    for ln in title_lines:
        draw.text((PANEL_BOX[0]+PADDING+3, y+3), ln, font=font_title, fill=(0,0,0,200))
        draw.text((PANEL_BOX[0]+PADDING,   y),   ln, font=font_title, fill=(255,255,255))
        y += font_title.getbbox("Ay")[3] + 6
    y += 20

    # Tags
    if tags:
        tag_list   = [t.strip() for t in tags.split(",")]
        font_tag   = _font("Poppins-Medium", TAG_FONT_SIZE)
        y = _draw_tags(draw, tag_list, PANEL_BOX[0]+PADDING, y,
                       font_tag, max_w=inner_w)
        y += 24  # gap before synopsis

    # Synopsis
    syn_max_h  = PANEL_BOX[1]+CONT_H-PADDING - y
    line_est   = _font("Poppins-Medium", SYN_FONT_SIZE).getbbox("Ay")[3] + 4
    max_lines  = max(1, syn_max_h//line_est)
    syn_lines, font_syn = _fit_lines(draw, synopsis.splitlines(),
                                     "Poppins-Medium", SYN_FONT_SIZE,
                                     inner_w, max_lines)
    for ln in syn_lines:
        if ln=="":
            y += line_est//2; continue
        draw.text((PANEL_BOX[0]+PADDING+2, y+2), ln, font=font_syn, fill=(0,0,0,180))
        draw.text((PANEL_BOX[0]+PADDING,   y),   ln, font=font_syn, fill=(255,255,255))
        y += font_syn.getbbox("Ay")[3] + 4

    # Save
    canvas.convert("RGB").save(out_file, "PNG", compress_level=2)
    meta = dict(title=title, tags=tag_list if tags else [],
                dimensions=[W,H], mode=mode, output=out_file)
    json_path = os.path.splitext(out_file)[0]+".json"
    with open(json_path,"w",encoding="utf8") as f: json.dump(meta,f,indent=2)
    print(f"✅ Saved → {out_file}")
    print(f"📝 Metadata → {json_path}")

# ─── CLI ────────────────────────────────────────────────────────────────────
def main():
    ap = argparse.ArgumentParser(description="Hyper‑versatile banner generator (10K‑edition, polished tags)")
    ap.add_argument("--cover", required=True)
    ap.add_argument("--title", required=True)
    ap.add_argument("--synopsis", required=True)
    ap.add_argument("--out", default="banner.png")
    ap.add_argument("--tags", default="")
    ap.add_argument("--mode", choices=MODES_DEFAULT_LOGO.keys(), default="manga")
    ap.add_argument("--logo")
    ap.add_argument("--ratio", choices=RATIOS.keys(), default="16:9")
    ap.add_argument("--crop", choices=("center","top","smart"), default="center")
    args = ap.parse_args()
    render(args.cover, args.title, args.synopsis, args.out,
           tags=args.tags, mode=args.mode, logo=args.logo,
           ratio=args.ratio, crop_mode=args.crop)

if __name__ == "__main__":
    main()
