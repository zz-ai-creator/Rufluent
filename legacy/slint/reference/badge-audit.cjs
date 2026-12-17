const vmUtf8=require('../tools/utf8.cjs');
const path=require('path'),fs=require('fs'),assert=require('node:assert/strict'),slint=require('slint-ui');
const dir=path.resolve(__dirname,'../.local/badges');
const palette=['brand','danger','important','informative','severe','subtle','success','warning'];
const looks=['filled','ghost','outline','tint'];
const states=['available','away','blocked','busy','do-not-disturb','offline','out-of-office','unknown'];
let src='import {BadgeTokens as B, BadgeColor, BadgeAppearance} from "../tokens/badges.slint"; import {RPresenceBadge,PresenceStatus} from "./badge.slint"; import {Fluent} from "../tokens/fluent.slint"; export {Fluent} export component Audit inherits Window { in property <bool> away;';
for(let i=0;i<32;i++)for(const channel of ['ink','fill','stroke']){
 src+='out property <color> '+channel+i+': B.palette(BadgeAppearance.'+looks[Math.floor(i/8)]+',BadgeColor.'+palette[i%8]+').'+channel+';';
}
for(const [i,status] of states.entries()){
 src+='p'+i+' := RPresenceBadge {status:PresenceStatus.'+status+';out-of-office:root.away;} out property <string> label'+i+':p'+i+'.label;';
}
const {Audit}=slint.loadSource(src+'}',path.resolve(__dirname,'../base/badge-audit.slint'),{style:'fluent',quiet:true});
const ui=new Audit();
for(const dark of [0,1]){
 ui.Fluent.scheme=dark;
 for(const away of [0,1]){
  ui.away=!!away;
  const data=JSON.parse(vmUtf8.read(path.join(dir,dark+'-circular-'+away+'.json')));
  for(let i=0;i<8;i++)assert.equal(ui['label'+i],data[32+i][8]);
  if(away)continue;
  for(let i=0;i<32;i++)for(const [channel,index] of [['ink',7],['fill',6],['stroke',9]]){
   const {red,green,blue,alpha}=ui[channel+i].color;
   const expected=data[i][index].match(/[0-9.]+/g).map(Number);
   assert.deepEqual([red,green,blue,alpha],[...expected.slice(0,3),Math.round((expected[3]??1)*255)],channel+i);
  }
 }
}
console.log('192 badge colors and 32 presence labels passed');

const probe=slint.loadSource(`
import { RCounterBadge, BadgeSize } from "./badge.slint";
export component CounterProbe inherits Window {
    in property <float> count;
    in property <float> limit;
    in property <string> children;
    in property <bool> dot;
    in property <bool> zero;
    in property <BadgeSize> size;
    badge := RCounterBadge { count: root.count; overflow-count: root.limit; children: root.children;
        dot: root.dot; show-zero: root.zero; size: root.size; }
    out property <string> caption: badge.text;
    out property <bool> shown: badge.visible;
    out property <length> w: badge.width;
    out property <length> h: badge.height;
}`,path.resolve(__dirname,'../base/counter-audit.slint'),{style:'fluent',quiet:true});
const instance=new probe.CounterProbe();
const {cases,states:expected}=JSON.parse(vmUtf8.read(path.join(dir,'counter-states.json')));
assert.equal(cases.length,486);
for(const [i,c] of cases.entries()){
 Object.assign(instance,{count:c.count,limit:c.overflowCount??99,children:String(c.children??''),dot:!!c.dot,zero:!!c.showZero,size:c.size});
 const s=expected[i],detail=JSON.stringify({c,s,w:instance.w,h:instance.h,caption:instance.caption});
 assert.equal(instance.caption,s.text,detail);
 assert.equal(instance.shown,s.visible,detail);
 assert.equal(instance.h,s.h,detail);
 assert(Math.abs(instance.w-s.w)<=1,detail);
}
console.log(cases.length,'counter states matched React text, visibility and dimensions');
