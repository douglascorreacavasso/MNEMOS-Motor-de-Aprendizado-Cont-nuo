
"use strict";
const {ReceiverNeural}=require("./receiver-neural.cjs");
const lab=require("./planning/R17/motores/laboratory.js");
const features=["train_size","minority_ratio","feature_count","sample_ratio","update_ratio","dev_balanced","interleave","epoch_ratio"];
let raw="";
process.stdin.setEncoding("utf8");process.stdin.on("data",x=>{raw+=x;if(raw.length>2097152)process.exit(2)});
process.stdin.on("end",()=>{
 try{
 const q=JSON.parse(raw),by=new Map(q.evidence.map(e=>[e.receipt,e]));
 const verify=e=>{const x=by.get(e.receipt);return !!x&&x.cycle===e.cycle&&x.y===e.y&&JSON.stringify(x.x)===JSON.stringify(e.x)};
 const n=new ReceiverNeural(lab,{receiver:"mnemos",project:q.project,features,verify,saved:q.saved});
 const e=q.evidence.at(-1);
 if(e)n.observe({receiver:"mnemos",project:q.project,schema:n.schema,...e});
 const result=n.train();
 console.log(JSON.stringify({ok:true,state:n.export(),result}));
 }catch(e){console.log(JSON.stringify({ok:false,error:String(e.message)}));process.exitCode=1}
});

