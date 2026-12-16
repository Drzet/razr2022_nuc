// SPDX-License-Identifier: GPL-2.0-only
// Offline review oracle; no USB reader, source activation or boot command.
function privateDescriptorReview() {
  // Pure synthetic byte-array oracle; no host hardware or I/O.
  const PROFILE="N1_INDICATOR_DESCRIPTOR_PRIVATE_1209_0001_026DC943_V1";
  const RELEASE="7.3.0-rc6-uartdiag-gc16cf8c8efab";
  const PRODUCT="ONELI_NATIVE_PRIVATE_026dc943_V1";
  const WARNING="1209:0001 is a shared private in-house test ID, not universally unique. Never distribute, sell, manufacture or use outside private testing.";
  const equal=(a,b)=>Array.isArray(a)&&a.length===b.length&&a.every((x,i)=>Number.isInteger(x)&&x===b[i]);
  const keys=(a,b)=>a!==null&&typeof a==="object"&&Object.keys(a).sort().join(",")===Object.keys(b).sort().join(",");
  const str=s=>[2+2*s.length,3,...Array.from(s).flatMap(c=>[c.charCodeAt(0),0])];
  const DEV=[18,1,1,2,0xef,2,1,64,0x09,0x12,1,0,0,1,1,2,3,1];
  const QUAL=[10,6,1,2,0xef,2,1,64,1,0];
  const BOS=[5,15,12,0,1,7,16,2,6,0,0,0];
  const STRINGS={0:[4,3,9,4],1:str(""),2:str(PRODUCT),3:str(""),
    4:str("CDC Abstract Control Model (ACM)"),5:str("CDC ACM Data"),6:str("CDC Serial")};
  const config=(hs,n,i,o)=>[9,hs?2:7,75,0,2,1,0,0x80,1,
    8,11,0,2,2,2,1,6,
    9,4,0,0,1,2,2,1,4,
    5,0x24,0,0x10,1,5,0x24,1,0,1,4,0x24,2,2,5,0x24,6,0,1,
    7,5,n,3,10,0,hs?9:32,
    9,4,1,0,2,10,0,0,5,
    7,5,i,2,hs?0:64,hs?2:0,0,
    7,5,o,2,hs?0:64,hs?2:0,0];
  const validIn=n=>Number.isInteger(n)&&n>=0x81&&n<=0x8f;
  const validOut=n=>Number.isInteger(n)&&n>=1&&n<=15;
  // Deliberately HS-only. Unknown or unsupported dynamic fields fail closed;
  // only endpoint numbers are variable, with exact cross-speed consistency.
  function matches(d) {
    if(!keys(d,{speed:0,device:0,config:0,qualifier:0,other:0,bos:0,strings:0})||
       d.speed!==480||!equal(d.device,DEV)||!equal(d.qualifier,QUAL)||
       !equal(d.bos,BOS)||!keys(d.strings,STRINGS)||
       !Object.keys(STRINGS).every(k=>equal(d.strings[k],STRINGS[k]))||
       !Array.isArray(d.config)||d.config.length!==75)return false;
    const n=d.config[47],i=d.config[63],o=d.config[70];
    return validIn(n)&&validIn(i)&&validOut(o)&&n!==i&&
      equal(d.config,config(true,n,i,o))&&equal(d.other,config(false,n,i,o));
  }
  const flags={privateOnly:true,licenseConfirmed:true,exactEnabledImage:true,
    stockA:true,recoveryReady:true,operatorPresent:true,isolatedPort:true,
    noSerialProbe:true,inventoryComplete:true,powerReviewed:true};
  class Trial {
    constructor(port,fastbootEpoch){this.port=port;this.fb=fastbootEpoch;
      this.used=false;this.departed=false;this.positive=false;this.returned=false;
      this.stopped=false;this.manual=false;this.epoch=null;this.last=-1;}
    begin(p) {
      if(this.used||this.stopped)return false;
      if(!p||!keys(p,{...flags,sharedCount:0,profile:0,release:0})||
         !Object.keys(flags).every(k=>p[k]===true)||p.sharedCount!==0||
         p.profile!==PROFILE||p.release!==RELEASE||!this.port||!this.fb){
        this.stopped=true;return false;
      }
      this.used=true;return true;
    }
    event(e) {
      if(e?.kind==="manual"){this.manual=true;this.stopped=true;return;}
      if(this.stopped||!this.used)return;
      if(!e||!Number.isSafeInteger(e.seq)||e.seq<=this.last){this.positive=false;this.stopped=true;return;}
      this.last=e.seq;
      // An actual collision or competing enumeration invalidates attribution.
      if(e.kind==="collision"||e.kind==="unexpected"||
         !Number.isInteger(e.sharedCount)||e.sharedCount<0||e.sharedCount>1){
        this.positive=false;this.stopped=true;return;
      }
      if(e.kind==="timeout"||e.kind==="failed-return"){this.stopped=true;return;}
      if(e.port!==this.port||e.fresh!==true){this.positive=false;this.stopped=true;return;}
      if(e.kind==="departure"&&!this.departed&&e.epoch===this.fb&&e.sharedCount===0){
        this.departed=true;return;
      }
      if(e.kind==="descriptor"&&this.departed&&!this.positive&&!this.returned&&
         typeof e.epoch==="string"&&e.epoch.length>0&&e.epoch!==this.fb&&
         e.sharedCount===1&&e.complete===true&&matches(e.descriptor)){
        this.positive=true;this.epoch=e.epoch;return;
      }
      if(e.kind==="disconnect"&&this.positive&&e.epoch===this.epoch&&
         e.sharedCount===0&&!this.disconnected){
        this.disconnected=true;return;
      }
      if(e.kind==="stock-return"&&this.departed&&!this.returned&&e.sharedCount===0&&
         typeof e.epoch==="string"&&e.epoch.length>0&&e.epoch!==this.fb&&e.epoch!==this.epoch){
        this.returned=e.stockVerified===true;this.stopped=true;return;
      }
      this.positive=false;this.stopped=true;
    }
    outcome(){return {nativePositive:this.positive,stockVerified:this.returned,manual:this.manual,timing:"INCONCLUSIVE",stop:this.stopped};}
  }
  // Deterministic fixtures. All arrays are constructed here, never captured.
  const sample=(n=0x82,i=0x81,o=1)=>({speed:480,device:[...DEV],qualifier:[...QUAL],bos:[...BOS],
    config:config(true,n,i,o),other:config(false,n,i,o),strings:Object.fromEntries(Object.entries(STRINGS).map(([k,v])=>[k,[...v]]))});
  let count=0;const check=(ok,label)=>{if(!ok)throw Error(label);++count;};
  const good={...flags,sharedCount:0,profile:PROFILE,release:RELEASE};
  check(matches(sample()),"canonical sample");
  check(matches(sample(0x8f,0x83,7)),"valid variable endpoint allocation");
  for(const key of ["device","qualifier","bos","config","other"]){
    const data=sample()[key];for(let x=0;x<data.length;x++){
      let d=sample();d[key][x]^=1;
      // A mutation of one speed's endpoint number must fail consistency.
      check(!matches(d),key+" byte "+x);
    }
    let d=sample();d[key].pop();check(!matches(d),key+" truncated");
    d=sample();d[key].push(0);check(!matches(d),key+" trailing");
  }
  for(const key of Object.keys(STRINGS)){
    for(let x=0;x<STRINGS[key].length;x++){
      let d=sample();d.strings[key][x]^=1;check(!matches(d),"string "+key+" byte "+x);
    }
    let d=sample();delete d.strings[key];check(!matches(d),"missing string "+key);
  }
  for(const d of [sample(0x81,0x81,1),sample(0x80,0x81,1),sample(0x82,0x81,0),
      {...sample(),speed:12},{...sample(),extra:true}]){
    check(!matches(d),"invalid descriptor shape");
  }
  for(const k of Object.keys(flags)){let t=new Trial("p","fb");check(!t.begin({...good,[k]:false})&&t.stopped,"preflight "+k);}
  for(const bad of [{sharedCount:1},{sharedCount:2},{sharedCount:-1},{sharedCount:null},{profile:"fixture"},{release:"old"}]){
    let t=new Trial("p","fb");check(!t.begin({...good,...bad}),"preflight mismatch");
  }
  const fresh=(kind,seq,epoch,sharedCount,rest={})=>({kind,seq,epoch,sharedCount,port:"p",fresh:true,...rest});
  function start(){let t=new Trial("p","fb");check(t.begin(good),"start");check(!t.begin(good),"no duplicate boot");return t;}
  const depart=t=>t.event(fresh("departure",1,"fb",0));
  const desc=(t,rest={})=>t.event(fresh("descriptor",2,"new",1,{complete:true,descriptor:sample(),...rest}));
  let t=start();depart(t);desc(t);check(t.positive,"positive");t.event(fresh("disconnect",3,"new",0));
  t.event(fresh("stock-return",4,"stock",0,{stockVerified:true}));
  check(t.outcome().nativePositive&&t.returned&&t.stopped&&t.outcome().timing==="INCONCLUSIVE","normal return");
  t=start();depart(t);desc(t);t.event({kind:"manual"});
  check(t.positive&&t.manual&&t.stopped&&t.outcome().timing==="INCONCLUSIVE","manual");
  t=start();depart(t);t.event(fresh("stock-return",2,"stock",0,{stockVerified:true}));
  check(!t.positive&&t.returned&&t.stopped,"silence not fallback");
  for(const bad of [{port:"other"},{fresh:false},{epoch:"fb"},{complete:false},{sharedCount:2},{sharedCount:0},{seq:1},
    {descriptor:{...sample(),speed:12}},{descriptor:sample(0x81,0x81,1)}]){
    t=start();depart(t);desc(t,bad);check(!t.positive&&t.stopped,"bad event");
  }
  t=start();desc(t);check(!t.positive&&t.stopped,"no departure");
  t=start();depart(t);desc(t);t.event(fresh("collision",3,"other",2));check(!t.positive&&t.stopped,"later collision");
  t=start();depart(t);desc(t);t.event(fresh("descriptor",3,"dup",1,{complete:true,descriptor:sample()}));check(!t.positive&&t.stopped,"duplicate enumeration");
  t=start();depart(t);t.event(fresh("timeout",2,"none",0));check(!t.positive&&t.stopped,"timeout");
  return {profile:PROFILE,release:RELEASE,product:PRODUCT,warning:WARNING,assertions:count,
    scope:"synthetic arrays/events only; no USB, kernel, enabled build or private data",result:"PASS"};
}
console.log(JSON.stringify(privateDescriptorReview(),null,2));
