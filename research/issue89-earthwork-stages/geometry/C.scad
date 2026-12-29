// Synthetic excavation void (not a historical or safety model). Units mm.
L=20000.0; W=8000.0; D=2000.0; side=1500.0;
H=650.0; crest=350.0; toe=1050.0;
ribs=[5000.0, 10000.0, 15000.0]; eps=1;
module prism(pts,len) { rotate([90,0,0]) linear_extrude(height=len,center=true) polygon(pts); }
module rib(length) { prism([[-toe/2,-D-eps],[toe/2,-D-eps],[toe/2,-D],[crest/2,-D+H],[-crest/2,-D+H],[-toe/2,-D]], length); }
difference() {
  translate([L/2,0,0]) rotate([0,0,90])
    prism([[-W/2,0],[W/2,0],[W/2-side,-D],[-W/2+side,-D]],L);
  for (x=ribs) translate([x,0,0]) rib(W+2*eps);
  translate([L/2,0,0]) rotate([0,0,90]) rib(L+2*eps);
}
