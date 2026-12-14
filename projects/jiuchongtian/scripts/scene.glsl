#version 330
in vec3 p;
in vec3 n;
in float index;
in mat4 model;
out vec3 world,normal;
flat out int id;
out float glow;
uniform mat4 screen;
uniform vec3 eye;
uniform int kind;
uniform float wave;
void main(){
  vec3 point=p;
  id=int(index+0.5);
  normal=normalize(mat3(model)*n+vec3(.000001));
  if(kind==2){
    float t=clamp((p.y-26.)/64.,0.,1.);
    point.xz+=wave*t*vec2(8.*sin(11.*t),6.*sin(9.*t));
  }
  world=(model*vec4(point,1.)).xyz;
  glow=1.;
  if(kind==1){
    float d=length(world-eye);
    world+=normal*min(.084,d*.00085);
    glow=1./(1.+d*.052);
  }
  gl_Position=screen*vec4(world,1.);
}
