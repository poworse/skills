// Deterministic photo stage. All motion is evaluated at absolute time in seconds.
function stage(ctx,film,assets){
 const {width:W,height:H,duration:D}=film, min=Math.min,max=Math.max;
 const sat=x=>max(0,min(1,x)), ease=x=>(x=sat(x),x*x*(3-2*x)), lerp=(a,b,t)=>a+(b-a)*t;
 let seed=5411;
 const rand=()=>((seed=(Math.imul(seed,1664525)+1013904223)>>>0)/4294967296);
 const particles=Array.from({length:1800},()=>[rand(),rand(),rand()**3,rand(),rand()*6.283]);
 function wash(col,alpha){ctx.save();ctx.globalAlpha*=sat(alpha);ctx.fillStyle=col;ctx.fillRect(0,0,W,H);ctx.restore()}
 function strength(keys,q){
  if(q<=keys[0][0])return keys[0][1];
  for(let j=1;j<keys.length;j++){
   const [t1,v1]=keys[j],[t0,v0]=keys[j-1];
   if(q<=t1)return lerp(v0,v1,ease((q-t0)/(t1-t0)));
  }
  return keys[keys.length-1][1];
 }
 function plate(p,u,q){
  const [x,y,w,h]=(p.box||[0,0,1,1]).map((v,i)=>v*(i%2?H:W));
  const im=assets[p.src],from=p.a||[.5,.5,1],to=p.b||from;
  const [cx,cy,z]=from.map((v,i)=>lerp(v,to[i],u));
  const k=max(w/im.width,h/im.height)*z,iw=k*im.width,ih=k*im.height;
  const left=x+max(w-iw,min(0,w/2-cx*iw)),top=y+max(h-ih,min(0,h/2-cy*ih));
  ctx.save();ctx.beginPath();ctx.rect(x,y,w,h);ctx.clip();
  ctx.drawImage(im,left,top,iw,ih);
  // The mask follows the source photo through crops, pans and panels.
  for(const light of p.lights||[]){
   const k=strength(light.keys,q);
   if(k>0){ctx.save();ctx.globalAlpha*=k;ctx.drawImage(assets[light.layer],left,top,iw,ih);ctx.restore()}
  }
  if(p.front){
   const off=p.drift||[0,0,0,0];
   ctx.drawImage(assets[p.front],left+w*lerp(off[0],off[2],u),top+h*lerp(off[1],off[3],u),iw,ih);
  }
  ctx.restore();
 }
 function paint(m,t){
  const q=sat((t-m.start)/m.d),u=lerp(q,ease(q),m.ease??.52);
  ctx.save();ctx.fillStyle=m.bg||'#101819';ctx.fillRect(0,0,W,H);
  for(const p of (m.panels||[m]))plate(p,u,q);
  if(m.tint)wash(m.tint[0],m.tint[1]);
  if(m.sun){
   const x=W*lerp(1.39,.18,u),y=H*.25,r=W*.67;
   const g=ctx.createRadialGradient(x,y,0,x,y,r);
   g.addColorStop(0,'rgba(255,200,116,.48)');g.addColorStop(.42,'rgba(241,149,55,.20)');g.addColorStop(1,'rgba(240,160,78,0)');
   ctx.save();ctx.globalCompositeOperation='screen';ctx.globalAlpha=m.sun*Math.sin(q*2.65);
   ctx.fillStyle=g;ctx.fillRect(0,0,W,H);ctx.restore();
  }
  if(m.veil){
   let [dir,amt]=m.veil;
   const grad=dir=='left'?ctx.createLinearGradient(0,0,W*.65,0):dir=='right'?ctx.createLinearGradient(W,0,W*.35,0):ctx.createLinearGradient(0,H,0,H*.47);
   grad.addColorStop(0,'rgba(2,9,13,'+amt+')');grad.addColorStop(1,'rgba(2,9,13,0)');ctx.fillStyle=grad;ctx.fillRect(0,0,W,H)
  }
  if(m.snow){
   const k=max(W,H)/1920;
   for(const [x,y,z,a,phase] of particles.slice(0,Math.floor(m.snow*1650))){
    const X=((x*1.2+.04+t*(.008+.032*z)+.027*Math.sin(t*1.2+phase))%1.2-.1)*W;
    const Y=((y*1.2+t*(.04+.19*z+a*.045))%1.2-.1)*H;
    const r=k*(.98+z*2.4+z**7*12);
    ctx.globalAlpha=(.3+a*.53)*(.8+.2*Math.cos(t*3+phase))*(1-.8*z**4);
    if(z>.48){
     const g=ctx.createRadialGradient(X,Y,0,X,Y,r);g.addColorStop(0,'#fffeff');g.addColorStop(1,'rgba(248,253,255,0)');ctx.fillStyle=g;
    }else ctx.fillStyle='#f2f7fc';
    ctx.beginPath();ctx.ellipse(X,Y,r,r*(1.35-z*.33),-.32,0,Math.PI*2);ctx.fill();
   }
  }
  ctx.restore()
 }
 return function draw(t){
  const i=Math.max(0,film.shots.findLastIndex(m=>t>=m.start)),m=film.shots[i];
  ctx.save();ctx.imageSmoothingEnabled=true;ctx.imageSmoothingQuality='high';
  const f=m.blend?ease((t-m.start)/m.blend):1;
  if(i&&f<1)paint(film.shots[i-1],t);
  ctx.save();
  if(m.transition==='gate'&&f<1){ctx.beginPath();ctx.rect(W*(1-f)/2,0,W*f,H);ctx.clip()}
  paint(m,t);ctx.restore();
  if(i&&f<1&&m.transition!=='gate'){
   ctx.save();ctx.globalAlpha=1-f;const old=film.shots[i-1];
   const back=ctx.canvas.ownerDocument?ctx.canvas.ownerDocument.createElement('canvas'):null;
   if(back){back.width=W;back.height=H;const orig=ctx;ctx=back.getContext('2d');paint(old,t);ctx=orig;ctx.drawImage(back,0,0)}
   else {const prev=ctx.globalAlpha;ctx.globalAlpha=1;const last=ctx.getImageData(0,0,W,H);paint(old,t);const buf=ctx.getImageData(0,0,W,H);for(let j=0;j<buf.data.length;j++)buf.data[j]=lerp(last.data[j],buf.data[j],prev);ctx.putImageData(buf,0,0)}
   ctx.restore()
  }
  for(const c of film.text||[]){
   if(t<c.in||t>=c.out)continue;
   let fade=c.fade??.42,p=ease((t-c.in)/fade),fadeout=ease((c.out-t)/fade);
   const im=assets[c.img],x=W*c.x,y=H*c.y+(1-p)*H*.012;
   ctx.save();ctx.globalAlpha=min(p,fadeout);
   if(c.reveal){const r=ease((t-c.in)/c.reveal);ctx.beginPath();ctx.rect(x-im.width/2,y-im.height/2,im.width*r,im.height);ctx.clip()}
   ctx.drawImage(im,Math.round(x-im.width/2),Math.round(y-im.height/2));ctx.restore()
  }
  if(film.fadeIn)wash('#040809',1-ease(t/film.fadeIn));
  if(film.fadeOut)wash('#040809',1-ease((D-t)/film.fadeOut));
  ctx.restore()
 }
}
if(typeof module!=='undefined')module.exports=stage;
