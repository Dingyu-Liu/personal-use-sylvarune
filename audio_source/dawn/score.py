"""SylvaRune / First Light. Original 6/8 score for chamber ensemble.
Run with Python 3.10+, numpy and soundfile. Input directory from fetch_samples.py.
"""
import sys
from functools import lru_cache
from pathlib import Path
import numpy as np
import soundfile as sf

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT/'assets/audio/dawn'
OUT.mkdir(parents=True,exist_ok=True)
CACHE = Path(sys.argv[1])
RATE = 32000
notes = {}
# VSCO harp labels use scientific pitch notation. The winds and strings use C3=60.
for file in sorted(CACHE.glob('*.wav')):
    inst,_,label=file.stem.partition('_')
    midi = 0 if not label else (12 if inst=='harp' else 24)+12*int(label[-1])+'C D EF G A B'.index(label[0])
    notes.setdefault(inst,{})[midi]=file

@lru_cache(None)
def source(file):
    x,sr=sf.read(file,always_2d=True,dtype='float32')
    x=x[:sr*5].mean(axis=1)
    x-=x.mean()
    i=max(0,int(np.argmax(abs(x)>.08*abs(x).max()))-int(sr*.014))
    x=x[i:]
    return x/max(.00001,np.sqrt(np.mean(x[:int(sr*.42)]**2))),sr

@lru_cache(180)
def voice(inst,pitch):
    native=min(notes[inst], key=lambda n:abs(n-pitch))
    raw,sr=source(notes[inst][native])
    delta=2**((pitch-native+(0.08 if inst=='harp' else 0))/12)*sr/RATE
    t=np.arange(0,len(raw)-1,delta)
    return np.interp(t,np.arange(len(raw)),raw).astype('float32')

# Roots, open fifths, thirds and color tones, low to high.
CHORDS={
 'd':[38,45,53,60,64], 'b':[34,41,50,57,60], 'f':[41,48,57,60,67],
 'c':[36,43,52,55,62], 'g':[43,50,58,62,69], 'a':[33,40,48,55,60],
 'A':[33,40,49,55,64], 'e':[39,46,55,62,65], 's':[38,45,52,57,65],
 'B':[34,41,53,58,62], 'F':[41,48,55,57,64], 'C':[36,43,50,55,64]}
# Each phrase is one bar. A zero pitch is a breath.
THEME=[
 [(0,1),(69,1),(74,2),(76,1),(77,1)],[(81,3),(79,1),(77,2)],
 [(76,1),(72,2),(69,2),(67,1)],[(67,4),(0,1),(69,1)],
 [(70,2),(74,1),(77,1),(76,1),(74,1)],[(72,3),(69,2),(65,1)],
 [(67,1),(69,1),(72,1),(74,2),(69,1)],[(69,4),(0,2)]]
ANSWER=[
 [(77,2),(79,1),(81,2),(84,1)],[(86,3),(81,2),(77,1)],
 [(79,2),(81,1),(79,1),(76,2)],[(74,4),(0,2)],
 [(70,2),(72,1),(74,2),(77,1)],[(76,2),(74,1),(72,2),(69,1)],
 [(67,1),(69,1),(70,1),(69,2),(67,1)],[(65,4),(0,2)]]
MARCH=[
 [(74,2),(69,1),(74,1),(76,1),(77,1)],[(81,2),(79,1),(77,2),(74,1)],
 [(72,2),(67,1),(72,2),(76,1)],[(74,4),(0,1),(69,1)],
 [(70,1),(74,1),(77,1),(82,2),(81,1)],[(79,2),(76,1),(72,2),(67,1)],
 [(69,2),(72,1),(77,2),(76,1)],[(73,2),(69,1),(0,2),(73,1)]]
NIGHT=[
 [(62,3),(65,2),(69,1)],[(70,3),(67,3)],[(63,2),(67,1),(70,2),(74,1)],[(73,4),(0,2)],
 [(74,2),(77,1),(81,2),(77,1)],[(79,3),(74,2),(70,1)],[(69,3),(67,1),(65,2)],[(64,2),(61,1),(57,3)]]

def render(key,tempo,form,phrases,shift):
    rng=np.random.default_rng(1847)
    unit=60/(tempo*3)
    n=round(len(form)*6*unit*RATE)
    mix=np.zeros((n,2),dtype=np.float32)
    def add(inst,at,midi,beats,gain,pan=0,tail=.18):
        pitch=midi+shift if midi else 0
        sound=voice(inst,pitch)
        length=min(len(sound),int((beats*unit+tail)*RATE))
        y=sound[:length].copy()
        fade=min(int(tail*RATE),length//2)
        y[-fade:]*=np.linspace(1,0,fade)**1.7
        attack=min(int((.058 if inst in ['cello','violin','horn'] else .009)*RATE),length//3)
        y[:attack]*=np.linspace(0,1,attack)
        pos=round((unit*at+rng.uniform(-.011,.011))*RATE)%n
        value=y[:,None]*np.sqrt([1-pan,1+pan])*gain*rng.uniform(.90,1.07)
        end=min(n-pos,length)
        mix[pos:pos+end]+=value[:end]
        if length>end:mix[:length-end]+=value[end:]
    camp=key=='camp'
    boss=key=='boss'
    for bar,symbol in enumerate(form):
        t=bar*6
        part=bar//8
        chord=CHORDS[symbol]
        bass,fifth,third,top,color=chord
        intensity=(.78,1,.65,1.06)[part]
        if bar%8==7:intensity*=.83
        add('cello',t-.14,bass,5.9,.105*intensity,.25,.32)
        if part>0 or not camp:
            add('violin',t-.22,third+12,5.95,.054*intensity,-.33,.36)
            add('violin',t+.03,top+12,5.8,.041*intensity,.42,.38)
        indices=([0,1,2,4,3,2],[0,2,3,4,2,3],[0,1,3,2,4,3])[bar%3]
        for j,idx in enumerate(indices):
            if part==2 and j in (2,4):continue
            add('harp',t+j,chord[idx]+12,3,.106*(1 if j in (0,3) else .65)*(.91 if camp else .69),-.36,.52)
        if camp:
            if bar%4 in [0,2]:
                add('bell',t+.025,top+24,3.1,.022,.39,.68)
            if part==1 or part==3:
                add('pizz',t+3.02,fifth,1.6,.075,.21,.24)
            if part==2:
                for when,idx in [(1,3),(2,4),(4,2),(5,3)]:
                    add('harp',t+when+.5,chord[idx]+24,1.25,.042,.46,.31)
        else:
            if bar%8==0:add('chime',t-.15,0,3,.018,.31,.46)
            if part!=2 or bar%2==0:
                add('bass',t,0,2.65,.126*intensity,.01,.31)
                add('timp',t+3,0,1.55,.057*intensity,.16,.15)
            if part in (1,3) or boss:
                add('horn',t-.18,fifth+12,3.5,.058,.15,.33)
                add('timp',t+5.45,0,.45,.041,-.1,.12)
            if bar%8==7:
                for j in range(5):add('timp',t+3.5+.5*j,0,.55,.026+.015*j,.1,.15)
            for j in ([0,1,2,3,4.5,5] if part!=2 else [0,3]):
                note=[third,top,fifth+12][int(j)%3]
                add('spiccato',t+j,note,.67,.086*intensity,-.41,.12)
                if j in (0,3):add('pizz',t+j,fifth,1.2,.117,.31,.17)
        melody=phrases[part][bar%8]
        instrument=(['flute','oboe','flute','flute'] if camp else ['horn','flute','oboe','violin'])[part]
        current=t
        for pitch,beats in melody:
            if pitch>0:
                p=pitch-(12 if instrument=='horn' and pitch>=69 and phrases[part]!=NIGHT else 0)
                if instrument=='flute' and p<65:p+=12
                add(instrument,current-.04,p,beats*.94,.148*intensity,-.09,.155)
                if part==3 and beats>=2:
                    add('flute' if not camp else 'violin',current+.02,p if not camp else p-12,beats*.89,.063,.34,.25)
            current+=beats
    # Circular stereo room reflections carry the decay across the loop point.
    wet=np.zeros_like(mix)
    for i in range(31):
        delay=.026+.0045*i+.00085*i*i
        wet+=np.roll(mix[:,::-1] if i%2 else mix,round(delay*RATE),0)*rng.uniform(.042,.105)*np.exp(-delay*3.5)
    mix+=wet
    mix-=np.mean(mix,axis=0)
    mix=np.tanh(mix*(.127/np.std(mix)))
    mix*=min(1,.86/np.max(abs(mix)))
    dest=OUT/(key+'.ogg')
    with sf.SoundFile(dest,'w',RATE,2,subtype='VORBIS') as encoded:
        for start in range(0,len(mix),4096):
            encoded.write(mix[start:start+4096])
    samples,sr=sf.read(dest)
    assert samples.shape==mix.shape and np.max(abs(samples))<1 and sr==RATE
    print(key,round(n/RATE,2),'s, peak',round(np.max(abs(samples)),3),'RMS dB',round(20*np.log10(np.std(samples)),1),'loop step',round(np.max(abs(samples[0]-samples[-1])),4),flush=True)

if __name__=='__main__':
    render('camp',58,'dbfcgfcd'+'fbcsbfAd'+'dbfcgfcd'+'fbcsbfAd',[THEME,ANSWER,THEME,ANSWER],0)
    render('battle',87,'dbcdgcFA'+'fbcsbfAd'+'dbfcgfcd'+'dbcdgcFA',[MARCH,ANSWER,THEME,MARCH],0)
    render('boss',99,'dbeAdgbA'+'dbcdgcFA'+'dbeAdgbA'+'dbcdgcFA',[NIGHT,MARCH,NIGHT,MARCH],-2)
    render('endless',78,'dbfcgfcd'+'dbcdgcFA'+'fbcsbfAd'+'dbfcgfcd',[THEME,MARCH,ANSWER,THEME],2)
