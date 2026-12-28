from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageChops
import random, math, numpy as np
import os
H=os.path.dirname(os.path.abspath(__file__)); F=H+'/fonts/'; T=H+'/tex/'; os.makedirs(T,exist_ok=True)
font=lambda n,s: ImageFont.truetype(F+n+'.ttf',s)
random.seed(4); rng=np.random.default_rng(4)
def noise(w,h,cell):
    a=rng.integers(0,256,(max(2,h//cell),max(2,w//cell)),dtype=np.uint8)
    return Image.fromarray(a).resize((w,h),Image.BICUBIC)
# displays
def disp(name,txt,col,fn='seg',w=640,h=200,size=130,ghost=True):
    im=Image.new('RGB',(w,h),(5,3,2)); d=ImageDraw.Draw(im); f=font(fn,size)
    b=d.textbbox((0,0),txt,font=f); p=((w-b[2]-b[0])//2,(h-b[3]-b[1])//2)
    if ghost: d.text(p,''.join('8' if c not in ' -' else c for c in txt),font=f,fill=tuple(int(c*.07) for c in col))
    g=Image.new('RGB',(w,h)); ImageDraw.Draw(g).text(p,txt,font=f,fill=col)
    im=ImageChops.add(im,g.filter(ImageFilter.GaussianBlur(14)).point(lambda v:v//2)); im=ImageChops.lighter(im,g); im.save(T+name+'.png')
disp('d0','0',(255,120,20)); disp('d1','-1',(255,120,20))
disp('p1','PASSENGERS  1',(255,60,25),size=52,h=110); disp('p2','PASSENGERS  2',(255,60,25),size=52,h=110)
# wallpaper: damask-like, aged
def wallpaper(name,base,ink,msg=None,patch=False,W=2048,H=1536):
    im=Image.new('RGB',(W,H),base); d=ImageDraw.Draw(im); s=128
    for r in range(-1,H//s+2):
        for c in range(-1,W//s+2):
            x=c*s+(r%2)*s//2; y=r*s
            for k in range(6):
                a=k*math.pi/3; px,py=x+math.cos(a)*20,y+math.sin(a)*20
                d.ellipse([px-13,py-13,px+13,py+13],outline=ink,width=4)
            d.ellipse([x-8,y-8,x+8,y+8],fill=ink)
            d.arc([x-50,y+20,x+2,y+110],270,80,fill=ink,width=5); d.arc([x-2,y+20,x+50,y+110],100,270,fill=ink,width=5)
    if patch:  # where the family picture used to hang
        x0,y0,x1,y1=patch; m=Image.new('L',(W,H)); ImageDraw.Draw(m).rectangle(patch,fill=215); m=m.filter(ImageFilter.GaussianBlur(3))
        im=Image.composite(Image.new('RGB',(W,H),tuple(min(255,int(v*1.9)+45) for v in base)),im,m)
        ImageDraw.Draw(im).ellipse([(x0+x1)//2-5,y0-34,(x0+x1)//2+5,y0-24],fill=(20,16,12))
    st=ImageChops.multiply(noise(W,H,260),noise(W,H,90)).point(lambda v:150+int(v*.41))
    im=ImageChops.multiply(im,Image.merge('RGB',[st]*3))
    if msg:
        m=Image.new('L',(W,H)); dd=ImageDraw.Draw(m)
        for t,x,y,sz in msg: dd.text((x,y),t,font=font('marker',sz),fill=255,stroke_width=5,stroke_fill=255)
        # drips
        arr=np.asarray(m)
        for _ in range(46):
            x=random.randrange(W); ys=np.nonzero(arr[:,x])[0]
            if len(ys): y=int(ys[-1]); L=random.randint(30,190); w=random.randint(3,7); dd.rounded_rectangle([x-w,y-10,x+w,y+L],w,fill=255); dd.ellipse([x-w-2,y+L-9,x+w+2,y+L+7],fill=255)
        n=noise(W,H,7).point(lambda v:255 if v>45 else 130); m=ImageChops.multiply(m.filter(ImageFilter.GaussianBlur(1.5)),n)
        im=Image.composite(Image.new('RGB',(W,H),(236,232,214)),im,m)
    im.save(T+name+'.png')
wallpaper('bedwall',(60,98,104),(98,140,140),[('DON\'T',480,180,390),('FOLLOW',290,520,390),('ME',790,860,390)],W=2048,H=2246)
wallpaper('hall',(150,104,58),(178,132,80),patch=(800,500,1200,1060))
# torn alpha for bedroom wall
W,H=2048,2246; a=Image.new('L',(W,H)); d=ImageDraw.Draw(a)
top=[(0,H)]; y=140
for x in range(0,W+1,16):
    y=max(8,min(300,y+random.randint(-34,34))) ; top.append((x,y+int(120*abs(x-W/2)/(W/2))))
top.append((W,H)); d.polygon(top,fill=255); a.save(T+'torn.png')
# bare footprints (R mask), lift floor 1.8 x 1.7 m -> 1800x1700
m=Image.new('L',(1800,1700)); 
def foot(cx,cy,ang,left,s=1.0,op=255):
    f=Image.new('L',(300,400)); q=ImageDraw.Draw(f)
    q.ellipse([95,250,185,350],fill=op); q.polygon([(150,120),(205,150),(180,300),(140,300)],fill=op)
    q.ellipse([80,95,212,205],fill=op); q.polygon([(95,170),(150,160),(150,300),(110,290)],fill=op)
    for x,y,r in [(98,72,21),(134,58,14),(160,62,13),(183,74,12),(202,92,10)]: q.ellipse([x-r,y-r,x+r,y+r],fill=op)
    if not left: f=f.transpose(Image.FLIP_LEFT_RIGHT)
    f=f.resize((int(300*s),int(400*s))).rotate(ang,expand=True,resample=Image.BICUBIC)
    m.paste(ImageChops.lighter(f,m.crop((int(cx-f.width/2),int(cy-f.height/2),int(cx-f.width/2)+f.width,int(cy-f.height/2)+f.height))),(int(cx-f.width/2),int(cy-f.height/2)))
# y=0 image top = door. They walk IN: toes point down (away from the door)
for i,(x,y) in enumerate([(820,130),(985,420),(810,720),(975,1010),(800,1290)]): foot(x,y,180+random.randint(-9,9),i%2==1,.82)
for _ in range(120):
    x,y,r=random.randint(700,1100),random.randint(20,1650),random.randint(2,11); ImageDraw.Draw(m).ellipse([x-r,y-r,x+r,y+r],fill=255)
m.filter(ImageFilter.GaussianBlur(3)).save(T+'feet.png')
# engraved plates
def plate(name,lines,w,h,col=(235,200,130)):
    im=Image.new('RGB',(w,h),(14,11,8)); d=ImageDraw.Draw(im)
    for t,fn,s,y in lines:
        f=font(fn,s); d.text(((w-d.textlength(t,font=f))/2,y),t,font=f,fill=col)
    im.save(T+name+'.png')
plate('pa',[('TURN AROUND','anton',92,14)],560,140); plate('pb',[('KEEP GOING DOWN','anton',84,20)],640,140)
for n in 'AB':
    im=Image.new('L',(512,512)); d=ImageDraw.Draw(im); f=font('anton',330); b=d.textbbox((0,0),n,font=f)
    d.text(((512-b[2]-b[0])/2,(512-b[3]-b[1])/2),n,font=f,fill=255); im.save(T+'btn'+n+'.png')
im=Image.new('L',(512,512)); ImageDraw.Draw(im).polygon([(110,150),(402,150),(256,390)],fill=255); im.save(T+'btnV.png')
# moon
n=ImageChops.multiply(noise(1024,1024,170),noise(1024,1024,60)).point(lambda v:min(255,150+int(v*.35)))
moon=Image.new('RGB',(1024,1024)); moon.paste(Image.merge('RGB',[n,n,n.point(lambda v:int(v*.93))]),(0,0)); d=ImageDraw.Draw(moon,'RGBA')
for _ in range(110):
    x,y,r=random.randint(0,1024),random.randint(0,1024),int(4+random.random()**3*60); d.ellipse([x-r,y-r,x+r,y+r],fill=(120,120,125,40),outline=(255,255,250,70),width=2)
moon.filter(ImageFilter.GaussianBlur(2)).save(T+'moon.png')

# eclipse (corona + dark disc)
rng=np.random.default_rng(11)
def fbm(w,h,c0,oct=6,sx=1.0,per=False):
    o=np.zeros((h,w),np.float32); a=1;t=0
    for k in range(oct):
        gw=max(2,int(w/(c0*sx)*2**k)); gh=max(2,int(h/c0*2**k))
        if gw>w or gh>h: break
        g=(rng.random((gh,gw))*255).astype(np.uint8)
        if per: g[:,-1]=g[:,0]
        o+=a*np.asarray(Image.fromarray(g).resize((w,h),Image.BICUBIC),np.float32)/255; t+=a; a*=.55
    return o/t
N=1536; y,x=np.mgrid[0:N,0:N].astype(np.float32)/(N/2)-1; r=np.hypot(x,y); th=np.arctan2(y,x)
R=.56; d=r-R
ang=fbm(2048,8,170,5,per=True)[4]; streak=ang[((th+np.pi)/(2*np.pi)*2047).astype(int)]
fine=fbm(2048,8,40,4,per=True)[4][((th+np.pi)/(2*np.pi)*2047).astype(int)]
out=np.clip(d,0,None)
cor=1.5*np.exp(-out/.010)+ (.20+.5*(streak-.4))*np.exp(-out/(.05+.10*streak))+.05*fine*np.exp(-out/.16)
cor*=(d>0)
cor+=.9*np.exp(-np.clip(-d,0,None)/.0045)*(d<=0)
spot=np.exp(-((x-R*np.cos(-.85))**2+(y-R*np.sin(-.85))**2)/.0045)*2.6*np.exp(-np.abs(d)/.05); cor=np.clip(cor+spot,0,None)
fade=np.clip((1-r)/.44,0,1); fade=fade*fade*(3-2*fade); cor*=fade
c=np.stack([cor*1.0,cor*.40+cor**2*.20,cor*.055+cor**2*.16],-1)
Image.fromarray((np.clip(c/1.6,0,1)**(1/2.2)*255).astype(np.uint8)).save(T+'corona.png')
m=fbm(N,N,330,6); disc=np.clip((R-r)/.004,0,1)
shade=.010+.030*np.clip(m-.35,0,1)+.05*np.exp(-np.clip(-d,0,None)/.05)
dc=np.stack([shade*.9,shade*1.0,shade*1.25],-1)
Image.fromarray(np.dstack([(np.clip(dc,0,1)**(1/2.2)*255),disc*255]).astype(np.uint8),'RGBA').save(T+'mdisc.png')
