// Measure the provider without constructing thousands of rendered rows.
const path=require('node:path'),assert=require('node:assert/strict');
process.env.SLINT_BACKEND='winit-skia-software';
const slint=require('slint-ui');
const indexed=process.argv.includes('--indexed');
const source=`
 import { RRadioGroupProvider, RadioOption, RadioIndex } from "radio.slint";
 export component Probe inherits Window {
  width:240px;height:180px;
  in property<[RadioOption]> items;
  out property<bool> scanning: group.indexing;
  out property<int> index:group.index;
  out property<string> value:group.value;
  out property<string> tab:Key.Tab;
  out property<string> next:Key.RightArrow;
  out property<bool> left:after.has-focus;
  in property<int> revision:-1;
  callback lookup(string,string)->RadioIndex;
  out property<bool> cached:group.using-index;
  group := RRadioGroupProvider {
   options:root.items; model-revision:root.revision;
   navigation-index(v,f)=>{return root.lookup(v,f);}
  }
  after := FocusScope {}
  public function rewind(){after.focus();}
 }`;
const Probe=slint.loadSource(source,path.resolve(__dirname,'../base/radio-scale.slint'),{style:'fluent',quiet:true}).Probe;
const wait=ms=>new Promise(r=>setTimeout(r,ms));
async function measure(n,early){
 const ui=new Probe();
 const mid=Math.floor(n/2);
 const rows=Array.from({length:n},(_,i)=>({value:String(i),label:String(i),disabled:i!==mid&&i!==n-1}));
 const model=new slint.ArrayModel(rows);
 const send=text=>{
  for(const type of ['key-pressed','key-released'])ui.window.dispatchEvent({type,text});
 };
 ui.window.dispatchEvent({type:'window-active-changed',active:true});
 await wait(40);
 const start=performance.now();
 if(indexed){
  ui.lookup=require('../host/radio-index.cjs').radioIndex(rows,slint);
  ui.revision=0;
 }
 ui.items=model;
 const until=async condition=>{
  while(!condition()){
   assert(performance.now()-start<10000,'scan timeout');
   await wait(1);
  }
 };
 if(indexed)await until(()=>ui.cached&&ui.index===mid);
 else await until(()=>ui.scanning||(!early&&ui.index===mid));
 if(!early)await until(()=>!ui.scanning);
 const ready=performance.now();
 send(ui.tab);
 const entered=performance.now();
 send(ui.next);
 const before=performance.now();
 if(early)send(ui.tab);
 const end=performance.now();
 if(early)assert(ui.left);
 await until(()=>!ui.scanning);
 const again=performance.now();
 if(!early){ui.rewind();send(ui.tab);}
 const repeat=performance.now()-again;
 assert(early||ui.index===n-1);
 const timing={wait:ready-start,entry:entered-ready,arrow:before-entered};
 if(early)timing.exit=end-before;
 else timing.reentry=repeat;

 assert.equal(ui.value,String(n-1));
 return timing;
}
async function run(){
 slint.runEventLoop({quitOnLastWindowClosed:false});
 await measure(129,false);
 for(const n of [257,1025,4097])for(const early of [false,true]){
  const samples=[];
  for(let i=0;i<5;i++)samples.push(await measure(n,early));
  const median={};
  for(const key of Object.keys(samples[0])){
   const values=samples.map(s=>s[key]).sort((a,b)=>a-b);
   median[key]=Number(values[2].toFixed(2));
  }
  console.log(n,indexed?(early?'indexed exit':'indexed'):(early?'early':'ready'),'median ms',JSON.stringify(median));
 }
}
run().then(()=>process.exit(0),e=>{console.error(e);process.exit(1)});
