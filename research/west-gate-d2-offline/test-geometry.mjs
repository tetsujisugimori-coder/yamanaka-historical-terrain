import {test} from 'node:test';
import {deepEqual,equal,throws,ok} from 'node:assert/strict';
import {assemblyToLocal,cadToAssembly,glbToAssembly,localToProjected,localToRender,instancePoint,rotate} from './geometry.mjs';
const close=(a,b)=>ok(Math.abs(a-b)<1e-9,a+' vs '+b);
test('basis & CAD axes, mm to m, and GLB Y-up are independent',()=>{
  deepEqual(cadToAssembly([1000,2000,3000]),[1,2,3]);
  deepEqual(glbToAssembly([1,3,-2]),[1,2,3]);
  deepEqual(localToRender([-191,-35,548]),[-191,548,35]);
  deepEqual(rotate([1,2,3],1),[-2,1,3]);
  deepEqual(rotate([1,2,3],3),[2,-1,3]);
  throws(()=>rotate([1,2,3],4));
});
test('D2 fixed positions span 4.6m and DO NOT snap inward to C',()=>{
  const l=assemblyToLocal([-2.3,.2,0]),r=assemblyToLocal([2.3,.2,0]);
  close(l[0],-191);close(r[0],-191);
  close(l[1],-32.7);close(r[1],-37.3);close(l[1]-r[1],4.6);
  close(l[1]-(-32.9),.2);close((-37.1)-r[1],.2);
  close(l[2],548.6599731445312);
  const [e,n,h]=localToProjected(assemblyToLocal([0,.2,0]));
  close(e,44671.121277226666);close(n,-93513.07235405142);close(h,548.6599731445312);
});
test('instance local rotation happens before placement and coordinate conversion',()=>{
  const [e,h,s]=instancePoint([0,1,-1],{translation_m:[-2.3,.2,0],yaw_quarters:1});
  close(e,-191);close(h,549.6599731445312);close(s,31.7);
});
