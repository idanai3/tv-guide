import sys
from PIL import Image, ImageDraw, ImageFont
out=sys.argv[1]
S=1024
img=Image.new('RGB',(S,S),'#0a3fa8'); d=ImageDraw.Draw(img)
# antenna
d.line([(400,150),(512,260)],fill='white',width=34); d.line([(624,150),(512,260)],fill='white',width=34)
d.ellipse([370,120,430,180],fill='white'); d.ellipse([594,120,654,180],fill='white')
# TV body
d.rounded_rectangle([150,250,874,700],radius=70,fill='white')
d.rounded_rectangle([205,300,819,650],radius=40,fill='#f2b705')
d.polygon([(450,370),(450,580),(630,475)],fill='#0a3fa8')
d.rounded_rectangle([330,700,694,740],radius=20,fill='white')
# Hebrew text, visual order reversed for PIL (no bidi)
f=ImageFont.truetype('/usr/share/fonts/truetype/freefont/FreeSansBold.ttf',190)
t='היום'
w=d.textlength(t,font=f); d.text(((S-w)/2,760),t,font=f,fill='white')
img.save(out+'/icon-1024.png')
for n in (512,192,180,32):
    img.resize((n,n),Image.LANCZOS).save(f'{out}/icon-{n}.png')
