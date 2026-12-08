"""Original short UI earcons. No generated service audio or external recording."""
from pathlib import Path
import math,wave,struct,json
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'assets/audio/sfx'
# name: duration, start/end frequency, gain, interval ratio
SOUNDS={'hover':(.055,920,1180,.07,1.5),'scroll':(.045,520,420,.045,1.5),'pick':(.18,390,740,.13,1.5),'slot':(.19,660,880,.11,1.25),'remove':(.16,680,360,.12,1.5),'save':(.34,523,1046,.14,1.25),'transition':(.42,220,590,.085,1.5),'error':(.18,200,145,.1,1.04),'direction':(.065,710,840,.07,1.5)}
report={}
for key,(duration,f0,f1,gain,ratio) in SOUNDS.items():
 n=int(duration*44100);phase=0;data=[]
 for i in range(n):
  t=i/44100;p=i/(n-1)
  # Sine layers and sine-squared fades avoid clicks and harsh harmonics.
  f=f0+(f1-f0)*p;phase+=2*math.pi*f/44100
  env=math.sin(math.pi*p)**1.7
  value=gain*env*(math.sin(phase)+.22*math.sin(phase*ratio))
  data.append(max(-32767,min(32767,round(value*32767))))
 path=OUT/('ui_'+key+'.wav')
 with wave.open(str(path),'wb') as w:w.setnchannels(1);w.setsampwidth(2);w.setframerate(44100);w.writeframes(struct.pack('<%dh'%n,*data))
 report[key]={'file':str(path.relative_to(ROOT)),'duration':duration,'sample_rate':44100,'peak':max(abs(v) for v in data)/32767,'start_sample':data[0],'end_sample':data[-1],'clipped':any(abs(v)>=32767 for v in data)}
(ROOT/'audio_source/ui_v12_validation.json').write_text(json.dumps(report,indent=2))
print('Created',len(report),'original UI sounds; clipping:',sum(x['clipped'] for x in report.values()))
