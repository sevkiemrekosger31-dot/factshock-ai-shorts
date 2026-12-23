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
function diagram(d,id,t,u,n){
 if(id==='yosemite-firefall')return valley(d,t,u,n);
 return processView(d,id,t,u)
}
module.exports={diagram};

// The key observation for each entry in topics.json. Text is fixed and short
// enough to read in one cut, with the supporting action handled below.
const cues={
 'liberty-repair':'A wider gap','octopus-hearts':'Two to the gills','blind-spot':'A gap in vision',
 'mercury-ice':'Polar ice','yosemite-firefall':'Sunset','popcorn-steam':'Steam pressure',
 'recorded-voice':'Two paths','gecko-toes':'Tiny contact points','bridge-stripes':'A proposed design',
 'titan-rain':'Rain on Titan','cuttlefish-colors':'Pigment sacs','marble-line':'Different stone',
 'soda-bubbles':'Pressure drops','goosebumps':'Hairs rise','sailing-rocks':'Drifting ice',
 'flamingo-filter':'Food stays behind','saturn-hexagon':'Six-sided jet stream','flavor-smell':'Aromas rise',
 'petrified-logs':'Brittle quartz','soap-colors':'Overlapping light','white-dunes':'Gypsum grains',
 'wood-frog':'Partial freezing','ear-balance':'Moving fluid','bubble-round':'Surface tension',
 'arch-tram':'Upright capsules','io-volcanoes':'Tidal flexing','blink-tears':'A thin tear film',
 'butterfly-feet':'Contact with a leaf','crater-basin':'A collapsing summit','floating-ice':'More space',
 'bat-echoes':'Returning echoes','mammoth-passages':'Water in cracks','eclipse-match':'Apparent size',
 'hearing-bones':'Three tiny bones','bryce-towers':'Expanding ice','beaver-incisors':'Growth and wear',
 'static-hair':'Opposite charges','shivering':'Muscle contractions','geyser-steam':'Expanding steam',
 'phobos-orbit':'An inward spiral','dam-cooling':'Cooling pipes','sunstar-feet':'Tube feet',
 'vocal-folds':'Vibrating folds','enceladus-spray':'Ice and vapor','sandstone-window':'Widening cracks',
 'onion-tears':'Airborne irritant','enamel-strength':'A protective layer','cleaner-fish':'Parasites removed',
 'reversing-dunes':'Opposing winds','uranus-tilt':'An extreme tilt','quiet-owl':'Soft fringes',
 'devils-columns':'Cooling rock','sky-colors':'Scattered light','kidney-filter':'Water returns',
 'rainier-ice':'Ice in the crater','bubble-net':'A ring of bubbles','sunlight-delay':'About eight minutes',
 'saliva-function':'Moisture','rushmore-workers':'Nearly 400 workers','road-salt':'Lower freezing point'
};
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
 if(id==='popcorn-steam'){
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
 }else if(is('gecko-toes','sunstar-feet','goosebumps','static-hair','butterfly-feet')){
   const hairs=is('goosebumps','static-hair');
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
 }else if(is('bridge-stripes','marble-line')){
   const bridge=id==='bridge-stripes';
   if(bridge){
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
   }else{
     polygon([[-57,146],[-42,-115],[0,-154],[42,-115],[57,146]],'#f5efe3');
     polygon([[-57,146],[-52,45],[52,45],[57,146]],'#c9b6a1');
     line(-148,45,-148+296*v,45,gold,4)
   }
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
 }else if(id==='titan-rain'){
   const sky=g.createLinearGradient(0,-170,0,105);
   sky.addColorStop(0,'#785336');sky.addColorStop(1,'#e4ac61');
   rect(-198,-168,396,275,sky);
   glow(70,-24,121,'#f9cb816b');
   polygon([[-198,42],[-121,-1],[-63,57],[7,81],[105,25],[198,2],[198,100],[-198,100]],'#8f562f');
   polygon([[-198,47],[-115,73],[16,82],[101,61],[198,42],[198,105],[-198,105]],'#513022');
   rect(-198,92,396,67,'#35251f');
   for(let j=0;j<43;j++){
     const x=-177+354*random(j),y=101+49*random(2*j),k=(u*1.92+random(j+2))%1;
     if(k<.73)line(x+1,-84+(y+84)*k/.73-9,x,-84+(y+84)*k/.73,'#ffe2aaad',1.6);
     else{
       g.save();g.globalAlpha=(1-k)/.27;
       g.beginPath();g.ellipse(x,y,1+(k-.73)*49,1+(k-.73)*8,0,0,tau);
       g.strokeStyle=gold;g.lineWidth=1.4;g.stroke();g.restore()
     }
   }
   for(let j=0;j<39;j++){
     const x=-160+320*random(6*j)+3*sin(t+j),y=-126+random(j)*35;
     arc(x,y,24+random(j+4)*10,20+random(3*j)*12,'#f3cc916e')
   }
 }else if(is('soda-bubbles','bubble-net','geyser-steam','enceladus-spray','onion-tears','flavor-smell','saliva-function')){
   const rain=id==='saliva-function',jet=is('geyser-steam','enceladus-spray');
   line(-192,121,192,121,aqua,6);
   for(let k=0;k<95;k++){
     const p=(random(k)+1.1*u)%1;
     const x=(random(k+4)-.5)*(jet?21+133*p:298)+sin(p*5+k)*10;
     const y=rain?-140+p**2*257:112-p*246;
     if(id==='bubble-net'&&abs(x)<85+30*(1-v))continue;
     if(rain)line(x,y-11,x,y,white,3);
     else if(id==='soda-bubbles'||id==='bubble-net')ring(x,y,2+8*p,aqua,2);
     else orb(x,y,2+4*random(k*4),k%3?aqua:gold)
   }
   if(id==='bubble-net')for(let i=0;i<18;i++)arc((random(i)-.5)*(181-97*v),sin(i)*55,9,4,gold)

 }else if(is('cuttlefish-colors','sailing-rocks','white-dunes','reversing-dunes','rushmore-workers','road-salt','wood-frog','floating-ice')){
   const people=id==='rushmore-workers',sand=is('reversing-dunes','white-dunes','sailing-rocks');
   if(sand){
     const dx=id==='reversing-dunes'?sin(phase)*114:220*v-110;
     for(let i=0;i<184;i++)orb(dx+(random(i)-.5)*217,110-random(i+28)*146+19*sin(t+i),1+random(i)*3,white);
     if(id==='sailing-rocks'){line(-116,90,dx,90,gold,4);arc(dx,72,40,23,'#c3926c');rect(dx-110,85,77,6,aqua)}
   }else{
     const N=people?20:10,spacing=(id==='floating-ice'?24+9*v:318/N);
     for(let i=0;i<N*N;i++){
       let x=((i%N)-(N-1)/2)*spacing,y=(floor(i/N)-(N-1)/2)*spacing*.8;
       if(people){if(i<Math.floor(400*v/10)*10)orb(x,y,4,i%5?white:gold);continue}
       const p=random(i),r=id==='cuttlefish-colors'?9+6*sin(phase+p*5):7;
       const ice=is('wood-frog','road-salt');
       if(ice){let a=id==='road-salt'?v:1-v*.74;x+=12*sin(i+t*5)*a;y+=13*cos(i+t*4)*a}
       dot(x,y,r,id==='cuttlefish-colors'?(i%3?gold:coral):aqua)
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
