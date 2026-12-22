/* Extract predecision geometry from pinned original ORIGAMI code; target from existing soltas audit. */
const cp=require('node:child_process'),vm=require('node:vm');
const dir=process.argv[2],rev='c6d26d7df8c22c0488c831f4afeea99caf8f5c5a';
const code=cp.execFileSync('git',['-C',dir,'show',rev+':js/popup180.js'],{encoding:'utf8'});
const c=vm.createContext({module:{exports:{}}});vm.runInContext(code,c);const P=c.module.exports;
const area=p=>Math.abs(p.reduce((a,q,i)=>{let r=p[(i+1)%p.length];return a+q[0]*r[1]-q[1]*r[0]},0))/2;
const bounds=p=>[Math.max(...p.map(q=>q[0]))-Math.min(...p.map(q=>q[0])),Math.max(...p.map(q=>q[1]))-Math.min(...p.map(q=>q[1]))];
const rows=[];
for(const [model,m]of Object.entries(P.MODELOS)){
 const pieces=m.p();
 for(const child of pieces.filter(p=>p.pai!=null&&!p.fatias)){
  const parent=pieces.find(p=>p.id===child.pai);if(!parent||!child.forma||!parent.forma)continue;
  const h=Math.max(...parent.forma.map(q=>q[0])),pb=bounds(parent.forma),cb=bounds(child.forma);if(!(h>0&&pb[1]>0&&area(parent.forma)>0))continue;
  for(const t of [null,-1.2,-.8,-.5,0,.5,.8,1.2]){
   const y=t===null?child.y0:t*h, scene=pieces.map(p=>p.id===child.id?{...p,y0:y}:p);
   const x={posicao:y/h,aspecto_pai:Math.min(4,pb[1]/h),altura_filho:Math.min(4,cb[0]/h),largura_filho:Math.min(4,cb[1]/pb[1]),area_relativa:Math.min(4,area(child.forma)/area(parent.forma)),cola_e:(child.aE??child.a)/90,cola_d:(child.aD??child.a)/90,vinco_e:(child.phiE??child.phi)/90,vinco_d:(child.phiD??child.phi)/90,complexidade:Math.min(4,parent.forma.length/40),direcao:child.dir||1};
   if(Object.values(x).some(v=>!Number.isFinite(v)))continue;
   const yloose=P.soltas(scene).some(p=>p.id===child.id);
   rows.push({group:model,id:model+':'+child.id+':'+String(t),x,y:Number(yloose),perturbado:t!==null});
  }
 }
}
console.log(JSON.stringify({rev,rows}));
