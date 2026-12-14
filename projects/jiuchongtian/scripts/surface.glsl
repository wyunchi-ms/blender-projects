#version 330
in vec3 world, normal;
in float glow;
flat in int id;
uniform float tm,storm,dusk;
uniform vec3 eye;
uniform sampler2D textureMap;
uniform vec3 palette[48];
out vec4 result;
const vec3 sun=vec3(-.423,.872,.24);
void main(){
    vec3 N=normalize(normal);
    vec3 V=eye-world;
    float range=length(V);
    V/=range;
    if(dot(N,V)<0.)N=-N;
    vec3 c=palette[clamp(id,0,47)];
    float metal=.025;
    vec3 col;
    if(id==20||id==30){
        vec2 q=vec2(world.x+world.y*.791,world.z*.39-world.y*.08)*.033;
        vec4 a=texture(textureMap,q);
        vec4 b=texture(textureMap,vec2(world.y-world.x*.63,world.z)*.14);
        float moss=smoothstep(.57,1.,a.b*.8+N.z*.63+.138*b.r);
        float strata=smoothstep(.23,.84,a.g*.65+b.g*.37);
        c=mix(vec3(.012,.016,.019),vec3(.27,.244,.194),strata);
        c*=.55+b.b*.86;
        c=mix(c,vec3(.039,.080,.029)*(.68+b.b),moss);
        N=normalize(N+.51*(b.xyz-.5));
    }else if(id==35){
        vec4 b=texture(textureMap,world.xy*vec2(.033,.122)+vec2(.0,.025*tm));
        N=normalize(vec3((b.rg-.5)*vec2(.23,.31),1));
        c=vec3(.005,.064,.082);
        float fr=pow(1.-abs(dot(V,N)),4.);
        c+=vec3(.51,.67,.73)*(.025+.23*fr);
        metal=1.;
    }else if(id==34){
        c*=.4+1.3*texture(textureMap,vec2((world.x+world.y)*.34,world.z*.012+tm*.5)).b;
    }else if(id==33||id==37||id==25||id==4){
        metal=id==4?.24:.79;
        c*=.62+.66*texture(textureMap,(world.xz+world.y*.32)*.15).b;
    }else if(id>=9&&id<=17){
        c*=.56+texture(textureMap,(world.xz+world.y*.4)*.25).r;
        metal=.29;
    }
    float diff=max(0.,dot(N,sun));
    float key=max(dot(N,vec3(.71,-.42,.51)),0.);
    vec3 light=mix(vec3(.29,.431,.56)+key*vec3(.41,.47,.52)+vec3(2.8,1.81,.85)*diff,
        vec3(.146,.191,.432)+vec3(.23,.22,.62)*key+vec3(.4,.45,1.)*diff,storm);
    col=c*light*(.8+.2*N.z);
    float ref=max(0.,dot(reflect(V,N),-sun));
    col+=vec3(1.,.72,.37)*pow(ref,mix(18.,120.,metal))*metal*(1.-.6*storm)*4.;
    col+=pow(1.-max(0.,dot(V,N)),3.)*metal*vec3(.29,.46,.52);
    if(id==3)col=vec3(4.,2.8,9.);
    if(id==18)col=vec3(1.35,.48,.11);
    if(id==19)col=vec3(.016,1.32,1.33);
    if(id==23||id==24)col=vec3(4.,1.23,.136);
    if(id==32||id==36)col=(id==32?vec3(5.,1.87,.32):vec3(3.66,1.1,.22))*glow;
    result=vec4(col,range);
}
