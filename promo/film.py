from PIL import Image,ImageDraw,ImageFont
import numpy as np, math, functools,sys,subprocess,wave
from math import sin,cos,pi
cache=functools.lru_cache(None)
W,H=1920,1080
white='#f5f9ff'; mute='#aec1d9'; ink='#081428'
colors=['#73efd3','#ffbd80','#baaaff','#77d6ff']
@cache
def font(s,b=0):
 return ImageFont.truetype('/System/Library/Fonts/'+('Avenir Next.ttc' if b<4 else 'SFNSMono.ttf'),s,index=[0,2,5,7,0][b])
def txt(x,y,a,s,c=white,b=0,anchor='la'):
 d.text((x,y),a,font=font(s,b),fill=c,anchor=anchor)
def box(x,y,w,h,r,c,outline=None,k=2):
 d.rounded_rectangle((x,y,x+w,y+h),r,c,outline,k)
def line(points,col,w=3):
 d.line(points,col,w,joint='curve')
def dot(x,y,r,c):
 d.ellipse((x-r,y-r,x+r,y+r),c)
def ease(a):
 return 1-(1-max(0,min(1,a)))**4
def rgb(c):return np.array(list(bytes.fromhex(c[1:])))
def mix(a,b,v):return tuple((rgb(a)*(1-v)+rgb(b)*v).astype(int))
@cache
def bg(j):
 y,x=np.mgrid[0:540,0:960]
 a=np.exp(-((x-725)**2+(y-245)**2)/74000)[:,:,None]
 n=np.random.default_rng(21).normal(0,1.25,a.shape)
 return Image.fromarray(np.clip([6,13,29]+a*(rgb(colors[j])*.16)+n,0,255).astype('uint8')).resize((W,H))
def wavebars(x,y,t,c,num=25,h=30,step=11):
 for i in range(num):
  v=4+h*(.5+.5*sin(i*.56+t*7))*(.56+.44*cos(i*.25-t*4))
  box(x+i*step,y-v,step*.59,2*v,step*.28,c)
def silk(t,j,cy,amp):
 c=colors[j]
 for i in range(38):
  p=i/37
  pts=[]
  for x in range(-4,W+7,6):
   u=x/W
   val=sin(6*u+t*1.35+2*p)+.44*sin(11*u-t*1.7+3*p)+.18*cos(17*u+t+3*p)
   pts.append((x,int(cy+amp*(val*.52+.54*p-.3))))
  line(pts,mix('#142444',c,.18+.72*p**3),2)
def check(x,y,c):
 line([(x-10,y),(x-3,y+7),(x+11,y-8)],c,5)
def header(j,t):
 c=colors[j]
 wavebars(106,82,t,c,7,20,10)
 txt(201,58,'Amazon Connect',34,white,1)
 txt(1812,61,'CONCEPT FILM   /   UI MOCKUPS',24,mute,4,'ra')
 box(106,1003,1706,4,2,'#28374c')
 box(106,1003,max(4,1706*t/48),4,2,c)
def phone(j,t,x):
 c=colors[j]
 box(x-9,151,509,772,68,'#091323','#617589',3)
 box(x,160,491,754,60,'#f5f8ff')
 box(x+178,180,135,29,16,'#0a1323')
 txt(x+40,247,['My appointments','My stay','My mortgage'][j],42,ink)
 z=x+37
 box(z,326,417,223,27,ink)
 if j==0:
  txt(z+25,343,'JUNE',24,c,4)
  for i in range(5):
   a=z+49+80*i
   if i==1:box(a-35,392,70,132,19,c)
   if i==4:box(a-35,392,70,132,19,None,c,2)
   txt(a,405,['M','T','W','T','F'][i],25,ink if i==1 else white,1,'ma')
   txt(a,453,str(9+i),33,ink if i==1 else white,0,'ma')
 if j==1:
  dot(z+319,389,31,c)
  dot(z+305,378,30,ink)
  for i in range(8):
   a=z+20+48*i; b=510-[55,95,120,157,132,62,80,101][i]
   box(a,b,44,516-b,3,'#223450')
   for v in range(b+10,506,21):
    for u in range(2):
     if (v+u*3+i)%5<3:box(a+8+18*u,v,8,10,1,c)
 if j==2:
  txt(z+25,347,'TERM',23,c,4);txt(z+25,386,'25 years',54)
  box(z+27,494,362,6,3,'#354967');box(z+27,494,192,6,3,c);dot(z+219,497,14,c)
 txt(z,584,['Tuesday confirmed','Step-free room','Comparison saved'][j],34,ink)
 txt(z,641,['Friday requested','Arrival at 1 am','Session paused'][j],29,'#4a5a73',2)
 box(z,731,417,98,48,ink);wavebars(z+60,780,t,c,28,28,11)
 box(z+135,879,146,6,3,ink)
def desk(j,t,x):
 c=colors[j]; w=766
 box(x,218,w,630,38,'#101e36','#475976')
 dot(x+53,278,10,c);txt(x+81,255,['Booking coordinator','Duty manager','Fraud specialist'][j],34)
 line([(x+2,329),(x+w-2,329)],'#354968',2)
 rows=[
 [('FRIDAY  /  10:30','Slot taken by another patient'),('TUESDAY  /  09:00','Original booking protected'),('NEXT STEP','Offer another time')],
 [('ORIGINAL HOTEL','Assigned room out of service'),('SISTER HOTEL','Step-free room secured'),('TRANSFER','Taxi dispatched')],
 [('REASON FOR TRANSFER','Unrecognised payment'),('CARD STATUS','No block submitted'),('DATA SHARED','Mortgage details excluded')]][j]
 for i,(a,b) in enumerate(rows):
  v=ease((t-.18-i*.72)/.65);y=364+i*151+int(24*(1-v))
  if v>0:
   dot(x+59,y+44,22,mix('#101e36',c,v*.17))
   if i: check(x+59,y+44,c)
   else:txt(x+59,y+21,'!',32,c,0,'ma')
   txt(x+106,y,a,22,mix('#101e36',c,v),4)
   txt(x+106,y+37,b,34,mix('#101e36',white,v),1)
stories=[
 (['“Can I move to','Friday and keep','Tuesday for now?”'],['Friday fills up.','Tuesday is safe.']),
 (['“We land at 1 am.','Is our step-free','room still booked?”'],['Room unavailable.','New hotel booked.','Taxi on its way.']),
 (['“My card’s gone.','I don’t recognise','that payment.”'],['Fraud takes priority.','The mortgage','can wait.'])]
def reveal(x,y,lines,t,size,c,delay=.18):
 for i,a in enumerate(lines):
  v=ease((t-i*delay)/.74)
  if v: txt(x,y+i*int(size*1.15)+int((1-v)*48),a,size,mix('#09132a',c if i==len(lines)-1 else white,v))
def frame(T):
 global d
 j= int((T-4.8+.00001)/9.6) if 4.8<=T<33.6 else 3
 im=bg(j).copy();d=ImageDraw.Draw(im);c=colors[j]
 if T<4.8:
  silk(T,j,790,178)
  reveal(104,237,['Plans change.','Can service keep up?'],T,142,c,.85)
 elif T<33.6:
  t=round(T-4.8-9.6*j,4);back=t>=4.8;u=t%4.8
  silk(T,j,758,163)
  # Shade the lower waves under the customer copy
  txt(109,252,'0'+str(j+1)+'   /   '+['HEALTHCARE','HOTELS','BANKING'][j],27,c,4)
  reveal(103,328,stories[j][back],u,83 if back else 88,c)
  if back:desk(j,u,1027+int((1-ease(u/.76))*900))
  else:phone(j,u,1188+int((1-ease(u/.75))*750))
 elif T<40.8:
  t=T-33.6
  reveal(105,187,['Follow one decision.'],t,107,c)
  txt(110,349,'Agentic CX Designer  /  Amazon Connect',41,mute,2)
  line([(126,582),(1774,582)],'#2a405a',5)
  end=128+int(1646*min(1,t/5.2))
  line([(126,582),(end,582)],c,5);dot(end,582,10,c)
  for i,(a,b) in enumerate([('Customer','“Wait.”'),('ACXD','Pause action'),('Service','Check status'),('Connect','Route to agent')]):
   x=134+i*429;v=ease((t-i*1.35)/.5)
   dot(x,582,33,mix('#21334b',c,v));dot(x,582,15,ink)
   txt(x-23,660,a.upper(),26,mix('#52647e',c,v),4)
   txt(x-23,720,b,46,mix('#52647e',white,v))
 else:
  t=T-40.8;silk(T,j,810,155)
  reveal(104,198,['When plans change,','keep the promise.'],t,132,c,.52)
  if t>1.25:txt(110,567,'Amazon Connect  +  Agentic CX Designer',46,mix('#09132a',white,ease((t-1.25)/.7)),1)
 header(j,T)
 if T>47:im=Image.blend(im,Image.new('RGB',im.size,'#060d1d'),(T-47))
 return im
if __name__=='__main__':
 if 'test' in sys.argv:
  sheet=Image.new('RGB',(1440,1080))
  for i,t in enumerate([3,8,12,18,22,27,32,40,46]):
   sheet.paste(frame(t).resize((480,270)),(i%3*480,i//3*270))
  sheet.crop((0,0,1440,810)).save('check.jpg',quality=95)
 else:
  p=subprocess.Popen('ffmpeg -loglevel error -y -f rawvideo -pix_fmt rgb24 -s 1920x1080 -r 25 -i - -i score.wav -c:v libx264 -crf 16 -preset veryfast -pix_fmt yuv420p -c:a aac -b:a 224k -movflags +faststart Connect-Concept.mp4'.split(),stdin=subprocess.PIPE)
  for i in range(1200):p.stdin.write(frame(i/25).tobytes())
  p.stdin.close();sys.exit(p.wait())
