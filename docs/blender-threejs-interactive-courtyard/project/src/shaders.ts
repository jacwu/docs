// All world-space lighting uses the original Z-up survey coordinates.
export const common = /* glsl */ `
#define PI 3.141592653589793
const vec3 SUN = vec3(.46460,.75076,.47004);
const vec3 KEY = vec3(1.44831,1.2600,.9921);
uniform sampler2D env;
uniform float time;
float luma(vec3 c){return dot(c,vec3(.224,.692,.084));}
float sat(float a){return clamp(a,0.,1.);}
float meter(vec3 c){return sat((log2(max(.000004,luma(c)))+18.)/24.);}
float hash(vec2 p){
 vec3 a=fract(vec3(p.xyx)*vec3(.1031,.1030,.0973));
 a+=dot(a,a.yzx+33.33);
 return fract((a.x+a.y)*a.z);
}
float noise(vec2 p){
 vec2 i=floor(p),u=fract(p);u=u*u*(3.-2.*u);
 return mix(mix(hash(i),hash(i+vec2(1,0)),u.x),mix(hash(i+vec2(0,1)),hash(i+vec2(1)),u.x),u.y);
}
vec3 sky(vec3 ray,float lod){
 vec2 coord=vec2(.5+(atan(ray.x,ray.y)+.07479)/(2.*PI),.5+asin(clamp(ray.z,-1.,1.))/PI);
 vec3 w=textureLod(env,coord,lod).rgb;w*=w;
 return .78*w/max(1.-w,vec3(.001));
}
`
export const skyVertex = `
varying vec3 dir;
void main(){
 dir=position;
 vec4 p=projectionMatrix*vec4(mat3(viewMatrix)*position,1.);
 gl_Position=p.xyww;
}
`
export const skyFragment =
  common +
  `
varying vec3 dir;
void main(){
 vec3 d=normalize(dir);
 vec3 rgb=sky(d,.50);
 float s=dot(d,SUN);
 rgb+=vec3(1.,.879,.63)*pow(max(0.,s),1300.)*.43;
 gl_FragColor=vec4(min(rgb,vec3(42.)),meter(rgb));
}
`
export const sceneVertex = `
attribute vec4 _gi;
attribute vec4 _properties;
attribute vec2 uv1;
attribute vec3 color;
uniform float time;
uniform int kind;
uniform vec3 base;
varying vec3 P,N,C;
varying vec2 tex,chart;
varying vec4 props,ambient;
void main(){
 P=(modelMatrix*vec4(position,1.)).xyz;
 N=mat3(modelMatrix)*normal;
 C=base*color;
 tex=uv;
 chart=uv1;
 props=_properties;
 ambient=_gi;
 if(kind==1||_gi.a>.97){
   float tree=smoothstep(.72,3.3,P.z);
   float phase=1.32*P.x+.94*P.y+P.z;
   float flutter=.0012*sin(phase*13.6+time*3.8);
   P.xy+=vec2(.69,.36)*((.004+tree*.011)*(sin(time*1.67+phase)+.5*sin(.74*time+phase*.38))+flutter);
 }else if(kind==3){
   float run=time*14.+P.z*31.;
   P.xy+=.0013*vec2(sin(run+P.y*19.),cos(run*.84+P.x*13.));
 }else if(kind==6){
   P.x+=.0036*sin(time*1.32+P.z*3.+P.y)*clamp(3.-P.z,0.,1.);
 }
 gl_Position=projectionMatrix*viewMatrix*vec4(P,1.);
}
`
export const sceneFragment =
  common +
  `
precision highp sampler2DShadow;
uniform sampler2D albedo,normalTex,giTex,caster;
uniform highp sampler2DShadow sunlight;
uniform highp sampler2DShadow kitchenMap,actorMap;
uniform mat4 actorVP;
uniform bool actorActive;
uniform mat4 lightVP,kitchenVP;
uniform vec2 oneTexel;
uniform int kind;
uniform bool hasMap,hasNormal,probes,plaster;
uniform samplerCube room,counter,court,gardenView;
vec3 boxDirection(vec3 pos,vec3 ray,vec3 origin,vec3 lo,vec3 hi){
 vec3 t=mix(lo,hi,step(vec3(0.),ray))-pos;
 vec3 q=t/(ray+vec3(.000001));
 return pos-origin+ray*max(0.,min(q.x,min(q.y,q.z)));
}
uniform float sharpness;
varying vec3 P,N,C;
varying vec2 tex,chart;
varying vec4 props,ambient;
float visibility(vec3 n){
 float a=dot(n,SUN);
 vec3 ns=n*sign(a);
 vec3 q=(lightVP*vec4(P+ns*(.0029+.0034*(1.-abs(a)))+SUN*.0017,1.)).xyz*.5+.5;
 if(any(lessThan(q,vec3(.001)))||any(greaterThan(q,vec3(.999))))return 1.;
 if(sharpness>.5&&kind!=1){
    // Approximate the angular size of the original sun disk. A close contact
    // stays sharp, a branch three metres above the paving casts a soft edge.
    float dist=0.;
    for(int i=0;i<4;i++){
       vec2 off=vec2(i<2?-1.:1.,i%2==0?-1.:1.);
       float z=textureLod(caster,q.xy+oneTexel*off*2.8,0.).r;
       dist=max(dist,(q.z-z)*73.75);
    }
    if(dist>.48){
       vec3 loc=(lightVP*vec4(ns,0.)).xyz;
       vec2 gradient=loc.xy*vec2(.1883,.09726)/max(.003,-loc.z);
       vec2 spread=clamp(dist*.00576,.0062,.040)*vec2(.03125,.043478);
       float h=6.28318*hash(floor(gl_FragCoord.xy));
       vec2 dir=vec2(cos(h),sin(h));float sum=0.;
       for(int j=0;j<16;j++){
          vec2 sampleOffset=dir*spread*sqrt((float(j)+.45)/16.);
          sum+=texture(sunlight,q+vec3(sampleOffset,dot(gradient,sampleOffset)));
          dir=mat2(-.737368,.67549,-.67549,-.737368)*dir;
       }
       return sum/16.;
    }
 }
 float filterRadius=kind==1?.88:1.45;
 vec2 r=filterRadius*oneTexel;
 float s=texture(sunlight,q)*2.;
 s+=texture(sunlight,q+vec3(r*vec2(.92,.18),0.));
 s+=texture(sunlight,q+vec3(r*vec2(-.92,-.18),0.));
 s+=texture(sunlight,q+vec3(r*vec2(.18,-.92),0.));
 s+=texture(sunlight,q+vec3(r*vec2(-.18,.92),0.));
 if(s>.01&&s<5.99 && sharpness>.5){
    s+=texture(sunlight,q+vec3(r*vec2(.94,1.13),0.));
    s+=texture(sunlight,q+vec3(r*vec2(-.94,-1.13),0.));
    s+=texture(sunlight,q+vec3(r*vec2(1.13,-.94),0.));
    s+=texture(sunlight,q+vec3(r*vec2(-1.13,.94),0.));
    return s*.10;
 }
 return s/6.;
}
vec3 eastWindow(vec3 n,vec3 V,float gloss){
 vec3 delta=vec3(9.451,-.99,4.59)-P;
 vec3 L=normalize(delta);
 float incidence=max(0.,dot(n,L));
 vec4 coord=kitchenVP*vec4(P+n*.004+L*.005,1.);
 vec3 tc=coord.xyz/coord.w*.5+.5;
 float gate=1.-smoothstep(.41,.499,length(tc.xy-.5));
 if(gate<=0.||tc.z>1.||tc.z<0.)return vec3(0.);
 float vis=0.;
 for(int i=-1;i<=1;i++)for(int j=-1;j<=1;j++){
   vis+=texture(kitchenMap,tc+vec3(vec2(float(i),float(j))*.0016,0.));
 }
 float spec=pow(max(0.,dot(n,normalize(V+L))),mix(16.,182.,gloss));
 return (vis/9.)*gate*vec3(1.,.802,.547)*24./max(3.,dot(delta,delta))*(incidence+spec*.38);
}
vec3 detailed(vec3 n,vec3 mapN,float factor){
 vec3 q0=dFdx(P),q1=dFdy(P);
 vec2 st0=dFdx(vec2(tex.x,-tex.y)),st1=dFdy(vec2(tex.x,-tex.y));
 vec3 q1perp=cross(q1,n),q0perp=cross(n,q0);
 vec3 t=q1perp*st0.x+q0perp*st1.x;
 vec3 b=q1perp*st0.y+q0perp*st1.y;
 float inv=inversesqrt(max(max(dot(t,t),dot(b,b)),1e-20));
 return normalize(n*max(.15,mapN.z)+factor*inv*(t*mapN.x+b*mapN.y));
}
vec3 poolNormal(){
 vec2 pos=P.xy-vec2(-2.65,7.22);
 float top=step(.33,P.z);
 float len=length(pos);
 vec2 p=pos;
 vec2 slope=vec2(noise(p*17.+time*.83),noise(p*14.-time*.94))-.5;
 slope+=.43*vec2(noise(p*38.+vec2(0.,time)),noise(p*46.+vec2(time,0.)))-.215;
 for(int i=0;i<6;i++){
   if(top<.5&&i>3)break;
   float a=float(i)*mix(1.5707963,1.04719755,top)+mix(.33,.19,top);
   vec2 d=p-vec2(cos(a),sin(a))*mix(.812,.339,top);
   float r=length(d);
   slope+=d/max(r,.001)*cos(76.*r-8.32*time)*exp(-5.27*r)*3.32;
 }
 return normalize(vec3(slope*.132,1.));
}
void main(){
 vec3 view=normalize(cameraPosition-P);
 vec3 geoN=normalize(N);
 if(dot(geoN,view)<0.)geoN=-geoN;
 float sun=visibility(geoN);
 if(actorActive&&sun>.001&&distance(P,cameraPosition)<5.33){
   vec3 t=(actorVP*vec4(P,1.)).xyz*.5+.5;
   if(all(greaterThan(t,vec3(.006)))&&all(lessThan(t,vec3(.994)))){
     float v=.0;
     for(int j=-1;j<=1;j++)for(int k=-1;k<=1;k++)
       v+=texture(actorMap,t+vec3(vec2(float(j),float(k))*.0024,0.));
     sun*=.042+.958*v/9.;
   }
 }
 vec3 al=C;
 if(hasMap){
   vec3 t=texture2D(albedo,tex).rgb;
   t=mix(vec3(max(t.r,max(t.g,t.b))),t,props.a*2.);
   al*=max(t,vec3(.0001));
 }
 float indoor=(1.-smoothstep(-.9,.13,P.y))*(1.-smoothstep(4.9,5.34,abs(P.x)))*(1.-smoothstep(3.8,4.2,P.z));
 vec3 lit=ambient.rgb;
 if(chart.x>0.)lit=texture2D(giTex,chart).rgb;
 lit=lit*lit*lit;
 vec3 bounce=max(lit,vec3(.001))+mix(vec3(.009,.009,.011),vec3(.00078,.00072,.00066),indoor);
 vec3 n=geoN;
 float alpha=1.;
 float rough=clamp(props.r,.08,1.),metal=props.g;
 if(hasNormal)n=detailed(n,texture2D(normalTex,tex).xyz*2.-1.,props.b*2.);
 float skyOpen=clamp(luma(lit)*3.8,.025,1.);
 if(kind==0 && hasNormal){
   vec2 p=P.xy+vec2(.36,.79)*P.z;
   float wear=noise(p*1.2)*.51+noise(p*3.15)*.29+noise(p*15.)*.20;
   al*=.86+.28*wear;
   if(plaster)al=mix(al,vec3(.544,.510,.455),.43*indoor);
   if(abs(n.z)<.65 && indoor<.1 && P.z<.6)al*=1.-.22*(1.-smoothstep(-.14,.6,P.z+wear*.35));
 }
 if(kind==2)n=poolNormal();
 if(kind==3)n=normalize(n+.16*vec3(sin(P.z*114.+P.x*50.+time*12.),cos(P.z*91.+P.y*36.+time*14.),0.));
 vec3 refl=reflect(-view,n);
 float NoV=max(dot(n,view),.002),NoL=dot(n,SUN);
 vec3 H=normalize(SUN+view);
 float NoH=max(dot(n,H),0.);
 float F=pow(1.-min(NoV,1.),5.);
 float wrap=max(0.,NoL);
 vec3 irradiance=bounce;
 if(kind==1||kind==6){
   float transluc=kind==6?.42:(ambient.w>.4&&ambient.w<.6?.41:.27);
   wrap=(1.-transluc)*wrap+transluc*max(-NoL,0.);
   if(kind==1){
     bounce+=vec3(.032,.034,.03)*(1.-indoor*.92);
     al*=mix(vec3(1.),vec3(1.33,1.30,.92),sat(-NoL));
     if(ambient.w>.18&&ambient.w<.33){
       // Side sprays rise obliquely from the central stem of each blade.
       vec2 blade=vec2(tex.x*2.-1.,1.-tex.y);
       float u=abs(blade.x);
       float h=blade.y-.26*u;
       vec2 st=vec2(blade.x*7.,h*25.);
       float w=smoothstep(.04,.13,u);
       float grain=noise(st)*.44+noise(st*1.9)*.56;
       float flick=.5+.5*sin((h*14.+1.6*grain)*6.283);
       float amount=1.-smoothstep(.025,.12,fwidth(h));
       al*=mix(.92,.54+.76*grain+.32*flick*w,amount);
       bounce+=vec3(.083,.101,.075);
     }
   }
   irradiance=bounce;
 }
 irradiance+=KEY*wrap*sun;
 if(indoor>.01){
   // Direct light through the kitchen opening. Soft window fill is in the bake.
   irradiance+=indoor*eastWindow(n,view,1.-rough);
   // Warm return from the sill and the sunlit reveal, strongest at the sink.
   vec3 sill=vec3(4.89,-4.32,1.57)-P;
   float windowBleed=(.002+.13*max(0.,dot(n,normalize(sill))))/(1.+dot(sill,sill)*2.5);
   float fade=smoothstep(2.35,3.74,P.x)*(1.-smoothstep(1.54,2.14,abs(P.y+4.25)));
   irradiance+=indoor*fade*windowBleed*vec3(1.,.898,.642);
 }
 vec3 diffuse=al*irradiance;
 vec3 f0=mix(vec3(.032),al,metal);
 vec3 fr=f0+(1.-f0)*F*(1.-.91*rough)*(1.-.75*indoor);
 float r2=rough*rough;
 float a2=r2*r2;
 float den=1.+NoH*NoH*(a2-1.);
 float D=a2/(PI*den*den+.00003);
 float k=(rough+1.)*(rough+1.)*.125;
 float G=.25/(mix(NoV,1.,k)*mix(max(NoL,0.),1.,k));
 vec3 directSpec=min(vec3(3.2),mix(f0,vec3(1.),pow(1.-max(dot(view,H),0.),5.))*(D*G))*KEY*PI*max(NoL,0.)*sun;
 vec3 indirect=mix(bounce,vec3(.63,.71,.86)*skyOpen,smoothstep(-.5,.8,refl.z));
 if(metal>.1||rough<.4||kind==2||kind==3||kind==4||kind==5||kind==7){
    vec3 envRefl=sky(refl,clamp(rough*8.+1.,1.,8.));
    indirect=mix(indirect,min(envRefl,vec3(1.45))*(skyOpen*.85+.05),.80);
    // Approximate the bright loggia opening and deep-set kitchen window on glazes.
    if(indoor>.1){
      vec3 a=(vec3(4.94,-4.15,2.02)-P);
      vec3 b=(vec3(0.,0.,1.57)-P);
      float glint=pow(max(0.,dot(refl,normalize(a))),max(2.,dot(a,a)*1.3));
      glint+=pow(max(0.,dot(refl,normalize(b))),max(2.,dot(b,b)*.67))*.65;
      indirect+=vec3(.61,.64,.67)*glint*mix(.085,.43,metal);
    }
 }
 if(probes && indoor>.0 && (metal>.1||rough<.58)){
    vec3 boxMin=vec3(-4.78,-7.41,0.);
    vec3 boxMax=vec3(4.91,-.03,3.68);
    float lod=clamp(rough*10.-.37,.5,6.);
    vec3 reflIndoor;
    if(P.x>2.1){
      vec3 ray=boxDirection(P,refl,vec3(3.97,-4.41,1.47),boxMin,boxMax);
      reflIndoor=textureLod(counter,ray,lod).rgb;
    }else{
      vec3 ray=boxDirection(P,refl,vec3(-.46,-3.89,1.21),boxMin,boxMax);
      reflIndoor=textureLod(room,ray,lod).rgb;
    }
    indirect=mix(indirect,min(reflIndoor,vec3(1.2))*(.62+.47*metal),.86*indoor);
    if(rough>.28&&metal<.1)indirect*=.68;
    fr=mix(fr,f0+(1.-f0)*F*(1.-.78*rough),.83*indoor);
 }
 vec3 radiance=diffuse*(1.-.73*metal)+directSpec+fr*indirect*(1.-.91*rough)*mix(1.,.7,indoor);
 if(indoor>.01){
    // Integrate the two bright openings over the material lobe. This preserves
    // an elongated reflection at grazing angles on varnish and metal.
    vec3 r1=vec3(4.94,-4.25,2.03)-P;
    float l1=pow(max(0.,dot(refl,normalize(r1))),mix(8.,2.3,rough)*max(.92,dot(r1,r1)));
    vec3 r2=vec3(0.,0.,1.61)-P;
    float l2=pow(max(0.,dot(refl,normalize(r2))),mix(3.,.40,rough)*max(.66,dot(r2,r2)));
    float window=mix(l1,l2,step(P.x,2.1));
    float power=metal*.033+.016*pow(1.-rough,1.34)*smoothstep(.08,.6,geoN.z);
    if(P.x>2.8)power*=1.26;
    radiance+=indoor*window*power*vec3(.93,.94,1.);
    if(metal>.3)radiance+=.0039*indoor*al*(.62+max(0.,n.z));
    if(P.x>3.5&&P.x<4.94&&P.z>1.18&&P.z<3.05){
       float windowLight=1.-smoothstep(.59,1.17,abs(P.y+4.25));
       radiance+=al*vec3(.064,.044,.024)*windowLight*smoothstep(3.5,4.79,P.x);
    }
 }else if(P.x>5.1&&P.x<10.&&P.y<0.&&P.y>-7.55&&kind==0){
    float factor=max(0.,dot(geoN,normalize(vec3(6.1,-5.65,2.9)-P)));
    radiance+=al*vec3(.18,.15,.10)*(.36+factor);
 }
 if(kind==2||kind==3||kind==7){
    vec3 r=probes?textureLod(court,refl,kind==2?1.06:2.65).rgb:sky(refl,2.4);
    float spark=pow(max(dot(refl,SUN),0.),400.)*sun;
    if(kind==2){
      float edge=length(P.xy-vec2(-2.65,7.22));
      vec3 pool=vec3(.011,.079,.055)*(.316+sun*.81+skyOpen*.22);
      pool*=.83+.08*cos(16.*edge+1.9*time+n.x*6.)+.09*noise(P.xy*24.+n.xy*2.);
      pool*=mix(1.,.62,smoothstep(.97,1.144,edge));
      radiance=mix(pool,min(r,vec3(1.16)),.042+.58*F)+spark*vec3(3.9,3.2,2.);
    }else if(kind==3){
      float ripple=noise(vec2(P.z*83.+time*11.,P.x*18.+P.y*8.));
      radiance=mix(vec3(.076,.13,.124),min(r,vec3(.5)),.52*F+.17)*(.64+ripple*.78)+spark*1.71;
      alpha=.243+.454*F+.089*ripple;
    }else{radiance=min(r,vec3(.54));alpha=.05+F*.67;}
 }
 if(kind==4||kind==5){
   vec3 gl=sky(refl,3.4);
   float t=smoothstep(-.73,.35,refl.z);
   radiance=mix(vec3(.066,.075,.078),min(gl,vec3(.86)),t)*mix(.78,.10,indoor);
   radiance+=directSpec;
   alpha=kind==4?.09+.43*F:.38+.34*F;
   if(probes){
     vec3 localGlass=indoor>.2?(P.x>1.7?textureLod(counter,refl,1.).rgb:textureLod(room,refl,1.).rgb):textureLod(gardenView,refl,1.75).rgb;
     radiance=min(localGlass,vec3(1.5))+directSpec;
     alpha=(kind==4?.115:.18)+.63*F;
   }
   if(kind==5 || (kind==4&&indoor>.1&&P.x<1.&&P.y<-2.8&&P.z<1.35)){
      radiance=mix(vec3(.00028,.00048,.00031),radiance,.018+.76*F);
      alpha=.92+.08*F;
   }
   if(kind==5){
      vec3 windowRay=normalize(vec3(0.,.4,1.8)-P);
      float sheen=pow(max(0.,dot(windowRay,refl)),29.);
      float top=pow(max(0.,refl.z),6.);
      radiance=mix(radiance,al*irradiance,.084)+vec3(.018*sheen+.004*top);
    }
 }
 if(kind==6)alpha=.875;
 float mist=smoothstep(14.,67.,length(cameraPosition-P))*.21;
 radiance=mix(radiance,vec3(.30,.37,.43),mist);
 if(kind==0||kind==1||kind==2)alpha=meter(radiance);
 gl_FragColor=vec4(min(radiance,vec3(16.)),alpha);
}
`
