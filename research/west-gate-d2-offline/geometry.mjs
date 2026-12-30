// Fixed nominal placement for Issue #67, not a geodetic field survey.
export const E=-191, N=-35, H=548.6599731445312, assemblyY=.2;
export const assetOrigin=Object.freeze([44862.121277226666,-93478.07235405142,0]);
export const frontStation=Object.freeze({eye:[-195,548.3800048828125+1.7,35], target:[-191,548.3800048828125+1.7,35], fov:60});
export const yamanaka='b1891f33553f4c38815b3adb31984a8432831481';
export const castle='c2f2ed8f5170d372208d739276eb0bca4d5c110a';
export const manifestLock=Object.freeze({sha256:'c07d9e1c9153fbe2a2b3c4e01d3d13ccd564fd71fd91a5238d424996a794c43b',sizeBytes:64825});
export const castleTree='a1a81970fda151a06a2748c540d9a1339b826bfb';
export function assemblyToLocal([x,y,z]) {
  return [E+y-assemblyY,N-x,H+z];
}
export function localToRender([e,n,h]) {return [e,h,-n];}
export function localToProjected([e,n,h]) {return [e+assetOrigin[0],n+assetOrigin[1],h+assetOrigin[2]];}
export function cadToAssembly([x,y,z]) {return [x/1000,y/1000,z/1000];}
export function glbToAssembly([x,y,z]) {return [x,-z,y];}
export function rotate([x,y,z],q) {
  if(!Number.isInteger(q)||q<0||q>3) throw Error('invalid quarter turn');
  return [[x,y,z],[-y,x,z],[-x,-y,z],[y,-x,z]][q].map(v=>v===0?0:v);
}
export function instancePoint(glb,instance) {
  return localToRender(assemblyToLocal(rotate(glbToAssembly(glb),instance.yaw_quarters).map((v,i)=>v+instance.translation_m[i])));
}
