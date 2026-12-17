const path=require('node:path'),assert=require('node:assert/strict');
const {chromium}=require('playwright-core');
const slint=require('slint-ui');
const model=Array.from({length:98},(_,i)=>({value:([23,53,96].includes(i)?'Z':'Item')+i}));
const sequences=[
 ['z','z','Space','ArrowDown','Space'],
 ['z','Space','z','Space','z','Space','z','Space'],
 ['q','ArrowDown','ArrowDown','Space','End','z','Space'],
 ['z','Shift','ArrowUp','Space','Home','z','ArrowDown','Space'],
 ['z','Alt+x','Space','ArrowUp','Space']
];
const code=require('esbuild').buildSync({entryPoints:[path.join(__dirname,'tree-select.jsx')],write:false,bundle:true,minify:true,define:{'process.env.NODE_ENV':'"production"'}}).outputFiles[0].text;
async function reference(browser,rtl){
 const p=await browser.newPage();
 try{
  await p.setContent('<div id="root"></div>');
  await p.addScriptTag({content:code});
  await p.evaluate(o=>show(o),{model,rtl,trace:true});
  const rows=p.locator('[role=treeitem]');
  await rows.first().focus();
  const traces=[];
  for(const seq of sequences){
   await p.keyboard.press('Home');
   for(const key of seq)await p.keyboard.press(key);
   traces.push(await rows.evaluateAll(rs=>[rs.indexOf(document.activeElement),window.changes.join('')]));
  }
  return traces;
 }finally{await p.close()}
}
const keys={Tab:'Tab',Home:'Home',End:'End',Space:'Space',ArrowDown:'DownArrow',ArrowUp:'UpArrow'};
const source=`
import { RFlatTree, TreeSelection, TreeNode } from "../base/tree.slint";
export component Navigation inherits Window {
 width: 360px; height: 360px;
 in property<bool> rtl;
 out property<int> idx: tree.focused-index;
 out property<string> log;
 out property<bool> pending:tree.navigation-pending;
 ${Object.entries(keys).map(([name,k])=>'out property<string> k'+name+':Key.'+k+';').join(' ')}
 in-out property<[TreeNode]> data: [${model.map(({value})=>'{level:1,label:"'+value+'",value:"'+value+'"}').join(',')}];
 tree:=RFlatTree {
  x:0px;y:0px;width:340px;rtl:root.rtl; selection:TreeSelection.multiselect;
  rows:root.data;
  check-change(v,b)=>{root.log += v+(b?"+":"-"); root.data[self.current].checked=b;}
 }
 next := FocusScope { x:350px; width:10px; height:10px; }
}`;
const {Navigation}=slint.loadSource(source,path.join(__dirname,'navigation.slint'),{style:'fluent',quiet:true});
async function native(rtl,expected){
 const ui=new Navigation({rtl});
 const send=(type,text)=>ui.window.dispatchEvent({type,text});
 const press=text=>{send('key-pressed',text);send('key-released',text)};
 ui.window.dispatchEvent({type:'window-active-changed',active:true});
 press(ui.kTab);
 const traces=[];
 for(const seq of sequences){
  press(ui.kHome);
  for(const key of seq){
   if(key==='Alt+x'){send('key-pressed','\u0012');press('x');send('key-released','\u0012')}
   else press(key==='Shift'?'\u0010':keys[key]?ui['k'+key]:key);
  }
  const start=performance.now();
  while(ui.pending){
   assert.ok(performance.now()-start<10000,'navigation timed out');
   await new Promise(resolve=>setTimeout(resolve,2));
  }
  traces.push([ui.idx,ui.log]);
 }
 assert.deepEqual(traces,expected);
 const before=ui.log;
 press(ui.kHome);press('z');press(ui.kSpace);
 assert.equal(ui.pending,true);
 for(const type of ['pointer-moved','pointer-pressed','pointer-released']){
  ui.window.dispatchEvent({type,position:{x:180,y:16},button:'left'});
 }
 assert.equal(ui.pending,false);
 assert.equal(ui.idx,0);
 press('z');press(ui.kSpace);press(ui.kTab);
 assert.equal(ui.idx,-1);
 assert.equal(ui.pending,false);
 await new Promise(resolve=>setTimeout(resolve,50));
 assert.equal(ui.log,before);
 console.log(rtl?'RTL':'LTR',traces.length,'navigation bursts matched');
}
(async()=>{
 const browser=await chromium.launch({channel:'chrome',headless:true});
 const traces=[];
 try{for(const rtl of [false,true])traces.push(await reference(browser,rtl))}
 finally{await browser.close()}
 slint.runEventLoop({quitOnLastWindowClosed:false});
 try{await native(false,traces[0]);await native(true,traces[1])}
 finally{slint.quitEventLoop()}
})().catch(e=>{console.error(e);process.exitCode=1});
