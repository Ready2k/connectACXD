import numpy as np,wave
S=48000
track=np.zeros((int(115.2*S),2))
rng=np.random.default_rng(88)
def add(at,z,pan=0):
 i=int(at*S);z=z[:len(track)-i]
 track[i:i+len(z)]+=z[:,None]*np.array([1-pan,1+pan])**.5
def times(n):return np.arange(round(n*S))/S
def note(at,midi,vol,kind,pan=0):
 t=times([4.6,1.8,1.4][kind]);p=t*2*np.pi*440*2**((midi-69)/12)
 if kind==0:
  z=(np.sin(p)+.45*np.sin(p*1.003)+.14*np.sin(p*2.001))*np.minimum(t/.42,1)*np.minimum((4.6-t)/2.4,1)
 elif kind==1:
  z=(np.sin(p+.9*np.sin(2*p)*np.exp(-12*t))+.24*np.sin(2.004*p))*np.exp(-3.7*t)*np.minimum(1,t/.008)
 else:z=(np.sin(p)+.23*np.sin(2*p))*np.exp(-2.6*t)*np.minimum(1,t/.025)
 add(at,z*vol,pan)
for bar in range(48):
 a=bar*2.4
 root,ch=[(38,[57,61,64,66]),(42,[57,61,64,68]),(33,[56,59,61,64]),(40,[56,59,62,66])][bar%4]
 if 34<=bar<44:
  root,ch=[(35,[54,57,61,64]),(31,[55,59,62,66]),(30,[54,57,61,64])][bar%3]
  for beat in range(4):
   note(a+beat*.6,root,.115,2)
   if beat%2: note(a+beat*.6,ch[0]+12,.045,1,-.35)
 if bar>=46:root,ch=33,[57,59,61,64]
 for i,m in enumerate(ch):note(a,m,.035,0,(-1)**i*.6)
 note(a,root,.17,2)
 if bar<47 and bar not in [34,35,39,40,41,42]:
  for i,offset in enumerate([0,.45,.9,1.5,1.8] if bar in range(6,33) else [0,.9,1.5]):
   m=ch[[1,2,3,0,2][i]]+(12 if i in [1,2] else 0)
   note(a+offset,m,.091 if i==0 else .059,1,(-1)**i*.35)
   note(a+offset+.45,m,.019,1,(-1)**(i+1)*.72)
 if 6<=bar<=33 and bar not in [28,29]:
  for b in [0,1.2,1.95] if bar<26 else [0,1.2]:
   t=times(.5);add(a+b,.27*np.sin(2*np.pi*(51*t+2.2*(1-np.exp(-44*t))))*np.exp(-11*t))
  for i in range(8):
   t=times(.17);noise=np.diff(rng.normal(size=len(t)+1))
   add(a+i*.3,noise*np.exp(-47*t)*(.027 if i%4==2 else .008),.3*(-1)**i)
 if bar in [1,3,5,7,9,11,13,15,17,19,21,23,25,27,29,31,33,43,45]:
  t=times(.8);n=rng.normal(size=len(t));add(a+1.8,np.convolve(n,np.ones(16)/16,'same')*.085*np.exp(-8*abs(t-.6)))
for k in [5,6,7,9,10,11,12,13,15,16,22]:
 for i,m in enumerate([76,81] if k!=13 else [73,76,81,85]):
  note(4.8*k+2.4+i*.15,m,.085,1,.15)
for at in [83.9,93.6,101.1]:
 for k,m in enumerate(([78,83] if at<85 else [64,59])):
  note(at+.18*k,m,.13,1)
track*=np.minimum(1,(115.2-times(115.2))/2.2)[:,None]
with wave.open('score.wav','wb') as f:
 f.setparams((2,2,S,0,'NONE',''));f.writeframes((np.tanh(track*1.6)*30500).astype('<i2').tobytes())
