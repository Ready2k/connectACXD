from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import film as f
from film import *
mint,peach,lilac,sky=colors
dim='#162940';hair='#291e32';skin='#cd8263';tan='#efa77a';yellow='#ffda76'
def arc(x,y,r,a,b,col,w):d.arc((x-r,y-r,x+r,y+r),a,b,col,w)
def star(x,y,r,c):
 pts=[]
 for i in range(8):
  l=r if i%2==0 else r*.28
  pts.append((x+l*cos(i*pi/4),y+l*sin(i*pi/4)))
 d.polygon(pts,c)
def person(x,y,r,k,t,look=0):
 # separate shoulder, head and eye motion
 col=lilac if k else mint;face=tan if k else skin
 bob=sin(3.3*t+k)*r*.029
 Y=y+bob
 def pt(a,b):return (x+r*a,Y+r*b)
 def circ(a,b,z,c):dot(*pt(a,b),r*z,c)
 if not k:
  circ(-.64,-.98,.59,hair)
  arc(*pt(-.65,-.65),r*.52,208,339,peach,int(.09*r))
  box(x-r*1.06,Y-1.12*r,2.12*r,2.66*r,r,hair)
 box(x-1.41*r,y+.83*r,2.82*r,1.6*r,.75*r,col)
 box(x-.34*r,y+.4*r,r*.68,.84*r,.32*r,face)
 arc(x,y+.93*r,r*.43,5,175,ink,max(2,int(r*.04)))
 for a in [-1,1]:
  circ(.85*a,.11,.2,face)
  if not k:circ(.94*a,.3,.075,yellow)
 circ(0,0,.91,face)
 if k:
  for a,b,z in [(-.77,-.4,.34),(-.52,-.73,.39),(-.11,-.83,.47),(.36,-.79,.38),(.73,-.49,.36),(.89,-.24,.2)]:circ(a,b,z,hair)
 else:
  d.polygon([pt(-.96,-.32),pt(-.9,-.84),pt(-.5,-1.01),pt(.43,-1.02),pt(.9,-.82),pt(.96,-.32),pt(0,-.71)],hair)
  arc(*pt(-.82,-1.03),r*.91,12,99,hair,int(r*.37))
  arc(*pt(.89,-1),r*.91,80,167,hair,int(r*.36))
 for a in [-.36,.36]:
  arc(*pt(a,-.03),r*.17,221,319,hair,max(2,int(.04*r)))
  if (t+k*.8)%3.2<.14:line([pt(a-.08,.04),pt(a+.08,.04)],hair,4)
  else:circ(a+.045*look,.046,.068,hair)
  circ(a*1.55,.27,.092,'#e87664' if k else '#b96253')
  if not k:arc(*pt(a,.057),r*.28,0,360,ink,max(2,int(.034*r)))
 if not k:line([pt(-.08,.06),pt(.08,.06)],ink,max(2,int(r*.032)))
 arc(*pt(0,.25),r*.235,29,151,hair,max(2,int(.052*r)))
 star(x+.74*r,y+1.51*r,.21*r,white)
def family(x,t,mode):
 box(x,282,720,551,62,'#1c3051')
 dot(x+583,383,54,yellow);dot(x+564,368,50,'#1c3051')
 for a,b in [(84,87),(469,71),(635,181),(369,160)]:star(x+a,b+282,11+4*sin(t*3+a),peach)
 box(x+24,562,672,260,68,'#465396')
 person(x+232,486,121,False,t,1);person(x+499,569,87,True,t,-1)
 box(x+23,771,674,61,20,'#343e80')
 if mode!=0:
  a=x+305+int(151*(ease((t-.85)/1.9) if mode==8 else 1-ease((t-.85)/1.9) if mode==10 else .38))
  y=647+7*cos(t*2.2)
  box(a-47,y,94,164,17,ink,'#718aa3',3)
  dot(a-25,y+22,10,'#495572');dot(a-25,y+22,5,ink)
  box(a-64,y+84,34,56,17,skin);box(a+30,y+86,34,56,17,tan)
def card(x,y,w,c):
 h=w*.56;box(x,y,w,h,w*.054,c)
 for i in range(5):arc(x+w*.82,y+h*.73,w*(.08+i*.042),181,349,ink,max(2,int(w*.012)))
 star(x+w*.8,y+h*.27,w*.063,white)
 box(x+w*.088,y+h*.37,w*.139,w*.106,9,yellow)
 txt(x+w*.09,y+h*.71,'MAYA',int(w*.07),ink,0)
def tick(x,y,c=mint):
 dot(x,y,22,c);check(x,y,ink)
def label(x,y,msg,c):txt(x,y,msg,26,c,4)
def panel(x,y,w,h):box(x,y,w,h,42,'#0d1c34','#405475',3)
def appointment(x,t):
 panel(x,232,714,604)
 txt(x+48,271,'Branch appointments',44)
 for i,(day,time,what) in enumerate([('MON','10 am','School'),('WED','2 pm','Work meeting'),('SAT','9 am','Fully booked')]):
  y=389+i*135;v=ease((t-.4-i*.57)/.7)
  box(x+39,y,636,110,22,dim)
  label(x+70,y+36,day,white);txt(x+190,y+28,time,35,white,1)
  if v:
   box(x+357,y+16,300*v,78,17,'#4b323b')
   if v>.75:txt(x+506,y+33,what,31,peach,1,'ma')
def route(x,t):
 panel(x,237,717,601)
 label(x+46,282,'SATURDAY   /   BRANCH VISIT',peach)
 for i in range(7):
  for j in range(3):box(x+49+i*91,366+j*85,78,71,8,dim)
 pts=[(x+83,579),(x+210,579),(x+210,468),(x+449,468),(x+449,393),(x+623,393)]
 line(pts,'#425779',9)
 for i in range(5):
  a,b=pts[i];u,v=pts[i+1];k=min(1,max(0,t*1.9-i))
  if k:line([(a,b),(a+k*(u-a),b+k*(v-b))],peach,10)
 dot(*pts[0],18,peach);dot(*pts[-1],23,peach);dot(*pts[-1],9,ink)
 txt(x+52,671,'Home',33);txt(x+656,671,'Bank',33,white,0,'ra')
 txt(x+52,746,'Meet a bank colleague in person',34,mute,2)
def quality(x,t):
 panel(x,207,724,655)
 label(x+48,252,'SUPERVISOR   /   SAMPLE CONTACT',sky)
 txt(x+46,315,'Where did Mum need help?',40)
 line([(x+44,403),(x+675,403)],'#405475',2)
 for k,(title,body) in enumerate([('ACXD   /   FLOW TAG','Document help requested'),('ACXD   /   RETRY PATH','Top edge missing'),('CONTACT LENS   /   TRANSCRIPT','“Include all four corners.”')]):
  y=435+k*126;v=ease((t-.15-k*.73)/.6)
  if v:
   dot(x+70,y+44,11,mix(ink,mint,v))
   label(x+109,y,title,mix(ink,sky,v))
   txt(x+109,y+36,body,35,mix(ink,white,v),1)
def native_phone(z,m,t,i):
 if i==21:
  box(z,328,433,413,28,'#e1eaf6')
  txt(m,352,'EXAMPLE',25,'#36567c',4,'ma')
  box(m-116,419,232,224,10,white)
  txt(m,438,'CERTIFICATE',22,ink,0,'ma')
  for q in range(4):box(m-87,496+26*q,173-q*15,8,4,'#8399bc')
  for a in (-1,1):
   for b in (-1,1):
    u=m+143*a;v=531+132*b
    line([(u-a*25,v),(u,v),(u,v-b*25)],'#057260',6)
  txt(m,681,'Show all four corners',29,ink,1,'ma')
  return 'Start private scan'
 box(z,346,433,189,27,ink)
 wavebars(z+50,442,t,sky,31,61 if t<2.15 else 10,11)
 txt(m,574,'“Seven blue boats.”',35,ink,1,'ma')
 if t>2.15:txt(m,663,'Words recognised',30,'#056758',1,'ma')
 return 'Voice prompt'

def device(x,t,i):
 box(x-9,142,523,792,69,'#091323','#7186a1',3)
 box(x,151,505,774,61,'#f6f9ff');box(x+178,171,149,31,16,ink)
 z=x+36;m=x+252
 title={21:'Photo guide',22:'Your turn, Mum',4:'Junior account',5:'Scan document',6:'Your turn, Mum',7:'Join together',9:'Choose your card',11:'Junior account',14:'Your messages'}[i]
 txt(m,245,title,42,ink,0,'ma')
 a,b='',''
 if i in (21,22):a=native_phone(z,m,t,i)
 elif i==4:
  box(z,350,433,139,24,ink)
  txt(z+26,374,'“Will her birth',32,white,1);txt(z+26,418,'certificate do?”',32,white,1)
  if t>1:
   txt(z,538,'Yes. Include all four',34,ink,1);txt(z,586,'corners in the photo.',34,ink,1)
   txt(z,662,'Junior account guide',26,'#385075',2)
  a='Show example'
 elif i==5:
  box(z,326,433,338,30,ink)
  q=ease((t-1.35)/.85)
  box(z+60,349,313,273,9,white)
  txt(m,378,'BIRTH CERTIFICATE',24,ink,0,'ma')
  for l in range(4):box(z+90,442+l*32,240-28*(l%3),9,4,'#94acc2')
  if q<1:box(z+60,349,313,73*(1-q),0,ink)
  for k in [1,-1]:
   for l in [1,-1]:
    u=m+k*171;v=486+l*148
    line([(u-k*32,v),(u,v),(u,v-l*32)],mint,6)
  if t<2.65:line([(z+28,356+(t%1.35)*202),(z+405,356+(t%1.35)*202)],mint,5)
  b='Top edge missing' if t<2.1 else 'All four corners visible';a='Try again' if t<2.1 else 'Use photo'
 elif i in [6,7]:
  box(z,332,433,320,30,'#dbe8f8')
  if i==6:person(m,485,66,False,t)
  else:
   person(m-78,481,68,False,t,1);person(m+88,521,52,True,t,-1)
  box(z,644,433,40,0,'#f6f9ff')
  b='Selfie check' if i==6 else 'Together on camera'
  a='Pass the phone' if i==7 else 'Check complete' if t>2.4 else 'Look at the camera'
  if i==6 and t>2.4:tick(m+98,398)
 elif i==9:
  k=int(t>=1.15)+int(t>=2.35)
  card(z+9,362,415,[peach,mint,lilac][k])
  for l,c in enumerate([peach,mint,lilac]):
   dot(m-105+l*105,680,33,c)
   if l==k:check(m-105+l*105,680,ink)
  a='I like this one'
 elif i==11:
  card(z+9,342,415,lilac)
  tick(m,641);b='Account open';a='View account'
 else:
  box(z,343,433,326,25,'#e1ebfa')
  txt(z+26,381,'Junior account',34,ink)
  for l,s in enumerate(['We’ve reviewed your','document. Please','sign in to see the','update.']):txt(z+26,448+l*44,s,31,ink,2)
  a='Sign in'
 if b:txt(m,682,b,32,ink,1,'ma')
 if i!=4 or t>1:
  box(z,773,433,92,46,ink);txt(m,795,a,30,white,1,'ma')
  if i in [4,5,7,9] and 3<t<3.62:
   r=int((t-3)*88);arc(z+383,819,r,0,360,mint,3)
 box(m-75,893,150,6,3,ink)
def bank(x,t,i):
 panel(x,226,725,623)
 txt(x+45,268,'Application  /  JR–1042' if i==12 else 'Amazon Connect task',42)
 rows=[('PARENT IDENTITY','Checked'),('CHILD’S DOCUMENT','Checked'),('AUTHORITY TO APPLY','Needs review')] if i==12 else [('ASSIGNED TO','Junior accounts team'),('REVIEW REQUEST','Confirm parental authority'),('FAMILY STATUS','Free to leave the app')]
 for k,(s,b) in enumerate(rows):
  y=391+k*146
  v=ease((t-k*.55-.25)/.65)
  if v:
   c=peach if i==12 and k==2 else mint
   label(x+110,y,s,mix(ink,c,v))
   txt(x+110,y+38,b,37,mix(ink,white,v),1)
   if v>.6:
    if c==peach:dot(x+60,y+50,22,c);txt(x+60,y+28,'!',31,ink,0,'ma')
    elif i==12:tick(x+60,y+50)
    else:dot(x+60,y+50,10,c)
coral='#ff9189'
def synthface(x,y,t):
 # A fictitious adult shown as a moving three-dimensional mesh.
 yaw=.34*sin(2*t)
 for row in range(-17,18):
  v=row/18
  prev=None
  for col in range(-20,21):
   u=col/20
   q=math.sqrt(1-v*v)
   a=u*1.48
   z=123*q*cos(a)+37*math.exp(-a*a*18-(v-.10)**2*24)
   X=127*q*sin(a)*(1-.24*max(v,0))
   Y=164*v+6*sin(3*t)
   pt=(int(x+X*cos(yaw)+z*sin(yaw)),int(y+Y))
   c=mix('#33405a',lilac,.43+.44*cos(a*2+v*2))
   if prev:line([prev,pt],c,1)
   if col%2==0:dot(*pt,2,c)
   prev=pt
 for k in [-1,1]:
  m=x+45*k+110*sin(yaw);b=y-27+6*sin(3*t)
  box(m-19,b,38,8,4,white)
 box(x-26+115*sin(yaw),y+71+6*sin(3*t),52,7+abs(11*cos(11*t)),4,white)
def fraud(x,t,i):
 panel(x,206,726,657)
 label(x+47,246,'SECURITY TEST   /   JR–2087',coral)
 line([(x+48,307),(x+677,307)],'#324565')
 m=x+363
 if i==15:
  synthface(m,503,t)
  for k in [-1,1]:
   for l in [-1,1]:
    a=m+k*185;b=505+l*169
    line([(a-k*35,b),(a,b),(a,b-l*35)],sky,4)
  txt(m,713,'Synthetic adult',42,white,0,'ma')
  txt(m,782,'Generated face and voice',29,mute,2,'ma')
 elif i==16:
  txt(m,362,'“Four green kites.”',52,white,0,'ma')
  wavebars(x+98,543,t,lilac,45,74 if t<2.4 else 10,12)
  if t>2.25:
   tick(x+148,705);txt(x+195,674,'Words match',42)
   txt(m,754,'Speaker identity still unknown',32,mute,2,'ma')
  else:txt(m,703,'Checking the words…',34,mute,2,'ma')
 elif i==17:
  for k,(s,v) in enumerate([('DOCUMENT   /   TEXT EXTRACTED','21 MAY 2015'),('ISSUER RECORD   /   SIMULATED','12 MAY 2015')]):
   if t>k*1.1:
    y=341+k*164
    box(x+43,y,640,143,22,dim)
    label(x+70,y+18,s,mute)
    txt(x+70,y+59,v,46,coral if k else white)
  if t>2.28:
   box(x+44,714,638,95,21,'#502e41')
   txt(m,732,'Dates disagree',40,coral,0,'ma')
 else:
  rows=([('SPOKEN WORDS','Match',mint),('ADULT FACE LIVENESS','Inconclusive',peach),('DOCUMENT CHECK','Issuer mismatch',coral)] if i==18 else [('BANK DECISION','On hold',coral),('AMAZON CONNECT TASK','Specialist review',sky),('ACCOUNTS OPENED','0',white)])
  for k,(s,v,c) in enumerate(rows):
   q=ease((t-.24-.78*k)/.55);b=354+157*k
   if q:
    dot(x+72,b+55,13,mix(ink,c,q))
    label(x+117,b,s,mix(ink,c,q))
    txt(x+116,b+40,v,46,mix(ink,white,q),1)

scenes=[
(2,'JUNIOR ACCOUNTS   /   MAYA, AGE 11',['“Mum, can I get','my first card?”'],''),
(1,'THE CHALLENGE   /   FIND THE TIME',['Book in advance.','Find a time we','can both make.'],''),
(1,'THE CHALLENGE   /   GET THERE',['Travel to a branch','or book a long','video call.'],'Either way, we both need time with a bank colleague.'),
(0,'SUNDAY   /   AT HOME',['“We’re both here.','Can we do it now?”'],'Mum signs in on her phone.'),
(3,'TOUCHPOINT   /   ASK BY VOICE',['“What do I need','for Maya?”'],'Agentic CX Designer checks the bank’s guide.'),
(0,'BANK APP   /   PRIVATE SCAN',['“Move back a little.','That’s it.”'],'The bank app spots a cropped edge and asks for a retake.'),
(3,'PARENT   /   IDENTITY CHECK',['“Now look at','the camera.”'],'The bank checks Mum’s selfie separately with Rekognition Face Liveness.'),
(0,'FAMILY   /   ONE APPLICATION',['Join on camera','or pass the phone.'],'The bank checks parental authority separately.'),
(2,'MUM   /   HANDOVER',['“Your turn, Maya.”'],'Mum’s balances and documents stay private.'),
(2,'MAYA   /   CHILD VIEW',['“Can I have','the purple one?”'],'Maya picks her card. Only Mum can apply.'),
(0,'MUM   /   FINAL REVIEW',['“Hand it back.','I’ll check it all.”'],'Mum signs in again and confirms the application.'),
(0,'ALL CHECKS PASSED   /   AT HOME',['Maya’s first','account is open.'],'No branch visit. No appointment. No call.'),
(1,'ALTERNATE OUTCOME   /   BANK VIEW',['What if one check','needs a colleague?'],'The application is saved and stays pending.'),
(3,'BEHIND THE SCENES   /   REVIEW',['One question goes','to a specialist.'],'A Connect task reaches the junior team. The family can leave the app.'),
(0,'LATER   /   IN THE APP',['The bank replies','in the app.'],'No need to stay on a call or start again.'),
(2,'NEW APPLICATION   /   FRAUD SIMULATION',['What if the parent','is AI-generated?'],'A second applicant submits an altered document and a synthetic selfie.'),
(2,'SYNTHETIC VOICE   /   FRESH PHRASE',['The voice gets','every word right.'],'Connect recognises the phrase. The words alone can’t identify the speaker.'),
(1,'BANK VIEW   /   DOCUMENT CHECK',['The date looks','convincing.'],'Textract reads the date. The bank compares it with a simulated issuer record.'),
(1,'BANK VIEW   /   INDEPENDENT CHECKS',['The selfie check','is inconclusive.'],'The correct words cannot override the conflicting evidence.'),
(0,'BANK VIEW   /   DECISION',['No account opens.','A specialist checks.'],'The bank puts the application on hold. Amazon Connect routes the review.'),
(2,'JUNIOR ACCOUNTS',['One phone.','Two people.','On their time.'],'Amazon Connect  +  Agentic CX Designer')]
scenes.extend([
(0,'LIVE SYNC   /   IMAGE CARD',['“Can you show me','an example?”'],'Touchpoint shows a sample. Mum starts the scan in the bank app.'),
(3,'CONNECT   /   AGENTIC VOICE',['“Please say','seven blue boats.”'],'Connect recognises the words. The bank compares them with a one-time phrase.'),
(3,'SERVICE QUALITY   /   TEAM VIEW',['Where did Mum','need help?'],'ACXD shows the retry. Contact Lens lets the team review what was said.')])
order=[0,1,2,3,4,21,5,22,6,7,8,9,10,11,12,13,14,15,16,17,18,19,23,20]
def render(n):
 global d
 i=order[n//120];t=(n%120)/25;T=n/25
 j,title,ls,sub=scenes[i];c=colors[j];im=bg(j).copy();f.d=d=ImageDraw.Draw(im)
 silk(T*.72,j,838,95)
 wavebars(106,82,T,c,7,20,10)
 txt(201,58,'Amazon Connect Customer',34,white,1)
 txt(1812,61,'JUNIOR ACCOUNTS   /   SIMULATED JOURNEY',24,mute,4,'ra')
 box(106,1003,1706,4,2,'#28374c');box(106,1003,max(4,1706*T/115.2),4,2,c)
 x=1040+int(905*(1-ease(t/.7)))
 if i in [0,3,8,10,20]:family(x,T if i==0 else t,i)
 elif 15<=i<=19:fraud(x,t,i)
 elif i==23:quality(x,t)
 elif i==1:appointment(x,t)
 elif i==2:route(x,t)
 elif i in [12,13]:bank(x,t,i)
 else:device(x+110,t,i)
 s=100 if i==20 else 88
 while max(font(s).getlength(a) for a in ls)>900:s-=1
 label(109,214 if i==20 else 260,title,c)
 reveal(103,278 if i==20 else 335,ls,t,s,c,.25)
 if sub:
  v=ease((t-.75)/.6)
  words=sub.split();lines=['']
  for word in words:
   if font(39,2).getlength(lines[-1]+' '+word)>827:lines.append('')
   lines[-1]=(lines[-1]+' '+word).strip()
  for k,a in enumerate(lines):
   if v:txt(109,(667 if i==20 else 650 if i==2 else 602)+k*54+int(22*(1-v)),a,39,mix(ink,white,v),2)
 if i==20 and t>4:im=Image.blend(im,Image.new('RGB',im.size,'#060d1d'),(t-4)/.8)
 return im
if __name__=='__main__':
 if 'test' in sys.argv:
  sheet=Image.new('RGB',(1760,1488),ink)
  for i in range(24):sheet.paste(render(i*120+86).resize((440,248)),(i%4*440,i//4*248))
  sheet.save('story.jpg',quality=94)
 else:
  p=subprocess.Popen('ffmpeg -loglevel error -y -f rawvideo -pix_fmt rgb24 -s 1920x1080 -r 25 -i - -i score.wav -c:v libx264 -crf 17 -preset veryfast -pix_fmt yuv420p -c:a aac -b:a 224k -movflags +faststart Junior-Accounts.mp4'.split(),stdin=subprocess.PIPE)
  for n in range(2880):p.stdin.write(render(n).tobytes())
  p.stdin.close();sys.exit(p.wait())
