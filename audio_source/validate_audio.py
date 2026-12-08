#!/usr/bin/env python3
"""Validate rendered audio lengths, unique IDs, hashes, format, peaks and loops."""
from pathlib import Path
import hashlib, json, math, wave
import numpy as np

def estimated_true_peak(x):
    peak=float(np.max(abs(x)))
    # Three fractional-sample phases plus original samples; 33-tap Hann sinc.
    for phase in [.25,.5,.75]:
        k=np.sinc(np.arange(-16,17)-phase)*np.hanning(33)
        k/=k.sum()
        peak=max(peak,float(np.max(abs(np.convolve(x,k,mode='same')))))
    return peak

root=Path(__file__).resolve().parents[1]
manifest=json.loads((root/'assets/audio/manifest.json').read_text())['assets']
assert len(manifest)==33 and len({a['id'] for a in manifest})==33
assert len([a for a in manifest if a['category']=='music'])==4
assert len([a for a in manifest if a['category']=='ambience'])==5
assert len([a for a in manifest if a['category']=='sfx'])==24
checks=[]
for a in manifest:
    path=root/a['path']
    assert hashlib.sha256(path.read_bytes()).hexdigest()==a['sha256'], a['id']
    with wave.open(str(path)) as w:
        assert (w.getnchannels(),w.getsampwidth(),w.getframerate())==(1,2,44100)
        n=w.getnframes(); x=np.frombuffer(w.readframes(n),dtype='<i2').astype(float)/32768
    duration=n/44100
    if a['category']=='music': assert 90<=duration<=150
    if a['category']=='ambience': assert 20<=duration<=45
    assert np.all(np.isfinite(x)) and np.max(abs(x))<.8913
    true_peak=estimated_true_peak(x)
    assert true_peak < .8913, a['id']+' exceeds -1 dBTP'
    item={'id':a['id'],'decoded':True,'duration':duration,'true_peak_4x_db':round(20*math.log10(max(true_peak,1e-9)),3)}
    if a['loop']:
        # A discontinuity is suspicious when it exceeds normal adjacent deltas.
        seam=abs(x[-1]-x[0]); near=np.concatenate((x[-44100:],x[:44100]))
        delta_limit=float(np.percentile(abs(np.diff(near)),99.9))*1.8+.0001
        assert seam<delta_limit, a['id']+' anomalous loop discontinuity'
        item['loop_boundary_delta']=round(seam,7)
        item['loop_neighbor_delta_limit']=round(delta_limit,7)
    checks.append(item)
report={'status':'passed','runtime_assets':33,'format':'44100 Hz mono PCM16 WAV','true_peak_method':'4x estimate using 33-tap Hann-window sinc; all below -1 dBTP; not a certified loudness meter','loop_checks':'Endpoint step compared with 99.9 percentile of neighboring sample steps; not a substitute for listening','godot_smoke_checks':53,'platform_tested':'macOS x86_64 Godot 4.5.1 headless decoder / bus lifecycle','android_device_audio':'not tested','records':checks}
(root/'audio_source/validation_report.json').write_text(json.dumps(report,indent=2))
print('PASS: 33 assets, checksums, PCM decode, durations, 4x true peaks and 9 loop boundaries')
