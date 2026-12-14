const {createCanvas,loadImage}=require('@napi-rs/canvas'),fs=require('node:fs'),events=require('node:events');
const plan=JSON.parse(fs.readFileSync('cut.json','utf8')),stage=require('./motion.cjs');
(async()=>{
 const c=createCanvas(plan.width,plan.height),assets={};
 for(const name of plan.media)assets[name]=await loadImage(name);
 const draw=stage(c.getContext('2d'),plan,assets);
 if(process.argv.length>2){
  for(const stamp of process.argv.slice(2)){const t=Number(stamp);if(!Number.isFinite(t)||t<0||t>=plan.duration)throw Error('Preview time out of bounds');draw(t);fs.writeFileSync('frame-'+t+'.jpg',c.toBuffer('image/jpeg',94))}
 }else{
  for(let i=0;i<Math.round(plan.duration*plan.fps);i++){draw(i/plan.fps);if(!process.stdout.write(c.data()))await events.once(process.stdout,'drain')}
 }
})().catch(e=>{console.error(e);process.exit(1)});
