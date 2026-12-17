const {kind}=require('./theme-lib.cjs');
const assert=require('node:assert/strict');
function validate(key,v){
 const type=kind(key);
 const valid={
  length:()=>typeof v==='string'&&/^(0|\d+(\.\d+)?px)$/.test(v),
  int:()=>Number.isInteger(v)&&v>0&&v<=1000,
  duration:()=>typeof v==='string'&&/^\d+ms$/.test(v),
  color:()=>typeof v==='string'&&(/^(transparent|#[\da-f]{6}([\da-f]{2})?)$/i.test(v)||
   (/^rgba\(\s*\d+\s*,\s*\d+\s*,\s*\d+\s*,\s*\d+(\.\d+)?\s*\)$/.test(v)&&v.slice(5,-1).split(',').every((x,i)=>Number(x)<=(i===3?1:255)))),
  easing:()=>typeof v==='string'&&/^cubic-bezier\(-?\d+(\.\d+)?(,\s*-?\d+(\.\d+)?){3}\)$/.test(v)&&v.slice(13,-1).split(',').every((x,i)=>i%2||(+x>=0&&+x<=1)),
  string:()=>typeof v==='string'&&v.trim()&&!/[\x00-\x1f\\]/.test(v)
 };
 assert(valid[type](),key+' invalid '+type+' value '+JSON.stringify(v));
 if(key.startsWith('shadow')){
  const layers=v.split(/,\s+(?=0 )/);
  assert.equal(layers.length,2,key+' needs two shadow layers');
  for(const layer of layers){
   const match=/^0 \d+(?:px)? \d+px (rgba\([^)]+\))$/.exec(layer);
   assert(match,key+' invalid layer');validate('colorShadow',match[1]);
  }
 }
}
function resolve(base,variants){
 const pending=new Set(),cache=new Map();
 function visit(name){
  if(Object.hasOwn(base,name))return base[name];
  if(cache.has(name))return cache.get(name);
  assert(Object.hasOwn(variants,name),'Unknown parent '+name);
  assert(!pending.has(name),'Theme cycle at '+name);
  pending.add(name);
  const item=variants[name];
  assert(typeof item.extends==='string'&&item.tokens&&typeof item.tokens==='object'&&!Array.isArray(item.tokens),'Invalid variant '+name);
  const inherited=visit(item.extends);
  for(const [key,value] of Object.entries(item.tokens)){
   assert(Object.hasOwn(inherited,key),'Unknown token '+key);
   validate(key,value);
  }
  const result={...inherited,...item.tokens};
  pending.delete(name);cache.set(name,result);return result;
 }
 return {...base,...Object.fromEntries(Object.keys(variants).map(name=>{
  assert(/^[a-zA-Z][a-zA-Z0-9_]*$/.test(name)&&!Object.hasOwn(base,name),'Invalid or reserved name '+name);
  return [name,visit(name)];
 }))};
}
module.exports={resolve};
