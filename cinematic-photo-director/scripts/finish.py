"""Mux a local sound master or explicit silence, measure delivery and extract review frames."""
import json,subprocess as sp,sys,re,math
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
import numpy as np
def cmd(*a):return list(map(str,a))
def run(*a):sp.run(cmd(*a),check=True)
def probe(f):
    return json.loads(sp.check_output(cmd('ffprobe','-v','error','-show_streams','-of','json',f)))['streams']
def main(plan,video,audio,out):
    cut=json.loads(Path(plan).read_text());D=cut['duration'];F=cut['fps'];N=round(D*F)
    W,H=cut['width'],cut['height'];out=Path(out)
    if out.exists():raise FileExistsError('Choose a fresh MP4 name')
    if audio!='-':
        music=next(x for x in probe(audio) if x['codec_type']=='audio')
        if abs(float(music['duration'])-D)>max(.11,2/F):raise ValueError('Conform audio length to picture first')
    run('ffmpeg','-nostdin','-v','error','-n','-i',video,*(['-i',audio] if audio!='-' else []),'-map','0:v:0','-map_metadata','-1','-c:v','copy',*(['-map','1:a:0','-c:a','aac','-b:a','256k','-ar','48000','-ac','2'] if audio!='-' else ['-an']),'-t',D,'-movflags','+faststart',out)
    streams=probe(out)
    v=next(x for x in streams if x['codec_type']=='video')
    assert (v['width'],v['height'],v['codec_name'],v['pix_fmt'])==(W,H,'h264','yuv420p'),v
    assert abs(float(v['duration'])-D)<1/F and int(v['nb_frames'])==N
    if audio!='-':
        a=next(x for x in streams if x['codec_type']=='audio')
        assert a['codec_name']=='aac' and abs(float(a['duration'])-D)<max(.06,1/F)
        proc=sp.run(cmd('ffmpeg','-hide_banner','-nostats','-xerror','-i',out,'-vn','-af','ebur128=peak=true','-f','null','-'),stderr=sp.PIPE,text=True,check=True)
        summary=proc.stderr.split('Summary:')[-1]
        print(summary)
        level=float(re.search(r'I:\s*([-\d.inf]+) LUFS',summary)[1])
        peak=float(re.search(r'Peak:\s*([-\d.inf]+) dBFS',summary)[1])
        if not -19<=level<=-12 or peak>-.9:raise ValueError('Review audio master, loudness or peak')
    frames={0,N-1};cuts=[]
    for m in cut['shots']:
        k=round(m['start']*F);cuts.append(k)
        frames.update((k,k+round(m['d']*F)//2,k+round(m['d']*F)-1))
        if m.get('blend'):frames.add(k+round(m['blend']*F/2))
    for t in cut.get('text',[]):frames.add(round((t['in']+t['out'])*F/2))
    smallW,smallH=(320,round(H/W*320)) if W>=H else (round(W/H*390),390)
    cols=4 if W>=H else 5
    p=sp.Popen(cmd('ffmpeg','-v','error','-xerror','-i',out,'-an','-vf',f'scale={smallW}:{smallH}:flags=area','-pix_fmt','rgb24','-f','rawvideo','-'),stdout=sp.PIPE)
    prev=None;freeze=0;alerts=[];images=[]
    for i in range(N):
        b=p.stdout.read(smallW*smallH*3)
        if len(b)!=smallW*smallH*3:raise RuntimeError('Decode short at '+str(i))
        a=np.frombuffer(b,dtype=np.uint8).reshape(smallH,smallW,3)[::3,::3,:].astype(np.int16)
        if prev is not None:
            diff=np.mean(np.abs(a-prev))
            freeze=freeze+1 if diff<.035 else 0
            if freeze==F or (diff>38 and i not in cuts and cut.get('fadeIn',0)<i/F<D-cut.get('fadeOut',0)):alerts.append((i,'hold or jump',round(float(diff),2)))
        if cut.get('fadeIn',0)+.08<i/F<D-cut.get('fadeOut',0)-.08 and a.std()<1.8:alerts.append((i,'flat'))
        prev=a
        if i in frames:
            images.append((i,Image.frombytes('RGB',(smallW,smallH),b)))
    p.stdout.close()
    assert p.wait()==0
    print('Decoded',N,'frames. Inspect flags:',alerts[:20])
    for start in range(0,len(images),cols*4):
        group=images[start:start+cols*4]
        board=Image.new('RGB',(smallW*cols,(smallH+22)*math.ceil(len(group)/cols)),'#13171b')
        for j,(i,im) in enumerate(group):
            x=j%cols*smallW;y=j//cols*(smallH+22)
            board.paste(im,(x,y));ImageDraw.Draw(board).text((x+6,y+smallH+2),f'{i/F:.2f}s  f{i}',fill='white',font=ImageFont.load_default(15))
        board.save(out.with_name(out.stem+'-review-%02d.jpg'%(start//(cols*4))),quality=94)
if __name__=='__main__':main(*sys.argv[1:])
