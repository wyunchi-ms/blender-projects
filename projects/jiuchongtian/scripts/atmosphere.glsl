#version 330
in vec2 uv;
uniform sampler2D img,textureMap;
uniform mat3 rays;
uniform vec3 eye;
uniform float tm,storm,dusk,portal,velocity;
uniform int realm;
out vec4 outColor;
const vec3 sun=vec3(-.423,.872,.24);
vec3 grade(vec3 v){
  v=max(v,vec3(0.));
  vec3 x=(v*(2.21*v+.058))/(v*(2.13*v+.83)+.179);
  return sqrt(clamp(x,0.,1.));
}
float cloud(float y,float a,float b){
  return smoothstep(a,a+52.,y)*(1.-smoothstep(b-52.,b,y));
}
void main(){
   vec3 D=normalize(rays*vec3(uv*2.-1.,1.));
   vec4 data=texture(img,uv);
   float d=data.a;
   vec3 C=data.rgb;
   float dsun=length(sun-D);
   float sunGlow=1./(1.+dsun*dsun*9.);
   vec3 fog=mix(vec3(.258,.488,.59),vec3(.92,.57,.32),dusk)+sunGlow*vec3(1.54,.86,.39);
   fog=mix(fog,vec3(.066,.062,.175)+vec3(.07,.059,.126)*sunGlow,storm);
   if (realm==1)fog=mix(fog,vec3(.16,.54,.58),.37);
   if (realm==2)fog=mix(fog,vec3(.21,.073,.35),.47);
   if (d>=1999.){
       vec2 v=D.xy/max(D.z+.10,.053)*vec2(.15,.27);
       vec4 tex=texture(textureMap,v+vec2(tm*.0013,0.));
       float aa=smoothstep(.335,.849,tex.b);
       C=mix(vec3(1.22,1.26,1.14),vec3(.044,.211,.333),smoothstep(-.03,.67,D.z));
       C=mix(C,mix(vec3(.29,.43,.51),vec3(2.1,1.72,1.31),tex.g),aa);
       C+=vec3(1.,.586,.237)*(.078/(.007+dsun*dsun)+7.*(1.-smoothstep(.021,.026,dsun)));
       C=mix(C,mix(vec3(.01,.015,.05),vec3(.24,.21,.43),tex.g*tex.g),storm);
       C=mix(fog,C,smoothstep(-.015,.178,D.z));
       if(realm>0){
          float v=length(D-normalize(vec3(-.46,.87,.21)));
          vec3 star=vec3(.94,.82,.54)*(1.-smoothstep(.0,.002,abs(v-.218)));
          vec3 glow=vec3(.21,.81,.97)*.009/max(.021,abs(v-.218));
          C+=star+glow;
          if(realm==2){
              vec3 hash=floor(D*218.);
              float seed=fract(sin(dot(hash,vec3(24.29,67.91,31.63)))*748.11);
              C+=step(.997,seed)*vec3(.72,.63,.96);
          }
       }
   }else{
       float a=1.-exp(-pow(d*(.00325+.00145*clamp((68.-(eye.z+D.z*d))*.018,0.,1.)),1.71));
       C=mix(C,fog,a);
   }
   // Approximate the cloud banks with depth-tested atmospheric layers.
   float haze=0.;vec3 clouds=vec3(0.);
   for(int i=0;i<9;i++){
      float u=(float(i)+.5)/9.;
      float len=u*min(211.,d);
      vec3 p=eye+len*D;
      float a=cloud(p.y,-225.,292.),b=cloud(p.y,508.,894.),c=cloud(p.y,1002.,1563.),e=cloud(p.y,2240.,2708.);
      if(realm>0) {a=0.;b=0.;c=0.;e=0.;}
      float cover=a+b+c+e;
      float base=a*52.+b*55.+c*(-6.)+e*202.;
      float rise=(p.z-base)/mix(33.,56.,e);
      if (realm==1){cover=.62;rise=(p.z+4.)/23.;}
      if (realm==2){cover=.75;rise=(p.z-7.)/38.;}
      if(abs(rise)<1.55&&cover>.01){
         vec2 v=(p.xy-vec2(.26*tm,0.))*.0065+vec2(.017,.007)*rise;
         vec4 noise=textureLod(textureMap,v,0.);
         vec4 curl=textureLod(textureMap,vec2(p.z*.013+p.y*.003-tm*.0008,p.x*.007+p.y*.004),.75);
         float cap=1.34*(noise.b-.47)+1.12*(curl.g-.5)-rise+.12;
         float rho=smoothstep(-.18,.52,cap)*smoothstep(-1.59,-.37,rise)*cover;
         float alpha=min(.92,rho*min(211.,d)*.0062)*smoothstep(5.,26.,len);
         vec3 mist=mix(vec3(.14,.238,.341),vec3(1.69,1.45,1.17),smoothstep(-.72,.61,rise+curl.b*.47-.53*cap));
         mist=mix(mist,fog,.22+len*.0025);
         clouds+=mist*alpha*(1.-haze);haze+=alpha*(1.-haze);
      }
   }
   C=C*(1.-haze)+clouds;
   vec2 sw=1./vec2(textureSize(img,0));
   vec3 bloom=vec3(0.);
   for(int i=0;i<4;i++){
      vec2 delta=vec2(i%2==0?1.:-1.,i<2?1.:-1.);
      bloom+=max(vec3(0.),texture(img,uv+delta*sw*1.3).rgb-1.32);
   }
   vec3 soft=vec3(0.);
   for(int i=0;i<4;i++){
      vec2 dx=(i==0?vec2(1,0):i==1?vec2(-1,0):i==2?vec2(0,1):vec2(0,-1))*sw;
      soft+=min(texture(img,uv+dx).rgb,vec3(1.5));
   }
   if(d<246.) C=mix(C,soft*.25,.26*(1.-haze)*(1.-smoothstep(40.,250.,d)));
   C+=bloom*.069;
   C*=1.-.79*dot(uv-.5,uv-.5);
   if(velocity>0.){
      vec2 radial=(uv-.5)*vec2(1.778,1.);
      float r=length(radial);
      float ang=atan(radial.y,radial.x);
      vec3 spark=textureLod(textureMap,vec2(.08*r-tm*.48,ang*.796),.75).rgb;
      float a=smoothstep(.51,.92,r)*smoothstep(.35,1.,velocity);
      C+=pow(smoothstep(.57,.93,spark.x),3.)*a*vec3(.43,.61,.76);
      C=mix(C,vec3(4.,2.87,1.55)+1.1*spark.b,portal*portal);
      C+=portal*vec3(.33,.78,.87)*(.14+spark.b)*1.3;
   }
   outColor=vec4(grade(C*.77),1.);
}
