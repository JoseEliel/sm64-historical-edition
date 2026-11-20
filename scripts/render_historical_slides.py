#!/usr/bin/env python3
"""Build editable lesson JSON into native-resolution game slides and a reading guide."""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
from render_historical_logo import render_historical_logo
import html
import json
import re

ROOT = Path(__file__).resolve().parents[1]
DATA = json.loads((ROOT/'session/lesson.json').read_text())
OUT = ROOT/'session/rendered'
OUT.mkdir(parents=True, exist_ok=True)
LOGO = render_historical_logo()
LOGO.save(OUT/'historical-logo.png', optimize=True)
W,H = 1600,900
BG = '#10151f'
FG = '#f5f3ed'
MUTED = '#b7c4d4'
ACCENT = '#99d8ed'
YELLOW = '#ffda72'
COLORS = ['#ff6867','#6fb5ff','#ffe178','#72d49b']
FONT = ROOT/'session/fonts/AtkinsonHyperlegibleNext-Regular.ttf'
BOLD = ROOT/'session/fonts/AtkinsonHyperlegibleNext-Bold.ttf'

def font(size,bold=False): return ImageFont.truetype(str(BOLD if bold else FONT), size)

def wrap(text, f, width):
    lines=[]
    for para in text.split('\n'):
        line=''
        for word in para.split():
            candidate=(line+' '+word).strip()
            if f.getlength(candidate)>width and line:
                lines.append(line);line=word
            else:line=candidate
        lines.append(line)
    return lines

def text(draw,value,x,y,width,size=42,bold=False,color=FG,leading=1.25):
    f=font(size,bold);lines=wrap(value,f,width)
    for line in lines:
        if f.getlength(line)>width:raise ValueError('Word exceeds line width: '+line)
        draw.text((x,y),line,font=f,fill=color,anchor='lt')
        y+=round(size*leading)
    return y

# Use the original HUD glyphs where the US ROM contains them. Its J, Q, V,
# X and Z slots are absent or repurposed; render those explicitly in the new font.
MISSING=set('JQVXZ')

def retro(draw,im,value,x,y,size=76):
    f=font(size,True)
    widths=[]
    for char in value:
        widths.append(size*.42 if char==' ' else size*.83)
    if sum(widths)>W-160:raise ValueError('Retro heading too long: '+value)
    for i,(char,advance) in enumerate(zip(value,widths)):
        if char==' ':x+=advance;continue
        idx=(int(char) if char.isdigit() else ord(char)-ord('A')+10)
        p=ROOT/f'textures/segment2/segment2.{idx*512:05X}.rgba16.png'
        if char not in MISSING and p.exists():
            glyph=Image.open(p).convert('RGBA')
            box=glyph.getbbox()
            if box:glyph=glyph.crop(box)
            scale=(size-6)/glyph.height
            glyph=glyph.resize((round(glyph.width*scale),round(glyph.height*scale)),Image.Resampling.NEAREST)
            im.paste(glyph,(int(x),int(y)),glyph)
        else:
            draw.text((x,y),char,font=f,fill=COLORS[i%4],anchor='lt',stroke_width=1)
        x+=advance


def shell(index):
    slide=DATA['slides'][index];chapter=DATA['chapters'][slide['chapter']]
    # These are translucent in-game panels: the selected level remains visible.
    im=Image.new('RGBA',(W,H),(7,12,22,48));d=ImageDraw.Draw(im)
    d.rectangle((0,0,W,85),fill=(7,12,22,195))
    d.rectangle((0,824,W,H),fill=(7,12,22,220))
    label=f"{slide['chapter']+1:02d}  {chapter['name']}"
    if index == 0:
        badge = LOGO.resize((218, round(LOGO.height*218/LOGO.width)), Image.Resampling.LANCZOS)
        im.alpha_composite(badge, (80, 3))
        text(d,label,330,40,950,27,color=ACCENT)
    else:
        text(d,label,80,40,1100,27,color=ACCENT)
    text(d,f"{index+1:02d} / {len(DATA['slides']):02d}",1390,40,140,27,color=MUTED)
    if slide.get('retro'):
        retro(d,im,slide['title'],80,105);y=207
    else:
        y=text(d,slide['title'],80,105,1440,58,True)+22
    d.line((80,824,1520,824),fill='#3b4555',width=1)
    text(d,'Left / Right: pages     Up / Down: chapters     A: play scene',80,846,1440,25,color=MUTED)
    return im,d,y

def panel_behind(im,box,alpha=218):
    backing=Image.new('RGBA',im.size,(0,0,0,0))
    d=ImageDraw.Draw(backing)
    d.rounded_rectangle(box,radius=18,fill=(13,22,37,alpha),outline=(155,202,236,85),width=2)
    return Image.alpha_composite(backing,im)

def play_strip(slide, hidden=False):
    """Keep the active experiment and its controls readable during shared play."""
    im=Image.new('RGBA',(W,H),(0,0,0,0));d=ImageDraw.Draw(im)
    experiment=slide.get('experiment')
    if experiment=='split':
        lines=['Mario: controller 1   ·   Lakitu: controller 2 or arrows (left / right / down)',
               'L + B: restart slide   ·   L + R + Start: slides']
    elif experiment=='modern':
        lines=['One controller   ·   Left stick: Mario   ·   Right stick: rotate / tilt camera',
               'L + B: restart route   ·   L + R + Start: slides']
    elif experiment=='shadow':
        state='hidden' if hidden else 'visible'
        lines=[f"Mario's shadow: {state}   ·   L + Z: switch shadow and restart",
               'L + B: repeat jumps   ·   L + R + Start: slides']
    elif slide.get('controls')=='tank':
        lines=['Tank controls: left/right turn, up/down move',
               'L + B: restart route   ·   L + R + Start: slides']
    elif slide.get('checkpoint'):
        lines=[slide['scene'], 'L + B: restart   ·   L + R + Start: slides']
    else:
        label=slide['scene']+'   ·   L + R + Start: back to slides'
        if slide['level']=='LEVEL_UNKNOWN_2':label+='   ·   L + B: reset'
        lines=[label]
    d.rectangle((0,802 if len(lines)==2 else 826,W,H),fill=(10,15,23,215))
    for row,line in enumerate(lines):
        y=(823+37*row) if len(lines)==2 else 850
        end=text(d,line,58,y,1484,27,color=YELLOW if row==0 and experiment else FG)
        if end>H:raise ValueError('Gameplay strip overflow: '+line)
    return im

bounds=[]
for i,s in enumerate(DATA['slides']):
    im,d,y=shell(i)
    panel_top=y-18
    if s.get('subtitle'):
        y=text(d,s['subtitle'],80,y,1420,44,True)+26
    layout=s['layout']
    if layout=='comparison':
        y=max(y,245)
        bottoms=[]
        for j,col in enumerate(s['columns']):
            x=80+j*493
            a=text(d,col['title'],x,y,440,30,color=ACCENT)+23
            a=text(d,col['name'],x,a,440,41,True)+24
            a=text(d,col['text'],x,a,430,35)
            bottoms.append(a)
        y=max(bottoms)
    elif layout=='opening':
        for j,p in enumerate(s['body']):y=text(d,p,80,y+14,1350,35 if j==0 else 40,color=MUTED if j==0 else FG)+18
    elif layout=='play':
        for j,p in enumerate(s['body']):
            text(d,f'{j+1:02d}',80,y+2,90,31,color=ACCENT)
            y=text(d,p,160,y,1350,40)+27
    elif layout=='quote':
        y=text(d,'“'+s['quote']+'”',80,y,1420,45,True)+22
        y=text(d,s['attribution'],80,y,1420,28,color=ACCENT)+28
        for p in s.get('body',[]): y=text(d,p,80,y,1420,36)+22
    else:
        for p in s.get('body',[]):y=text(d,p,80,y,1420,42)+28
    if s.get('steps'):
        y=text(d,'   /   '.join(s['steps']),80,y+2,1430,36,True,color=YELLOW)+20
    prompt_y=max(655,y+20)
    end=text(d,s['prompt'],80,prompt_y,1430,35,True,color=YELLOW)
    if end>785:raise ValueError(f'Slide {i+1} content overflow: {end}')
    bounds.append({'page':i+1,'content_bottom':end})
    im=panel_behind(im,(54,88,1546,panel_top-4),175)
    im=panel_behind(im,(54,panel_top,1546,y+6))
    im=panel_behind(im,(54,prompt_y-24,1546,end+22),205)
    im.save(OUT/f'page-{i:02d}.png',optimize=True)
    play_strip(s).save(OUT/f'play-{i:02d}.png',optimize=True)
    if s.get('experiment')=='shadow':
        play_strip(s,hidden=True).save(OUT/f'play-{i:02d}-hidden.png',optimize=True)

# Drop only obsolete generated page/strip files when a lesson page is removed
# or an experiment moves to a different index. Otherwise the bundle's PNG glob
# would retain a removed page or an outdated hidden-shadow strip.
expected_images = {f'{kind}-{i:02d}.png'
                   for i in range(len(DATA['slides'])) for kind in ('page', 'play')}
expected_images.update(f'play-{i:02d}-hidden.png'
                       for i, slide in enumerate(DATA['slides']) if slide.get('experiment') == 'shadow')
for path in OUT.iterdir():
    if re.fullmatch(r'(page|play)-\d{2}(-hidden)?\.png', path.name) and path.name not in expected_images:
        path.unlink()

# Generated C contains navigation metadata, never the rendered PNG data.
EXPERIMENTS={None:'HISTORICAL_EXPERIMENT_NONE',
             'split':'HISTORICAL_EXPERIMENT_SPLIT',
             'shadow':'HISTORICAL_EXPERIMENT_SHADOW',
             'modern':'HISTORICAL_EXPERIMENT_MODERN'}
CHECKPOINTS={None:'HISTORICAL_CHECKPOINT_NONE',
             'castle_start':'HISTORICAL_CHECKPOINT_CASTLE_START',
             'secret_slide':'HISTORICAL_CHECKPOINT_SECRET_SLIDE',
             'bob_start':'HISTORICAL_CHECKPOINT_BOB_START',
             'bitdw_shadow':'HISTORICAL_CHECKPOINT_BITDW_SHADOW'}
c=['// Generated by scripts/render_historical_slides.py from session/lesson.json.',
   'static const struct HistoricalSlide sHistoricalSlides[] = {']
for i,s in enumerate(DATA['slides']):
    vals=[json.dumps(s['title']),json.dumps(s['scene']),s['level'],str(s['chapter']),str(int(s.get('controls')=='tank')),
          EXPERIMENTS[s.get('experiment')],CHECKPOINTS[s.get('checkpoint')],
          f'"page-{i:02d}.png"',f'"play-{i:02d}.png"',
          f'"play-{i:02d}-hidden.png"' if s.get('experiment')=='shadow' else 'NULL']
    c.append('    { '+', '.join(vals)+' },')
c+=['};',f'#define HISTORICAL_SLIDE_COUNT {len(DATA["slides"])}',f'#define HISTORICAL_CHAPTER_COUNT {len(DATA["chapters"])}','']
path=ROOT/'src/menu/historical_content.inc.h'
content='\n'.join(c)
if not path.exists() or path.read_text()!=content:path.write_text(content)

# The guide can be kept on a second display; content and source links stay editable.
esc=html.escape
parts=['<!doctype html><html lang="en"><meta charset="utf-8"><title>Mario 64 · presenter guide</title>',
'<style>@font-face{font-family:Atkinson;src:url(fonts/AtkinsonHyperlegibleNext-Regular.ttf)}body{background:#10151f;color:#f5f3ed;font:20px/1.5 Atkinson,sans-serif;max-width:960px;margin:60px auto;padding:0 30px}h1,h2{line-height:1.15}a{color:#99d8ed}article{border-top:1px solid #46515e;padding:35px 0}summary{cursor:pointer;color:#ffda72}small{color:#b7c4d4}img{width:100%;border-radius:4px}li{margin-bottom:10px}@media print{body{background:white;color:black;font-size:12pt}article{break-inside:avoid}img{display:none}details{display:block}}</style>',
f'<h1>{esc(DATA["title"])}</h1><p>{esc(DATA["duration"])} · {esc(DATA["lens"])}</p><p>{esc(DATA["play_focus"])}</p>',
'<p>Pages: left/right. Chapters: up/down. A plays the scene. During play, L + R + Start returns to the same page. Prepared activities and Athletic reset with L + B. On the shadow page, L + Z switches the shadow and restarts the two jumps. Default keyboard: L for A, left Shift + comma to reset, both Shift keys + Space to return. Either controller can play Mario and navigate the lesson. Both Lakitu pages use controller 1 for Mario and controller 2 or physical keyboard arrows for the camera. On controller 2, either stick or D-pad left/right turns, and down changes distance. Controllers are numbered in detection order, and their roles stay fixed while connected. During this experiment these arrow keys and the keyboard reset/return shortcuts above are fixed, independent of saved bindings. Camera adjustments do not change Mario’s steering reference.</p><nav>']
for i,ch in enumerate(DATA['chapters']):parts.append(f'<a href="#chapter-{i}">{i+1}. {esc(ch["name"])}</a> · ')
parts.append('</nav>')
last=-1
for i,s in enumerate(DATA['slides']):
    if s['chapter']!=last:
        ch=DATA['chapters'][s['chapter']];parts.append(f'<h2 id="chapter-{s["chapter"]}">{s["chapter"]+1}. {esc(ch["name"])} <small>· {ch["minutes"]} min · block {ch["block"]}</small></h2>');last=s['chapter']
    parts.append(f'<article><h2>{i+1:02d} · {esc(s["title"])}</h2><img src="rendered/page-{i:02d}.png" alt="Slide {i+1}: {esc(s["title"])}"><p><b>Play:</b> {esc(s["scene"])}</p>')
    if s.get('quote'):
        parts.append(f'<blockquote>“{esc(s["quote"])}”<br><small>{esc(s["attribution"])}</small></blockquote>')
    for label,key in [('Say','say'),('Look for','notice'),('Then','bridge')]:parts.append(f'<p><b>{label}:</b> {esc(s[key])}</p>')
    parts.append('<small>Sources: '+ ' · '.join(f'<a href="{esc(DATA["sources"][k]["url"])}">{esc(DATA["sources"][k]["label"])}</a>' if DATA['sources'][k]['url'] else esc(DATA['sources'][k]['label']) for k in s['sources'])+'</small></article>')
parts.append('</html>');(ROOT/'session/Presenter Guide.html').write_text('\n'.join(part.rstrip() for part in parts)+'\n')
(OUT/'layout-check.json').write_text(json.dumps(bounds,indent=2)+'\n')
# Contact sheets for visual QA, kept with generated local assets.
for group in range((len(DATA['slides']) + 5) // 6):
    sheet=Image.new('RGB',(1600,900), '#262c35')
    for n in range(6):
        idx=group*6+n
        if idx >= len(DATA['slides']): break
        page=Image.open(OUT/f'page-{idx:02d}.png')
        im=Image.new('RGBA',page.size,BG);im=Image.alpha_composite(im,page).convert('RGB');im.thumbnail((530,300))
        sheet.paste(im,((n%3)*533,(n//3)*450+40))
    sheet.save(OUT/f'contact-{group+1}.jpg',quality=92)
print(f'Rendered {len(DATA["slides"])} slides, gameplay strips and separate presenter guide.')
