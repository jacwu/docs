import * as T from 'three'
// Measured curve from the film's grade.py. Inputs are log2 scene luminance.
export function transfer() {
  const x = [-16, -12, -10, -9, -8, -7, -6, -5, -4, -3, -2, -1, 0, 1, 2, 3, 5, 8]
  const y = [5, 6, 7.5, 10, 14, 21, 31.4, 46.1, 68.1, 99, 138, 184, 220, 240, 250, 254, 255, 255]
  let k = 0
  const pixels = new Uint8Array(1024)
  const m = x.map((a, i) =>
    i === 0 || i === x.length - 1 ? 0 : (y[i + 1] - y[i - 1]) / (x[i + 1] - x[i - 1]),
  )
  for (let j = 0; j < pixels.length; j++) {
    const a = (j / 1023) * 24 - 16
    while (a > x[k + 1]) k++
    const r = x[k + 1] - x[k],
      t = (a - x[k]) / r
    pixels[j] = Math.round(
      y[k] +
        (y[k + 1] - y[k]) * t * t * (3 - 2 * t) +
        t * (1 - t) * r * ((1 - t) * m[k] - t * m[k + 1]),
    )
  }
  let tex = new T.DataTexture(pixels, pixels.length, 1, T.RedFormat)
  tex.magFilter = tex.minFilter = T.LinearFilter
  tex.needsUpdate = true
  return tex
}
export const vertex = `
varying vec2 v;
void main(){v=uv;gl_Position=vec4(position.xy,0.,1.);}
`
export const fragment = `
uniform sampler2D field,curve;
uniform float exposure,wi,aspect,glare,scale,time;
uniform vec2 source;
uniform sampler2D zbuf;
uniform vec2 clip,invSize;
uniform float lens,occlusion;
varying vec2 v;
float luma(vec3 c){return dot(c,vec3(.224,.692,.084));}
float noise(vec2 p){return fract(52.982*(fract(.06711056*p.x+.00583715*p.y)));}
vec3 local(float lod){
 vec3 c=textureLod(field,v,lod+scale).rgb;
 return max(c*exposure,vec3(.00009));
}
vec3 pointAt(vec2 pixel){
 float depth=textureLod(zbuf,pixel,0.).r;
 float z=(clip.x*clip.y)/(clip.y-depth*(clip.y-clip.x));
 return vec3((pixel*2.-1.)*vec2(aspect,1.)*lens*z,-z);
}
// Short-range occlusion restores contact at chair legs, the foot of columns,
// and the rims of tableware. Work in eye space, so scale is in metres.
float contact(){
 if(occlusion<.01)return 1.;
 vec3 p=pointAt(v);
 if(p.z<-15.)return 1.;
 vec2 dx=vec2(invSize.x,0.),dy=vec2(0.,invSize.y);
 vec3 a=pointAt(v+dx)-p,b=p-pointAt(v-dx);
 vec3 c=pointAt(v+dy)-p,d=p-pointAt(v-dy);
 vec3 n=normalize(cross(abs(a.z)<abs(b.z)?a:b,abs(c.z)<abs(d.z)?c:d));
 float radius=clamp(-p.z*.19,.064,.45);
 float scaleXY=clamp(.5*radius/(-lens*p.z),.004,.104);
 vec2 ellipse=vec2(scaleXY/aspect,scaleXY);
 float sum=0.;
 float angle=6.2831853*noise(gl_FragCoord.xy);
 vec2 dir=vec2(cos(angle),sin(angle));
 const mat2 rot=mat2(-.737368,.675490,-.675490,-.737368);
 for(int j=0;j<16;j++){
   float t=(float(j)+.65)/16.;
   vec2 u=v+dir*ellipse*(.047+.953*t*t);
   vec3 s=pointAt(u)-p;
   float dist=length(s);
   float horizon=max(0.,(dot(n,s)-.00074)/max(.0001,dist)-.085);
   sum+=horizon*(1.-smoothstep(radius*.18,radius,dist));
   dir=rot*dir;
 }
 return 1.-occlusion*clamp(sum*.139,0.,.62);
}
void main(){
 vec2 lensUV=(v*2.-1.)*vec2(1.,1./aspect);
 float r=dot(lensUV,lensUV);
 float vig=clamp(1.-r*(.089+r*.044),.67,1.);
 vec3 wb=vec3(.974-.033*wi,1.021,1.03+.092*wi);
 vec3 a=textureLod(field,v,0.).rgb;
 a*=mix(contact(),1.,smoothstep(.55,1.9,luma(a))*.52)*vig*wb*exposure;
 vec3 nearAvg=local(4.75),farAvg=local(7.02);
 float dist=length((v-source)*vec2(2.,2./aspect));
 float flare=glare*(.16*exp(-dist*4.19)+.57*exp(-dist*11.2)+1.41*exp(-dist*31.));
 if(glare>0.){
    // Suppress flare behind masonry. A partial opening in the foliage
    // gives a smaller halo than a directly visible solar disk.
    float gap=luma(textureLod(field,source,4.25+scale).rgb);
    a+=vec3(1.,.863,.578)*flare*smoothstep(.23,1.88,gap);
 }
 float glow=.047*clamp(luma(nearAvg)-1.04,0.,4.8)+.028*clamp(luma(farAvg)-1.04,0.,4.8);
 a+=vec3(1.,.94,.859)*glow;
 float Y=luma(a);
 float lg=log2(Y+.00009);
 // The alpha mip chain stores the local mean of the log luminance.
 // Arithmetic averages alone over-weight the sun, especially through glass.
 float distant=textureLod(field,v,7.33+scale).a*24.-18.+log2(exposure*vig);
 float nearby=textureLod(field,v,4.93+scale).a*24.-18.+log2(exposure*vig);
 float large=mix(log2(luma(farAvg)),distant,.79);
 float small=mix(log2(luma(nearAvg)),nearby,.86);
 float grey=lg+clamp(-.157*(large+2.51),-.44,.91)+clamp((lg-small)*.066,-.17,.16);
 float film=texture2D(curve,vec2(clamp((grey+16.)/24.,0.,1.),.5)).r;
 vec3 chroma=clamp(a/(Y+.000033),0.,6.8);
 float sat=.889-.896*max(film-.68,0.)-.027*wi;
 sat-=clamp((chroma.b-chroma.g)*.116,0.,.118)+clamp((chroma.r-chroma.g)*.038,0.,.079);
 vec3 rgb=1.+sat*(sqrt(chroma+.001)-1.);
 rgb=(rgb+1.-luma(rgb))*film;
 float peak=max(max(rgb.r,rgb.g),rgb.b);
 float compress=1.-clamp((peak-.907)/(peak-film+.0002),0.,1.)*clamp((peak-.923)*3.4,0.,1.)*.86;
 rgb=film+compress*(rgb-film);
 rgb+=max(0.,.46-film)*vec3(.002,.004,.012);
 rgb+=(noise(gl_FragCoord.xy+fract(time)*43.)-.5)*.009;
 gl_FragColor=vec4(clamp(rgb,0.,1.),1.);
}
`
