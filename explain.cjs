'use strict';
const {floor,min,max,sin,cos,PI,abs,sqrt}=Math;
// A light study drawn in depth from the far sky to moving mist and nearby pines.
function valley(d,t,u,n){
 const {g,rect,orb,glow,fade,title,line,polygon,ease,random,mix}=d;
 const sunset=n===5?ease(u*1.28):1;
 const sunX=428-43*sunset,sunY=209+203*sunset;
 const water=n===5?1:1-ease((u-.14)/.28);
 const lit=ease((sunset-.58)/.34);
 fade(0,960,['#142844','#667898','#ffbf79','#a96968','#213447','#091629']);
 g.save();g.globalAlpha=sunset;
 fade(0,906,['#1a1532','#ab5360','#f58949','#ffc376','#714050','#061627']);g.restore();
 for(let k=0;k<16;k++){
   let x=(t*(2+k*.08)+random(k+4)*620)%730-94,y=140+random(k)*204;
   line(x,y,x+60+random(k+8)*82,y-2,'#ffdca32c',1+random(k*2)*8)
 }
 glow(sunX,sunY,219,'#ff9f28d4');glow(sunX,sunY,96,'#ffe560ec');orb(sunX,sunY,33,'#fffbd6');
 for(let k=0;k<4;k++){
   let pts=[[0,923]];
   for(let x=0;x<=544;x+=4){
     let y=516+66*k-abs(x-339)*.31+22*sin(x*.037+2*k)+15*cos(.022*x+3*k)-random(x+17*k)*11;
     pts.push([x,y])
   }
   polygon([...pts,[546,950]],['#a75a53','#794153','#503651','#272844'][k])
 }
 // Atmospheric rays meet the fall as the sun lowers.
 g.save();g.globalAlpha=lit;
 for(let i=-8;i<=8;i++){
   polygon([[sunX+7,sunY+i*3],[185,436+i*16],[185,464+i*16]],'#ffe37c25')
 }
 g.restore();
 polygon([[0,234],[54,230],[87,257],[131,261],[170,280],[192,301],[190,352],[208,435],[202,523],[261,759],[273,960],[0,960]],'#20223a');
 for(let i=0;i<43;i++){
   const x=random(3*i)*176,y=279+random(14*i)*190;
   polygon([[x,y],[x+24,y+182],[x+10,y+173]],i%2?'#55415990':'#121829af')
 }
 line(172,281,191,301,'#fecc81',3);
 if(water>0){
   const bright=lit>.5;
   g.save();g.globalAlpha=water;
   glow(209,465,135,bright?'#ffa13375':'#c3e6ff46');
   for(let j=0;j<225;j++){
     const h=(random(j)+t*.85)%1;
     const v=h*(h*.80+.2),y=297+v*356;
     const x=190+37*h+(.5-random(j+117))*(5+v*39)+sin(t*3+v*8)*v*9;
     line(x,y,x+.65,y+4+14*h,bright?(j%2?'#ffd751cb':'#fff9b6aa'):'#d7f2ff9a',1.5+random(j*2)*1.75)
   }
   for(let i=0;i<60;i++){
     let v=(t*.48+random(i))%1;
     glow(216+v*(49+random(i)*88),500+random(i*5)*128-38*v,18+24*v,bright?'#ffd16935':'#c8dbee28')
   }
   g.restore()
 }
 polygon([[0,584],[205,713],[412,656],[540,525],[540,960],[0,960]],'#0a1c2a');
 for(let i=0;i<65;i++){
   let x=i*9,h=20+random(i)*65+(i%9===0?105:0),y=735-abs(x-249)*.48;
   line(x,y-h,x,y+100,'#081828',3);
   for(let j=1;j<=8;j++){
     let z=y-h+j*h/8;
     polygon([[x,z-h*.29],[x-j*h*.021,z],[x+j*h*.021,z]],'#081828')
   }
 }
 if(n===5)title('FEBRUARY',265,146,19,'#ffe1ac');
 else if(water<.03)title('No spray',270,225,34,'#fff2ce')
}
// Local close-ups use a single coordinate system for the stationary reference
// and the changing part. Their clock is the measured duration of sentence five.
function demonstration(d,id,t,u){
 const {g,rect,orb,glow,line,fade,polygon,title,random,mix,ease,pane}=d;
 const warm='#ffe3a8',cream='#fff8eb',water='#8ceaff',ink='#071a2b';
 const ramp=(a,b)=>ease((u-a)/(b-a));
 const curve=(x,y,rx,ry,c,w=0)=>{
   g.beginPath();g.ellipse(x,y,rx,ry,0,0,2*PI);
   if(w){g.strokeStyle=c;g.lineWidth=w;g.stroke()}else{g.fillStyle=c;g.fill()}
 };
 const grain=(count,top,bottom,c)=>{
   for(let i=1;i<=count;i++)orb(540*random(i),top+(bottom-top)*random(i+26),.4+random(i+81)*1.6,c)
 };
 function label(s){fade(0,265,['#071422bb','#07142299','#07142200']);title(s,259,166,32,cream)}
 if(id==='titan-rain'){
   fade(0,960,['#22182a','#ab582a','#ffc064','#492738','#100d20']);
   glow(348,386,220,'#ffc157ac');
   for(let k=0;k<3;k++){
     let p=[[0,720]];
     for(let x=0;x<=540;x+=5)p.push([x,476+49*k+sin(.022*x+3*k)*38+19*cos(.036*x+k)+random(x+k)*10]);
     polygon([...p,[540,720]],['#9c5036','#7b3c2a','#442333'][k])
   }
   fade(558,402,['#d48b4b','#6b372e','#26192a','#100e19']);
   for(let i=0;i<180;i++){
     let x=random(i)*556-8,y=563+random(i+5)*319;
     line(x,y,x+8+7*sin(i+t*1.9),y,'#ffe8b534',1.5)
   }
   for(let i=0;i<83;i++){
     const x=random(i)*542,y=580+random(i+10)*170,p=(random(i+30)+u*1.25)%1;
     if(p<.76){
       const h=mix(270,y,(p/.76)**1.25);
       line(x+2,h-15,x,h,'#ffe0af97',1.6)
     }else{
       const r=(p-.76)/.24;
       g.save();g.globalAlpha=1-r;curve(x,y,2+r*43,1+r*8,warm,1.8);g.restore()
     }
   }
   for(let i=0;i<30;i++)glow(-30+random(i)*600+15*u,206+random(i+9)*70,92,'#542639df');
   for(let i=0;i<20;i++)glow(540*random(i)-10*u,235+random(i+25)*42,62,'#ffc17879');
   label('Rain on Titan')
 }else if(id==='cuttlefish-colors'){
   fade(0,960,['#14313b','#365e5c','#05202d']);glow(250,429,360,'#b9f3c457');
   const spread=ramp(.09,.45)-ramp(.57,.88);
   for(let row=-3;row<=3;row++)for(let col=-2;col<=2;col++){
     const center=!col&&!row,x=266+col*182+row%2*76,y=457+row*162;
     const k=center?spread:.22+.16*sin(t+row+col);
     const r=17+80*k,shade=center?'#ffbd53':'#de7644';
     for(let i=0;i<26;i++){
       const a=i*2*PI/26,rx=cos(a),ry=sin(a);
       line(x+r*.84*rx,y+r*.84*ry,x+122*rx,y+122*ry,center?'#ffcf8980':'#ffe3be24',center?2:1)
     }
     orb(x,y,r+2,shade);
     const pigment=g.createRadialGradient(x-r*.26,y-r*.31,1,x,y,r);
     pigment.addColorStop(0,shade);pigment.addColorStop(.79,center?'#ae4322':'#6c2926');pigment.addColorStop(1,'#411e20');
     orb(x,y,r,pigment);
     for(let i=0;i<100;i++){
       const radius=r*sqrt(random(i)),a=i*2.4;
       orb(x+cos(a)*radius,y+sin(a)*radius,1+.01*r,i%3?'#3c140b45':'#fde2ae36')
     }
   }
   grain(720,90,890,'#dcf3de20');label('Pigment sacs')
 }else if(id==='marble-line'){
   fade(0,960,['#12304a','#3780a5','#ffd99b','#b38267']);
   for(let j=0;j<15;j++)glow(-36+random(j)*611+26*u,312+random(j+7)*286,80,'#fffde528');
   glow(150,385,182,'#ffd5858b');
   polygon([[0,674],[112,655],[362,676],[540,649],[540,960],[0,960]],'#2a4e48');
   // Rebuild above the construction break and retain the seam when complete.
   const base=663,seam=526,peak=222;
   const side=y=>40+(y-270)*.036;
   function stone(y,c,shade){
     const w=side(y),x=270-w;
     rect(x,y,w*1.45,8.1,c);rect(x+w*1.45,y,w*.55,8.1,shade);
     line(x,y,x+2*w,y,'#876a5038',.7);
     line(261+11*sin(y),y,261+11*sin(y),y+8,'#7753363d',.6)
   }
   for(let y=seam;y<base;y+=8)stone(y,'#e9dcc3','#a48d78');
   const top=seam-(seam-peak)*ramp(.12,.79);
   pane(0,top,540,seam-top,()=>{
     for(let y=seam-8;y>=270;y-=8)stone(y,y===seam-8?'#b9ab90':'#fff2de','#b3a490');
     polygon([[230,270],[270,peak],[288,270]],cream);
     polygon([[288,270],[270,peak],[310,270]],'#aa947c')
   });
   const a=ramp(.7,.96);
   line(212,seam,212-105*a,seam,warm,3);orb(211,seam,4,warm);
   rect(196,base+4,148,10,'#f0dac1');
   label('A different quarry')
 }else if(id==='soda-bubbles'){
   fade(0,960,['#071729','#133c55','#0a1a2b']);glow(267,473,280,'#37c0e077');
   const release=ramp(.1,.32),growth=ramp(.24,.68);
   const steel=g.createLinearGradient(124,0,416,0);
   ['#304754','#faffff','#889ca6','#d0e0e6','#455865'].forEach((c,i)=>steel.addColorStop(i/4,c));
   polygon([[150,287],[390,287],[418,337],[418,656],[394,684],[146,684],[122,656],[122,337]],steel);
   rect(133,342,274,304,'#1c191e');
   const honey=g.createLinearGradient(0,371,0,651);
   honey.addColorStop(0,'#ffba33');honey.addColorStop(.5,'#bf5617');honey.addColorStop(1,'#692516');
   rect(133,375,274,271,honey);line(134,375,406,375,'#fff0ae',4);
   rect(141,280,258,12,steel);
   rect(165,280,79*release,14,'#0b1c2b');
   g.save();g.translate(262,280);g.rotate(-release*.85);
   curve(44,-6,51,10,'#c8d9df');curve(55,-6,24,5,'#416278');g.restore();
   for(let i=0;i<13;i++){
     const x=175+random(i)*52,p=(u*3+random(i))%1;
     if(release>.1)line(x,277-p*57,x-4,265-p*57,'#d7f6ff6b',2)
   }
   grain(65,200,270,'#c7ecff33');
   for(let i=1;i<=99;i++){
     const x=145+random(i)*250,y=629-((random(i+70)+growth*(u-.15)*(.52+.55*random(i+19)))%1)*238;
     const r=1+growth*(2+8*random(i+61));
     if(r>1.6){orb(x,y,r,'#7335186b');curve(x,y,r,r,'#fff2b9af',1.4)}
     orb(x-r*.35,y-r*.45,max(1,.28*r),cream)
   }
   label(release<.4?'Under pressure':'Pressure drops')
 }else if(id==='goosebumps'){
   fade(0,960,['#0e2037','#426683','#f6a884','#8c3933']);
   const v=ramp(.09,.86);
   for(let k=-1;k<=1;k++){
     const cx=257+220*k,base=466,tip=base-31*v,dx=108-87*v;
     let profile=[[cx-111,970]];
     for(let j=-111;j<=111;j+=3)profile.push([cx+j,base-31*v*Math.exp(-j*j/1760)]);
     polygon([...profile,[cx+111,970]],'#cb7662');
     for(let j=1;j<profile.length-1;j++)line(...profile[j],...profile[j+1],'#ffc395',10);
     const rootX=cx-dx*.56,rootY=tip+114;
     line(rootX,rootY,cx,tip,'#8b463e',30);orb(rootX,rootY,15,'#814037');
     line(rootX+dx*.17,rootY-36,cx+74,base+16,'#93393c',13+8*v);
     line(rootX+dx*.17,rootY-36,cx+74,base+16,'#ffc577',4+3*v);
     line(rootX,rootY,cx+dx,tip-204,'#372322',7);
     orb(rootX,rootY,8,'#4f2822')
   }
   grain(500,489,875,'#ffc88d3d');label('A tiny muscle pulls')
 }else if(id==='sailing-rocks'){
   fade(0,960,['#183856','#95d4df','#f7d5a4','#5a3728']);
   glow(120,352,117,'#ffefa390');
   polygon([[0,425],[89,339],[175,408],[350,345],[414,370],[540,305],[540,551],[0,551]],'#865c54');
   polygon([[0,365],[126,444],[210,403],[385,454],[540,395],[540,560],[0,560]],'#483d42');
   const dx=188*ramp(.38,.93),x=174+dx;
   rect(0,472,540,110,'#568797');rect(0,582,540,378,'#77513a');
   grain(420,588,863,'#ffe8b640');
   line(153,582,x+15,582,'#402a20',13);
   for(let j=0;j<9;j++){
     const xx=(u*450+random(j)*680)%680-93,yy=218+j*19;
     line(xx,yy,xx+42+random(j+22)*51,yy-4,'#edfaff88',2.3)
   }
   const edge=x-46-58*(1-ramp(.08,.38));
   polygon([[0,465],[edge,465],[edge-7,480],[0,480]],'#a6ebff');
   line(0,465,edge,465,cream,3);line(edge-79,466,edge-96,479,'#4f99b0',2);
   if(u>.38){
     const y=461,w=76*ramp(.38,.62);
     line(edge-95,y-19,edge-95+w,y-19,water,4);
     polygon([[edge-81+w,y-19],[edge-98+w,y-27],[edge-98+w,y-11]],water)
   }
   polygon([[x-53,489],[x-34,411],[x+21,403],[x+58,467],[x+42,583],[x-44,583]],'#946047');
   polygon([[x-53,489],[x-34,411],[x+21,403],[x-7,476]],'#d49767');
   polygon([[x-7,476],[x+21,403],[x+58,467],[x+42,583],[x+4,550]],'#513432');
   rect(0,480,540,102,'#376c827d');line(0,582,540,582,'#ffe4bf63',2);
   label('Drifting ice')
 }else return false;
 return true
}
function diagram(d,id,t,u,n){
 if(id==='yosemite-firefall')return valley(d,t,u,n);
 if(!demonstration(d,id,t,u))return processView(d,id,t,u)
}
module.exports={diagram};

// The key observation for each entry in topics.json. Text is fixed and short
// enough to read in one cut, with the supporting action handled below.
const cues=Object.fromEntries(require('./topics.json').map(({id,cue})=>[id,cue]));
module.exports.cues=cues;
function processView(d,id,t,u){
 const {g,rect,orb,glow,fade,title,line,polygon,ease,random,mix,cl}=d;
 const gold='#ffbe57',aqua='#50e5de',white='#fff6e3',dark='#081931',coral='#ff7764',blue='#5189dd';
 const v=ease((u-.09)/.74),phase=2*PI*u, tau=2*PI;
 const is=(...ids)=>ids.includes(id);
 const dot=(x,y,r,c)=>{orb(x,y,r,c);orb(x-r*.27,y-r*.36,r*.22,'#ffffff70')};
 function ring(x,y,r,col,w=3,angle=tau){
   g.beginPath();g.arc(x,y,r,0,angle);g.lineWidth=w;g.strokeStyle=col;g.stroke()
 }
 function arc(x,y,rx,ry,color,a=0){
   g.beginPath();g.ellipse(x,y,rx,ry,a,0,tau);g.fillStyle=color;g.fill()
 }
 function stroke(pts,color,w){
   g.beginPath();pts.forEach(([x,y],i)=>i?g.lineTo(x,y):g.moveTo(x,y));g.lineWidth=w;g.strokeStyle=color;g.stroke()
 }
 const seq=(n,f)=>Array.from({length:n},(_,i)=>f(i));
 fade(0,960,['#061323','#16365a','#061831','#060f23']);
 glow(253,425,317,'#0f919549');
 for(let i=0;i<95;i++)orb(random(i)*540,(random(i*3)*980+t*5)%980,random(i+5)*1.6,'#eefffa4d');
 g.save();g.lineCap='round';g.lineJoin='round';
 const caption=id==='bridge-stripes'&&v>.5?'International Orange':cues[id];
 title(caption||'Look closer',259,185+12*ease(u*5),34,white);
 line(221,226,221+76*ease(u*4),226,gold,3);
 g.translate(265,436);
 if(id==='cold-can'){
   // Vapor approaches only from outside. Small drops form, join and slide.
   const paint=g.createLinearGradient(-186,0,22,0);
   paint.addColorStop(0,'#153958');paint.addColorStop(.65,'#2197bc');paint.addColorStop(1,'#115076');
   rect(-184,-135,196,270,paint);arc(-86,135,98,17,'#96c3d5');
   arc(-86,-135,98,17,'#dceafa');arc(-86,-135,86,12,'#7b9aab');
   arc(-75,-135,25,6,white);arc(-69,-135,11,3,dark);
   for(let i=0;i<44;i++){
     const p=(u*.94+random(i))%1;
     orb(15+170*(1-p),257*(random(51+i)-.5)+8*sin(t*3+i),1.8+2*p,white)
   }
   line(12,-134,12,134,'#dceafa',4);
   for(let y of [-100,-67,88])dot(14,y,1+8*v,aqua);
   const merge=ease((u-.39)*3);
   if(merge<1)dot(18,-34+34*merge,3+11*v,aqua);
   dot(18,52*ease((u-.72)*4),4+12*v+5*merge,aqua);
   for(let i=0;i<13;i++)dot(-158+147*random(i),210*random(41+i)-102,1+6*random(i+9)*v,'#9cf6ffaf')
 }else if(id==='loose-laces'){
   const hit=sin(PI*cl(u/.34)), tug=ease((u-.34)/.58);
   g.save();g.translate(0,20*hit);
   arc(0,6,79,151,'#2d547b');arc(0,9,42,128,'#112e4d');
   for(let j=0;j<3;j++){
     for(let side of [-1,1]){
       const x=side*45,y=14+32*j;
       ring(x,y,8,white);line(x,y,-x,y-32,'#d5c2a0',6)
     }
   }
   for(let s of [-1,1]){
     const width=s<0?100-85*tug:86;
     g.beginPath();g.moveTo(0,-23);g.bezierCurveTo(s*width,-122,s*width*1.65,-4,0,-23);
     g.strokeStyle=gold;g.lineWidth=10;g.stroke();
     const x=s*(s>0?95+88*tug:91),y=35+55*sin(phase+.3*s);
     stroke([[0,-23],[s*75,-1],[x,y]],gold,9);
     line(x,y,x+s*13,y+5,white,8)
   }
   dot(0,-23,15+4*hit,coral);g.restore();
   line(-110,176,110,176,'#91b5c8',4)
 }else if(id==='cool-spoon'){
   for(let j=0;j<2;j++){
     const y=j*157-86,c=j?'#c58651':'#bdcfda';
     rect(-78,y-12,202,24,c);arc(123,y,45,34,c);
     arc(129,y-3,32,21,j?'#925028':'#657e95');
     arc(-108,y,38,29,'#f5ae8b');rect(-188,y-29,80,58,'#f5ae8b');
     for(let i=0;i<7;i++){
       const p=cl((u-.06*i)*1.72);
       dot(-72+210*p*(j?.18:1),y+6*sin(i*3),4,coral)
     }
     title(j?'Wood':'Steel',0,y+65,21,white)
   }
 }else if(id==='bent-straw'){
   rect(-203,0,406,157,'#166891');line(-203,0,203,0,aqua,4);
   g.setLineDash([6,8]);line(0,-132,0,141,'#abcbda',2);g.setLineDash([]);
   line(-98,139,-136,-110,coral,13);dot(-98,139,8,white);
   const a=cl(u/.43),b=cl((u-.43)/.5);
   line(-98,139,-98+98*a,139-139*a,gold,5);
   if(b>0)line(0,0,154*b,-122*b,gold,5);
   if(b>.5){g.setLineDash([6,8]);line(0,0,-98,77,white,3);g.setLineDash([]);dot(-98,77,7,white)}
   title('Air',-68,-88,21,white);title('Water',90,110,21,white)
 }else if(id==='spinning-egg'){
   const stop=.22, release=.63;
   const shell=9*(min(u,stop)+max(0,u-release)*.7);
   g.save();g.rotate(shell);
   arc(0,0,110,139,'#c49070');arc(0,0,103,132,white);
   orb(0,-120,7,coral);g.restore();
   orb(0,0,91,'#f4deb3');orb(0,0,62,gold);
   for(let j=0;j<9;j++){
     const a=j*tau/9+8*u;
     arc(75*cos(a),75*sin(a),10,4,'#cf7d3d',a+PI/2)
   }
   if(u>=stop&&u<release){line(-157,-138,-121,-103,white,5);dot(-157,-138,15,coral)}
 }else if(id==='drinking-straw'){
   rect(-138,9,276,132,'#e69032');
   stroke([[-140,-63],[-140,144],[140,144],[140,-63]],white,6);
   for(let x of [31,75])line(x,-169,x,91,'#bbecff',5);
   const y=9-162*v;
   rect(35,y,36,19-y,gold);
   for(let x of [-102,-51,0,112]){
     const dy=12*sin(phase);
     line(x,-115+dy,x,-44+dy,aqua,5);
     polygon([[x-11,-51+dy],[x+11,-51+dy],[x,-29+dy]],aqua)
   }
 }else if(id==='microwave-plate'){
   orb(0,0,162,'#14385c');ring(0,0,162,white,4);ring(0,0,123,'#aecced6b');
   for(let j=0;j<3;j++){
     const a=j*tau/3;glow(100*cos(a),100*sin(a),77,'#ff8360e1')
   }
   for(let i=0;i<70;i++){
     const a=random(i)*tau+u*tau,r=112*sqrt(random(i+101));
     arc(r*cos(a),r*sin(a),4,2,'#f8e8c082',a)
   }
   const x=98*cos(phase),y=98*sin(phase);
   ring(x,y,26,white,3);dot(x,y,16,'#a6e855')
 }else if(id==='snack-flight'){
   const w=66+62*v;
   g.beginPath();g.moveTo(-90,-138);g.lineTo(90,-138);g.quadraticCurveTo(2*w-90,0,90,138);
   g.lineTo(-90,138);g.quadraticCurveTo(90-2*w,0,-90,-138);g.fillStyle='#bf3945';g.fill();
   for(let s of [-1,1]){
     rect(-93,s*138-9,186,18,coral);
     for(let j=-1;j<=1;j++){
       const x=s*(w+14+9*(1-v)*abs(j)),y=j*56;
       line(s*196,y,x,y,aqua,6-3*v);polygon([[x,y],[x+s*14,y-9],[x+s*14,y+9]],aqua)
     }
   }
   for(let i=0;i<30;i++)orb((2*random(i)-1)*(w-15),103*(2*random(40+i)-1)+6*sin(t*4+i),3,white);
   for(let j=-1;j<=1;j++)arc(j*26,76+7*j,17,25,gold,.6*j)
 }else if(id==='mirror-distance'){
   rect(0,-166,210,300,'#468ec233');line(0,-160,0,128,aqua,6);
   for(let i=-2;i<=2;i++)line(i*84,91,i*84,120,white,3);
   line(-168,98,168,98,white,3);
   for(let s of [-1,1]){
     const x=s*84*(2-v),color=s<0?gold:'#92d9eb';
     orb(x,-75,22,color);line(x,-48,x,22,color,12);
     for(let z of [-1,1]){
       line(x,22,x+z*21,84,color,9);line(x,-32,x+z*23,2,color,8)
     }
     line(s*8,140,x,140,color,4);dot(x,140,6,color)
   }
 }else if(id==='touch-grid'){
   rect(-134,-165,268,330,'#081931');
   const x=-81+157*v,y=66-160*v;
   for(let i=-4;i<=4;i++)line(30*i,-148,30*i,148,'#517a9b',2);
   for(let j=-5;j<=5;j++)line(-120,30*j,120,30*j,'#517a9b',2);
   glow(x,y,85,'#24e2ebba');
   for(let i=-4;i<=4;i++)for(let j=-5;j<=5;j++){
     const p=max(0,1-Math.hypot(30*i-x,30*j-y)/58);
     orb(30*i,30*j,2+9*p,p>.36?gold:aqua)
   }
   ring(x,y,37,white,3);line(x+26,y+27,x+89,y+95,'#ffe0b290',43)
 }else if(id==='quarter-edge'){
   const gap=90*(1-v);
   for(let i of [1,0,-1]){
     const y=i*(gap+37),h=i?17:57;
     rect(-144,y-h/2,288,h,i?'#abc0d1':'#b6613d');
     arc(0,y+h/2,144,17,i?'#abc0d1':'#b6613d');
     arc(0,y-h/2,144,17,i?'#e5eff2':'#ed9762');
     for(let j=-13;j<=13;j++)line(j*10,y-h/2+18,j*10,y+h/2+12,'#48241455',3)
   }
 }else if(id==='lcd-shades'){
   rect(-193,-139,386,278,blue);rect(-187,-133,374,266,aqua);
   for(let j=-3;j<=3;j++)line(j*43,-99,j*43,99,'#deffff',4);
   g.save();g.rotate(v*PI/2);
   const alpha=.14+.85*Math.pow(sin(v*PI/2),2);
   orb(0,0,103,'rgba(6,20,40,'+alpha+')');ring(0,0,103,white,6);
   line(0,-80,0,80,gold,6);g.restore()
 }else if(id==='popcorn-steam'){
   const pop=ease((u-.57)*7),s=1+.14*v+.019*sin(t*31)*v;
   glow(0,8,207,'#ff8f257a');
   g.save();g.scale(s,s);
   if(pop<1){
     arc(0,4,99,116,gold);arc(0,2,87,103,'#cf652f');arc(0,-5,79,91,'#ffe4a4');
     for(let i=0;i<45;i++){
       let a=2*i+t*(.5+v*2),r=65*random(i);
       dot(r*cos(a),r*sin(a),3+3*v,i%4?aqua:white)
     }
     stroke([[0,-110],[14,-80],[-4,-57],[8,-57+48*v]],'#7a331c',v*6)
   }
   g.restore();
   if(pop>0)for(let i=0;i<33;i++){
     const r=pop*random(i)*104;
     dot(r*cos(i*3.8),r*sin(i*3.8)-30*pop+22*ease((u-.81)*6),pop*(32+19*random(i+112)),i%4?white:'#ffdf9b')
   }
 }else if(is('recorded-voice','bat-echoes','hearing-bones','quiet-owl','soap-colors','shivering','vocal-folds')){
   const two=is('recorded-voice','bat-echoes','soap-colors'),wave=(y,rate,c,delay,amp=29)=>{
     const end=cl((u-delay)*2.7);
     const pts=seq(160,i=>{let p=end*i/159;
       return [(id==='bat-echoes'&&delay>0?-1:1)*(350*p-175),y+sin(p*rate+delay*8-t*8)*amp*sin(PI*p)*(id==='quiet-owl'?1-p:.96)]
     });
     stroke(pts,c,4);dot(...pts[159],6,c)
   };
   if(two){
     const echo=id==='bat-echoes',voice=id==='recorded-voice';
     wave(-56,29,gold,0);wave(58,echo?29:35,aqua,echo?.48:.12);
     if(voice){title('AIR',0,-115,18,gold);title('BONE',0,142,18,aqua)}
     if(echo)line(180,-122,180,114,white,8)
   }else if(id==='hearing-bones'){
     for(let i=0;i<3;i++){
       const x=-97+97*i,k=sin(phase*5-i)*15;
       line(x-25,-51+k,x+18,55-k,white,17);dot(x-25,-51+k,25,white);
       if(i<2)line(x+18,55-k,x+72,-51+sin(phase*5-i-1)*15,gold,6)
     }
   }else if(id==='vocal-folds'){
     for(const s of [-1,1])arc(s*(92-55*v+11*sin(phase*10)*v),0,29,117,coral);
     for(let i=0;i<8;i++)orb(0,150-((i+4*u)%8)*38,4,aqua)
   }else if(id==='shivering'){
     for(let i=0;i<6;i++)arc(0,i*29-80,138+20*sin(40*t),12,i%2?coral:gold)
   }else wave(0,45,aqua,0,52)
 }else if(is('gecko-toes','sunstar-feet','static-hair','butterfly-feet')){
   const hairs=id==='static-hair';
   if(hairs){
     const angle=id==='static-hair'?1:1-v;
     if(id==='static-hair'){orb(100,-110,58,coral);title('−',99,-95,48,white)}
     for(let k=-5;k<=5;k++){
       const x=k*30;let tip=x+angle*(id==='static-hair'?(99-x)*v*.61:57);
       line(x,80,tip,80-147*(id==='static-hair'?1:.48+v*.52),white,3);
       arc(x,82,16,7+v*7,gold)
     }
     if(id==='static-hair')title('+',0,140,35,aqua)
   }else{
     const feet=id==='sunstar-feet',step=id==='butterfly-feet'?3:feet?10:26;
     rect(-186,61,372,26,id==='butterfly-feet'?'#309c6f':blue);
     let top=-105+70*v;
     line(-164,top,164,top,gold,28);
     for(let j=0;j<step;j++){
       let x=(j/(step-1)-.5)*309,y=60-70*(1-v)-(feet?max(0,sin(phase*2+j))*27:0);
       line(x,top,x+7,y,white,feet?9:3);orb(x+7,y,feet?8:4,aqua);
       if(v>.87)glow(x+7,y,11,'#5aeedd9a')
     }
   }
 }else if(is('uranus-tilt','saturn-hexagon','phobos-orbit','eclipse-match','io-volcanoes','sunlight-delay','mercury-ice','sky-colors')){
   if(id==='eclipse-match'){
     glow(0,0,197,'#ffb542ad');orb(0,0,101,white);orb(-204+204*v,1,99,'#081225')
   }else if(is('sky-colors','sunlight-delay')){
     orb(-167,0,40,gold);glow(-167,0,97,'#ffc63e83');orb(160,0,34,blue);
     line(-120,0,123,0,'#ffda7692',3);dot(-120+243*v,0,9,white);
     if(id==='sky-colors')for(let i=0;i<26;i++){
       let x=random(i)*160-60,p=cl(v*1.8-random(i));
       line(x,0,x+35*cos(i)*p,135*sin(i)*p,'#73bdffb4',3)
     }
   }else if(id==='phobos-orbit'){
     orb(0,0,64,coral);
     stroke(seq(130,i=>[(173-78*i/129)*cos(i/129*4*PI),(173-78*i/129)*sin(i/129*4*PI)]),'#9ecbe46b',2);
     dot((173-78*u)*cos(phase*2),(173-78*u)*sin(phase*2),15,white)
   }else if(id==='saturn-hexagon'){
     orb(0,0,155,'#306981');orb(0,0,44,'#153850');ring(0,0,27,coral,8);
     const points=seq(7,i=>[125*cos(i*PI/3),125*sin(i*PI/3)]);
     stroke(points,aqua,6);
     for(let k=0;k<12;k++){const x=(6*u+k*.5)%6,j=floor(x);
       dot(...points[j].map((p,l)=>mix(p,points[j+1][l],x-j)),6,gold)}
   }else if(id==='uranus-tilt'){
     g.rotate(98*PI/180);orb(0,0,117,aqua);line(0,-189,0,189,white,3);
     for(let j=-2;j<=2;j++)arc(0,j*36,sqrt(117**2-(j*36)**2),6,'#248a99aa');
     dot(112*sin(phase),-39,7,gold)
   }else if(id==='mercury-ice'){
     orb(0,0,133,'#7a7072');arc(0,-111,63,20,dark);
     for(let j=0;j<22;j++)orb((random(j)-.5)*84,-114+10*sin(j),4+v*3,aqua)
   }else{
     const flex=sin(phase*3)*13;
     glow(0,0,188,'#ff813698');arc(0,0,104-flex,104+flex,gold);arc(0,0,73-flex,73+flex,coral);orb(0,0,30,white)
   }
 }else if(id==='ear-balance'){
   ring(0,0,117,'#2d759c',38);
   for(let i=0;i<39;i++){
     const a=tau*i/39+1.72*ease(u*1.4);
     orb(117*cos(a),117*sin(a),4,aqua)
   }
   const bend=sin(PI*v);
   for(let i=-2;i<=2;i++)line(i*6,141,15*bend+6*i,104+6*bend,gold,4)
 }else if(id==='arch-tram'){
   const pts=seq(121,i=>[195*cos(PI*i/120),142-280*sin(PI*i/120)]);
   stroke(pts,blue,35);stroke(pts,white,2);
   for(let i=0;i<8;i++){const j=floor(v*41+i*2.5),[x,y]=pts[j];rect(x-7,y-7,14,14,gold);rect(x-5,y-4,10,5,dark)}
 }else if(id==='dam-cooling'){
   rect(-168,-135,336,270,'#926666');
   for(let k=0;k<5;k++){
     let y=-100+50*k;
     line(-143,y,143,y,'#412e3d',18);line(-143,y,-143+286*v,y,aqua,11);
     if(k<4)line(k%2?-143:143,y,k%2?-143:143,y+50,white,9)
   }
 }else if(id==='bridge-stripes'){
     // The striped proposal changes into the design that ships actually see.
     const sky=g.createLinearGradient(0,-146,0,92);
     sky.addColorStop(0,'#427db1');sky.addColorStop(1,'#e6eac9');
     rect(-206,-146,412,236,sky);
     polygon([[-206,-14],[-190,-22],[-147,4],[-86,31],[-34,90],[-206,90]],'#be7744');
     polygon([[206,-38],[154,1],[96,29],[51,90],[206,90]],'#d49355');
     rect(-206,90,412,63,'#176488');
     for(let j=0;j<46;j++){
       const x=-195+368*random(j)+7*sin(t+j);
       line(x,95+random(2*j)*54,x+10+random(j+3)*9,95+random(2*j)*54,'#ceeafa68',1.6)
     }
     function span(paint){
       const cable=x=>abs(x)<=115?22-118*(x/115)**2:-96+130*(abs(x)-115)/75;
       for(let x=-190;x<=190;x+=10)line(x,cable(x),x,43,paint,1.45);
       stroke(seq(191,k=>{const x=2*k-190;return [x,cable(x)]}),paint,3.8);
       rect(-199,39,398,10,paint);
       for(const x of [-115,115]){
         rect(x-11,-108,22,210,paint);
         for(let k=0;k<8;k++)rect(x-11,-108+26*k,22,13,paint==='#f1b125'?'#151524':'#cf4a2e');
         rect(x-17,95,34,9,'#a8b4b5')
       }
     }
     span('#f1b125');
     g.save();g.beginPath();g.rect(-206,-146,412*v,300);g.clip();
     span('#cf4a2e');g.restore();
     if(v>0&&v<1)line(-206+412*v,-133,-206+412*v,106,white,2);
     const x=-135+258*ease(u),y=124+sin(5*t)*1.7;
     polygon([[x-40,y-12],[x+41,y-12],[x+30,y],[x-31,y]],dark);
     rect(x-28,y-27,21,15,white);rect(x-23,y-35,6,8,dark);
     for(let j=0;j<3;j++)rect(x-25+6*j,y-24,3,4,dark);
     line(x-39,y,x-47-12*v,y+3,white,2);
 }else if(is('petrified-logs','bryce-towers','sandstone-window','mammoth-passages','devils-columns','liberty-repair','crater-basin')){
   const fill=id==='bryce-towers'?aqua:dark;
   for(let i=-1;i<=1;i++){
     const h=id==='crater-basin'&&i===0?92*v:0,x=(100+22*v)*i;
     polygon([[x-52,-114+h],[x+53,-113+h],[x+46,122],[x-56,122]],i?'#c87f61':'#f2b470')
   }
   if(id!=='crater-basin')for(let k of [-1,1]){
     const x=k*49;
     stroke([[x,-114],[x+9,-52],[x-7,9],[x+5,62],[x,122]],fill,2+17*v)
   }
 }else if(id==='blink-tears'){
   arc(0,0,150,75,white);orb(0,0,61,blue);orb(0,0,34,dark);orb(19,-18,11,white);
   const q=sin(PI*u)**4;
   arc(0,0,150,75,'#4eeaff40');
   g.beginPath();g.moveTo(-160,0);g.quadraticCurveTo(0,-171+336*q,160,0);
   g.lineTo(160,-112);g.lineTo(-160,-112);g.closePath();g.fillStyle='#123655';g.fill();
   g.beginPath();g.moveTo(-160,0);g.quadraticCurveTo(0,-171+336*q,160,0);g.strokeStyle=aqua;g.lineWidth=5;g.stroke()
 }else if(is('bubble-net','geyser-steam','enceladus-spray','onion-tears','flavor-smell','saliva-function')){
   const rain=id==='saliva-function',jet=is('geyser-steam','enceladus-spray');
   line(-192,121,192,121,aqua,6);
   for(let k=0;k<95;k++){
     const p=(random(k)+1.1*u)%1;
     const x=(random(k+4)-.5)*(jet?21+133*p:298)+sin(p*5+k)*10;
     const y=rain?-140+p**2*257:112-p*246;
     if(id==='bubble-net'&&abs(x)<85+30*(1-v))continue;
     if(rain)line(x,y-11,x,y,white,3);
     else if(id==='bubble-net')ring(x,y,2+8*p,aqua,2);
     else orb(x,y,2+4*random(k*4),k%3?aqua:gold)
   }
   if(id==='bubble-net')for(let i=0;i<18;i++)arc((random(i)-.5)*(181-97*v),sin(i)*55,9,4,gold)

 }else if(is('white-dunes','reversing-dunes','rushmore-workers','road-salt','wood-frog','floating-ice')){
   const people=id==='rushmore-workers',sand=is('reversing-dunes','white-dunes');
   if(sand){
     const dx=id==='reversing-dunes'?sin(phase)*114:220*v-110;
     for(let i=0;i<184;i++)orb(dx+(random(i)-.5)*217,110-random(i+28)*146+19*sin(t+i),1+random(i)*3,white);
   }else{
     const N=people?20:10,spacing=(id==='floating-ice'?24+9*v:318/N);
     for(let i=0;i<N*N;i++){
       let x=((i%N)-(N-1)/2)*spacing,y=(floor(i/N)-(N-1)/2)*spacing*.8;
       if(people){if(i<Math.floor(400*v/10)*10)orb(x,y,4,i%5?white:gold);continue}
       const r=7;
       const ice=is('wood-frog','road-salt');
       if(ice){let a=id==='road-salt'?v:1-v*.74;x+=12*sin(i+t*5)*a;y+=13*cos(i+t*4)*a}
       dot(x,y,r,aqua)
     }
   }
 }else if(id==='cleaner-fish'){
   arc(0,50,161,67,blue);orb(115,37,7,white);
   for(let i=0;i<6;i++)if(i>=6*v)orb(-93+i*31,-14+i%2*6,5,gold);
   const x=-132+185*v;
   arc(x,-41+8*sin(t*8),39,13,aqua);orb(x+24,-41+8*sin(t*8),4,dark)
 }else if(is('flamingo-filter','kidney-filter')){
   const kidney=id==='kidney-filter',fish=id==='cleaner-fish';
   for(let j=-5;j<=5;j++)rect(-8,j*25-6,16,12,'#ffeacb');
   for(let i=0;i<72;i++){
     const p=(u+random(i))%1;
     const keep=i%5===0;
     const dx=kidney&&!keep?1-abs(2*p-1):!kidney&&keep?min(.434,p):p;
     dot(dx*318-159,113*sin(i*1.2)+(fish?5:0),keep?8:3,keep?gold:aqua)
   }
 }else if(id==='octopus-hearts'){
   for(let s of [-1,1]){
     dot(s*93,-78,38+sin(t*8)*4,coral);line(s*93,-39,0,53,blue,8);dot(s*93*(1-u),-39+92*u,8,aqua)
   }
   dot(0,79,45+sin(t*8+.8)*5,coral)
 }else if(id==='blind-spot'){
   ring(0,0,67,'#94dbff48',2);orb(-173+346*v,0,abs(v-.5)>.18?17:0,gold);
   line(-23,0,23,0,white,3);line(0,-23,0,23,white,3)
 }else if(id==='bubble-round'){
   arc(0,0,145-40*v,79+26*v,'#52e3e579');arc(-42,-37,27,11,white,-.53)
 }else if(is('enamel-strength','beaver-incisors')){
   for(let s of [-1,1]){
     const h=id==='beaver-incisors'?49*sin(u*PI):0;
     rect(s*51-42,-71-h,84,182+h,white);arc(s*51,-72-h,42,42,id==='beaver-incisors'?gold:aqua);
     rect(s*51-27,-69-h,54,171+h,'#c89565');
     if(id==='enamel-strength')ring(s*51,-72,42,gold,6,PI*2*v)
   }
 }else if(id==='rainier-ice'){
   polygon([[-196,123],[-86,-99],[0,-63],[80,-99],[196,123]],blue);
   polygon([[-86,-99],[80,-99],[0,-63]],white);
   for(let i of [-1,1])line(i*82,-95,i*(82+101*v),-95+205*v,aqua,9)
 }else throw Error('Missing diagram for '+id);
 g.restore()
}
