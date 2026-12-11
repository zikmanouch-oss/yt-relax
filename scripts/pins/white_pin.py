import random
from PIL import Image, ImageDraw, ImageFilter, ImageFont
W,H=1000,1500; random.seed(11)
img=Image.new('RGB',(W,H))
d=ImageDraw.Draw(img)
for y in range(H):
    t=y/H; d.line([(0,y),(W,y)],fill=(int(10+12*t),int(14+16*t),int(34+28*t)))
for _ in range(260):
    x,y=random.randrange(W),random.randrange(int(H*0.62)); r=random.choice([1,1,1,2]); c=random.randint(150,240)
    d.ellipse([x-r,y-r,x+r,y+r],fill=(c,c,min(255,c+10)))
glow=Image.new('L',(W,H),0); ImageDraw.Draw(glow).ellipse([340,230,660,550],fill=150)
glow=glow.filter(ImageFilter.GaussianBlur(70))
img=Image.composite(Image.new('RGB',(W,H),(235,228,200)),img,glow)
d=ImageDraw.Draw(img); d.ellipse([400,290,600,490],fill=(244,236,206))
# hills silhouette
pts=[(0,H)]
import math
for x in range(0,W+1,10): pts.append((x,int(1020+40*math.sin(x/140)+25*math.sin(x/53+1))))
pts.append((W,H)); d.polygon(pts,fill=(8,11,26))
F='/usr/share/fonts/truetype/dejavu/'
big=ImageFont.truetype(F+'DejaVuSerif-Bold.ttf',84); mid=ImageFont.truetype(F+'DejaVuSerif-Bold.ttf',54)
sm=ImageFont.truetype(F+'DejaVuSans.ttf',34); xs=ImageFont.truetype(F+'DejaVuSans.ttf',30); br=ImageFont.truetype(F+'DejaVuSerif-Bold.ttf',36)
def c(y,t,f,col): w=d.textlength(t,font=f); d.text(((W-w)/2,y),t,font=f,fill=col)
c(640,'SOFT WHITE NOISE',big,(245,238,215)); c(745,"for Baby's Sleep",mid,(225,218,195))
c(850,'10 hours · calm night sky · no music',sm,(190,198,225)); c(900,'sharp highs softened, steady all night',sm,(190,198,225))
c(1120,'Keep the volume low and the',xs,(165,172,200)); c(1160,'speaker ~2 m from the crib',xs,(165,172,200))
c(1360,'Calm Haven Sounds · YouTube',br,(232,226,205))
img.save('docs/pins/pin_mY-MRYqy0EY_2x3.jpg',quality=90)
