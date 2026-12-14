"""Stereo temp track for editorial preview. Deterministic synthesized sounds only."""
import math, wave
import numpy as np
from pathlib import Path
root=Path(__file__).resolve().parents[1]
import sys
rush='--rush' in sys.argv
cache=root/'.venv'/('rush' if rush else 'ride')
fps=60 if rush else 30
sr=48000
n=120*sr
out=np.zeros((n,2),dtype='f')
r=np.random.default_rng(8372)
pi=np.pi
def tvec(sec):return np.arange(round(sec*sr),dtype='f')/sr
def filtered(count,low,high):
    # Short FIR in the frequency domain, used for wind and water beds.
    f=np.fft.rfftfreq(count,1/sr)
    env=np.exp(-np.square(f/high))*(1-np.exp(-np.square(f/low)))
    a=np.fft.irfft(env*(r.normal(size=len(f))+1j*r.normal(size=len(f))),n=count).astype('f')
    return a/(a.std()+1e-9)
def put(t,sound,level,pan=0):
    i=int(round(t*sr))
    l=max(0,-i);h=min(len(sound),n-i)
    if h<=l:return
    a=sound[l:h]*level
    stereo=out[i+l:i+h]
    stereo[:,0]+=a*np.sqrt((1-pan)*.5)
    stereo[:,1]+=a*np.sqrt((1+pan)*.5)
def echo(t,a,v,p=0):
    put(t,a,v,p)
    for delay,m in [(.107,.164),(.228,.104),(.347,.086),(.501,.043),(.77,.024)]:
        put(t+delay,a,v*m,-p)
cam=np.load(cache/'camera.npy')
speed=np.linalg.norm(np.gradient(cam[:,:3,3],axis=0),axis=1)*fps
if rush:
    jumps=speed>400
    speed[jumps]=np.interp(np.flatnonzero(jumps),np.flatnonzero(~jumps),speed[~jumps])
speed=np.minimum(speed/(102. if rush else 54.),1)
t=tvec(120)
vel=np.interp(t,np.arange(len(speed))/fps,speed).astype('f')
water=np.exp(-((t-40)/6.)**2)+np.exp(-((t-76)/3.)**2)
if rush:
    water=sum(np.exp(-((t-sec)/w)**2) for sec,w in [(14,2.6),(25,1.17),(31,1.17),(60,1.7)])
for channel in range(2):
    # Stereo layers of moving air with turbulence coupled to camera velocity.
    breeze=filtered(n,78,564)
    gust=filtered(n,28,145)
    hiss=filtered(n,530,3370)
    drift=.87+.096*np.sin(1.72*t+channel)+.07*np.sin(2.71*t+channel)
    out[:,channel]+=drift*(breeze*(.006+.035*vel)+gust*(.007+.039*vel)+hiss*(.0016+.009*vel+.008*water))
del breeze,gust,hiss,water,drift,vel
def bell(start,freq,level,pan,dur=6):
    x=tvec(dur)
    a=np.zeros_like(x)
    for ratio,strength,decay in [(1,.85,.42),(2.006,.34,.64),(2.71,.082,1.03),(3.94,.053,1.71),(5.18,.022,3.8)]:
        a+=np.cos(2*pi*x*freq*ratio)*np.exp(-x*decay*(6/dur))*strength
    echo(start,a*(1-np.exp(-x*54))*np.minimum(1,(dur-x)*3),level,pan)
for start,pitch,level,pan in [(0.3,146.83,.118,-.15),(6.35,587.33,.038,.32),(15.6,220,.055,.35),(31.6,293.66,.061,-.31),(42.6,440,.042,.46),(51.1,146.83,.077,-.31),(60.73,220,.066,.14),(69.9,293.66,.078,-.25),(98,110,.057,.43),(104,146.83,.098,-.13),(109,293.66,.071,.25),(112.2,440,.046,-.25),(115.2,587.33,.038,.25)]:
    bell(start,pitch,level,pan,8 if pitch<=220 else 4.8)
# Resonant, gently detuned strings; breath between phrases.
def string(start,hz,duration,pitchbend=0):
    x=tvec(duration)
    env=np.sin(pi*x/duration)**1.35
    for ch in [-1,1]:
        phase=2*pi*hz*x*(1+ch*.0014)+.075*np.sin(2*pi*x*4.93)+pitchbend*np.sin(pi*x/duration)
        a=np.sin(phase)*.74+.2*np.sin(2.001*phase)+.13*np.sin(2.997*phase)
        put(start,a*env,.034,ch*.57)
for start,hz,duration in [(0,146.83,14),(1,220,12),(9,164.81,12),(14,110,13),(21,196,14),(24,146.83,11),(31,98,15),(38,146.83,12),(45,220,11),(49,164.81,11),(53,110,13),(59,146.83,12),(64,73.42,17),(70,110,15),(76,98,12),(81,73.42,13),(88,55,15),(95,73.42,12),(103,110,11),(106,146.83,15),(109,220,12),(112,293.66,8)]:
    string(start,hz,duration,.17)
for i,start in enumerate([6.8,22.2,34.5,44,54.8,61,69,76,79.4,97.8,104,109,114]):
    if rush:start=[3.4,13.08,24.31,29.5,35.27,42.66,47.44,54.58,63.71,79.4,84.9,93.1,108.3][i]
    x=tvec(2.8)-1.4
    a=filtered(len(x),85,1300)
    env=np.exp(-np.abs(x)*3.7)
    put(start-1.4,a*env,.031 if i<5 else .072,(-1)**i*.42)
    if i in (5,6,9,10):
        echo(start-.55,np.sin(2*pi*(670*x-54*x*x))*env,.029,.31)
# Thunder and a low breath under the dragon flyby.
for i,start in enumerate([78.27,89.27,92.47,95.4,99.91,103.15]):
    if rush:start=[63.35,95.92,97.69,99.85,102.14,105.5][i]
    x=tvec(5.45)
    a=filtered(len(x),24,105)+.31*filtered(len(x),100,344)
    env=np.minimum(x*(1.55 if i==0 else 13.),1.)*np.exp(-x*.86)*(.86+.21*np.sin(12*x)+.12*np.sin(21*x))
    echo(start,a*env,.146 if i==0 else .127,(-1)**i*.46)
if rush:
    # Each threshold inhales, resonates, then opens. Use a small delay on the
    # opposite side. Preserve silence at the peak before the dive.
    for i,start in enumerate([22,51,70,96]):
        x=tvec(2.8)
        fx=np.sin(2*pi*(51*x+42*(1-np.exp(-5*x))))*np.minimum(1,60*x)*np.exp(-3.6*x)
        air=filtered(len(x),112,2800)*np.exp(-6*x)
        echo(start-.018,.9*fx+.43*air,.143,(-1)**i*.26)
        put(start-2.8,(fx*.6+air*.51)[::-1],.091)
        bell(start+.09,[293.66,440.,220.,146.83][i],.058,.36)
    for start in [40.12,75.86]:
        out*= (1-.83*np.exp(-((t-start)/.82)**4))[:,None]
        bell(start,880,.021,-.45,1.5)
    for start in [1.07,41.64,77.1,106.71]:
        x=tvec(2.6)
        a=np.sin(2*pi*(43.*x+26.*(1.-np.exp(-2.1*x))))+.56*filtered(len(x),44,291)
        echo(start,a*np.minimum(1,14*x)*np.exp(-1.74*x),.128)
    for i,start in enumerate([12.85,26.5,28.,32,38.2,42.66,44.4,47.42,55.9,61.7,72.51,74,77.63,78.25,78.95,79.58,82.32,84.9,87.6,90.3,92.6]):
        x=tvec(1.14)-.57
        swish=np.exp(-np.abs(x)*10)*filtered(len(x),175,1830)
        for side in [-1,1]:
            pan=np.clip(.5+side*(-1)**i*x*2.7,0,1)
            put(start-.57,swish*pan,.091,side)
    for j in range(2):
        x=tvec(10.)
        a=filtered(len(x),63,420)
        out[81*sr:91*sr,j]+=.032*a*np.sin(pi*x/10)*(.74+.56*np.cos(x*pi*.4+pi*j))
out*=np.clip(np.minimum(t*.98,(120-t)*.48),0,1)[:,None]
out=.94*np.tanh(out*1.71)
print('track peak / rms',np.abs(out).max(),np.sqrt(np.mean(out**2)),flush=True)
with wave.open(str(cache/'air.wav'),'wb') as wav:
    wav.setparams((2,2,sr,n,'NONE','NONE'))
    wav.writeframes((out*32767).astype('<i2').tobytes())
