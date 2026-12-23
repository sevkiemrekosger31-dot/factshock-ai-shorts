'use strict';
// A single continuous camera clock. All distances below use a 540 x 960 frame.
const {createCanvas,loadImage}=require('@napi-rs/canvas');
const {once}=require('node:events');
const {diagram}=require('./explain.cjs');
const fs=require('node:fs');
const {sin,cos,PI,min,max,abs,sqrt,floor,exp}=Math;
const mix=(a,b,x)=>a+(b-a)*x,cl=x=>min(1,max(x,0)),ease=x=>cl(x)**2*(3-2*cl(x));
const random=i=>{const x=sin(1.13+i*116.27)*5652.791;return x-floor(x)};
const cv=createCanvas(1080,1920),g=cv.getContext('2d');
g.scale(2,2);
function rect(x,y,w,h,c){g.fillStyle=c;g.fillRect(x,y,w,h)}
function line(x,y,X,Y,c,w=1){
 g.beginPath();g.moveTo(x,y);g.lineTo(X,Y);g.strokeStyle=c;g.lineWidth=w;g.stroke()
}
function orb(x,y,r,c){g.beginPath();g.arc(x,y,r,0,2*PI);g.fillStyle=c;g.fill()}
function glow(x,y,r,c){
 const grad=g.createRadialGradient(x,y,0,x,y,r);
 grad.addColorStop(0,c);grad.addColorStop(1,c.slice(0,7)+'00');rect(x-r,y-r,2*r,2*r,grad)
}
function fade(y,h,colors){
 const grad=g.createLinearGradient(0,y,0,y+h);
 colors.forEach((color,i)=>grad.addColorStop(i/(colors.length-1),color));rect(0,y,540,h,grad)
}
function title(s,x,y,h,color='#fff7de',w=422){
 g.save();g.shadowColor='#091225ad';g.shadowBlur=12;g.shadowOffsetY=3;
 g.fillStyle=color;g.textAlign='center';g.font='bold '+h+'px "DejaVu Sans"';g.fillText(s,x,y,w);g.restore()
}
function pane(x,y,w,h,cb){
 g.save();g.beginPath();g.rect(x,y,w,h);g.clip();cb();g.restore()
}
function polygon(coords,c){
 g.beginPath();coords.forEach(([x,y],i)=>i?g.lineTo(x,y):g.moveTo(x,y));g.closePath();g.fillStyle=c;g.fill()
}
const draw={g,rect,orb,glow,line,fade,title,polygon,pane,ease,random,mix,cl};
// Find the ribbon from the reviewed image itself. Only move spray along a
// connected warm highlight. Never draw water on a substitute landscape.
function stream(img){
 const c=createCanvas(168,252),p=c.getContext('2d');p.drawImage(img,0,0,168,252);
 const pixels=c.data(),curve=[];
 let x0=null;
 for(let y=9;y<205;y++){
   let best=0,X;
   for(let x=20;x<150;x++){
     if(x0!==null&&abs(x-x0)>8)continue;
     let n=(168*y+x)*4,[r,b,a]=[pixels[n],pixels[n+1],pixels[n+2]];
     if(r<202||r-a<74||r-b<12||b<80)continue;
     let value=b*.97+r-a*.24-(x0===null?0:abs(x0-x)*4);
     if(value>best){best=value;X=x}
   }
   if(X!==undefined){
     x0=x0===null?X:mix(x0,X,.38);curve.push([x0/168,y/252])
   }else if(curve.length>11) break;
   else {x0=null;curve.length=0}
 }
 return curve.length>74?curve:[]
}
function spray(curve,t,x,y,w,h){
 if(!curve.length)return;
 g.save();g.globalCompositeOperation='screen';
 const at=v=>curve[min(floor(cl(v)*(curve.length-1)),curve.length-1)];
 for(let i=0;i<560;i++){
   let a=random(i+500),s=(t*(.64+.22*a)+random(i))%1,v=.14*s+.86*s*s;
   let lateral=(random(i*7)-.5)*(4+30*v)+2*sin(i+6*t+v*5);
   let [X,Y]=at(v);
   const r=x+X*w+lateral*w/630,b=y+Y*h;
   g.globalAlpha=(.12+.48*a)*sin(s*PI);
   if(i%4===0)orb(r+v*69*sin(i)+v*33*sin(t*1.8+i),b,random(300+i)*1.2+.3,'#ffedc0');
   else line(r,b,r-.5*sin(i),b-1-s*10,'#ffcf7c',a*1.5+.35)
 }
 g.restore()
}
// The same frame, cooled in the shadow of a passing cloud.
function shadow(img){
 const c=createCanvas(img.width,img.height),ctx=c.getContext('2d');ctx.drawImage(img,0,0);
 const d=ctx.getImageData(0,0,img.width,img.height);
 for(let i=0;i<d.data.length;i+=4){
   const l=.28*d.data[i]+.57*d.data[i+1]+.15*d.data[i+2];
   d.data[i]=l*.62;d.data[i+1]=l*.75+6;d.data[i+2]=l*.86+13
 }
 ctx.putImageData(d,0,0);return c
}
// Pin a narrated action to one point in the drawing without retiming the
// recording, the cut, the background clock or the subtitle track.
function actionPhase(u,action){
 if(!action)return u;
 const {when,phase}=action;
 if(!(when>.1&&when<.9&&phase>0&&phase<1))return u;
 return u<=when?u*phase/when:phase+(1-phase)*(u-when)/(1-when)
}
function loadScene(plan,assets){
 const id=plan.topic,fire=id==='yosemite-firefall',A=plan.sources;
 const hot=fire&&A[0]===1?shadow(assets[1]):null;
 const paths={};
 if(fire)for(const j of [1,8])if(assets[j])paths[j]=stream(assets[j]);
 function frame(key,t,z=1,cx=.5,cy=.5,cold=false){
   const im=assets[key],fit=max(540/im.width,960/im.height)*z;
   const w=fit*im.width,h=fit*im.height;
   const x=min(0,max(540-w,270-w*cx)),y=min(0,max(960-h,480-h*cy));
   g.drawImage(cold&&hot?hot:im,x,y,w,h);
   if(!cold&&paths[key])spray(paths[key],t,x,y,w,h)
 }
 function contrast(n,t,u){
   const a=n===3?A[0]:A[5],b=n===3?A[1]:A[7];
   const key=b===a?A.find(e=>e!==a):b;
   const cut=480+74*sin(PI*(u-.5));
   pane(0,0,540,cut,()=>frame(a,t,1.16+.08*u,.52,.70));
   pane(0,cut,540,960-cut,()=>frame(key,t,1.27-.1*u,.50,.31));
   line(0,cut,540,cut,'#ffca69',3)
 }
 return (n,t,u)=>{
   const r=ease(u),src=A[n-1];
   g.save();
   if(plan.archival){
     frame(src,t,plan.plates[n-1]?1:1.015+.073*r)
   }else if(n===5||n===7&&fire){
     diagram(draw,id,t,n===5?actionPhase(u,plan.action):u,n);
   }else if(n===2&&!fire&&A[0]===1&&src===2){
     // Keep the clue on screen until the first word of the answer, then
     // cross the actual approved pair. Slow enough to see the comparison.
     const cut=540*ease(u/.14);
     if(cut<540)frame(A[0],t,1.10,.5,.455);
     pane(0,0,cut,960,()=>frame(src,t,1.17-.12*r,.50,.47));
     if(cut>0&&cut<540)line(cut,0,cut,960,'#ffdd9e',2)
   }else if(n===2&&hot){
     frame(1,t,1.04+.05*r,.50,.45);
     g.save();g.globalAlpha=ease((u-.03)/.52);frame(1,t,1.04+.05*r,.50,.45,true);g.restore();
     g.save();g.globalAlpha=ease((u-.57)/.24);frame(src,t,1.24-.20*r,.56,.43);g.restore()
   }else if(n===3&&hot){
     const cut=540*(.26+.52*ease(u));
     frame(1,t,1.08,.5,.5,true);
     pane(0,0,cut,960,()=>frame(1,t,1.08,.5,.5));
     line(cut,0,cut,960,'#fff4ca',2);
     orb(cut,481,13,'#fff8dd');line(cut-6,481,cut+6,481,'#172533',2)
   }else if(n===3||n===7){
     contrast(n,t,u)
   }else if(n===4&&fire){
     frame(src,t,1.31-.28*r,.64,.45);
     fade(0,317,['#081628bf','#08162800']);
     title('Y O S E M I T E',265,144+12*ease(u*4),19,'#ffe1a6');
     title('Horsetail Fall',265,207+8*ease(u*4),43)
   }else if(n===1){
     frame(src,t,1.32-.24*ease(u*1.45)+.02*u,.5,.50-.045*r)
   }else if(n===9){
     frame(A[0],t,1.10+.22*r,.5,.455+.045*r)
   }else if(n===6){
     frame(src,t,1.09+.28*r,.47+.065*r,.48-.18*r)
   }else if(n===8){
     if(u<.52)frame(src,t,1.06+.17*ease(u/.52),.5,.48);
     else frame(src,t,1.73-.20*ease((u-.52)/.48),.55,.42+.13*r)
   }else if(n===4){
     frame(src,t,1.31-.24*r,.59-.16*r,.5)
   }else{
     frame(src,t,1.05+.16*r,.47+.06*r,.47)
   }
   fade(556,404,['#07121a00','#08111e46','#07101ba1']);
   g.restore()
 }
}
async function run(){
 const plan=JSON.parse(fs.readFileSync('output/motion.json','utf8'));
 const assets={};
 for(const id of new Set(plan.sources))assets[id]=await loadImage('output/scene_'+String(id).padStart(2,'0')+'.png');
 const render=loadScene(plan,assets);
 let first=0;
 for(let j=0;j<9;j++){
   let end=plan.ends[j];
   if(end<=first)throw Error('Non-increasing scene clock');
   for(let f=first;f<end;f++){
     render(j+1,f/plan.fps,(f-first)/max(1,end-first-1));
     if(!process.stdout.write(cv.data()))await once(process.stdout,'drain')
   }
   first=end
 }
}
if(require.main===module)run().catch(err=>{console.error(err);process.exitCode=1});
module.exports={loadScene,cv,draw,actionPhase}
