import * as T from 'three'
// Emit at the two rings of impact points from the master scene. Time in seconds,
// lengths in metres. Seeded random so repeat captures are deterministic.
export function fountain(time: T.IUniform, pixelRatio: T.IUniform) {
  const points: number[] = [],
    motion: number[] = [],
    sizes: number[] = []
  let seed = 41708
  const rand = () => {
    seed = (1664525 * seed + 1013904223) >>> 0
    return seed / 4294967296
  }
  const add = (angle: number, radius: number, h: number, count: number, spread: number) => {
    for (let i = 0; i < count; i++) {
      let a = rand() * 2 * Math.PI,
        p = radius + (rand() - 0.5) * 0.049
      points.push(
        -2.65 + Math.cos(angle) * p + Math.cos(a) * 0.014,
        7.22 + Math.sin(angle) * p + Math.sin(a) * 0.014,
        -0.43 + h,
      )
      let speed = spread * (0.17 + 0.46 * rand())
      motion.push(Math.cos(a) * speed, Math.sin(a) * speed, spread * (0.44 + 0.76 * rand()), rand())
      sizes.push(0.0013 + 0.0031 * rand(), 0.24 + rand() * 0.24)
    }
  }
  for (let j = 0; j < 4; j++) add((j * Math.PI) / 2 + 0.33, 0.814, 0.416, 60, 1)
  for (let j = 0; j < 6; j++) add((j * Math.PI) / 3 + 0.19, 0.336, 1.193, 18, 0.68)
  const geo = new T.BufferGeometry()
  geo.setAttribute('position', new T.Float32BufferAttribute(points, 3))
  geo.setAttribute('ballistic', new T.Float32BufferAttribute(motion, 4))
  geo.setAttribute('drop', new T.Float32BufferAttribute(sizes, 2))
  geo.computeBoundingSphere()
  geo.boundingSphere!.radius += 0.36
  const mat = new T.ShaderMaterial({
    transparent: true,
    depthWrite: false,
    uniforms: { time, pixelRatio },
    vertexShader: `
    attribute vec4 ballistic;
    attribute vec2 drop;
    uniform float time,pixelRatio;
    varying float a;
    void main(){
      float t=fract(time/drop.y+ballistic.w)*drop.y;
      float end=ballistic.z/4.905;
      float grow=smoothstep(0.,.025,min(end-t,t));
      vec3 p=position+ballistic.xyz*t;
      p.z-=4.905*t*t;
      vec4 mv=viewMatrix*vec4(p,1.);
      gl_Position=projectionMatrix*mv;
      float size=pixelRatio*drop.x*grow/max(.01,-mv.z);
      gl_PointSize=clamp(size,1.,6.);
      a=clamp(size,.0,1.)*.54;
    }
    `,
    fragmentShader: `
    varying float a;
    void main(){
      float r=length(gl_PointCoord-.5);
      float fade=1.-smoothstep(.18,.5,r);
      gl_FragColor=vec4(.82,.80,.71,fade*a);
    }`,
  })
  const mist = new T.Points(geo, mat)
  mist.renderOrder = 5
  return mist
}
