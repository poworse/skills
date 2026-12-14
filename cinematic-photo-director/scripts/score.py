"""Render an authored cue sheet with a small additive instrument ensemble. No external samples."""
import json,sys
import numpy as np
from scipy.signal import butter,sosfilt,fftconvolve
from scipy.io.wavfile import write
from math import pi
def render(plan,cues,output):
    sr=48000
    n=round(plan['duration']*sr)
    rng=np.random.default_rng(cues.get('seed',75))
    uniform=rng.uniform
    bed=np.zeros((n,2),np.float32)
    fx=np.zeros_like(bed)
    def clock(d):return np.arange(round(sr*d),dtype=np.float32)/sr
    def noise(t,lo,hi):
        x=sosfilt(butter(2,[lo,hi],'bandpass',fs=sr,output='sos'),rng.standard_normal(len(t)))
        return (x/(x.std()+1e-8)).astype(np.float32)
    def put(at,wave,amp,pan,dst=bed):
        start=round(at*sr);lo=max(start,0);hi=min(n,start+len(wave))
        if hi>lo:dst[lo:hi]+=wave[lo-start:hi-start,None]*amp*np.sqrt([1-pan,pan])
    def note(at,midi,level,pan,hold=0):
        t=clock(hold+3.3 if hold else 4.6)
        freq=440*2**((midi-69)/12);x=np.zeros_like(t)
        if hold:
            for delta in [-.0032,.0001,.0027]:
                phase=2*pi*freq*t*(1+delta)+uniform(0,6)+.085*np.sin(31*t+uniform(0,6))
                for k in range(1,8):
                    x+=np.sin(k*phase)*np.exp(-k*.19)*k**(-1.06)
            x*=.51*(1-np.exp(-t*3.9))*np.exp(-np.maximum(0,t-hold)*2.1)*(.83+.17*np.sin(2.4*t))
        else:
            for k,g in [(1,1),(2,.36),(3,.168),(4,.12),(5,.06),(6,.035),(8,.014)]:
                phase=2*pi*freq*k*(1+.00015*k*k)*t
                x+=g*(np.sin(phase)+.44*np.sin(phase*1.00145))*np.exp(-t*(.74+.36*k))
            x+=(.081*noise(t,520,5900)+.12*np.sin(2*pi*freq*.497*t))*np.exp(-t*39)
            x*=1-np.exp(-t*195)
        put(at,x,level,pan)
    for at,d,level,notes in cues.get('chords',[]):
        for i,pitch in enumerate(notes):
            note(at+uniform(0,.05),pitch,level*(.64 if i else 1),.48 if i==0 else uniform(.15,.85),d)
    for at,key,lvl in cues.get('melody',[]):
        note(at,key,lvl,uniform(.32,.68))
    for at,kind,amp in cues.get('hits',[]):
        t=clock(4)
        if kind=='drum':
            f=uniform(49,58)
            y=sum(a*np.sin(2*pi*b*(f*t+1.85*(1-np.exp(-t*31))))*np.exp(-r*t) for a,b,r in [(1,1,2.3),(.64,1.51,3.4),(.43,2.23,4),(.18,3.94,10),(.11,5.12,13)])
            y+=.5*noise(t,130,570)*np.exp(-18*t)+.14*noise(t,1200,4800)*np.exp(-38*t)
            put(at,y*(1-np.exp(-t*352)),amp,.5,fx)
        elif kind=='air':
            for p in [.16,.84]:
                env=np.exp(-np.abs(t-1.3)*np.where(t<1.3,3.7,2.5))
                put(at-1.3,(noise(t,100,480)+.26*noise(t,860,3200)+.15*noise(t,3400,9500))*env,amp,p,fx)
        elif kind=='step':
            t=clock(.7)
            y=noise(t,80,230)*np.exp(-30*t)+.42*noise(t,480,2350)*np.exp(-30*t)+.095*noise(t,1500,5200)*np.exp(-15*t)
            put(at,y+.42*noise(t,160,720)*np.exp(-np.abs(t-.1)*38),amp,uniform(.28,.59),fx)
        elif kind=='bell':
            t=clock(7)
            for k,v,r in [(1,1,.44),(.5,.38,.31),(1.004,.34,.64),(1.51,.27,.68),(2.01,.28,1),(2.71,.13,1.3),(4.09,.08,1.6)]:
                put(at,np.sin(2*pi*cues.get('bellHz',220)*k*t)*np.exp(-r*t)*(1-np.exp(-114*t)),amp*v,uniform(.3,.7))
        else:raise ValueError('unrecognized sound '+kind)
    if cues.get('wind'):
        for p in [.17,.83]:
            t=clock(plan['duration']);put(0,(noise(t,98,600)+.15*noise(t,1100,3600))*(.62+.24*np.sin(t*1.49+p*4)),cues['wind'],p,fx)
    t=clock(4.2)
    mixed=bed+fx
    for p in range(2):
        h=noise(t,155,4700)*np.exp(-1.9*t)*np.minimum(1,t/.12)**2;h[:1300]=0
        for v in [.043,.084,.159]:h[int(sr*v*uniform(.85,1.1))]+=12
        h/=np.linalg.norm(h)
        mixed[:,p]+=.43*fftconvolve(.78*bed[:,p]+.22*bed[:,1-p]+.44*fx[:,p],h)[:n]
    t=clock(n/sr)
    mixed*=np.minimum(1,np.minimum(t/.095,(n/sr-t)/min(1.9,n/sr*.2)))[:,None]
    if np.max(np.abs(mixed))<.0001:raise ValueError('Empty cue sheet')
    mixed=np.tanh(.175*mixed/np.sqrt(np.mean(mixed**2)))*.94
    write(output,sr,np.int16(mixed*32767))
if __name__=='__main__':
    with open(sys.argv[1]) as f:plan=json.load(f)
    with open(sys.argv[2]) as f:cues=json.load(f)
    render(plan,cues,sys.argv[3])
