# Writes the Falcon Client project files and draws its logo. Run: python3 falcon_project.py
import os
from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))


def run(name):
    exec(open(os.path.join(HERE, name), encoding='utf-8').read(), globals())


FILES = {}
run('part1.py')
run('part2.py')
for path, text in FILES.items():
    os.makedirs(os.path.dirname(path) or '.', exist_ok=True)
    open(path, 'w', encoding='utf-8').write(text)

# A, heart, Z logo
im = Image.new('RGBA', (512, 512))
d = ImageDraw.Draw(im)
white, red = (255, 255, 255), (225, 29, 46)
d.ellipse((8, 8, 504, 504), fill=(12, 12, 16), outline=red, width=18)
d.line([(46, 335), (94, 175), (142, 335)], fill=white, width=32, joint='curve')
d.line([(62, 280), (126, 280)], fill=white, width=26)
d.line([(372, 178), (464, 178), (372, 332), (468, 332)], fill=white, width=32, joint='curve')
d.ellipse((164, 176, 262, 276), fill=red)
d.ellipse((250, 176, 348, 276), fill=red)
d.polygon([(170, 248), (342, 248), (256, 354)], fill=red)
os.makedirs('src/main/resources/assets/falcon', exist_ok=True)
im.resize((128, 128), Image.LANCZOS).save('src/main/resources/assets/falcon/icon.png')

run('ci.py')
