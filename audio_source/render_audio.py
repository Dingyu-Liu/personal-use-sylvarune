#!/usr/bin/env python3
"""Original, deterministic forest-defense score and foley synthesizer.

No third-party recordings, sample libraries, or reused puzzle-game music.
Python + NumPy only. Rendered mono PCM16 WAV, 44100 Hz. Event JSON and aligned
stems retain the arrangement. Music tails and delays wrap around loop bounds.
Run: <bundled-python> audio_source/render_audio.py
"""
from pathlib import Path
import hashlib, json, math, wave
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "assets/audio"
SRC = ROOT / "audio_source"
SR = 44100
SEED = 20261202
RNG = np.random.default_rng(SEED)
MANIFEST = []

def freq(midi):
    return 440.0 * 2.0 ** ((midi - 69) / 12)

def envelope(n, attack=.008, release=.1):
    out = np.ones(n, dtype=np.float32)
    a, r = min(n, int(attack * SR)), min(n, int(release * SR))
    if a: out[:a] *= np.sin(np.linspace(0, np.pi / 2, a)) ** 2
    if r: out[-r:] *= np.sin(np.linspace(np.pi / 2, 0, r)) ** 2
    return out

def tone(midi, seconds, instrument="flute", velocity=1):
    t = np.arange(max(2, round(seconds * SR))) / SR
    f = freq(midi)
    phase = 2 * np.pi * f * t
    if instrument == "flute":
        vibrato = .018 * np.sin(2*np.pi*4.7*t) * np.minimum(t/.18, 1)
        s = np.sin(phase + vibrato) + .19*np.sin(2*phase+.3) + .045*np.sin(3*phase)
        s *= envelope(len(t), .065, min(.22, seconds/3))
    elif instrument == "harp":
        s = sum((.56 ** (k-1))*np.sin(k*phase+0.07*k)*np.exp(-t*(1.8+.65*k)) for k in range(1, 6))
        s *= envelope(len(t), .006, .18)
    elif instrument == "bell":
        s = np.sin(phase)*np.exp(-t*2.1) + .25*np.sin(2.01*phase)*np.exp(-t*4) + .1*np.sin(3.02*phase)*np.exp(-t*7)
        s *= envelope(len(t), .004, .2)
    elif instrument == "pad":
        s = .54*np.sin(phase) + .24*np.sin(phase*1.0018+.5) + .16*np.sin(2*phase+.3) + .06*np.sin(3*phase)
        s *= envelope(len(t), min(.42, seconds/4), min(.7, seconds/3))
    elif instrument == "bass":
        s = np.sin(phase) + .24*np.sin(2*phase) + .08*np.sin(3*phase)
        s *= np.exp(-t*.75)*envelope(len(t), .018, .2)
    else:
        s = np.sin(phase)*envelope(len(t))
    return (s*velocity).astype(np.float32)

def noise(seconds, smooth=1):
    n = max(2, round(seconds*SR))
    x = RNG.normal(0, 1, n).astype(np.float32)
    if smooth > 1:
        x = np.convolve(x, np.ones(smooth)/smooth, mode="same") * math.sqrt(smooth)
    return x

def thump(seconds=.35, f0=105, f1=48):
    t = np.arange(round(seconds*SR))/SR
    phase = 2*np.pi*(f1*t + (f0-f1)*.035*(1-np.exp(-t/.035)))
    s = np.sin(phase)*np.exp(-t*12) + .14*noise(seconds, 8)*np.exp(-t*35)
    return (s*envelope(len(t), .002, .04)).astype(np.float32)

def add(buf, signal, seconds, gain=1, wrap=True):
    start = round(seconds*SR)
    sig = signal*gain
    if wrap:
        start %= len(buf)
        head = min(len(sig), len(buf)-start)
        buf[start:start+head] += sig[:head]
        if head < len(sig): buf[:len(sig)-head] += sig[head:]
    elif start < len(buf):
        end = min(len(buf), start+len(sig))
        buf[start:end] += sig[:end-start]

def reverb(x, wet=.14, looping=True):
    out = x.copy()
    for delay, gain in [(.113, .55), (.227, .4), (.379, .3), (.547, .2)]:
        samples = round(delay*SR)
        if looping:
            out += np.roll(x, samples)*wet*gain
        elif len(x) > samples:
            out[samples:] += x[:-samples]*wet*gain
    return out

def save(path, x, category, semantic_id, extra=None, normalize=True):
    path.parent.mkdir(parents=True, exist_ok=True)
    x = np.asarray(x, dtype=np.float32)
    peak = float(np.max(np.abs(x)))
    if normalize and peak: x *= min(1, .75/peak)
    assert np.max(np.abs(x)) < .999
    with wave.open(str(path), "wb") as wav:
        wav.setnchannels(1); wav.setsampwidth(2); wav.setframerate(SR)
        wav.writeframes((x*32767).astype('<i2').tobytes())
    record = {"id":semantic_id,"path":str(path.relative_to(ROOT)),"category":category,
        "source":"audio_source/render_audio.py","origin":"original procedural composition / synthesis",
        "license":"Project original asset; unrestricted project use, modification and redistribution",
        "sample_rate":SR,"channels":1,"bit_depth":16,"duration_seconds":round(len(x)/SR,6),
        "peak_dbfs":round(20*math.log10(max(float(np.max(np.abs(x))),1e-8)),2),
        "rms_dbfs":round(20*math.log10(max(float(np.sqrt(np.mean(x*x))),1e-8)),2),
        "seam_delta":round(float(abs(x[0]-x[-1])),7),
        "sha256":hashlib.sha256(path.read_bytes()).hexdigest(),"seed":SEED,"version":1}
    if extra: record.update(extra)
    if category != 'stem': MANIFEST.append(record)
    return record

def music(key, bpm, bars, intensity, tonic, motif):
    beat = 60/bpm; duration = bars*4*beat; n = round(duration*SR)
    stems = {name:np.zeros(n,dtype=np.float32) for name in ['woodwind','harp_and_runes','low_strings','drums']}
    events=[]; scale=[0,2,3,5,7,9,10]
    progression=[0,5,3,4,0,2,5,4]
    def pitch(degree, octave=0): return tonic+scale[degree%7]+12*(degree//7+octave)
    def note(stem, at, degree, length, instrument, gain, octave=0):
        midi = pitch(degree,octave)
        add(stems[stem],tone(midi,length*beat,instrument),at*beat,gain)
        events.append({"at_beats":round(at,3),"duration_beats":length,"midi":midi,"instrument":instrument,"gain":gain,"stem":stem})
    for bar in range(bars):
        root=progression[(bar//2)%len(progression)]
        a=bar*4
        # Four-bar breathing phrases and an eight-bar response keep the loop calm.
        phrase_gain=.8 if bar%8 in [6,7] else 1
        for degree in [root,root+2,root+4]:
            note('low_strings',a,degree,4.6,'pad',.045*phrase_gain,octave=-1)
        note('low_strings',a,root,2.8,'bass',.11+intensity*.025,octave=-2)
        if intensity > .4: note('low_strings',a+2,root+4,1.8,'bass',.07,octave=-2)
        arp=[root,root+4,root+2,root+7,root+4,root+2,root+5,root+4]
        steps=8 if intensity>.3 else 4
        for k in range(steps):
            note('harp_and_runes',a+k*4/steps,arp[k],1.9,'harp',.065 if k%2 else .083)
        if bar%4 in [0,2]:
            note('harp_and_runes',a+.05,root+7,2.7,'bell',.032)
        # Deliberately written motifs, varied by a responding phrase and cadence.
        phrase=motif[(bar%8)%len(motif)]
        if bar%8==7: phrase=[(0,2,0),(2.5,1.2,-2)]
        for offset,length,degree in phrase:
            note('woodwind',a+offset,degree+(2 if (bar//8)%2 else 0),length,'flute',.085*phrase_gain)
        if intensity > 0:
            for offset,gain in [(0,.15),(2,.105)]:
                add(stems['drums'],thump(.5,90+intensity*30,45), (a+offset)*beat, gain*intensity)
                events.append({"at_beats":a+offset,"instrument":"frame_drum","gain":gain*intensity,"stem":"drums"})
            for offset in [1,3]:
                x=noise(.17,25)*np.exp(-np.arange(round(.17*SR))/SR*28)
                x*=envelope(len(x),.003,.04)
                add(stems['drums'],x,(a+offset)*beat,.045*intensity)
            if intensity>.7:
                for off in np.arange(.5,4,.5):
                    x=noise(.065,4)*np.exp(-np.arange(round(.065*SR))/SR*65)
                    x*=envelope(len(x),.002,.018)
                    add(stems['drums'],x,(a+off)*beat,.012)
    for name in stems: stems[name]=reverb(stems[name],.16 if name!='drums' else .07)
    mix=sum(stems.values())
    rms=float(np.sqrt(np.mean(mix*mix)))
    gain=min(.79/max(float(np.max(np.abs(mix))),1e-8),(.1 if key=='camp' else .115)/max(rms,1e-8))
    mix*=gain
    for name,x in stems.items():
        save(SRC/'stems'/key/(name+'.wav'),x*gain,'stem',f'music.{key}.stem.{name}',normalize=False)
    save(OUT/'music'/(key+'.wav'),mix,'music',f'music.{key}',{"bpm":bpm,"bars":bars,"loop":True,"stems":list(stems),"note_events":f'audio_source/{key}_events.json'},normalize=False)
    (SRC/(key+'_events.json')).write_text(json.dumps({"bpm":bpm,"beats_per_bar":4,"bars":bars,"duration_seconds":duration,"tonic_midi":tonic,"scale":"Dorian","seed":SEED,"events":events},indent=2))
    print(f'Music {key}: {duration:.2f}s, {len(events)} events',flush=True)

def periodic_noise(seconds, cutoff=400, lower=0):
    n=round(seconds*SR)
    f=np.fft.rfftfreq(n,1/SR)
    spectrum=np.fft.rfft(RNG.normal(size=n))
    filt=np.exp(-(f/cutoff)**2)
    if lower: filt*=1-np.exp(-(f/lower)**2)
    x=np.fft.irfft(spectrum*filt,n)
    return (x/max(np.std(x),1e-8)).astype(np.float32)

def environments():
    duration=24.; n=round(duration*SR); t=np.arange(n)/SR
    for key in ['cave','marsh','forest','grave','rift']:
        if key=='cave':
            x=periodic_noise(duration,180,30)*.022
            for at in [1.4,3.9,8.1,8.7,12.4,16.2,20.4,22.2]:
                drip=tone(80+int(at)%9,.8,'bell')*.06
                add(x,drip,at)
                add(x,drip,at+.21,.3)
                add(x,drip,at+.43,.15)
        elif key=='marsh':
            x=periodic_noise(duration,4200,500)*(.025+.009*np.sin(2*np.pi*t/12))
            x+=periodic_noise(duration,230,50)*.014
            for at in [2.1,4.6,10.4,17.2,21.3]:
                add(x,tone(70,.22,'bell'),at,.016)
        elif key=='forest':
            x=periodic_noise(duration,1600,70)*(.02+.012*np.sin(2*np.pi*t/24)**2)
            x+=periodic_noise(duration,220,25)*(.013+.009*np.sin(2*np.pi*t/8)**2)
            for at,midi in [(3.2,93),(3.48,96),(11.3,89),(11.55,93),(19.1,94),(19.4,91)]:
                add(x,tone(midi,.16,'flute'),at,.021)
        elif key=='grave':
            x=periodic_noise(duration,150,30)*.026
            x+=.012*np.sin(2*np.pi*55*t)*(.4+.6*np.sin(2*np.pi*t/24)**2)
            for at in [2,10,18]: add(x,tone(62,4,'pad'),at,.012)
        else:
            pulse=.3+.7*np.sin(2*np.pi*t/6)**4
            x=periodic_noise(duration,420,40)*.027*pulse
            x+=.018*np.sin(2*np.pi*44*t)*pulse
            for at in [0,6,12,18]: add(x,tone(45,3.2,'bell'),at,.018)
        x=reverb(x,.18)
        save(OUT/'ambience'/(key+'.wav'),x,'ambience',f'ambience.{key}',{"loop":True})
        print(f'Environment {key}: {duration:.0f}s',flush=True)

def sfx():
    def seq(notes,duration=1,instrument='bell'):
        x=np.zeros(round(duration*SR),dtype=np.float32)
        for at,note,length,gain in notes: add(x,tone(note,length,instrument),at,gain,False)
        return x
    def whoosh(duration=.25,cut=7,fall=9):
        x=noise(duration,cut)
        t=np.arange(len(x))/SR
        return x*np.exp(-t*fall)*envelope(len(x),.015,min(.08,duration/3))
    sounds={}
    sounds['ui_confirm']=seq([(0,76,.25,.25),(.07,83,.3,.2)],.42)
    sounds['ui_cancel']=seq([(0,76,.2,.17),(.08,69,.2,.17)],.35,'harp')
    sounds['ui_page']=whoosh(.2,15,17)*.18
    sounds['deploy']=seq([(0,50,.5,.24),(.04,62,.55,.17),(.1,69,.5,.17)],.8,'harp')
    sounds['insufficient']=seq([(0,57,.14,.18),(.19,57,.14,.16)],.4,'harp')
    sounds['retreat']=seq([(0,74,.22,.2),(.09,69,.25,.18),(.17,62,.32,.14)],.65,'flute')
    sounds['down']=seq([(0,50,.7,.3),(.12,43,.8,.23)],1.1,'bass')
    sounds['bow']=whoosh(.25,5,18)*.25+seq([(0,57,.2,.2)],.25,'harp')
    sounds['crossbow']=whoosh(.38,8,14)*.31+seq([(0,45,.32,.26)],.38,'harp')
    sounds['blade']=whoosh(.32,3,12)*.27+seq([(.07,47,.21,.16)],.32,'bell')
    sounds['shield']=seq([(0,39,.65,.29),(0,58,.5,.14),(0,65,.4,.08)],.8,'bell')
    sounds['shield'][:round(.15*SR)]+=whoosh(.15,25,24)*.18
    sounds['fireball']=whoosh(.85,30,4)*.3
    sounds['fireball'][:round(.4*SR)]+=thump(.4,110,35)*.34
    sounds['ice']=seq([(0,88,.6,.16),(.04,95,.7,.13),(.1,100,.5,.08)],1.0,'bell')
    sounds['lightning']=np.zeros(round(.7*SR),dtype=np.float32)
    for at in [0,.07,.16,.28]: add(sounds['lightning'],whoosh(.15,2,24),at,.18,False)
    sounds['lightning']+=seq([(0,43,.55,.23)],.7,'bass')
    sounds['wind_blade']=whoosh(.5,17,5)*.28+seq([(0,81,.38,.1)],.5,'flute')
    sounds['heal']=seq([(0,74,.6,.15),(.12,78,.7,.13),(.25,81,.75,.12),(.42,86,.7,.1)],1.35,'bell')
    sounds['buff']=seq([(0,62,.8,.13),(.09,69,.8,.12),(.18,74,.85,.14)],1.25,'harp')
    sounds['enemy_spawn']=whoosh(.55,40,7)*.22+seq([(0,46,.45,.13)],.55,'bass')
    sounds['elite_warning']=seq([(0,62,.24,.22),(.32,65,.24,.22),(.64,62,.5,.24)],1.4,'bell')
    sounds['boss_cast']=seq([(0,38,1.15,.3),(.2,50,1,.18),(.4,56,.9,.15),(.65,62,.8,.12)],1.7,'pad')
    sounds['core_damage']=seq([(0,45,.7,.3),(.08,57,.65,.19),(.35,45,.6,.25)],1.1,'bell')
    sounds['victory']=seq([(0,62,.9,.21),(.22,66,.9,.18),(.44,69,1,.2),(.75,74,1.4,.21),(1.05,81,1.2,.12)],2.5,'bell')
    sounds['defeat']=seq([(0,62,.9,.17),(.35,60,.9,.18),(.7,57,1.3,.18),(1,50,1.3,.17)],2.6,'harp')
    sounds['unlock']=seq([(0,74,.65,.17),(.1,78,.65,.16),(.2,81,.7,.16),(.37,86,1.2,.19)],1.75,'bell')
    for key,x in sounds.items():
        x=reverb(x,.12,False)
        x*=envelope(len(x),.002,.03)
        save(OUT/'sfx'/(key+'.wav'),x,'sfx',f'sfx.{key}',{"loop":False})
    print(f'{len(sounds)} distinct sound effects rendered',flush=True)

if __name__=='__main__':
    # Eight short motifs are independent original note sequences.
    music('camp',80,32,.16,62,[[(0,1.1,0),(1.5,.7,2),(2.5,1.1,4)],[(.5,1,5),(2,.7,4),(3,.6,2)],[(0,1.4,1),(2,1.1,3)],[(0,.8,2),(1.2,.7,1),(2.4,1.2,0)]])
    music('battle',96,40,.75,62,[[(0,.6,0),(.75,.6,2),(1.5,.8,4),(3,.6,3)],[(0,.6,5),(1,.6,4),(2,.6,2),(3,.7,1)],[(.5,.8,2),(1.5,.6,4),(2.5,1,6)],[(0,.7,5),(1,.7,3),(2.5,1.2,1)]])
    music('boss',104,40,1,57,[[(0,.8,0),(1,.6,1),(2,.8,4),(3,.65,3)],[(.5,.7,5),(1.5,.7,4),(2.5,1,1)],[(0,.7,0),(1,.7,3),(2,.6,6),(3,.6,5)],[(0,1.2,4),(1.5,.7,3),(2.5,1,1)]])
    music('endless',96,40,.92,59,[[(0,.7,0),(1,.65,4),(2,.7,6),(3,.7,5)],[(0,1,3),(1.5,.6,2),(2.5,1,4)],[(0,.65,1),(.75,.65,3),(1.5,.7,5),(3,.7,6)],[(0,1.2,7),(1.5,.8,5),(2.7,.9,4)]])
    environments(); sfx()
    (OUT/'manifest.json').write_text(json.dumps({"generator":"audio_source/render_audio.py","sample_rate":SR,"assets":MANIFEST},indent=2))
    (SRC/'render_report.json').write_text(json.dumps({"seed":SEED,"count":len(MANIFEST),"music":4,"ambience":5,"sfx":24,"peak_max_dbfs":max(x['peak_dbfs'] for x in MANIFEST),"assets":MANIFEST},indent=2))
    print(f'Done: {len(MANIFEST)} original runtime assets',flush=True)
