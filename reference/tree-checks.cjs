const fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict');
process.env.SLINT_BACKEND='winit-skia-software';
const slint=require('slint-ui');
const bridge=path.resolve(__dirname,'../.local/tree-checks-reference.cjs');
fs.mkdirSync(path.dirname(bridge),{recursive:true});
require('esbuild').buildSync({stdin:{resolveDir:__dirname,contents:`
export {createHeadlessTree} from './node_modules/@fluentui/react-tree/lib/utils/createHeadlessTree.js';
export {ImmutableMap} from './node_modules/@fluentui/react-tree/lib/utils/ImmutableMap.js';
export {createNextFlatCheckedItems} from './node_modules/@fluentui/react-tree/lib/components/FlatTree/useFlatControllableCheckedItems.js';
`},bundle:true,platform:'node',outfile:bridge,define:{'process.env.NODE_ENV':'"production"'}});
const {createHeadlessTree,ImmutableMap,createNextFlatCheckedItems}=require(bridge);
const source=`
import { RTreeChecks,TreeCheck } from "../base/tree-checks.slint";
export component Probe inherits Window {
    in property <bool> single;
    in-out property <[TreeCheck]> items;
    out property <bool> busy: checks.busy;
    callback committed(int,bool);
    public function apply(index:int,value:bool) -> bool { return checks.set-checked(index,value); }
    checks := RTreeChecks {
        single: root.single; items <=> root.items;
        committed(i,v) => { root.committed(i,v); }
    }
}`;
const ui=new (slint.loadSource(source,path.join(__dirname,'probe.slint'),{style:'fluent',quiet:true}).Probe)();
const parents=[-1];
for(let group=0;group<8;group++){
 const start=parents.length;
 parents.push(0,start,...Array(17).fill(start+1),start);
}
parents.push(-1,161);
const nodes=parents.map((p,i)=>p<0?{value:String(i)}:{value:String(i),parentValue:String(p)});
const tree=createHeadlessTree(nodes);
const delay=ms=>new Promise(resolve=>setTimeout(resolve,ms));
async function run(){
 let comparisons=0;
 for(const single of [false,true]){
  ui.single=single;
  const items=new slint.ArrayModel(parents.map(parent_index=>({parent_index,mark:'off'})));
  ui.items=items;
  let ref=ImmutableMap.empty;
  const calls=[];
  ui.committed=(i,on)=>calls.push([i,on]);
  assert(!ui.apply(-1,true));assert(!ui.apply(items.rowCount(),true));
  const actions=[[0,true],[6,false],[2,true],[21,false],[162,true],[49,false],[0,false],[60,true],[161,false],[0,true]];
  for(const [index,on] of actions){
   const before=calls.length;
   ref=createNextFlatCheckedItems({selectionMode:single?'single':'multiselect',value:String(index),checked:on},ref,tree);
   assert(ui.apply(index,on));
   if(ui.busy)assert(!ui.apply(index,!on));
   const limit=Date.now()+4000;
   while(ui.busy){assert(Date.now()<limit,'timeout');await delay(5)}
   assert.equal(calls.length,before+1);
   assert.deepEqual(calls.at(-1),[index,on]);
   for(let i=0;i<parents.length;i++){
    const expected=ref.get(String(i));
    assert.equal(items.rowData(i).mark,expected==='mixed'?'mixed':expected?'on':'off',JSON.stringify({single,index,on,i,expected,actual:items.rowData(i)}));
    comparisons++;
   }
  }
 }
 console.log(parents.length,'nodes,',comparisons,'marks matched Fluent');
}
slint.runEventLoop({quitOnLastWindowClosed:false});
run().catch(e=>{console.error(e);process.exitCode=1}).finally(()=>slint.quitEventLoop());
