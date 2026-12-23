/* the station, part 1: drawing it.
   every spot is a path-traced 360 (see /station-src). the photo is projected back onto a rough mesh of the station from the
   point it was "taken", so standing still is exact and walking has real parallax. the water is the only live geometry:
   it reflects the *other* station, sampled from a second 360 taken from the mirrored eye, as far below the surface as you are above. */
"use strict";
const S = (window.STN = {});
S.W = -0.45;
S.NODES = { mezz: [1.6, 4.42, 5.95], foot: [6.1, 15.2, 1.65], bench: [5.9, 28.6, 1.62], edge: [4.75, 36.6, 1.6], phone: [6.2, 57, 1.62], water: [1.7, 33, 1.25], ride: [-0.25, -1.6, 1.42] };

/* smoothstep with descending edges is undefined in the spec, and i use it everywhere */
const SS = `precision highp float;float ss(float a,float b,float x){float t=clamp((x-a)/(b-a),0.,1.);return t*t*(3.-2.*t);}vec2 ss(vec2 a,vec2 b,vec2 x){vec2 t=clamp((x-a)/(b-a),0.,1.);return t*t*(3.-2.*t);}\n`;
const COMMON = `#version 300 es
precision highp float; precision highp sampler2D;
const float PI=3.14159265;
uniform float uT; uniform vec3 uC; uniform float uDead, uRide;
float h21(vec2 p){p=fract(p*vec2(123.34,456.21));p+=dot(p,p+45.32);return fract(p.x*p.y);}
float vn(vec2 p){vec2 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);return mix(mix(h21(i),h21(i+vec2(1,0)),f.x),mix(h21(i+vec2(0,1)),h21(i+vec2(1,1)),f.x),f.y);}
float fbm(vec2 p){float a=.5,s=0.;for(int i=0;i<4;i++){s+=a*vn(p);p=p*2.03+7.1;a*=.5;}return s;}
/* equirect lookup with honest derivatives across the seam */
vec4 eq(sampler2D t,vec3 d){d=normalize(d);vec2 uv=vec2(.5+atan(d.x,d.y)/(2.*PI),.5-asin(clamp(d.z,-1.,1.))/PI);
 vec2 dx=dFdx(uv),dy=dFdy(uv);dx.x-=round(dx.x);dy.x-=round(dy.x);return textureGrad(t,uv,dx*.8,dy*.8);}
/* a 360 with up to two crops laid over it: a sharper one (det) where you look first, and (away) what the train hides once it has gone */
vec2 puv(vec3 d){d=normalize(d);return vec2(.5+atan(d.x,d.y)/(2.*PI),.5-asin(clamp(d.z,-1.,1.))/PI);}
float inr(vec2 uv,vec4 R){vec2 f=vec2(.005,.010),a=smoothstep(vec2(0.),f,uv-R.xy)*smoothstep(vec2(0.),f,R.zw-uv);return a.x*a.y;}
vec3 lay(vec3 c,sampler2D t,vec4 R,vec2 uv,vec2 dx,vec2 dy,float k){float f=inr(uv,R)*k;if(f<=0.)return c;vec2 s=1./(R.zw-R.xy);return mix(c,textureGrad(t,(uv-R.xy)*s,dx*s*.8,dy*s*.8).rgb,f);}
/* light coming off moving water: two drifting cell layers, bright where the walls meet */
float cell(vec2 p,float t){vec2 i=floor(p),f=fract(p);float a=9.,b=9.;for(int y=-1;y<2;y++)for(int x=-1;x<2;x++){vec2 g=vec2(x,y);vec2 o=vec2(h21(i+g),h21(i+g+71.3));o=.5+.43*sin(t+6.283*o);float d=length(g+o-f);if(d<a){b=a;a=d;}else if(d<b)b=d;}return b-a;}
float caustic(vec2 p,float t){p+=.35*vec2(sin(p.y*.9+t*.4),cos(p.x*.8-t*.35));float a=1.-smoothstep(0.,.28,cell(p,t*.8)),b=1.-smoothstep(0.,.34,cell(p*1.7+3.1,t*1.1));return a*a*.7+b*b*.5;}
`;
const LIGHT = `
uniform vec3 uHaze; uniform float uHazeK;
vec3 haze(vec3 col,vec3 P){vec3 v=P-uC;float d=length(v);if(d>400.)return col;float n=fbm(P.xy*.16+vec2(uT*.03,-uT*.05))+.35*fbm(P.yz*.3+uT*.02);
 float f=1.-exp(-max(d-3.,0.)*uHazeK*(.35+1.2*n));return mix(col,uHaze,clamp(f,0.,.75));}
/* the shaft of daylight through the roof: march the ray through a leaning cylinder */
vec3 shaft(vec3 P){if(uDead<.5)return vec3(0);vec3 o=uC,v=P-uC;float L=length(v);v/=L;vec3 ax=normalize(vec3(.128,.10,1.));vec3 c0=vec3(.6,42.,-.45);
 vec3 oc=o-c0;vec3 dp=v-ax*dot(v,ax),op=oc-ax*dot(oc,ax);float R=2.9,a=dot(dp,dp),b=dot(dp,op),c=dot(op,op)-R*R,D=b*b-a*c;if(D<0.)return vec3(0);D=sqrt(D);
 float t0=max((-b-D)/a,0.),t1=min((-b+D)/a,L);if(t1<=t0)return vec3(0);float s=0.;float st=(t1-t0)/9.;float j=h21(gl_FragCoord.xy+fract(uT)*91.);
 for(int i=0;i<9;i++){vec3 q=o+v*(t0+st*(float(i)+j));if(q.z<-.45||q.z>11.)continue;vec3 w=q-c0;w-=ax*dot(w,ax);float r=length(w)/R;float beams=smoothstep(.35,.75,vn(w.xy*2.1+vec2(3.7,uT*.02)))*.8+.35;s+=(1.-smoothstep(.55,1.,r))*beams*(.55+.9*fbm(q.xy*.7+vec2(uT*.06,q.z*.6-uT*.03)));}
 return vec3(.62,.86,.92)*s*st*.030;}
`;
const VS_WORLD = `#version 300 es
in vec3 p; uniform mat4 uM; uniform float uS; uniform vec3 uOff; out vec3 vP; void main(){vP=p*uS+uOff;gl_Position=uM*vec4(vP,1.);}`;
const FS_WORLD = COMMON + LIGHT + `
in vec3 vP; uniform sampler2D uA,uB,uDA,uDB,uPA,uPB; uniform vec4 uRDA,uRDB,uRPA,uRPB; uniform vec3 uNA,uNB; uniform float uMix,uAway; uniform vec3 uTr; out vec4 o;
vec3 pano(sampler2D t,sampler2D D,vec4 RD,sampler2D Q,vec4 RQ,vec3 d){vec2 uv=puv(d),dx=dFdx(uv),dy=dFdy(uv);dx.x-=round(dx.x);dy.x-=round(dy.x);vec3 c=textureGrad(t,uv,dx*.8,dy*.8).rgb;c=lay(c,D,RD,uv,dx,dy,1.);return lay(c,Q,RQ,uv,dx,dy,uAway);}
void main(){vec3 c=pano(uA,uDA,uRDA,uPA,uRPA,vP-uNA);if(uMix>.001)c=mix(c,pano(uB,uDB,uRDB,uPB,uRPB,vP-uNB),uMix);
 float lum=dot(c,vec3(.3,.55,.15));
 if(uDead>.5&&vP.z>.2){float warm=smoothstep(.0,.10,c.r-c.b+.02);float k=caustic(vP.xy*.30+vP.z*vec2(.10,.16),uT)*warm*smoothstep(60.,8.,abs(vP.y-26.))*smoothstep(.62,.28,lum)*smoothstep(2.6,4.2,length(vP.xy-vec2(.6,42.)));c+=c*vec3(1.25,.95,.6)*(k*.62-.05*warm);}
 /* the train you can't see, lighting the ceiling from under the water. uTr = where its middle is, how bright, how far it has rolled */
 if(uDead>.5&&uTr.y>.001&&vP.z>.1){float g=exp(-pow(max(abs(vP.y-uTr.x)-20.,0.)/8.,2.))*uTr.y;float win=.55+.45*sin((vP.y-uTr.z)*2.1+vP.x*.25);float k=caustic(vP.xy*.34+vec2(0.,-uTr.z*.12),uT*1.6);c+=(c*vec3(1.5,1.02,.55)+vec3(.020,.012,.005))*g*win*(.55+1.3*k)*smoothstep(12.,2.,abs(vP.x+1.5))*smoothstep(.62,.25,lum)*smoothstep(2.4,4.4,length(vP.xy-vec2(.6,42.)));}
 if(uDead<.5&&uRide<.5&&vP.z>.3){c+=c*vec3(.8,.95,1.)*(caustic(vP.xy*.5+vP.z*.2,uT*.8)*.22-.03)*smoothstep(.9,.3,lum);}
 c=haze(c,vP)+shaft(vP);o=vec4(c,1.);}`;
const FS_WATER = COMMON + LIGHT + `
in vec3 vP; uniform mat4 uM; uniform sampler2D uPA,uPB,uTR; uniform vec4 uRPA,uRPB; uniform float uAway,uTRon; uniform sampler2D uA,uB,uMA,uMB,uKA,uKB,uSim; uniform vec3 uNA,uNB; uniform float uMix,uW,uSimOn,uUnder; uniform vec4 uBox; uniform vec4 uFish[6]; uniform vec4 uFishB[6]; out vec4 o;
vec2 grad(vec2 p,float d){ /* slow swell + small ripples, calmer far away */
 vec2 g=vec2(0);float e=.05;vec2 q=p*.9;
 for(int i=0;i<3;i++){float s=pow(2.1,float(i));vec2 r=q*s+vec2(uT*.11*s*.6,-uT*.09)+float(i)*13.;float a=vn(r),b=vn(r+vec2(e,0)),c=vn(r+vec2(0,e));g+=vec2(b-a,c-a)/e*.5/s*(i==0?.5:.75);}
 return g/(1.+d*.06);}
/* koi. drawn from above as a bent leaf with a tail. xy pos, z heading, w phase */
vec4 koi(vec2 p,vec4 f,vec4 k){vec2 d=p-f.xy;float c=cos(f.z),s=sin(f.z);vec2 q=vec2(d.x*c+d.y*s,-d.x*s+d.y*c)/k.w;float u=q.x;if(abs(u)>.75||abs(q.y)>.4)return vec4(0);
 q.y+=.055*sin(f.w-u*5.)*(1.-smoothstep(-.6,.45,u))+.012*sin(f.w);float x=(u-.06)/.42,k0=max(0.,1.-x*x);float w=.118*(x>0.?sqrt(k0):pow(k0,1.15));float body=smoothstep(.012,-.012,abs(q.y)-w)*step(abs(x),.995);
 float tl=smoothstep(-.28,-.62,u);float tail=smoothstep(.02,-.015,abs(q.y)-tl*.15+.03*smoothstep(-.5,-.62,u)*(1.-smoothstep(.0,.05,abs(q.y))))*step(u,-.28)*step(-.62,u);
 float fin=smoothstep(.012,-.01,abs(abs(q.y)-w-.03-.02*sin(f.w))-.03)*smoothstep(.04,.10,u)*smoothstep(.24,.15,u);
 float spot=smoothstep(.45,.56,vn(q*7.+k.x*31.));vec3 a=vec3(1.,.93,.82),b=mix(vec3(1.,.33,.05),vec3(1.,.66,.12),k.y);vec3 col=mix(a,b,k.z>.5?1.:spot);col*=.72+.28*smoothstep(w,0.,abs(q.y));
 return vec4(col,max(body,.55*max(tail,fin)));}
vec3 withGap(sampler2D t,sampler2D Q,vec4 RQ,vec3 d){vec2 uv=puv(d),dx=dFdx(uv),dy=dFdy(uv);dx.x-=round(dx.x);dy.x-=round(dy.x);return lay(textureGrad(t,uv,dx*.8,dy*.8).rgb,Q,RQ,uv,dx,dy,uAway);}
/* the night outside the far end: same gradient and moon as the render */
vec3 night(vec3 P,vec3 d){vec3 c=mix(vec3(.223,.318,.482),vec3(.067,.129,.29),smoothstep(0.,.15,d.z));c=mix(c,vec3(.03,.06,.18),smoothstep(.15,.6,d.z));vec3 v=vec3(-3.5,204.,8.6)-P;float b=dot(v,d);return mix(c,vec3(.86,.83,.77),b>0.?smoothstep(13.2,11.8,sqrt(max(0.,dot(v,v)-b*b))):0.);}
void main(){vec3 V=vP-uC;float dist=length(V);V/=dist;vec3 mA=vP-uNA,mB=vP-uNB;
 vec2 msk=vec2(eq(uKA,mA).r,uMix>.001?eq(uKB,mB).r:0.);float m=mix(msk.x,msk.y,uMix);if(m<.004)discard;
 vec2 g=grad(vP.xy+(uRide>.5?vec2(0.,uT*7.):vec2(0.)),dist);if(uSimOn>.5){vec2 uv=(vP.xy-uBox.xy)/uBox.zw;if(all(greaterThan(uv,vec2(.004)))&&all(lessThan(uv,vec2(.996)))){vec2 px=1./vec2(textureSize(uSim,0));float l=texture(uSim,uv-vec2(px.x,0)).r,r=texture(uSim,uv+vec2(px.x,0)).r,d=texture(uSim,uv-vec2(0,px.y)).r,u=texture(uSim,uv+vec2(0,px.y)).r;g+=vec2(r-l,u-d)*2.6;}}
 float sea=uRide>.5?1.:uDead>.5?0.:smoothstep(60.,75.,vP.y);g*=1.+sea*min(dist*.01,2.);
 vec3 N=normalize(vec3(-g*.16,1.));float cosT=max(dot(-V,N),0.);
 /* reflection */
 vec3 Rv=reflect(V,N);Rv.z=abs(Rv.z)+.002;vec3 refl=vec3(0),open=vec3(0);float tra=0.;
 if(sea>.001){vec3 M0=reflect(V,vec3(0,0,1));float rough=.05+.10*smoothstep(0.,60.,dist);vec2 sg=g/(1.+dist*.02);float gl=vn(vec2(vP.x*.5,vP.y*1.6+uT*.4))*.6+vn(vec2(vP.x*1.7,vP.y*4.-uT*.7))*.4;
  for(int i=0;i<7;i++){float k=(float(i)-3.)/3.;vec3 r2=normalize(vec3(M0.x+sg.x*.10+k*.012,M0.y,max(.012,M0.z+sg.y*.12+(k+.9)*rough*(.4+gl))));open+=uRide>.5?eq(uMA,r2).rgb:night(vec3(uC.xy,0.),r2);}open*=.15*(.72+.6*gl);if(uTRon>.5&&uDead<.5){vec4 q=uM*vec4(vP+vec3(sg.x*.5,sg.y*1.2,(gl-.5)*.9),1.);vec4 tr=texture(uTR,q.xy/q.w*.5+.5);open=open*(1.-tr.a)+tr.rgb*.8;tra=tr.a*.5;}}
 if(sea<.999){vec3 cA=vec3(uNA.xy,2.*uW-uNA.z),cB=vec3(uNB.xy,2.*uW-uNB.z);float reach=3.5;vec3 bend=(Rv-reflect(V,vec3(0,0,1)))*reach;if(uDead>.5&&uAway>0.){refl=withGap(uMA,uPA,uRPA,vP+bend-cA);if(uMix>.001)refl=mix(refl,withGap(uMB,uPB,uRPB,vP+bend-cB),uMix);}else{refl=eq(uMA,vP+bend-cA).rgb;if(uMix>.001)refl=mix(refl,eq(uMB,vP+bend-cB).rgb,uMix);}refl*=uDead>.5?1.18:.95;
  if(uDead>.5)refl+=vec3(.004,.026,.030)*smoothstep(.10,.0,dot(refl,vec3(.33)));
  if(uTRon>.1&&uDead>.5){vec4 q=uM*vec4(vP+bend*vec3(1.,1.,-1.)*uTRon,1.);vec4 tr=texture(uTR,q.xy/q.w*.5+.5);refl=refl*(1.-tr.a)+tr.rgb*1.18;tra=tr.a;}}
 refl=mix(refl,open,sea);
 /* what's under it */
 vec3 Tv=normalize(V+vec3(g*.07,0.));vec3 uD=mix(mA,mA+Tv*2.,.5)+vec3(g*.10,0.),under;if(uDead<.5&&uAway>0.){under=withGap(uA,uPA,uRPA,uD);if(uMix>.001)under=mix(under,withGap(uB,uPB,uRPB,mB+vec3(g*.10,0.)),uMix);}else{under=eq(uA,uD).rgb;if(uMix>.001)under=mix(under,eq(uB,mB+vec3(g*.10,0.)).rgb,uMix);}
 float path=2.75/max(-Tv.z,.12);vec3 tr=exp(-path*(uDead>.5?vec3(.62,.20,.22):vec3(.50,.22,.16)));vec3 deep=uDead>.5?vec3(.004,.040,.044):vec3(.010,.045,.070);
 if(uDead>.5){vec2 fp=vP.xy+Tv.xy/max(-Tv.z,.12)*2.6;under*=.75+1.5*caustic(fp*.8,uT);}
 vec3 col=mix(deep,under,tr);
 if(uDead>.5&&uRide<.5){float dz=.42;vec2 fp=vP.xy+Tv.xy/max(-Tv.z,.18)*dz+g*.05;for(int i=0;i<6;i++){vec4 sh=koi(fp+vec2(.12,-.1),uFish[i],uFishB[i]);col*=1.-.35*sh.a;vec4 k=koi(fp,uFish[i],uFishB[i]);col=mix(col,k.rgb*vec3(.62,.70,.62)*.85,k.a*.9);}}
 float R0=uDead>.5?.34:.16;R0=mix(R0,.10,sea)+.22*tra;float F=R0+(1.-R0)*pow(1.-cosT,uDead>.5?2.2:3.2);
 col=mix(col,refl,clamp(F,0.,1.));
 col+=pow(max(0.,1.-abs(length(g)-.9)),6.)*.02;
 col=haze(col,vP)+shaft(vP);o=vec4(col,m);}`;
/* the train in motion. p is where a point sits when it's parked; the photo of it from (you - how far it rolled) is the right one */
const VS_TRAIN = `#version 300 es
in vec3 p;uniform mat4 uM;uniform float uS,uDy,uMir,uW;out vec3 vP,vW;void main(){vP=p*uS;vW=vP+vec3(0.,uDy,0.);vec3 q=vW;if(uMir>.5)q.z=2.*uW-q.z;gl_Position=uM*vec4(q,1.);}`;
const FS_TRAIN = COMMON + `
in vec3 vP,vW;uniform sampler2D uC0,uC1,uA,uB,uDA;uniform vec3 uK0,uK1,uNA,uNB;uniform vec4 uR0,uR1,uRDA;uniform float uKm,uMix,uOwn,uBlur,uW,uMir,uHull;out vec4 o;
vec4 cap(sampler2D t,vec3 K,vec4 R,vec3 P){vec2 uv=puv(P-K),dx=dFdx(uv),dy=dFdy(uv),s=1./(R.zw-R.xy);dx.x-=round(dx.x);dy.x-=round(dy.x);vec2 q=(uv-R.xy)*s;if(any(lessThan(q,vec2(0.)))||any(greaterThan(q,vec2(1.))))return vec4(0.);vec4 c=textureGrad(t,q,dx*s*.8,dy*s*.8);return vec4(c.rgb*c.a,c.a);}
void main(){if(uMir<.5&&vW.z<uW-.02)discard;vec4 c=vec4(0.);
 if(uOwn<.999){float j=h21(gl_FragCoord.xy+fract(uT*7.)*53.);for(int i=0;i<6;i++){vec3 P=vP+vec3(0.,((float(i)+j)/6.-.5)*uBlur,0.);vec4 a=vec4(0.);if(uKm<.999)a=cap(uC0,uK0,uR0,P)*(1.-uKm);if(uKm>.001)a+=cap(uC1,uK1,uR1,P)*uKm;c+=a/6.;}}
 if(uOwn>.001){vec3 d=vP-uNA;vec2 uv=puv(d),dx=dFdx(uv),dy=dFdy(uv);dx.x-=round(dx.x);dy.x-=round(dy.x);vec3 e=lay(textureGrad(uA,uv,dx*.8,dy*.8).rgb,uDA,uRDA,uv,dx,dy,1.);if(uMix>.001)e=mix(e,eq(uB,vP-uNB).rgb,uMix);c=mix(c,vec4(e,1.),uOwn);}
 /* from below: a dark hull, edged by the light spilling out of the windows, trucks and boxes going by */
 if(uHull>.5){float l0=dot(c.rgb,vec3(.3,.6,.1)),win=smoothstep(.42,.70,l0)*smoothstep(.55,.75,vP.z)*smoothstep(1.75,1.55,vP.z);c.rgb=mix(c.rgb*vec3(.50,.47,.50),c.rgb*vec3(1.5,1.16,.74)+vec3(.10,.05,.0)*c.a,win);float und=smoothstep(-.44,-.52,vP.z),x=abs(vP.x+2.62),y=vP.y-15.77,car=mod(y,23.3);float ribs=.5+.5*smoothstep(.3,.7,fract(y*.72)),truck=smoothstep(1.9,1.6,abs(car-4.1))+smoothstep(1.9,1.6,abs(car-18.8));vec3 h=vec3(.010,.034,.040)*ribs+vec3(.035,.040,.036)*truck*step(x,1.15)+vec3(1.,.62,.26)*(.55*exp(-pow((x-1.46)/.05,2.))+.09*smoothstep(.7,1.5,x));c=mix(c,vec4(h,1.),und*step(.5,uMir));}
 /* out past the end of the platform it's lit by the moon, and by itself */
 float out_=smoothstep(66.,84.,vW.y),L=dot(c.rgb,vec3(.3,.6,.1)),self=smoothstep(.50,.80,L)*smoothstep(.0,.12,c.r-c.b);c.rgb=mix(c.rgb,mix(vec3(L)*vec3(.20,.29,.50),c.rgb*1.05,self),out_*.92);
 if(c.a<.01)discard;o=c;}`;
const VS_FULL = `#version 300 es
out vec2 uv;void main(){vec2 p=vec2((gl_VertexID<<1)&2,gl_VertexID&2);uv=p;gl_Position=vec4(p*2.-1.,0.,1.);}`;
const FS_SIM = `#version 300 es
precision highp float;in vec2 uv;uniform sampler2D uP;uniform vec4 uD[10];uniform vec2 uAsp;uniform vec2 uShift;out vec4 o;
void main(){vec2 t=uv+uShift;vec2 px=1./vec2(textureSize(uP,0));vec2 c=texture(uP,t).rg;float n=texture(uP,t+vec2(px.x,0)).r+texture(uP,t-vec2(px.x,0)).r+texture(uP,t+vec2(0,px.y)).r+texture(uP,t-vec2(0,px.y)).r;
 float v=(n*.5-c.g);v=mix(v,n*.25,.012)*.9925;for(int i=0;i<10;i++){vec2 d=(uv-uD[i].xy)*uAsp;v+=uD[i].w*exp(-dot(d,d)/(uD[i].z*uD[i].z));}
 vec2 e=smoothstep(vec2(0.),vec2(.02),t)*smoothstep(vec2(1.),vec2(.98),t);v*=mix(.9,1.,e.x*e.y);if(any(lessThan(t,vec2(0)))||any(greaterThan(t,vec2(1)))){v=0.;c=vec2(0);}o=vec4(clamp(v,-1.5,1.5),c.r,0,1);}`;
const FS_BLUR = `#version 300 es
precision highp float;in vec2 uv;uniform sampler2D uP;uniform vec2 uDir;uniform float uTh;out vec4 o;
void main(){vec3 s=vec3(0);float w=0.;for(int i=-6;i<=6;i++){float g=exp(-float(i*i)/14.);vec3 c=texture(uP,uv+uDir*float(i)).rgb;if(uTh>0.){float l=max(c.r,max(c.g,c.b));c*=smoothstep(uTh,1.05,l);}s+=c*g;w+=g;}o=vec4(s/w,1);}`;
const FS_POST = `#version 300 es
precision highp float;in vec2 uv;uniform sampler2D uP,uG;uniform vec2 uRes;uniform float uT,uFade,uWet,uDead,uWhite;out vec4 o;
float h(vec2 p){p=fract(p*vec2(123.34,456.21));p+=dot(p,p+45.32);return fract(p.x*p.y);}
void main(){vec2 q=uv;vec2 c=uv-.5;if(uWet>.001){q+=uWet*.035*vec2(sin(uv.y*17.+uT*5.)+sin(uv.y*41.-uT*7.)*.4,cos(uv.x*15.+uT*4.));q=mix(q,.5+(q-.5)*(1.-.18*length(c)),uWet);}
 float ca=.0011+uWet*.01;vec3 s;s.r=texture(uP,q+c*ca).r;s.g=texture(uP,q).g;s.b=texture(uP,q-c*ca).b;
 vec2 px=1./uRes;vec3 bl=(texture(uP,q+vec2(px.x,0)).rgb+texture(uP,q-vec2(px.x,0)).rgb+texture(uP,q+vec2(0,px.y)).rgb+texture(uP,q-vec2(0,px.y)).rgb)*.25;s+=(s-bl)*.45*(1.-uWet);
 vec3 g=texture(uG,q).rgb;s=1.-(1.-clamp(s,0.,1.))*(1.-g*mix(.42,.30,uDead));s=mix(s,s*vec3(.45,.95,1.)+vec3(0.,.05,.06),uWet*.8);
 s*=1.-dot(c,c)*.50;float gr=h(uv*uRes+fract(uT*7.3)*311.)-.5;s+=gr*.030*(1.-.5*s);s=mix(s,vec3(.80,.97,.98),uWhite);o=vec4(s*uFade,1.);}`;
/* flat things with live pictures on them (clock, arrivals board, map, newspaper) */
const VS_QUAD = `#version 300 es
in vec3 p;in vec2 t;uniform mat4 uM;out vec2 v;out vec3 vP;void main(){v=t;vP=p;gl_Position=uM*vec4(p,1.);gl_Position.z-=.0006*gl_Position.w;}`;
const FS_QUAD = COMMON + LIGHT + `
in vec2 v;in vec3 vP;uniform sampler2D uTex,uA;uniform vec3 uNA;uniform float uMode,uGain,uAlpha;out vec4 o;
void main(){vec4 t=texture(uTex,v);if(uMode>.5){vec3 c=t.rgb*uGain;o=vec4(haze(c,vP)*uAlpha,0.);return;}
 vec3 l=eq(uA,vP-uNA).rgb;vec3 c=t.rgb*mix(l*1.12,vec3(dot(l,vec3(.33))),.25)*uGain;o=vec4(haze(c,vP),t.a*uAlpha);}`;
/* the animals: flat pictures standing where they stood when the picture was taken. two frames, blended */
const VS_SPRITE = `#version 300 es
uniform mat4 uM;uniform vec3 uQ[4];uniform float uMir,uW;out vec2 v;out vec3 vP;void main(){int i=gl_VertexID<3?gl_VertexID:(gl_VertexID==3?0:gl_VertexID-2);vec3 p=uQ[i];v=vec2(i==1||i==2?1.:0.,i>1?1.:0.);vP=p;if(uMir>.5)p.z=2.*uW-p.z;gl_Position=uM*vec4(p,1.);}`;
const FS_SPRITE = COMMON + LIGHT + `
in vec2 v;in vec3 vP;uniform sampler2D uTex;uniform vec4 uF0,uF1;uniform float uK,uAlpha;uniform vec3 uTint;out vec4 o;
vec4 fr(vec4 F){vec4 c=texture(uTex,F.xy+clamp(v,.004,.996)*F.zw);return vec4(c.rgb*c.a,c.a);}
void main(){vec4 c=uK<.999?mix(fr(uF0),fr(uF1),uK):fr(uF1);if(c.a<.004)discard;c.rgb=haze(c.rgb/c.a*uTint,vP)*c.a;o=c*uAlpha;}`;
/* petals and dust */
const VS_PETAL = `#version 300 es
in vec2 q;in vec4 a;in vec4 b;uniform mat4 uM;uniform vec3 uRight,uUp;uniform float uT,uKind,uPx,uGust;uniform vec3 uC;out vec2 v;out float vA;out float vL;
void main(){v=q;vec3 p;float s;vL=b.w;
 if(uKind<.5){float life=fract(a.w+uT*b.x);float z=8.2-life*8.6;p=vec3(a.x+.9*sin(uT*.5+a.w*40.)+.4*sin(uT*1.3+a.w*90.),a.y+.8*cos(uT*.43+a.w*70.)+life*b.y*3.+uGust*(.5+fract(a.w*7.)*1.4)*(.4+.6*smoothstep(0.,3.,z)),z);s=.024;float r=uT*b.z+a.w*50.;vec3 e1=vec3(cos(r),sin(r)*cos(r*.7),sin(r)*sin(r*.7)),e2=vec3(-sin(r*.7)*.4,cos(r*.7),sin(r*1.1));p+=normalize(e1)*q.x*s+normalize(e2)*q.y*s*1.35;vA=smoothstep(0.,.05,life)*smoothstep(1.,.98,life);}
 else if(uKind<1.5){float r=a.w*6.28+.2*sin(uT*.2+a.w*9.);vec2 k=vec2(cos(r)*q.x-sin(r)*q.y*1.35,sin(r)*q.x+cos(r)*q.y*1.35)*.027;p=vec3(a.xy+k,-.445+.004*sin(uT*1.1+a.x*3.));vA=1.;}
 else{p=a.xyz+vec3(sin(uT*.11+a.w*50.),cos(uT*.09+a.w*31.),.5*sin(uT*.13+a.w*77.))*.7;float d=distance(p,uC);s=.0016+.0022*b.x+max(0.,.9-d)*.004;p+=uRight*q.x*s+uUp*q.y*s;vA=(.35+.65*sin(uT*b.y+a.w*60.))*smoothstep(.15,.6,d)*smoothstep(14.,5.,d);}
 gl_Position=uM*vec4(p,1.);if(uKind<1.5)vA*=clamp(s*uPx/gl_Position.w*.8,0.,1.);}`;
const FS_PETAL = `#version 300 es
precision highp float;in vec2 v;in float vA,vL;uniform float uKind;uniform vec3 uCol;out vec4 o;
void main(){if(uKind>1.5){float d=length(v);o=vec4(uCol*exp(-d*d*3.5)*vA,0.);return;}float y=v.y;float w=.62*sqrt(max(0.,1.-y*y))*(1.-.25*y);float n=.14*smoothstep(.72,1.,y);float e=abs(v.x)-w+n*(1.-smoothstep(0.,.16,abs(v.x)));float a=smoothstep(.05,-.05,e)*step(abs(y),1.);vec3 c=mix(vec3(.93,.62,.72),vec3(1.,.90,.93),smoothstep(-1.,.6,y))*mix(.55,1.05,vL);o=vec4(c,a*vA);}`;

S.boot = function (canvas) {
  const gl = canvas.getContext("webgl2", { antialias: false, alpha: false, powerPreference: "high-performance", preserveDrawingBuffer: !!S.debug });
  if (!gl) return null;
  const aniso = gl.getExtension("EXT_texture_filter_anisotropic"), fl = gl.getExtension("EXT_color_buffer_float"), hf = gl.getExtension("EXT_color_buffer_half_float");
  gl.getExtension("OES_texture_float_linear");
  function prog(vs, fs, name) {
    const p = gl.createProgram();
    for (const [t, s] of [[gl.VERTEX_SHADER, vs], [gl.FRAGMENT_SHADER, fs]]) { const h = gl.createShader(t); gl.shaderSource(h, s.replace(/^(#version 300 es\n)/, "$1" + SS).replace(/smoothstep\(/g, "ss(")); gl.compileShader(h); if (!gl.getShaderParameter(h, gl.COMPILE_STATUS)) throw new Error(name + ": " + gl.getShaderInfoLog(h)); gl.attachShader(p, h); }
    ["p", "t"].forEach((a, i) => gl.bindAttribLocation(p, i, a)); ["q", "a", "b"].forEach((a, i) => gl.bindAttribLocation(p, i + 2, a));
    gl.linkProgram(p); if (!gl.getProgramParameter(p, gl.LINK_STATUS)) throw new Error(name + ": " + gl.getProgramInfoLog(p));
    const u = {}; for (let i = 0, n = gl.getProgramParameter(p, gl.ACTIVE_UNIFORMS); i < n; i++) { const a = gl.getActiveUniform(p, i), k = a.name.replace("[0]", ""); u[k] = gl.getUniformLocation(p, a.name); }
    return { p, u };
  }
  const P = { world: prog(VS_WORLD, FS_WORLD, "world"), water: prog(VS_WORLD, FS_WATER, "water"), sim: prog(VS_FULL, FS_SIM, "sim"), blur: prog(VS_FULL, FS_BLUR, "blur"), post: prog(VS_FULL, FS_POST, "post"), train: prog(VS_TRAIN, FS_TRAIN, "train"), quad: prog(VS_QUAD, FS_QUAD, "quad"), petal: prog(VS_PETAL, FS_PETAL, "petal"), sprite: prog(VS_SPRITE, FS_SPRITE, "sprite") };
  const maxTex = gl.getParameter(gl.MAX_TEXTURE_SIZE);
  const vao0 = gl.createVertexArray();
  const black = tex1(0, 0, 0), grey = tex1(20, 30, 34);
  function tex1(r, g, b) { const t = gl.createTexture(); gl.bindTexture(gl.TEXTURE_2D, t); gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, 1, 1, 0, gl.RGBA, gl.UNSIGNED_BYTE, new Uint8Array([r, g, b, 255])); return t; }
  function setTex(t, src, o = {}) {
    gl.bindTexture(gl.TEXTURE_2D, t); gl.pixelStorei(gl.UNPACK_FLIP_Y_WEBGL, !!o.flip); gl.texImage2D(gl.TEXTURE_2D, 0, o.gray ? gl.R8 : gl.RGBA8, o.gray ? gl.RED : gl.RGBA, gl.UNSIGNED_BYTE, src); gl.pixelStorei(gl.UNPACK_FLIP_Y_WEBGL, false);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, o.repeat ? gl.REPEAT : gl.CLAMP_TO_EDGE); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE);
    gl.generateMipmap(gl.TEXTURE_2D); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR_MIPMAP_LINEAR); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, gl.LINEAR);
    if (aniso) gl.texParameterf(gl.TEXTURE_2D, aniso.TEXTURE_MAX_ANISOTROPY_EXT, 4); return t;
  }
  // ---- meshes
  const geos = {};
  async function loadGeo(w) {
    if (geos[w]) return geos[w];
    const b = await (await fetch(S.base + "geo/" + w + ".geo" + S.v)).arrayBuffer(); const [nv, nf] = new Uint32Array(b, 0, 2); const v = new Int16Array(b, 8, nv * 3); const off = 8 + nv * 6 + (nv % 2 ? 2 : 0); const ix = new Uint32Array(b, off, nf * 3);
    const vao = gl.createVertexArray(); gl.bindVertexArray(vao); gl.bindBuffer(gl.ARRAY_BUFFER, gl.createBuffer()); gl.bufferData(gl.ARRAY_BUFFER, v, gl.STATIC_DRAW); gl.enableVertexAttribArray(0); gl.vertexAttribPointer(0, 3, gl.SHORT, false, 0, 0);
    gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER, gl.createBuffer()); gl.bufferData(gl.ELEMENT_ARRAY_BUFFER, ix, gl.STATIC_DRAW); gl.bindVertexArray(null); return (geos[w] = { vao, n: nf * 3 });
  }
  function mesh(arr, attrs) { const vao = gl.createVertexArray(); gl.bindVertexArray(vao); const buf = gl.createBuffer(); gl.bindBuffer(gl.ARRAY_BUFFER, buf); gl.bufferData(gl.ARRAY_BUFFER, new Float32Array(arr), gl.STATIC_DRAW); const st = attrs.reduce((a, x) => a + x[1], 0) * 4; let o = 0; for (const [l, n] of attrs) { gl.enableVertexAttribArray(l); gl.vertexAttribPointer(l, n, gl.FLOAT, false, st, o); o += n * 4; } gl.bindVertexArray(null); return { vao, buf, n: arr.length / (st / 4) }; }
  const grid = (x0, x1, y0, y1, z) => mesh([x0, y0, z, x1, y0, z, x1, y1, z, x0, y0, z, x1, y1, z, x0, y1, z], [[0, 3]]);
  const big = 900, sky = mesh([[-1, -1, -1], [1, -1, -1], [1, 1, -1], [-1, 1, -1], [-1, -1, 1], [1, -1, 1], [1, 1, 1], [-1, 1, 1]].length ? [0, 1, 2, 0, 2, 3, 4, 6, 5, 4, 7, 6, 0, 5, 1, 0, 4, 5, 1, 6, 2, 1, 5, 6, 2, 7, 3, 2, 6, 7, 3, 4, 0, 3, 7, 4].flatMap((i) => [(((i & 3) === 1 || (i & 3) === 2) ? 1 : -1) * big, ((i & 2) ? 1 : -1) * big, (i & 4 ? 1 : -1) * big]) : [], [[0, 3]]);
  const pool = grid(-4.32, 4.32, -6, 74, S.W), sea = grid(-850, 850, 72, 850, S.W), rideSea = grid(-850, 850, -850, 850, -1.15);
  const texMesh = { pool, sea, rideSea };
  // ---- targets
  let W = 0, H = 0, main, blA, blB, mirT;
  function rt(w, h, o = {}) { const t = gl.createTexture(); gl.bindTexture(gl.TEXTURE_2D, t); if (o.f) gl.texImage2D(gl.TEXTURE_2D, 0, gl.RG16F, w, h, 0, gl.RG, gl.HALF_FLOAT, null); else gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA8, w, h, 0, gl.RGBA, gl.UNSIGNED_BYTE, null); for (const [k, v] of [[gl.TEXTURE_MIN_FILTER, gl.LINEAR], [gl.TEXTURE_MAG_FILTER, gl.LINEAR], [gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE], [gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE]]) gl.texParameteri(gl.TEXTURE_2D, k, v); const f = gl.createFramebuffer(); gl.bindFramebuffer(gl.FRAMEBUFFER, f); gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0, gl.TEXTURE_2D, t, 0); let d = null; if (o.depth) { d = gl.createRenderbuffer(); gl.bindRenderbuffer(gl.RENDERBUFFER, d); gl.renderbufferStorage(gl.RENDERBUFFER, gl.DEPTH_COMPONENT24, w, h); gl.framebufferRenderbuffer(gl.FRAMEBUFFER, gl.DEPTH_ATTACHMENT, gl.RENDERBUFFER, d); } const ok = gl.checkFramebufferStatus(gl.FRAMEBUFFER) === gl.FRAMEBUFFER_COMPLETE; gl.bindFramebuffer(gl.FRAMEBUFFER, null); return { t, f, d, w, h, ok }; }
  const kill = (r) => { if (!r) return; gl.deleteTexture(r.t); gl.deleteFramebuffer(r.f); if (r.d) gl.deleteRenderbuffer(r.d); };
  function size(w, h) { if (w === W && h === H) return; W = w; H = h; canvas.width = w; canvas.height = h; [main, blA, blB, mirT].forEach(kill); main = rt(w, h, { depth: true }); mirT = rt(Math.max(2, w * .6 | 0), Math.max(2, h * .6 | 0), { depth: true }); blA = rt(Math.max(2, w >> 2), Math.max(2, h >> 2)); blB = rt(Math.max(2, w >> 2), Math.max(2, h >> 2)); }
  // ---- wave sim, a window that follows you down the pool
  const SW = 192, SH = 512, box = [-4.3, 0, 8.6, 23]; let simA = null, simB = null, simOK = !!(fl || hf); const drops = [];
  if (simOK) { simA = rt(SW, SH, { f: 1 }); simB = rt(SW, SH, { f: 1 }); simOK = simA.ok && simB.ok; if (simOK) for (const s of [simA, simB]) { gl.bindFramebuffer(gl.FRAMEBUFFER, s.f); gl.clearColor(0, 0, 0, 1); gl.clear(gl.COLOR_BUFFER_BIT); } }
  let shiftY = 0;
  function simCentre(y) { const n = Math.max(-6, Math.min(74 - box[3], y - box[3] * .4)); shiftY += (n - box[1]) / box[3]; box[1] = n; }
  function drop(x, y, r = .12, a = .25) { if (drops.length < 40) drops.push([x, y, r, a]); }
  let simAcc = 0;
  function stepSim(dt) {
    if (!simOK) { drops.length = 0; return; } simAcc = Math.min(simAcc + dt, .05); gl.useProgram(P.sim.p); gl.bindVertexArray(vao0); gl.disable(gl.DEPTH_TEST); gl.disable(gl.BLEND); gl.viewport(0, 0, SW, SH);
    while (simAcc > 0) { simAcc -= 1 / 75; const d = new Float32Array(40); drops.splice(0, 10).forEach((k, i) => d.set([(k[0] - box[0]) / box[2], (k[1] - box[1]) / box[3], k[2], k[3]], i * 4)); for (let i = 0; i < 10; i++) if (!d[i * 4 + 2]) d[i * 4 + 2] = 1; gl.uniform4fv(P.sim.u.uD, d); gl.uniform2f(P.sim.u.uAsp, box[2], box[3]); gl.uniform2f(P.sim.u.uShift, 0, shiftY); shiftY = 0; bind(0, simA.t, P.sim.u.uP); gl.bindFramebuffer(gl.FRAMEBUFFER, simB.f); gl.drawArrays(gl.TRIANGLES, 0, 3); [simA, simB] = [simB, simA]; }
  }
  function bind(i, t, u) { gl.activeTexture(gl.TEXTURE0 + i); gl.bindTexture(gl.TEXTURE_2D, t); gl.uniform1i(u, i); }
  // ---- instanced petals + dust
  const Q = [-1, -1, 1, -1, 1, 1, -1, -1, 1, 1, -1, 1];
  function inst(data) { const vao = gl.createVertexArray(); gl.bindVertexArray(vao); gl.bindBuffer(gl.ARRAY_BUFFER, gl.createBuffer()); gl.bufferData(gl.ARRAY_BUFFER, new Float32Array(Q), gl.STATIC_DRAW); gl.enableVertexAttribArray(2); gl.vertexAttribPointer(2, 2, gl.FLOAT, false, 0, 0); const buf = gl.createBuffer(); gl.bindBuffer(gl.ARRAY_BUFFER, buf); gl.bufferData(gl.ARRAY_BUFFER, data, gl.DYNAMIC_DRAW); for (const l of [3, 4]) { gl.enableVertexAttribArray(l); gl.vertexAttribPointer(l, 4, gl.FLOAT, false, 32, (l - 3) * 16); gl.vertexAttribDivisor(l, 1); } gl.bindVertexArray(null); return { vao, buf, n: data.length / 8, data }; }
  const R = Math.random, rnd = (a, b) => a + (b - a) * R(), gauss = () => (R() + R() + R() - 1.5) * 1.3;
  const fall = inst(new Float32Array(Array.from({ length: 130 }, () => [.6 + gauss() * 2.1, 41.6 + gauss() * 2.3, 0, R(), rnd(.035, .06), rnd(-.4, .4), rnd(.8, 2.4), R()]).flat()));
  const floaters = inst(new Float32Array(Array.from({ length: 1100 }, () => { const far = R() < .4; return [Math.max(-4.1, Math.min(4.1, .6 + gauss() * (far ? 4.2 : 2.7))), 39.5 + gauss() * (far ? 16 : 5.6), 0, R(), 0, 0, 0, rnd(.35, 1)]; }).flat()));
  const dust = inst(new Float32Array(Array.from({ length: 700 }, () => [0, 0, 0, R(), R(), rnd(.2, .9), 0, 0]).flat()));
  function dustAround(c) { for (let i = 0; i < dust.n; i++) { dust.data[i * 8] = c[0] + rnd(-7, 7); dust.data[i * 8 + 1] = c[1] + rnd(-9, 9); dust.data[i * 8 + 2] = rnd(-.2, 4.5) + Math.max(0, c[2] - 2); } gl.bindBuffer(gl.ARRAY_BUFFER, dust.buf); gl.bufferData(gl.ARRAY_BUFFER, dust.data, gl.DYNAMIC_DRAW); }
  function pushPetals(x, y, dx, dy) { let hit = false; const d = floaters.data; for (let i = 0; i < floaters.n; i++) { const ex = d[i * 8] - x, ey = d[i * 8 + 1] - y, r = ex * ex + ey * ey; if (r < .5) { const k = Math.exp(-r * 7) * .6; d[i * 8] = Math.max(-4.15, Math.min(4.15, d[i * 8] + dx * k + ex * k * .05)); d[i * 8 + 1] += dy * k + ey * k * .05; hit = true; } } if (hit) { gl.bindBuffer(gl.ARRAY_BUFFER, floaters.buf); gl.bufferData(gl.ARRAY_BUFFER, d, gl.DYNAMIC_DRAW); } }
  // ---- fish
  const fish = Array.from({ length: 6 }, (_, i) => ({ x: rnd(-3, 3.4), y: 30 + i * 3, a: R() * 6, v: rnd(.35, .6), ph: R() * 9, tx: 2, ty: 36, s: rnd(.75, 1.15), c: [R(), R(), R() < .35 ? 1 : 0] }));
  function stepFish(dt, cy) { for (const f of fish) { if (Math.hypot(f.tx - f.x, f.ty - f.y) < .8 || R() < dt * .06) { f.tx = rnd(-3.6, 3.8); f.ty = Math.max(-4, Math.min(72, cy + rnd(-3, 11))); if (R() < .3) f.v = 1.3; } if (Math.hypot(f.x - .6, (f.y - 42) * .8) < 3) { f.tx = f.x > .6 ? 3.7 : -3.6; } let da = Math.atan2(f.ty - f.y, f.tx - f.x) - f.a; da = Math.atan2(Math.sin(da), Math.cos(da)); f.a += Math.max(-1.3, Math.min(1.3, da * 1.4)) * dt; f.v += (.42 - f.v) * dt * .8; f.x += Math.cos(f.a) * f.v * dt; f.y += Math.sin(f.a) * f.v * dt; f.ph += dt * (4 + f.v * 7); f.x = Math.max(-3.9, Math.min(4, f.x)); if (Math.abs(f.y - cy) > 26) f.y = cy + rnd(4, 14); if (R() < dt * (.5 + f.v)) drop(f.x, f.y, .10, .035 + .05 * (f.v > .9)); } }
  const scare = (x, y) => { for (const f of fish) { const d = Math.hypot(f.x - x, f.y - y); if (d < 2.4) { f.a = Math.atan2(f.y - y, f.x - x); f.tx = f.x + Math.cos(f.a) * 5; f.ty = f.y + Math.sin(f.a) * 5; f.v = 2.4; } } };
  // ---- quads with live canvases
  const quads = [];
  function quad(o) { // corners: tl,tr,br,bl  (or a ready strip in o.verts)
    const [a, b, c, d] = o.corners || []; const v = o.verts || [...a, 0, 0, ...b, 1, 0, ...c, 1, 1, ...a, 0, 0, ...c, 1, 1, ...d, 0, 1]; o.m = mesh(v, [[0, 3], [1, 2]]); o.tex = gl.createTexture(); o.alpha = 1; o.set = (cv) => setTex(o.tex, cv); quads.push(o); return o;
  }
  // ---- draw
  const cam = (S.cam = { p: [...S.NODES.mezz], yaw: 0, pitch: -.1, roll: 0, fov: 1.15 });
  let M = new Float32Array(16), right = [1, 0, 0], up = [0, 0, 1], fwd = [0, 1, 0];
  function camera() {
    const { yaw, pitch, roll, fov, p } = cam, cp = Math.cos(pitch), sp = Math.sin(pitch), cy = Math.cos(yaw), sy = Math.sin(yaw); fwd = [sy * cp, cy * cp, sp]; const r0 = [cy, -sy, 0], u0 = [-sy * sp, -cy * sp, cp], c = Math.cos(roll), s = Math.sin(roll); right = r0.map((v, i) => v * c + u0[i] * s); up = u0.map((v, i) => v * c - r0[i] * s);
    const asp = W / H, f = 1 / Math.tan(fov / 2) , fx = asp > 1 ? f / asp * 1 : f / asp, near = .05, far = 2200, A = (far + near) / (near - far), B = 2 * far * near / (near - far); const dt = (v) => -(v[0] * p[0] + v[1] * p[1] + v[2] * p[2]);
    M.set([right[0] * fx, up[0] * f, -fwd[0] * -1 * -A * 0 + -A * fwd[0], fwd[0], right[1] * fx, up[1] * f, -A * fwd[1], fwd[1], right[2] * fx, up[2] * f, -A * fwd[2], fwd[2], dt(right) * fx, dt(up) * f, -A * dt(fwd) + B, dt(fwd)]); cam.f = f; cam.fx = fx;
  }
  S.project = (q) => { const x = M[0] * q[0] + M[4] * q[1] + M[8] * q[2] + M[12], y = M[1] * q[0] + M[5] * q[1] + M[9] * q[2] + M[13], w = M[3] * q[0] + M[7] * q[1] + M[11] * q[2] + M[15]; return w > .05 ? [x / w * .5 + .5, .5 - y / w * .5, w] : null; };
  S.ray = (nx, ny) => { const a = (nx * 2 - 1) / cam.fx, b = (1 - ny * 2) / cam.f, d = fwd.map((v, i) => v + right[i] * a + up[i] * b), l = Math.hypot(...d); return d.map((v) => v / l); };
  S.onWater = (nx, ny) => { const d = S.ray(nx, ny), z = view.w === "ride" ? -1.15 : S.W; if (d[2] > -.01) return null; const t = (z - cam.p[2]) / d[2], x = cam.p[0] + d[0] * t, y = cam.p[1] + d[1] * t; return t > 0 && t < 60 ? [x, y, t] : null; };
  const view = (S.view = { w: "dead", a: null, b: null, mix: 0, fade: 0, wet: 0, white: 0 }); // a/b: {n, eye, mir, mask}
  const HAZE = { dead: [.065, .105, .110, .0042], live: [.30, .215, .15, .0016], ride: [.03, .045, .085, .0] };
  function common(pr, t) { const u = pr.u, h = HAZE[view.w]; gl.useProgram(pr.p); gl.uniform1f(u.uT, t); gl.uniform3fv(u.uC, cam.p); gl.uniform1f(u.uDead, view.w === "dead" ? 1 : 0); gl.uniform1f(u.uRide, view.w === "ride" ? 1 : 0); gl.uniformMatrix4fv(u.uM, false, M); if (u.uHaze) { gl.uniform3f(u.uHaze, h[0], h[1], h[2]); gl.uniform1f(u.uHazeK, h[3]); } }
  // ---- the train. mode: parked (it's in the pictures already), moving (drawn from cap_*/mir_* photos), away (pictures patched to an empty track)
  const T = (S.tr = { mode: "parked", dy: 0, v: 0, glow: 0, gust: 0, sets: {} }), NONE = [2, 2, 3, 3], ov = (u, uR, i, o) => { bind(i, o ? o.t : black, u); gl.uniform4fv(uR, o ? o.r : NONE); };
  function between(set, y) { let i = 0; while (i < set.length - 1 && set[i + 1].p[1] > y) i++; const a = set[i], b = set[Math.min(i + 1, set.length - 1)]; if (a === b || y >= a.p[1]) return [a, a, 0]; const k = Math.min(1, (a.p[1] - y) / (a.p[1] - b.p[1])), q = Math.max(0, Math.min(1, (k - .2) / .6)); return [a, b, q * q * (3 - 2 * q)]; }
  function drawTrain(a, b, mix, mir, photo) { // mir: draw it upside down under the water. photo: which side the photos are from
    const g = geos.train, C = cam.p, hi = C[2] > 4, set = T.sets[photo ? (hi ? "mz" : "mp") : hi ? "cz" : C[0] < 3.2 ? "cw" : "cp"]; if (!g || !set) return; const [c0, c1, k] = between(set, C[1] - T.dy), pr = P.train, u = pr.u; gl.useProgram(pr.p); gl.uniformMatrix4fv(u.uM, false, M); gl.uniform1f(u.uS, 1 / 300); gl.uniform1f(u.uDy, T.dy); gl.uniform1f(u.uMir, mir ? 1 : 0); gl.uniform1f(u.uW, S.W); gl.uniform1f(u.uT, last);
    const e = photo ? "mir" : "eye", np = (v) => (photo ? [v.p[0], v.p[1], 2 * S.W - v.p[2]] : v.p), own = photo ? 0 : 1 - Math.min(1, Math.max(0, (T.dy - .4) / 5)); gl.uniform1f(u.uHull, photo ? 1 : 0); bind(0, c0.t, u.uC0); bind(1, c1.t, u.uC1); bind(2, a[e] || grey, u.uA); bind(3, b[e] || a[e] || grey, u.uB); ov(u.uDA, u.uRDA, 4, photo ? null : a.det); gl.uniform3fv(u.uK0, c0.p); gl.uniform3fv(u.uK1, c1.p); gl.uniform4fv(u.uR0, c0.r); gl.uniform4fv(u.uR1, c1.r); gl.uniform1f(u.uKm, k); gl.uniform1f(u.uMix, mix); gl.uniform1f(u.uOwn, own * own * (3 - 2 * own)); gl.uniform1f(u.uBlur, T.v * .022); gl.uniform3fv(u.uNA, np(a)); gl.uniform3fv(u.uNB, np(b));
    gl.enable(gl.BLEND); gl.blendFunc(gl.ONE, gl.ONE_MINUS_SRC_ALPHA); gl.enable(gl.DEPTH_TEST); gl.depthMask(true); gl.bindVertexArray(g.vao); gl.drawElements(gl.TRIANGLES, g.n, gl.UNSIGNED_INT, 0);
  }
  function drawSprites(l, t, mir) { if (!l.length) return; const pr = P.sprite, u = pr.u; common(pr, t); gl.enable(gl.BLEND); gl.blendFunc(gl.ONE, gl.ONE_MINUS_SRC_ALPHA); gl.depthMask(false); gl.bindVertexArray(vao0); gl.uniform1f(u.uMir, mir ? 1 : 0); gl.uniform1f(u.uW, S.W); for (const s of l) { if (s.depth && !mir) gl.enable(gl.DEPTH_TEST); else gl.disable(gl.DEPTH_TEST); bind(0, s.t, u.uTex); gl.uniform3fv(u.uQ, new Float32Array(s.q.flat())); gl.uniform4fv(u.uF0, s.f0); gl.uniform4fv(u.uF1, s.f1); gl.uniform1f(u.uK, s.k); gl.uniform1f(u.uAlpha, s.a); gl.uniform3fv(u.uTint, s.tint || [1, 1, 1]); gl.drawArrays(gl.TRIANGLES, 0, 6); } gl.enable(gl.DEPTH_TEST); }
  let last = 0;
  S.frame = function (ms) {
    const t = ms / 1000, dt = Math.min(.05, t - last); last = t; if (!W || !view.a) return; camera(); if (view.w === "dead") stepFish(dt, cam.p[1]); stepSim(dt);
    const a = view.a, b = view.b || a, mix = view.b ? view.mix : 0, g = geos[view.w], land = view.w !== "ride", dead = view.w === "dead", gone = land && (T.mode !== "parked" || (dead && !!T.sets.mp && !!T.sets.mz && !!geos.train)), rolling = gone && T.mode !== "away", [here, below] = S.zoo.step(dt), under = rolling || below.length > 0;
    if (under) { gl.bindFramebuffer(gl.FRAMEBUFFER, mirT.f); gl.viewport(0, 0, mirT.w, mirT.h); gl.depthMask(true); gl.clearColor(0, 0, 0, 0); gl.clear(gl.COLOR_BUFFER_BIT | gl.DEPTH_BUFFER_BIT); drawSprites(below, t, true); if (rolling) drawTrain(a, b, mix, true, dead); }
    gl.bindFramebuffer(gl.FRAMEBUFFER, main.f); gl.viewport(0, 0, W, H); gl.enable(gl.DEPTH_TEST); gl.depthMask(true); gl.disable(gl.BLEND); gl.clearColor(0, 0, 0, 1); gl.clear(gl.COLOR_BUFFER_BIT | gl.DEPTH_BUFFER_BIT);
    let pr = P.world, u = pr.u; common(pr, t); bind(0, a.eye || grey, u.uA); bind(1, b.eye || a.eye || grey, u.uB); gl.uniform3fv(u.uNA, a.p); gl.uniform3fv(u.uNB, b.p); gl.uniform1f(u.uMix, mix); ov(u.uDA, u.uRDA, 2, a.det); ov(u.uDB, u.uRDB, 3, b.det); ov(u.uPA, u.uRPA, 4, dead ? null : a.gap); ov(u.uPB, u.uRPB, 5, dead ? null : b.gap); gl.uniform1f(u.uAway, gone && !dead ? 1 : 0); gl.uniform3f(u.uTr, 38.85 + T.dy, T.glow, T.dy);
    if (g) { gl.uniform1f(u.uS, 1 / 300); gl.uniform3f(u.uOff, 0, 0, 0); gl.bindVertexArray(g.vao); gl.drawElements(gl.TRIANGLES, g.n, gl.UNSIGNED_INT, 0); if (view.w === "live" && !gone && geos.train) { gl.bindVertexArray(geos.train.vao); gl.drawElements(gl.TRIANGLES, geos.train.n, gl.UNSIGNED_INT, 0); } }
    gl.uniform1f(u.uS, 1); gl.uniform3fv(u.uOff, cam.p); gl.bindVertexArray(sky.vao); gl.depthMask(false); gl.depthFunc(gl.LEQUAL); gl.drawArrays(gl.TRIANGLES, 0, sky.n); gl.depthMask(true);
    gl.enable(gl.BLEND);
    // water: the per-pixel mask decides what's in front of it, so no depth test while standing still
    pr = P.water; u = pr.u; common(pr, t); gl.blendFuncSeparate(gl.SRC_ALPHA, gl.ONE_MINUS_SRC_ALPHA, gl.ZERO, gl.ONE); bind(0, a.eye || grey, u.uA); bind(1, b.eye || a.eye || grey, u.uB); bind(2, a.mir || black, u.uMA); bind(3, b.mir || a.mir || black, u.uMB); { const mk = (v) => (gone && !dead && v.maskV) || v.mask; bind(4, mk(a) || black, u.uKA); bind(5, mk(b) || mk(a) || black, u.uKB); } { const q = dead ? "mgap" : "gap"; ov(u.uPA, u.uRPA, 7, a[q]); ov(u.uPB, u.uRPB, 8, b[q]); } bind(9, mirT.t, u.uTR); gl.uniform1f(u.uTRon, rolling ? 1 : under ? .3 : 0); gl.uniform1f(u.uAway, gone ? 1 : 0); if (simOK) bind(6, simA.t, u.uSim); gl.uniform1f(u.uSimOn, simOK ? 1 : 0); gl.uniform4fv(u.uBox, box);
    gl.uniform3fv(u.uNA, a.p); gl.uniform3fv(u.uNB, b.p); gl.uniform1f(u.uMix, mix); gl.uniform1f(u.uW, view.w === "ride" ? -1.15 : S.W); gl.uniform1f(u.uS, 1); gl.uniform3f(u.uOff, 0, 0, 0); if (u.uFish) { gl.uniform4fv(u.uFish, new Float32Array(fish.flatMap((f) => [f.x, f.y, f.a, f.ph]))); gl.uniform4fv(u.uFishB, new Float32Array(fish.flatMap((f) => [...f.c, f.s]))); }
    if (mix <= .001) gl.disable(gl.DEPTH_TEST); gl.depthMask(false);
    for (const m of view.w === "ride" ? [rideSea] : view.w === "live" ? [sea, pool] : [pool]) { gl.bindVertexArray(m.vao); gl.drawArrays(gl.TRIANGLES, 0, m.n); } gl.enable(gl.DEPTH_TEST); if (rolling && !dead) drawTrain(a, b, mix, false, false); gl.depthMask(false);
    // live pictures
    pr = P.quad; u = pr.u; common(pr, t); bind(1, (mix > .5 ? b : a).eye || grey, u.uA); gl.uniform3fv(u.uNA, (mix > .5 ? b : a).p);
    for (const q of quads) { if (!(q.worlds || ["dead", "live"]).includes(view.w)) continue; const al = q.alphaFn ? q.alphaFn(view.w, t) : q.alpha; if (al <= 0) continue; const n = q.normal; if (n) { const c = q.centre; if ((cam.p[0] - c[0]) * n[0] + (cam.p[1] - c[1]) * n[1] + (cam.p[2] - c[2]) * n[2] < 0) continue; } if (q.glow) gl.blendFunc(gl.ONE, gl.ONE); else gl.blendFunc(gl.SRC_ALPHA, gl.ONE_MINUS_SRC_ALPHA); bind(0, q.tex, u.uTex); gl.uniform1f(u.uMode, q.glow ? 1 : 0); gl.uniform1f(u.uGain, q.gain || 1); gl.uniform1f(u.uAlpha, al); gl.bindVertexArray(q.m.vao); gl.drawArrays(gl.TRIANGLES, 0, q.m.n); }
    drawSprites(here, t, false);
    // petals, dust
    pr = P.petal; u = pr.u; gl.useProgram(pr.p); gl.uniformMatrix4fv(u.uM, false, M); gl.uniform1f(u.uT, t); gl.uniform1f(u.uPx, H * cam.f / 2); gl.uniform1f(u.uGust, T.gust); gl.uniform3fv(u.uRight, right); gl.uniform3fv(u.uUp, up); gl.uniform3fv(u.uC, cam.p); const I = (k, i) => { gl.uniform1f(u.uKind, k); gl.bindVertexArray(i.vao); gl.drawArraysInstanced(gl.TRIANGLES, 0, 6, i.n); };
    if (view.w === "dead") { gl.blendFunc(gl.SRC_ALPHA, gl.ONE_MINUS_SRC_ALPHA); gl.uniform3f(u.uCol, 1, 1, 1); I(1, floaters); I(0, fall); }
    gl.blendFunc(gl.ONE, gl.ONE); const dc = { dead: [.30, .40, .40], live: [.34, .25, .15], ride: [.05, .04, .03] }[view.w]; gl.uniform3fv(u.uCol, dc); I(2, dust); gl.depthMask(true); gl.disable(gl.BLEND); gl.disable(gl.DEPTH_TEST);
    // bloom + finish
    gl.bindVertexArray(vao0); pr = P.blur; u = pr.u; gl.useProgram(pr.p); gl.viewport(0, 0, blA.w, blA.h); gl.bindFramebuffer(gl.FRAMEBUFFER, blA.f); bind(0, main.t, u.uP); gl.uniform1f(u.uTh, .70); gl.uniform2f(u.uDir, 1.6 / blA.w, 0); gl.drawArrays(gl.TRIANGLES, 0, 3); gl.uniform1f(u.uTh, 0);
    for (const [x, y, s, d] of [[0, 1.6, blA, blB], [3.4, 0, blB, blA], [0, 3.4, blA, blB]]) { gl.bindFramebuffer(gl.FRAMEBUFFER, d.f); bind(0, s.t, u.uP); gl.uniform2f(u.uDir, x / blA.w, y / blA.h); gl.drawArrays(gl.TRIANGLES, 0, 3); }
    gl.bindFramebuffer(gl.FRAMEBUFFER, null); gl.viewport(0, 0, W, H); pr = P.post; u = pr.u; gl.useProgram(pr.p); bind(0, main.t, u.uP); bind(1, blB.t, u.uG); gl.uniform2f(u.uRes, W, H); gl.uniform1f(u.uT, t % 1000); gl.uniform1f(u.uFade, view.fade); gl.uniform1f(u.uWet, view.wet); gl.uniform1f(u.uWhite, view.white); gl.uniform1f(u.uDead, view.w === "dead" ? 1 : 0); gl.drawArrays(gl.TRIANGLES, 0, 3);
  };
  Object.assign(S, { gl, maxTex, setTex, loadGeo, size, simCentre, simBox: () => box, drop, scare, quad, dustAround, pushPetals, fish });
  return S;
};
