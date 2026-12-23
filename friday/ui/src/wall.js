// A wall of pins that rise and fall on springs. Heights are worked out here; the graphics card draws light and shadow.
import * as T from 'three';
import {RoomEnvironment} from 'three/examples/jsm/environments/RoomEnvironment.js';

function pinShape(){const a=.482,b=.425,e=.06,d=-9,P=[],N=[],q=(p,n)=>{for(const i of[0,1,2,0,2,3]){P.push(...p[i]);N.push(...n)}};
 q([[-b,0,b],[b,0,b],[b,0,-b],[-b,0,-b]],[0,1,0]);
 for(let i=0;i<4;i++){const c=Math.round(Math.cos(i*Math.PI/2)),s=Math.round(Math.sin(i*Math.PI/2)),r=(x,y,z)=>[x*c+z*s,y,-x*s+z*c],n=.707;
  q([r(-a,-e,a),r(a,-e,a),r(b,0,b),r(-b,0,b)],r(0,n,n));q([r(-a,d,a),r(a,d,a),r(a,-e,a),r(-a,-e,a)],r(0,0,1))}
 const g=new T.InstancedBufferGeometry;g.setAttribute('position',new T.Float32BufferAttribute(P,3));g.setAttribute('normal',new T.Float32BufferAttribute(N,3));return g}

export class Wall{
 constructor(canvas,{cols,rows,shadow=2048,fov=30}){Object.assign(this,{cols,rows,n:cols*rows});
  const r=this.r=new T.WebGLRenderer({canvas,antialias:true,powerPreference:'high-performance',preserveDrawingBuffer:true});r.shadowMap.enabled=true;r.shadowMap.type=T.PCFShadowMap;r.toneMapping=T.ACESFilmicToneMapping;r.toneMappingExposure=1.05;
  const s=this.scene=new T.Scene;s.fog=new T.Fog(0,cols*.86,cols*1.35);s.background=new T.Color;const pm=new T.PMREMGenerator(r);s.environment=pm.fromScene(new RoomEnvironment,.04).texture;s.environmentIntensity=.3;
  this.cam=new T.PerspectiveCamera(fov,1,1,cols*4);this.eye=new T.Vector3(0,cols*.68,cols*.44);this.look=new T.Vector3;this.eyeTo=this.eye.clone();this.lookTo=this.look.clone();
  const sun=this.sun=new T.DirectionalLight(0xffffff,3.5);sun.position.set(-cols*.52,cols*.42,-cols*.3);sun.castShadow=true;sun.shadow.mapSize.set(shadow,shadow);const c=sun.shadow.camera,k=cols*.56;c.left=-k;c.right=k;c.top=k;c.bottom=-k;c.near=1;c.far=cols*2;sun.shadow.bias=-.0006;sun.shadow.normalBias=.06;sun.shadow.radius=2.5;s.add(sun);
  const fill=new T.DirectionalLight(0xffffff,.5);fill.position.set(cols*.5,cols*.5,cols*.5);s.add(fill);
  const U=this.U={bA:{value:new T.Color},tA:{value:new T.Color},bB:{value:new T.Color},tB:{value:new T.Color},front:{value:1e3},peak:{value:5},half_:{value:new T.Vector2(cols/2,rows/2)}};
  const move=m=>{m.onBeforeCompile=o=>{Object.assign(o.uniforms,U);o.vertexShader='attribute float aH;varying float vH,vY,vR,vE;uniform vec2 half_;\n'+o.vertexShader.replace('#include <begin_vertex>','#include <begin_vertex>\n vY=position.y;transformed.y+=aH;vH=aH;vR=length(instanceMatrix[3].xz);vE=max(abs(instanceMatrix[3].x)/half_.x,abs(instanceMatrix[3].z)/half_.y);');
   o.fragmentShader='varying float vH,vY,vR,vE;uniform vec3 bA,tA,bB,tB;uniform float front,peak;\n'+o.fragmentShader.replace('#include <color_fragment>','#include <color_fragment>\n float up=smoothstep(.22,.8,vH/peak);vec3 one=mix(bA,tA,up),two=mix(bB,tB,up);diffuseColor.rgb=mix(two,one,step(front,vR))*mix(.34,1.,exp(min(vY+.1,0.)*.42))*mix(1.,.5,smoothstep(.1,.95,vE));').replace('#include <fog_fragment>','float ff=max(smoothstep(fogNear,fogFar,vFogDepth),smoothstep(.62,.97,vE));gl_FragColor.rgb=mix(gl_FragColor.rgb,fogColor,ff);')};return m};
  const mesh=this.mesh=new T.InstancedMesh(pinShape(),move(new T.MeshStandardMaterial({roughness:.46,metalness:0})),this.n);mesh.customDepthMaterial=move(new T.MeshDepthMaterial({depthPacking:T.RGBADepthPacking}));mesh.customDepthMaterial.onBeforeCompile=o=>{o.vertexShader='attribute float aH;\n'+o.vertexShader.replace('#include <begin_vertex>','#include <begin_vertex>\n transformed.y+=aH;')};
  mesh.castShadow=mesh.receiveShadow=true;mesh.frustumCulled=false;this.x=new Float32Array(this.n);this.z=new Float32Array(this.n);this.d=new Float32Array(this.n);this.soft=new Float32Array(this.n);const M=new T.Matrix4;
  for(let i=0;i<this.n;i++){const x=i%cols-(cols-1)/2,z=(i/cols|0)-(rows-1)/2;this.x[i]=x;this.z[i]=z;this.d[i]=Math.hypot(x,z);this.soft[i]=.85+.3*((Math.sin(i*12.9898)*43758.5)%1+1)%1;mesh.setMatrixAt(i,M.makeTranslation(x,0,z))}
  this.live=this.state();this.attr=new T.InstancedBufferAttribute(new Float32Array(this.n),1);this.attr.setUsage(T.DynamicDrawUsage);mesh.geometry.setAttribute('aH',this.attr);s.add(mesh);this.ray=new T.Raycaster;this.plane=new T.Plane(new T.Vector3(0,1,0),0);this.pt=new T.Vector3;this.shift=0;this.shiftTo=0}
 state(){return{h:new Float32Array(this.n),v:new Float32Array(this.n),shape:new Float32Array(this.n),next:new Float32Array(this.n),since:9,t:0}}
 // draw(ctx) paints white on black in units of pins, with the middle of the wall at 0,0
 relief(draw,st=this.live,atOnce){const{cols,rows}=this,q=4,c=this.pad??=Object.assign(document.createElement('canvas'),{width:cols*q,height:rows*q}),x=this.ctx??=c.getContext('2d',{willReadFrequently:true});x.setTransform(1,0,0,1,0,0);x.fillStyle='#000';x.fillRect(0,0,c.width,c.height);x.setTransform(q,0,0,q,cols*q/2,rows*q/2);x.fillStyle=x.strokeStyle='#fff';x.lineCap=x.lineJoin='round';draw(x);
  const D=x.getImageData(0,0,c.width,c.height).data;for(let i=0;i<this.n;i++)st.shape[i]=0+(st.since<9?st.shape[i]:st.next[i]);
  for(let i=0;i<this.n;i++){const cx=(i%cols)*q,cy=(i/cols|0)*q;let a=0;for(let y=0;y<q;y++)for(let z=0;z<q;z++)a+=D[((cy+y)*c.width+cx+z)*4];st.next[i]=a/(255*q*q)}st.since=atOnce?9:0}
 // live(i,x,z,d,t) gives extra height; amount scales the relief
 step(dt,live,amount=5,st=this.live,poke){st.since+=dt;st.t+=dt;const{h,v,shape,next}=st,{x,z,d,soft}=this,t=st.t,s=st.since;let most=0;for(let i=0;i<this.n;i++){const front=s*95-d[i];if(front>0)shape[i]=next[i];let to=shape[i]*amount+(live?live(i,x[i],z[i],d[i],t):0);if(s<2&&front>0&&front<9)to+=1.5*Math.sin(front/9*3.14159);if(poke){const a=x[i]-poke.x,b=z[i]-poke.z,e=a*a+b*b;if(e<90)to+=poke.k*Math.exp(-e/22)}
   const k=150*soft[i];v[i]+=((to-h[i])*k-v[i]*17)*dt;h[i]+=v[i]*dt;const m=Math.abs(v[i]);if(m>most)most=m}return most}
 colours(base,top,far,now){const U=this.U;if(!now){U.bA.value.copy(U.bB.value);U.tA.value.copy(U.tB.value)}else{U.bA.value.set(base);U.tA.value.set(top)}U.bB.value.set(base);U.tB.value.set(top);U.front.value=now?1e3:0;this.farTo=new T.Color(far);if(now){this.scene.background.copy(this.farTo);this.scene.fog.color.copy(this.farTo)}}
 size(w,h,ratio){if(this.w!=w||this.hh!=h||this.ratio!=ratio){this.w=w;this.hh=h;this.ratio=ratio;this.r.setPixelRatio(ratio);this.r.setSize(w,h,false);this.cam.aspect=w/h}}
 under(nx,ny){this.ray.setFromCamera({x:nx,y:ny},this.cam);return this.ray.ray.intersectPlane(this.plane,this.pt)}
 draw(dt,st=this.live,lean=[0,0],ease=3.2){const e=1-Math.exp(-dt*ease);this.eye.lerp(this.eyeTo,e);this.look.lerp(this.lookTo,e);this.shift+=(this.shiftTo-this.shift)*(1-Math.exp(-dt*5));
  if(this.U.front.value<999)this.U.front.value=this.U.front.value>this.cols?1e3:this.U.front.value+dt*110;if(this.farTo){this.scene.background.lerp(this.farTo,e*1.4>1?1:e*1.4);this.scene.fog.color.copy(this.scene.background)}
  const c=this.cam;c.position.set(this.eye.x+lean[0]*this.cols*.045,this.eye.y,this.eye.z+lean[1]*this.cols*.03);c.lookAt(this.look);c.setViewOffset(this.w,this.hh,-this.shift,0,this.w,this.hh);this.attr.array.set(st.h);this.attr.needsUpdate=true;this.r.render(this.scene,c)}
}
window.Wall=Wall;
