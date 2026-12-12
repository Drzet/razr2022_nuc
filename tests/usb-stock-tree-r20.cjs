/* Offline reference metadata and producer-DTB comparison; not an overlay engine. */
'use strict';
const STOCK_SHA='1a07f09d9ce7c3c4c1bcd4317ef634b28197a93bffe464e1c63f737579063465';
const CONFIG_SHA='f7b1895f306b55a92c65449120ec9dbcd561b54a0667d68a1e2cdbcdded8ccfc';
const DTB_SHA='a5521a4923e67abc0fd22f4b1b1b622b3cb198590102976dc5a15fcd76103af2';
const SOURCE='8358090d0078139dcb5ac47d66a441232abd3822';
const matches={bus:['simple-bus','simple-mfd','isa','arm,amba-bus'],integrated:['qcom,snps-dwc3'],legacy:['qcom,dwc3'],core:['snps,dwc3','synopsys,dwc3'],phy:['qcom,sm8550-snps-eusb2-phy'],ptn:['nxp,ptn3222'],i2c:['qcom,geni-i2c','qcom,geni-i2c-master-hub','qcom,sa8255p-geni-i2c'],gcc:['qcom,gcc-sm8450','qcom,sm8475-gcc'],rpmh:['qcom,sm8450-rpmh-clk'],tlmm:['qcom,sm8450-tlmm'],reg:['qcom,pm8350-rpmh-regulators','qcom,pm8350c-rpmh-regulators']};
function need(ok,msg){if(!ok)throw Error(msg);}
function eq(a,b){return JSON.stringify(a)===JSON.stringify(b);}
function hit(list,kind){return list.some(x=>matches[kind].includes(x));}
function available(s){return s==='absent'||s==='okay'||s==='ok';}
function population(w,c){return available(w.status)&&available(c.status)&&hit(c.compatible,'core')&&(hit(w.compatible,'bus')||hit(w.compatible,'legacy'));}
function strings(raw){return Array.from(raw).map(x=>String.fromCharCode(x)).join('').split('\0').filter(Boolean);}
function hex(s){return Uint8Array.from(s.match(/../g)||[],x=>parseInt(x,16));}
function stock(j){
  const pick=pred=>{const a=j.per_fdt.filter(pred);need(a.length===1,'ambiguous provenance');return a[0];};
  const b=pick(x=>x.provenance.member==='vendor_boot.img'&&x.provenance.offset_in_dtb_region===0);
  const o=pick(x=>x.provenance.member==='dtbo.img'&&x.provenance.table_entry===3);
  function prop(t,p,k){return t.nodes_with_requested_properties.find(x=>x.path===p)?.properties[k];}
  function ss(t,p,k){const v=prop(t,p,k);return v?strings(hex(v.raw_hex)):null;}
  function cc(t,p,k){const v=prop(t,p,k);return v?v.cells_be_u32??(v.bytes===0?[]:null):null;}
  function node(t,p){const v=t.node_index.find(x=>x.path===p);need(v,'missing retained node '+p);return v;}
  function symbol(k){const a=ss(b,'/__symbols__',k);need(a?.length===1,'missing symbol '+k);return a[0];}
  function target(k){return (ss(o,'/__fixups__',k)||[]).filter(x=>x.endsWith(':target:0')).map(x=>x.split(':')[0]+'/__overlay__');}
  const wp=symbol('usb0'),hp=symbol('eusb2_phy0'),ip=symbol('qupv3_se5_i2c'),gp=symbol('clock_gcc'),tp=symbol('tlmm');
  const w=node(b,wp),c=node(b,wp+'/dwc3@a600000'),h=node(b,hp),i=node(b,ip),g=node(b,gp),t=node(b,tp);
  need(eq(target('usb0'),['/fragment@23/__overlay__','/fragment@50/__overlay__']),'unexpected wrapper fixups');
  for(const p of target('usb0')){need(eq(node(o,p).compatible,[])&&node(o,p).status==='absent','wrapper overlay changes match/status');}
  need(eq(target('eusb2_phy0'),['/fragment@22/__overlay__']),'PHY target');
  need(eq(target('qupv3_se5_i2c'),['/fragment@21/__overlay__']),'I2C target');
  const rp='/fragment@21/__overlay__/eusb2_repeater@4f',r=node(o,rp);
  const supplyParents=['smpb10','ldob2','ldob5','ldoc10'].map(x=>node(b,'/soc/rsc@17a00000/rpmh-regulator-'+x));
  const rpmh=node(b,'/soc/rsc@17a00000/qcom,rpmhclk');
  const obs={wrapper:w.compatible,child:c.compatible,wrapperStatus:w.status,childStatus:c.status,wrapperReg:w.reg_cells,childReg:c.reg_cells,wrapperClocks:ss(b,wp,'clock-names'),wrapperClockCells:cc(b,wp,'clocks'),wrapperReset:cc(b,wp,'resets'),wrapperIRQs:cc(b,wp,'interrupts-extended'),childIRQ:cc(b,c.path,'interrupts'),childIOMMU:cc(b,c.path,'iommus'),wrapperGdscSupply:cc(b,wp,'USB3_GDSC-supply'),wrapperRoleSwitch:prop(o,'/fragment@23/__overlay__','usb-role-switch')!==undefined,childRole:ss(b,c.path,'dr_mode'),childSpeed:ss(b,c.path,'maximum-speed'),childPhy:ss(b,c.path,'phy-names'),phy:h.compatible,phyReg:h.reg_cells,phyClocks:ss(b,hp,'clock-names'),phyClockCells:cc(b,hp,'clocks'),phyReset:cc(b,hp,'resets'),phySupplies:[cc(b,hp,'vdd-supply'),cc(b,hp,'vdda12-supply')],phyDummy:cc(o,'/fragment@22/__overlay__','dummy-supply'),phyGenericLink:cc(o,'/fragment@22/__overlay__','phys'),repeater:r.compatible,repeaterReg:r.reg_cells,repeaterSupplyNames:Object.keys(o.nodes_with_requested_properties.find(x=>x.path===rp).properties).filter(k=>k.endsWith('-supply')),repeaterReset:cc(o,rp,'reset-gpio'),repeaterPinctrl:cc(o,rp,'pinctrl-0'),i2c:i.compatible,i2cClocks:ss(b,ip,'clock-names'),i2cStatus:i.status,i2cOverlayStatus:node(o,'/fragment@21/__overlay__').status,i2cIRQ:cc(b,ip,'interrupts'),i2cPins:cc(b,ip,'pinctrl-0'),gcc:g.compatible,rpmh:rpmh.compatible,tlmm:t.compatible,regulatorParents:supplyParents.map(x=>x.compatible)};
  const checks={wrapper_population:population(w,c),integrated_wrapper:hit(w.compatible,'integrated'),phy_match:hit(h.compatible,'phy'),repeater_match:hit(r.compatible,'ptn'),i2c_match:hit(i.compatible,'i2c'),gcc_match:hit(g.compatible,'gcc'),rpmh_match:hit(rpmh.compatible,'rpmh'),tlmm_match:hit(t.compatible,'tlmm'),regulator_match:supplyParents.every(x=>hit(x.compatible,'reg'))};
  need(Object.values(checks).every(x=>x===false),'unexpected stock match; reassess scope');
  need(obs.wrapperRoleSwitch&&eq(obs.phyClocks,['ref_clk_src','ref_clk'])&&eq(obs.repeaterSupplyNames,['vdd18-supply','vdd3-supply']),'unexpected stock interface');
  need(!population({compatible:['qcom,dwc-usb3-msm'],status:'okay'},c),'vendor wrapper negative');
  need(population({compatible:['qcom,dwc3'],status:'okay'},c),'legacy population positive (not resource acceptance)');
  need(!population({compatible:['qcom,dwc3'],status:'disabled'},c),'disabled wrapper negative');
  return {base:b.provenance,overlay:o.provenance,observations:obs,checks,controls:3,verdict:'NO-GO unchanged stock reference; null=not retained, not absent'};
}
function fdt(bytes){
  const d=new DataView(bytes.buffer,bytes.byteOffset,bytes.byteLength),u=p=>d.getUint32(p),a=(p)=>((p+3)&~3),z=p=>{let e=p;while(e<bytes.length&&bytes[e])e++;need(e<bytes.length,'unterminated FDT string');return [strings(bytes.subarray(p,e))[0]||'',e+1];};
  need(u(0)===0xd00dfeed&&u(4)===bytes.length,'FDT header');let p=u(8),str=u(12),end=p+u(36),stack=[],nodes={};need(end<=bytes.length&&str<bytes.length,'FDT bounds');
  while(p<end){const t=u(p);p+=4;if(t===1){const [s,n]=z(p);stack.push(s);p=a(n);const k=stack.join('/')||'/';need(!nodes[k],'duplicate node');nodes[k]={};}else if(t===2){need(stack.length,'node underflow');stack.pop();}else if(t===3){const n=u(p),off=u(p+4);p+=8;const [k]=z(str+off);need(p+n<=end&&stack.length,'property bounds');const v=nodes[stack.join('/')||'/'];need(!(k in v),'duplicate property');v[k]=bytes.slice(p,p+n);p=a(p+n);}else if(t===4)continue;else if(t===9){need(!stack.length,'unclosed FDT');return nodes;}else throw Error('FDT token');}throw Error('missing FDT end');
}
function diagnostic(nodes,config){
  const required=['OF','USB_GADGET','USB_DWC3','USB_DWC3_QCOM','USB_DWC3_DUAL_ROLE','PHY_SNPS_EUSB2','PHY_NXP_PTN3222','SM_GCC_8450','QCOM_CLK_RPMH','QCOM_GENI_SE','I2C_QCOM_GENI','QCOM_GPI_DMA','PINCTRL_SM8450','PINCTRL_QCOM_SPMI_PMIC','SPMI_MSM_PMIC_ARB','REGULATOR_QCOM_RPMH','QCOM_RPMH','QCOM_COMMAND_DB','INTERCONNECT_QCOM_SM8450','ARM_SMMU','CONFIGFS_FS','USB_CONFIGFS_ACM'];
  for(const k of required)need(config.includes('CONFIG_'+k+'=y\n'),'not built-in '+k);
  for(const k of ['USB_CONFIGFS','USB_LIBCOMPOSITE','USB_U_SERIAL','USB_F_ACM'])need(config.includes('CONFIG_'+k+'=m\n'),'gadget module '+k);
  const s=(p,k)=>strings(nodes[p]?.[k]||[]),cells=(p,k)=>{const v=nodes[p]?.[k];need(v&&v.length%4===0,'missing/non-cell '+p+':'+k);const d=new DataView(v.buffer,v.byteOffset,v.byteLength);return Array.from({length:v.length/4},(_,i)=>d.getUint32(i*4));};
  function live(p){for(let q=p;q;){need(nodes[q],'missing node '+q);const st=s(q,'status');need(!st.length||available(st[0]),'disabled supplier '+q);if(q==='/')break;q=q.slice(0,q.lastIndexOf('/'))||'/';}}
  function find(suffix){const a=Object.keys(nodes).filter(p=>p.endsWith(suffix));need(a.length===1,'ambiguous '+suffix);live(a[0]);return a[0];}
  const ph=new Map();for(const p of Object.keys(nodes))if(nodes[p].phandle){const k=cells(p,'phandle')[0];need(!ph.has(k),'duplicate phandle');ph.set(k,p);}
  function link(p,k,suffix,args=[]){const a=cells(p,k),q=ph.get(a[0]);need(q,'missing supplier '+p+':'+k);live(q);need(q.endsWith(suffix)&&eq(a.slice(1),args),'wrong supplier/specifier '+p+':'+k);return q;}
  function match(p,k){need(hit(s(p,'compatible'),k),'incompatible '+p);}
  const u=find('/usb@a600000'),h=find('/phy@88e3000'),r=find('/i2c@994000/phy@4f'),i=find('/i2c@994000'),g=find('/clock-controller@100000'),t=find('/pinctrl@f100000'),rp=find('/rsc@17a00000/clock-controller');
  for(const [p,k] of [[u,'integrated'],[h,'phy'],[r,'ptn'],[i,'i2c'],[g,'gcc'],[t,'tlmm'],[rp,'rpmh']])match(p,k);
  need(eq(cells(u,'reg'),[0,0xa600000,0,0xfc100])&&eq(s(u,'clock-names'),['cfg_noc','core','iface','sleep','mock_utmi','xo']),'controller resources');
  need(eq(cells(u,'clocks'),[20,169,12,174,171,175].flatMap(x=>[cells(g,'phandle')[0],x])),'controller clock specifiers');
  link(u,'resets','/clock-controller@100000',[26]);link(u,'power-domains','/clock-controller@100000',[3]);
  need(cells(u,'interrupts-extended').length===21&&cells(u,'iommus').length===3&&cells(u,'interconnects').length===12,'controller IRQ/IOMMU/ICC shape');
  need(eq(s(u,'dr_mode'),['peripheral'])&&eq(s(u,'maximum-speed'),['high-speed'])&&!('usb-role-switch' in nodes[u])&&'qcom,select-utmi-as-pipe-clk' in nodes[u],'fixed role');
  need(eq(s(u,'phy-names'),['usb2-phy']),'USB2 name');link(u,'phys','/phy@88e3000');
  need(eq(cells(h,'reg'),[0,0x88e3000,0,0x154])&&eq(s(h,'clock-names'),['ref']),'PHY resources');link(h,'clocks','/clock-controller@100000',[31]);link(h,'resets','/clock-controller@100000',[21]);link(h,'phys','/i2c@994000/phy@4f');
  need(eq(cells(r,'reg'),[79])&&eq(s(r,'nxp,usb2-tuning-profile'),['motorola,oneli']),'PTN profile/address');
  const reset=link(r,'reset-gpios','/pmic@2/gpio@8800',[7,1]);need(s(reset,'compatible').includes('qcom,pm8350c-gpio'),'reset provider');
  for(const [p,k,rail,uv] of [[h,'vdd-supply','regulators-0/ldo5',[880000,880000]],[h,'vdda12-supply','regulators-1/ldo10',[1200000,1200000]],[r,'vdd1v8-supply','regulators-0/smps10',[1800000,1800000]],[r,'vdd3v3-supply','regulators-0/ldo2',[2700000,3300000]]]){const q=link(p,k,'/'+rail);match(q.slice(0,q.lastIndexOf('/')),'reg');need(eq([cells(q,'regulator-min-microvolt')[0],cells(q,'regulator-max-microvolt')[0]],uv),'rail limits '+rail);}
  need(s(i.slice(0,i.lastIndexOf('/')),'compatible').includes('qcom,geni-se-qup'),'QUP parent');
  need(eq(s(i,'clock-names'),['se'])&&eq(cells(i,'interrupts'),[0,606,4]),'I2C resources');link(i,'clocks','/clock-controller@100000',[96]);
  const pin=link(i,'pinctrl-0','/qup-i2c5-data-clk-state');need(eq(s(pin,'pins'),['gpio206','gpio207'])&&eq(s(pin,'function'),['qup5']),'I2C pinmux');
  const dma=find('/dma-controller@900000'),d=cells(dma,'phandle')[0];need(eq(cells(i,'dmas'),[d,0,5,3,d,1,5,3]),'I2C DMA');
  need(eq(cells(g,'clocks').slice(0,2),[cells(rp,'phandle')[0],0])&&s(g,'clock-names')[0]==='bi_tcxo','GCC parent');
  return {transportBuiltIn:required.length,gadgetModules:4,controller:u,phy:h,repeater:r,i2c:i,checks:'PASS selected producer DT resource and supplier contracts (not probe)'};
}
function producer(bytes,config){const n=fdt(bytes),result=diagnostic(n,config);let bad=0;function reject(mut,msg){let copy=Object.fromEntries(Object.entries(n).map(([k,v])=>[k,{...v}]));mut(copy);try{diagnostic(copy,config);}catch(e){need(e.message.includes(msg),'wrong negative: '+e.message);bad++;return;}throw Error('accepted negative '+msg);}
  reject(x=>{x[result.controller].compatible=Uint8Array.from('qcom,dwc-usb3-msm\0',c=>c.charCodeAt(0));},'incompatible');
  reject(x=>{delete x[result.repeater].phandle;},'missing supplier');
  reject(x=>{x[result.phy].status=Uint8Array.from('disabled\0',c=>c.charCodeAt(0));},'disabled supplier');
  return {...result,negativeControls:bad};}
if(typeof module!=='undefined')module.exports={stock,producer,STOCK_SHA,CONFIG_SHA,DTB_SHA,SOURCE};
if(typeof require!=='undefined'&&typeof module!=='undefined'&&require.main===module){
  const fs=require('node:fs'),crypto=require('node:crypto'),zlib=require('node:zlib'),cp=require('node:child_process');
  const sha=b=>crypto.createHash('sha256').update(b).digest('hex');
  const [mode,path]=process.argv.slice(2);need(path,'usage: node usb-stock-tree-r20.cjs stock <metadata.gz> | producer <producer.zip>');
  if(mode==='stock'){const b=zlib.gunzipSync(fs.readFileSync(path));need(sha(b)===STOCK_SHA,'stock SHA256');console.log(JSON.stringify({sha256:sha(b),...stock(JSON.parse(b))},null,2));}
  else if(mode==='producer'){cp.execFileSync('unzip',['-tq',path]);const read=n=>cp.execFileSync('unzip',['-p',path,'release/'+n],{maxBuffer:4*1024*1024});const c=read('kernel.config'),b=read('sm8475-motorola-oneli.dtb');need(sha(c)===CONFIG_SHA&&sha(b)===DTB_SHA,'producer SHA256');need(read('source-identity.txt').toString().includes('kernel_source='+SOURCE+'\n'),'kernel source identity');console.log(JSON.stringify({configSha:sha(c),dtbSha:sha(b),...producer(b,c.toString())},null,2));}
  else throw Error('unknown mode');
}
