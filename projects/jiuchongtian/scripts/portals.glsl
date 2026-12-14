#version 330
in vec2 uv;
out vec4 outColor;
uniform sampler2D before,beyond,depthRGB,noiseMap,sword,stableBlade;
uniform vec2 center;
uniform mat3 basis;
uniform vec3 origin;
uniform float dt;
uniform int realm;
const vec2 aspect=vec2(1.77777778,1.);
const vec3 gold=vec3(1.,.65,.25);
const float tau=6.2831853;
float halo(float x,float w){x/=w;return 1./(1.+x*x);}
float cycle(float x){return abs(fract(x+.5)-.5);}
vec3 tunnel(float r,float a,float t,vec3 hue,vec3 shade){
    // Ray/cylinder intersection. A second, faster particle shell gives parallax.
    float z=.24/max(r,.08);
    float u=a+.068*z+.026*t+.008*sin(3.*z-1.2*t);
    float d=z+1.42*t;
    vec3 fog=textureLod(noiseMap,vec2(.17*d,2.*u),.9).rgb;
    vec3 gas=textureLod(noiseMap,vec2(.28*d,3.*u+.19*fog.r),.7).rgb;
    vec3 silk=textureLod(noiseMap,vec2(.042*d,5.*u+.008*gas.r),.45).rgb;
    float light=smoothstep(.25,.93,.47*fog.g+.37*gas.r+.39*silk.g);
    vec3 c=shade*(.28+.8*gas.g)+hue*(.052+.37*light+.081*silk.r);
    float curl=u+.004*sin(43.98*u+z*2.)+.0018*sin(81.68*u+6.*z);
    float threads=pow(smoothstep(.55,.96,silk.g),2.);
    c+=threads*(hue+.27)*.45;
    float vein=cycle(9.*curl);
    c+=halo(vein,.032)*(.2+.57*fog.r)*mix(hue,gold,smoothstep(.33,.69,gas.r));
    c+=halo(cycle(18.*curl+.14),.012)*.47*gold;
    float band=cycle(1.23*d+.012*sin(tau*8.*u));
    c+=halo(band,.047)*hue*.18;
    c+=halo(band,.008)*gold*(.13+.45*smoothstep(.31,.69,gas.g));
    for(int i=0;i<2;i++){
        float f=float(i);
        float lane=a*(163.+94.*f)+t*(2.-4.*f)+.72*z;
        float seed=fract(52.371*sin(floor(lane)*32.79));
        float y=cycle(z*(1.1+.5*seed)+t*(1.96+.68*f)+seed*18.);
        float l=halo(fract(lane)-.5,.047+.018*f)*halo(y,.042+.057*seed);
        c+=smoothstep(.25,.8,seed)*l*mix(vec3(1.28,1.25,.99),hue+.43,f);
    }
    return c;
}
void main(){
    float rise=smoothstep(-1.6,-1.02,dt);
    float enter=smoothstep(-.54,-.18,dt);
    float leave=smoothstep(1.09,1.3,dt);
    vec2 pivot=mix(center,vec2(.5),enter);
    vec2 p=(uv-pivot)*aspect;
    float r=max(length(p),.00001);
    float a=atan(p.y,p.x)/tau;
    vec2 ray=p/r/aspect;
    vec3 dir=basis*vec3(uv*2.-1.,1.);
    float hit=-origin.y/(abs(dir.y)<.00001?.00001:dir.y);
    float shell=hit>0.?length((origin+dir*hit).xz):4.;
    float edge=mix(shell-.918,-1.,enter);
    float activeGate=rise*(1.-smoothstep(-.022,.02,edge));
    vec3 hue=realm==0?vec3(.15,.9,.8):realm==1?vec3(.46,.75,1.):
             realm==2?vec3(.65,.45,1.):vec3(.18,.59,1.);
    vec3 shade=realm==0?vec3(.016,.071,.15):realm==1?vec3(.052,.084,.19):
               realm==2?vec3(.095,.032,.22):vec3(.045,.036,.18);
    float lens=halo(edge,.24)*rise*(1.-enter);
    vec2 warp=ray*(.018+.009*sin(26.*edge+dt*11.-a*tau*4.))*lens;
    float depth=texture(depthRGB,uv).a;
    float foreground=(1.-smoothstep(3.,13.,depth))*(1.-smoothstep(-.74,-.3,dt));
    vec3 base=texture(before,uv).rgb;
    vec3 world=texture(before,uv+warp*(1.-foreground)).rgb;
    float exitSize=.155+.038*smoothstep(-1.34,-.77,dt)-.055*smoothstep(-.68,-.05,dt)
                  +.087*smoothstep(-.06,.64,dt)+.99*pow(smoothstep(.12,1.46,dt),2.);
    float lip=r-exitSize;
    float glow=halo(lip,.035);
    float zoom=1.+1.12*(1.-smoothstep(.142,.454,exitSize));
    vec2 dst=.5+(uv-pivot)*zoom-ray*glow*.023;
    vec3 view=texture(beyond,dst).rgb*(.85+.15*smoothstep(.22,.56,exitSize));
    float spin=(realm==1||realm==3)?-1.:1.;
    vec3 tube=tunnel(r,a*spin+.137*float(realm),dt+.347*float(realm),hue,shade);
    float ticks=cycle((a-.057*dt)*64.);
    float jewel=cycle((a-.057*dt)*8.)*.46+abs(lip-.021);
    tube+=gold*(halo(ticks,.064)*(1.-smoothstep(.007,.013,abs(lip-.019)))+
                halo(jewel-.012,.0018)+halo(lip-.036,.0016)*.71);
    vec3 portal=mix(view,tube,smoothstep(-.007,.014,lip));
    portal+=glow*(hue*.29+.064)+gold*halo(lip,.003)*.83;
    portal+=.062*hue*halo(lip,.11);
    // Gold filaments continue the two guide rails towards the opening.
    float rail=abs(abs(p.x)*.58-p.y-.021*sin(4.*r+dt*3.));
    float rails=smoothstep(-.77,-.36,dt)*(1.-smoothstep(.4,.94,dt))*smoothstep(.02,.22,lip);
    portal+=rails*gold*(halo(rail,.0024)*.89+halo(rail,.018)*.26+halo(rail-.024*r,.0015)*.81);
    portal-=max(portal-.81,vec3(0.))*.67;
    vec3 c=mix(world,portal,activeGate);
    c+=rise*(1.-enter)*(gold*halo(edge,.016)+hue*.38*halo(edge,.095));
    c=mix(c,base,foreground);
    c=mix(c,base,leave);
    float blade=texture(sword,uv).r;
    float inside=smoothstep(-.59,-.12,dt)*(1.-smoothstep(.09,.86,dt));
    vec3 reflected=mix(base,texture(stableBlade,uv).rgb*.74+hue*.19,inside);
    outColor=vec4(mix(c,reflected,blade),1.);
}
