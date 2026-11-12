from pathlib import Path
from PIL import Image, ImageOps, ImageDraw, ImageFont
import json

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / '实验2_241220152_严书珩'
QA = ROOT / '设计工作区' / '检查'
QA.mkdir(parents=True, exist_ok=True)
font = ImageFont.truetype('C:/Windows/Fonts/msyh.ttc', 22)

def sheet(folder, name, cols=2, cell=(1000, 750)):
    files = sorted((OUT / folder).glob('*.png'))
    rows = (len(files) + cols - 1) // cols
    canvas = Image.new('RGB', (cols * cell[0], rows * cell[1]), '#e8edf4')
    draw = ImageDraw.Draw(canvas)
    items = []
    for i, path in enumerate(files):
        im = Image.open(path).convert('RGB')
        items.append({'file': str(path.relative_to(ROOT)), 'size': list(im.size), 'bytes': path.stat().st_size})
        thumb = ImageOps.contain(im, (cell[0]-28, cell[1]-66))
        x, y = (i % cols)*cell[0], (i//cols)*cell[1]
        canvas.paste(thumb, (x+(cell[0]-thumb.width)//2, y+50))
        draw.text((x+16, y+12), path.stem, font=font, fill='#132c4c')
    if files:
        canvas.save(QA / name)
    return items

data = sheet('UML', 'UML总览.jpg') + sheet('UI界面', 'UI总览.jpg', 3, (800, 650))
(QA / '图片检查.json').write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding='utf-8')
print(json.dumps(data, ensure_ascii=False, indent=2))
