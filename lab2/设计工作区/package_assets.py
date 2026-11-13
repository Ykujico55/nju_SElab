from pathlib import Path
from PIL import Image, ImageOps, ImageDraw, ImageFont
import json, hashlib, html, zipfile, re
import xml.etree.ElementTree as ET
from urllib.parse import quote

ROOT = Path(__file__).resolve().parent.parent
WORK = ROOT / '设计工作区'
BASE = ROOT / '实验2_241220152_严书珩'
CHECK = WORK / '检查'
CHECK.mkdir(exist_ok=True)
manifest = json.loads((WORK / 'ui_manifest.json').read_text(encoding='utf-8'))
native = json.loads((CHECK / 'diagrams-net导出记录.json').read_text(encoding='utf-8-sig'))
layout = json.loads((WORK / 'UI布局检查.json').read_text(encoding='utf-8'))
ui_count=len(manifest)
main_count=sum(bool(re.fullmatch(r"UI\d{2}", x["id"])) for x in manifest)
variant_count=ui_count-main_count
assert ui_count == len(native)
assert all(x['exitCode'] == 0 for x in native)
assert len(layout) == ui_count and all(not x['issues'] for x in layout)
drawio = ET.parse(BASE / 'UI界面' / 'UI设计源文件.drawio').getroot()
assert len(drawio.findall('diagram')) == ui_count
cells = len(drawio.findall('.//mxCell[@vertex="1"]'))
assert cells > 1500
sources = sorted((BASE / 'UML').glob('*.puml'))
uml_count=len(sources)
assert uml_count >= 4
assert len(list((BASE / 'UML').glob('*.png'))) == uml_count
assert len(list((BASE / 'UI界面').glob('*.png'))) == ui_count
assert len(list((BASE / 'UI界面').glob('*.svg'))) == ui_count

assets = []
def add_image(png, source, category):
    assert png.exists() and source.exists(), str(png)
    with Image.open(png) as im:
        im.verify()
    with Image.open(png) as im:
        size = list(im.size)
    assert all(x > 500 for x in size) and 4096 not in size
    assets.append(dict(name=png.stem, kind=category, image=png.relative_to(ROOT).as_posix(),
        source=source.relative_to(ROOT).as_posix(), size=size,
        sha256=hashlib.sha256(png.read_bytes()).hexdigest()))
for src in sources:
    text = src.read_text(encoding='utf-8-sig')
    assert text.count('@startuml') == 1 and text.count('@enduml') == 1
    add_image(src.with_suffix('.png'), src, 'UML')
for item in manifest:
    src = BASE / 'UI界面' / item['file']
    add_image(src.with_suffix('.png'), src, 'UI')

coverage = (WORK / '02_需求覆盖表.md').read_text(encoding='utf-8')
for i in range(1, 19):
    assert f'REQ-{i:03}' in coverage
result = dict(uml_types=5, uml_images=uml_count, ui_main_pages=main_count, ui_variants=variant_count,
    native_drawio_pages=ui_count, editable_cells=cells, png_files_verified=len(assets),
    svg_text_overflow_issues=sum(len(x['issues']) for x in layout),
    native_drawio_exports_successful=ui_count, requirements_mapped=18,
    implementation_runtime_tested=False, performance_tested=False,
    report_pdf_included=(BASE / '实验报告.pdf').exists(), assets=assets)
(CHECK / '交付检查.json').write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding='utf-8')

rows = []
for i, a in enumerate(assets):
    rows.append(f'<button class="navitem" data-kind="{a["kind"]}" data-i="{i}" onclick="show({i})">{html.escape(a["name"])}</button>')
data = json.dumps(assets, ensure_ascii=False).replace('</', '<\\/')
page = '''<!doctype html><html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>实验二设计预览 · 聚场</title><style>
*{box-sizing:border-box}body{margin:0;background:#eef2f8;color:#162943;font:15px/1.6 "Microsoft YaHei",sans-serif}header{background:#142744;color:white;padding:18px 26px;display:flex;align-items:center;gap:20px}header strong{font-size:22px}header span{color:#b8c9e4}a{color:#315de0}header a{margin-left:auto;color:#c4d6ff}aside{position:fixed;top:72px;bottom:0;width:285px;overflow:auto;background:white;border-right:1px solid #dce4ee;padding:16px}main{margin-left:285px;padding:22px}.filters{display:flex;gap:7px;margin-bottom:12px}button{cursor:pointer;font:inherit;border:1px solid #dce4ee;border-radius:7px;background:white;padding:7px 12px;color:#172b4d}.navitem{display:block;text-align:left;width:100%;font-size:13px;margin:5px 0;border-color:transparent}.active{background:#ecf1ff;color:#315de0;border-color:#d2ddff}.toolbar{display:flex;flex-wrap:wrap;align-items:center;gap:12px;background:white;border:1px solid #dce4ee;border-radius:10px;padding:12px 18px;margin-bottom:16px}.toolbar strong{margin-right:auto;font-size:18px}.picture{background:white;border:1px solid #dce4ee;border-radius:12px;padding:15px;overflow:auto;text-align:center}img{max-width:100%;height:auto;display:block;margin:auto}.note{color:#65758b;font-size:13px;margin:12px 0}body.actual img{max-width:none}@media(max-width:800px){aside{position:static;width:auto;max-height:220px}main{margin-left:0;padding:12px}header{flex-wrap:wrap}.navitem{display:inline-block;width:auto}header span{font-size:12px}}
</style><header><strong>聚场 · 实验二设计预览</strong><span>5 种 UML / 8 张图 · 15 个 UI 主页面 / 5 个状态变体</span><a href="开始阅读.txt">使用说明</a></header>
<aside><div class="filters"><button onclick="filter('')">全部</button><button onclick="filter('UML')">UML</button><button onclick="filter('UI')">UI</button></div>''' + '\n'.join(rows) + '''</aside><main><div class="toolbar"><strong id="title"></strong><button onclick="step(-1)">上一张</button><button onclick="step(1)">下一张</button><button onclick="document.body.classList.toggle('actual')">原尺寸 / 适应宽度</button><a id="png" target="_blank">打开 PNG</a><a id="src" target="_blank">源文件</a></div><div class="picture"><img id="image" alt="设计图"></div><div class="note">左右方向键切换。UI 按钮为静态设计稿；可编辑 UI 源文件包含全部 20 页。</div><a href="实验2_241220152_严书珩/UI界面/UI设计源文件.drawio">下载可编辑 diagrams.net 源文件</a> · <a href="设计工作区/04_报告自写检查清单.md">报告自写检查清单</a></main><script>const assets=''' + data + ''';let current=0;let currentFilter='';function show(i){current=i;const a=assets[i];document.getElementById('title').textContent=a.name;document.getElementById('image').src=a.image;document.getElementById('image').alt=a.name;document.getElementById('png').href=a.image;document.getElementById('src').href=a.source;document.querySelectorAll('.navitem').forEach(n=>n.classList.toggle('active',Number(n.dataset.i)===i));}function filter(kind){currentFilter=kind;document.querySelectorAll('.navitem').forEach(n=>n.style.display=!kind||n.dataset.kind===kind?'':'none');const next=assets.findIndex(a=>!kind||a.kind===kind);show(next);}function step(d){const list=assets.map((a,i)=>({a,i})).filter(x=>!currentFilter||x.a.kind===currentFilter).map(x=>x.i);show(list[(list.indexOf(current)+d+list.length)%list.length]);}document.addEventListener('keydown',e=>{if(e.key==='ArrowRight')step(1);if(e.key==='ArrowLeft')step(-1);});show(0);</script></html>'''
page=page.replace('5 种 UML / 8 张图 · 15 个 UI 主页面 / 5 个状态变体',f'5种UML / {uml_count}张图 · {main_count}个UI主页面 / {variant_count}个状态变体').replace('全部 20 页',f'全部 {ui_count} 页')
(ROOT / '设计预览.html').write_text(page, encoding='utf-8')

font = ImageFont.truetype('C:/Windows/Fonts/msyh.ttc', 22)
canvas = Image.new('RGB', (1600, 1260), '#e8edf4')
draw = ImageDraw.Draw(canvas)
for i, key in enumerate(['UI01', 'UI05', 'UI11', 'UI15']):
    item = next(m for m in manifest if m['id'] == key)
    image = Image.open((BASE / 'UI界面' / item['file']).with_suffix('.png')).convert('RGB')
    image = ImageOps.contain(image, (768, 560))
    x, y = (i%2)*800, (i//2)*630
    draw.text((x+16,y+14), item['name'], fill='#172b4d', font=font)
    canvas.paste(image, (x+(800-image.width)//2, y+54))
canvas.save(CHECK / '界面精选.png')

archive = ROOT / '实验2_241220152_严书珩_设计素材.zip'
files = list(BASE.rglob('*')) + list(WORK.rglob('*')) + [ROOT/'设计预览.html', ROOT/'开始阅读.txt', ROOT/'2.md', ROOT/'README.md', ROOT/'我的前置lab1'/'requirement.md']
with zipfile.ZipFile(archive, 'w', compression=zipfile.ZIP_DEFLATED, compresslevel=6) as z:
    for file in files:
        if file.is_file() and '__pycache__' not in file.parts:
            z.write(file, file.relative_to(ROOT).as_posix())
with zipfile.ZipFile(archive) as z:
    assert z.testzip() is None
    names = z.namelist()
    assert len([n for n in names if '/UML/' in n and n.endswith('.png')]) == uml_count
    assert len([n for n in names if '/UI界面/' in n and n.endswith('.png')]) == ui_count
print(json.dumps({'archive':archive.name, 'files':len(names), 'bytes':archive.stat().st_size,
    'uml_images':uml_count,'ui_images':ui_count,'native_editable_cells':cells,'report_included':result['report_pdf_included']}, ensure_ascii=False))
