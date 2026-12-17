const vmUtf8=require('../tools/utf8.cjs');
const fs=require('fs'),path=require('path'),assert=require('node:assert/strict');
process.env.SLINT_BACKEND='winit-skia-software';
process.env.SLINT_SCALE_FACTOR='1';
const slint=require('slint-ui'),dir=path.resolve(__dirname,'../.local/persona-themes');
const file=path.resolve(__dirname,'../base/persona.slint');
const slots=['title','second','third','fourth'];
const fields={family:'font-family',sizepx:'font-size/1px',weight:'font-weight',leadingpx:'leading/1px',red:'color.red',green:'color.green',blue:'color.blue',offset:'y/1px',advance:'advance/1px',aligned:'aligned/1px'};
const type=k=>k==='family'?'string':'float';
const bindings=(isRoot)=>slots.map((slot,i)=>Object.entries(fields).map(([k,v])=>{
 const name=k+i;
 let expr=isRoot?'item.'+name:slot+'.'+v;
 if(!isRoot&&k==='offset')expr='labels.y/1px + '+expr;
 return 'out property <'+type(k)+'> '+name+': '+expr+';';
}).join(' ')).join(' ');
const src=vmUtf8.read(file).replace('in property <length> leading;',`
 in property <length> leading;
 out property <length> advance: (metric.preferred-width - 0.5phx)/32;
 out property <length> aligned: self.horizontal-alignment == TextHorizontalAlignment.center ? (self.width - advance)/2 :
     self.horizontal-alignment == TextHorizontalAlignment.right ? self.width - advance : 0px;
 metric := Text { visible:false; text:parent.text; font-family:parent.font-family; font-weight:parent.font-weight; font-size:parent.font-size*32; }
`).replace('    coin :=',bindings(false)+`
 out property <float> lx: labels.x/1px;
 out property <float> lw: labels.width/1px;
 coin :=`)+`
export component Probe inherits Window {
 width:192px; height:160px;
 in property <int> scheme;
 in property <int> ordinal;
 in property <int> pos;
 in property <bool> reverse;
 in property <bool> compact;
 in property <bool> full;
 item := RPersona {
    width:192px; height:self.preferred-height;
    theme-index:root.scheme; rtl:root.reverse;
    size:[PersonaSize.extra-small,PersonaSize.small,PersonaSize.medium,PersonaSize.large,PersonaSize.extra-large,PersonaSize.huge][root.ordinal];
    center:root.pos>=3; text-position:[PersonaPosition.after,PersonaPosition.before,PersonaPosition.below][mod(root.pos,3)];
    name:"Ada Lovelace"; presence:true; presence-only:root.compact;
    secondary-text:root.full?"Design lead":""; tertiary-text:root.full?"Studio":""; quaternary-text:root.full?"London":"";
 }
 out property <float> lx: item.lx;
 out property <float> lw: item.lw;
 ${bindings(true)}
}`;
const Probe=slint.loadSource(src,file,{style:'fluent',quiet:true}).Probe;
const ui=new Probe(),rows=[];
for(const c of vmUtf8.json(path.join(dir,'tests.json'))){
 Object.assign(ui,{scheme:c.scheme,compact:c.compact,reverse:c.rtl,full:c.lines===4});
 vmUtf8.json(path.join(dir,c.id+'.styles.json')).forEach((lines,j)=>{
  ui.ordinal=Math.floor(j/6);ui.pos=j%6;
  lines.forEach((ref,i)=>{
   if(!ref)return;
   const [family,size,weight,leading,r,g,b,offset,w,aligned]=Object.keys(fields).map(k=>ui[k+i]);
   const expected=ref.slice();if(expected[0]==='-apple-system')expected[0]='Segoe UI';
   const left=ui.lx+aligned;
   const top=offset;
   const actual=[family,size,weight,leading,'rgb('+[r,g,b].join(', ')+')',top,left,w];
   const ok=expected.every((v,k)=>k<5?v===actual[k]:Math.abs(v-actual[k])<0.1);
   rows.push({id:c.id,j,i,expected,actual,ok});
  });
 });
}
fs.writeFileSync(path.join(dir,'styles.json'),JSON.stringify(rows));
const bad=rows.filter(r=>!r.ok);
console.log(rows.length,bad.length,bad.slice(0,2));
assert.equal(rows.length,6480);assert.equal(bad.length,0);
