"""Compile an agent-authored cut into a local HyperFrames project."""
import argparse,json,io,os,shutil,subprocess,sys,math
from pathlib import Path
from PIL import Image,ImageOps,ImageCms,ImageFont,ImageDraw,ImageFilter
here=Path(__file__).parent
def open_image(f):
    with Image.open(f) as src:
        pic=ImageOps.exif_transpose(src)
        mode='RGBA' if 'A' in pic.getbands() else 'RGB'
        icc=pic.info.get('icc_profile')
        if icc:
            try: return ImageCms.profileToProfile(pic,ImageCms.ImageCmsProfile(io.BytesIO(icc)),ImageCms.createProfile('sRGB'),outputMode=mode)
            except Exception as err: print('Check profile',f,err,file=sys.stderr)
        return pic.convert(mode)
def sheet(files,out):
    for offset in range(0,len(files),24):
        group=files[offset:offset+24]
        board=Image.new('RGB',(1280,254*((len(group)+3)//4)),'#111519')
        for i,f in enumerate(group):
            im=open_image(f); w,h=im.size
            x,y=i%4*320,i//4*254
            im.thumbnail((314,221))
            board.paste(im,(x+(320-im.width)//2,y+(221-im.height)//2))
            ImageDraw.Draw(board).text((x+6,y+226),f'{offset+i+1:02d}   {w} x {h}',fill='white',font=ImageFont.load_default(17))
            print(offset+i+1,w,h,f)
        board.save(out/('sheet-%02d.jpg'%(1+offset//24)),quality=94)
def lettering(c):
    family=c.get('font','Noto Serif CJK SC')
    if Path(family).is_file(): path,idx=family,0
    else:
        path,idx=subprocess.check_output(['fc-match','--format','%{file}|%{index}',family],text=True).split('|')
    font=ImageFont.truetype(path,3*c['size'],index=int(idx or 0))
    s=c['line']; gap=c.get('track',0)*3
    if not s.strip() or '\n' in s: raise ValueError('Provide one non-empty line per text layer')
    if any(ord(k)>255 for k in s):
        if any(bytes(font.getmask(k))==bytes(font.getmask(chr(0x10ffff))) for k in s if ord(k)>255 and not k.isspace()):
            raise ValueError('Missing glyph. Select a different font for '+s)
    vert=c.get('vertical',False);step=c['size']*3+gap
    w,h=(step+500,step*len(s)+500) if vert else (font.getlength(s)+len(s)*gap+700,6*c['size']+500)
    p=Image.new('L',(round(w),round(h)));d=ImageDraw.Draw(p)
    if not gap and not vert: d.text((w/2,h/2),s,255,font,anchor='mm')
    else:
        x=y=240
        for ch in s:
            d.text((x,y if vert else h/2),ch,255,font,anchor='mm' if vert else 'lm')
            if vert:y+=step
            else:x+=font.getlength(ch)+gap
    p=p.crop(p.getbbox());p=p.resize((max(1,round(p.width/3)),max(1,round(p.height/3))),Image.Resampling.LANCZOS)
    if c.get('seal'):
        p=ImageOps.expand(p,9,0);p=ImageOps.invert(p);d=ImageDraw.Draw(p);d.rectangle((3,3,p.width-4,p.height-4),outline=0,width=1)
    p=ImageOps.expand(p,16,0)
    top=Image.new('RGBA',p.size,c.get('color','#fff9ef'));top.putalpha(p)
    if c.get('shadow',True):
        base=Image.new('RGBA',p.size,(0,4,9));base.putalpha(p.filter(ImageFilter.GaussianBlur(4)).point(lambda v:min(236,v*2.2)))
        top=Image.alpha_composite(base,top)
    return top
def local_light(spec,src,root,out,media):
    """Bake an optional exposure endpoint in image space. Never overwrite the source."""
    ev=float(spec['ev'])
    if not -2<=ev<=2:raise ValueError('Light ev must be within [-2, 2]')
    points=spec.setdefault('keys',[[0,0],[1,1]])
    if not points or any(len(pt)!=2 or any(not isinstance(v,(float,int)) or not 0<=v<=1 for v in pt) for pt in points):
        raise ValueError('Use normalized [time, intensity] pairs')
    if any(a[0]>=b[0] for a,b in zip(points,points[1:])):
        raise ValueError('Light keys must be strictly increasing')
    with Image.open(root/spec.pop('mask')) as f:
        mask=ImageOps.exif_transpose(f).convert('L')
    with Image.open(out/src) as f:
        if abs(math.log((mask.width/mask.height)/(f.width/f.height)))>.003:
            raise ValueError('Light mask must match the oriented image, not the viewport')
        if mask.size!=f.size:mask=mask.resize(f.size,Image.Resampling.LANCZOS)
        if 'A' in f.getbands() and f.getchannel('A').getextrema()[0]<255:
            raise ValueError('Apply local light to an opaque photo layer')
        # Smooth toe and shoulder keep black and white fixed.
        gain=2**ev
        def curve(v):
            x=v/255
            lin=x/12.92 if x<=.04045 else ((x+.055)/1.055)**2.4
            y=lin*gain/(1+(gain-1)*lin)
            return round(255*(12.92*y if y<=.0031308 else 1.055*y**(1/2.4)-.055))
        layer=f.convert('RGB').point([curve(i) for i in range(256)]*3)
    layer.putalpha(mask)
    name='assets/light%03d.png'%len(media)
    layer.save(out/name,compress_level=2,icc_profile=None,exif=b'')
    media.append(name)
    spec['layer']=name

def compile_cut(plan,out):
    film=json.loads(plan.read_text());root=plan.resolve().parent
    W,H,F=[film[k] for k in ['width','height','fps']]
    assert all(isinstance(v,int) and v>0 and v%2==0 for v in (W,H)) and F in (24,25,30,50,60)
    assets=out/'assets';assets.mkdir(exist_ok=True)
    cache={};media=[];count=0
    def asset(name):
        f=(root/name).resolve()
        if f not in cache:
            im=open_image(f);im.thumbnail((max(W,H)*2,max(W,H)*2),Image.Resampling.LANCZOS)
            path='assets/photo%03d.png'%len(cache)
            im.save(out/path,compress_level=2,icc_profile=None,exif=b'')
            cache[f]=path;media.append(path)
        return cache[f]
    for i,shot in enumerate(film['shots']):
        shot['start']=count/F;frames=round(shot['d']*F)
        assert frames>=1 and 0<=shot.get('blend',0)<frames/F
        shot['d']=frames/F;count+=frames
        for panel in shot.get('panels',[shot]):
            panel['src']=asset(panel['src'])
            if 'front' in panel:panel['front']=asset(panel['front'])
            for effect in panel.get('lights',[]):
                local_light(effect,panel['src'],root,out,media)
            for key in ('a','b'):
                x,y,z=panel.get(key,[.5,.5,1]);assert 0<=x<=1 and 0<=y<=1 and z>=1,(i,key)
            x,y,w,h=panel.get('box',[0,0,1,1])
            assert min(x,y)>=0 and min(w,h)>0 and max(x+w,y+h)<=1.00001
    assert count>0
    D=film['duration']=count/F
    for i,c in enumerate(film.get('text',[])):
        assert 0<=c['in']<c['out']<=D and c.get('fade',.42)>0
        im=lettering(c);x=W*c['x'];y=H*c['y']
        if min(x,W-x)<im.width*.5 or min(y,H-y)<im.height*.5+H*.012:raise ValueError('Text outside frame: '+c['line'])
        if min(x,W-x)<im.width*.5+W*.06 or min(y,H-y)<im.height*.5+H*.06:print('Check safe margin:',c['line'])
        c['img']='assets/line%03d.png'%i;im.save(out/c['img']);media.append(c['img'])
    film['media']=media
    for filename in ['native.cjs','motion.js']:
        shutil.copyfile(here/filename,out/filename.replace('.js','.cjs'))
    j=json.dumps(film,ensure_ascii=False).replace('<',r'\u003c')
    (out/'cut.json').write_text(j)
    gs=next((p/'node_modules/gsap/dist/gsap.min.js' for p in [out,*out.parents] if (p/'node_modules/gsap/dist/gsap.min.js').exists()),None)
    if gs:
        shutil.copyfile(gs,assets/'gsap.min.js')
        images=''.join(f'<img hidden src="{path}" id="pic{i}">' for i,path in enumerate(media))
        html=f'''<!doctype html><html><head><meta charset="utf-8"><script src="assets/gsap.min.js"></script></head>
<body style="margin:0;background:#080b0d"><main id="film" data-composition-id="film" data-width="{W}" data-height="{H}" data-start="0" data-fps="{F}" data-duration="{D}">
<canvas id="stage" width="{W}" height="{H}"></canvas></main>{images}
<script>{(here/'motion.js').read_text()}
const project={j};const photos=Object.fromEntries(project.media.map((path,i)=>[path,document.getElementById('pic'+i)]));
const paint=stage(document.getElementById('stage').getContext('2d'),project,photos);
let ready=false,now=0;const time={{get sec(){{return now}},set sec(t){{now=t;if(ready)paint(t)}}}};
Promise.all(Object.values(photos).map(img=>img.decode())).then(()=>{{ready=true;paint(now)}});
window.__timelines=window.__timelines||{{}};window.__timelines.film=gsap.timeline({{paused:true}}).to(time,{{sec:{D},duration:{D},ease:"none"}});
</script></body></html>'''
        (out/'index.html').write_text(html)
    else:print('No GSAP. Use native.cjs only.')
    print('frames',count,'seconds',D)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('out',type=Path)
    g=p.add_mutually_exclusive_group(required=True);g.add_argument('--sheet',nargs='+',type=Path);g.add_argument('--plan',type=Path)
    a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True)
    if a.sheet:sheet(a.sheet,a.out)
    else: compile_cut(a.plan,a.out.resolve())
