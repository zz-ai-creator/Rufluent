const assert=require('node:assert/strict'),path=require('node:path');
const {fixtures,cases}=require('../tools/utf8.cjs').json(path.resolve(__dirname,'../.local/rating-display/tests.json'));
process.env.SLINT_BACKEND='winit-skia-software';
const slint=require('slint-ui');
const src=`
import {RRatingDisplay} from "rating.slint";
export component Display inherits Window {
 in property<int> n;
 in property<float> v;
 in property<string> sep;
 in property<bool> lakh;
 in property<string> label;
 in property<bool> replace-score;
 in property<bool> replace-total;
 in property<string> score;
 in property<string> total;
 raw := RRatingDisplay { value:root.v;count:root.n;separator:root.sep;lakh-grouping:root.lakh; }
 sample := RRatingDisplay {
  value-text:root.replace-score?root.score:raw.value-text;
  count-text:root.replace-total?root.total:raw.count-text;
  label:root.label;
 }
 out property<string> actual:sample.effective-label;
 out property<string> value-text:sample.value-text;
 out property<string> count-text:sample.count-text;
}`;
const ui=new (slint.loadSource(src,path.resolve(__dirname,'../base/display-probe.slint'),{style:'fluent',quiet:true}).Display)();
for(const c of cases){
 ui.sep={'de-DE':'.','fr-FR':'\u202f'}[c.locale]||',';
 ui.lakh=c.locale==='hi-IN';
 for(const [i,f] of fixtures.entries()){
  ui.n=f.count??-1;ui.v=f.value??-1;ui.label=f['aria-label']||'';
  ui.replace_score='valueText' in f;ui.score=f.valueText||'';
  ui.replace_total='countText' in f;ui.total=f.countText||'';
  assert.deepEqual([ui.value_text,ui.count_text,ui.actual],[...c.texts[i],c.names[i]],c.locale+' '+i);
 }
}
console.log(cases.length*fixtures.length,'display cases matched');

const quote=JSON.stringify;
const fields=fixtures.map((f,i)=>`
 r${i} := RRatingDisplay {
  x:8px; y:${12+32*i}px; width:320px; height:16px;
  rtl:root.rtl; compact:${!!f.compact}; label:${quote(f['aria-label']||'')};
  value:${f.value??-1};count:root.counts[${i}];separator:root.sep;lakh-grouping:root.lakh;
  ${'valueText' in f?'value-text:'+quote(f.valueText||'')+';':''}
  ${'countText' in f?'count-text:'+quote(f.countText||'')+';':''}
 }`).join('\n');
const sample=`import {RRatingDisplay} from "../../base/rating.slint";
export component Samples inherits Window {
 title:"RatingDisplay";width:336px;height:496px;background:white;
 in property<[int]> counts;
 in property<bool> rtl;
 in property<string> sep;
 in property<bool> lakh;
 ${fields}
 out property<string> names:${fixtures.map((_,i)=>'r'+i+'.effective-label').join('+"|"+')};
}`;
require('node:fs').writeFileSync(path.resolve(__dirname,'../.local/rating-display/sample.slint'),sample);
