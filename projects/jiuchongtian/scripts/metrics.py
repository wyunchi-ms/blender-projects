import numpy as np
from pathlib import Path
cache=Path(__file__).resolve().parents[1]/'.venv'/'rush'
c=np.load(cache/'camera.npy')
v=np.diff(c[:,:3,3],axis=0)*60
vel=np.linalg.norm(v,axis=1)
a=np.degrees(np.arccos(np.clip(((c[:-1,:3,:3]*c[1:,:3,:3]).sum((1,2))-1)/2,-1,1)))*60
print("Portal jumps",(np.where(vel>500)[0]+1)/60)
vel[vel>500]=0
for b,e in [(0,22),(22,51),(51,70),(70,96),(96,120)]:
 lo=b*60;hi=e*60-1
 q=vel[lo:hi];r=a[lo:hi]
 print(b,e,'metres, avg, max m/s, max deg/s, time',q.sum()/60,q.mean(),q.max(),r.max(),b+r.argmax()/60)
print("spikes",np.unique(np.round(np.where(a>250)[0]/60,1)))
print("total length",sum(vel)/60)
print('inversions',(np.where((c[1:,2,1]<0)&(c[:-1,2,1]>=0))[0]+1)/60)
