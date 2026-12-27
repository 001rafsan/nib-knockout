import * as THREE from 'three';
// Sky dome that samples an equirect strip (elevations +52 to -38 degrees) stored as sRGB( L / range )
export function backdrop(map, tint, range, c) {
  map.wrapS = THREE.RepeatWrapping; map.generateMipmaps = false; map.minFilter = THREE.LinearFilter; const lo = ((90 - 52) / 180).toFixed(6), sp = (90 / 180).toFixed(6);
  const m = new THREE.ShaderMaterial({ side: THREE.BackSide, depthWrite: false, uniforms: { map: { value: map }, tint, c: { value: c } }, vertexShader: 'varying vec3 vP; void main(){ vP=(modelMatrix*vec4(position,1.)).xyz; gl_Position=projectionMatrix*viewMatrix*vec4(vP,1.); gl_Position.z=gl_Position.w*.99999; }',
    fragmentShader: `uniform sampler2D map; uniform vec3 tint,c; varying vec3 vP;
    void main(){ vec3 d=normalize(vP-c); float v=.5-asin(clamp(d.y,-1.,1.))/3.14159265; v=(v-${lo})/${sp}; vec2 uv=vec2(atan(d.z,d.x)/6.2831853+.5,1.-clamp(v,.002,.998));
      gl_FragColor=vec4(textureGrad(map,uv,vec2(.0002,0.),vec2(0.,.0008)).rgb*${range.toFixed(3)}*tint,1.);
      #include <tonemapping_fragment>
      #include <colorspace_fragment>
    }` });
  const d = new THREE.Mesh(new THREE.SphereGeometry(55, 48, 24), m); d.renderOrder = -10; d.frustumCulled = false; return d;
}
