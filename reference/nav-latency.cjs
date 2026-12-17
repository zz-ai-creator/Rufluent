const path=require('node:path'),assert=require('node:assert/strict');
process.env.SLINT_BACKEND='winit-skia-software';
process.env.SLINT_SCALE_FACTOR='1';
const slint=require('slint-ui');
const file=path.join(__dirname,'nav-latency.slint');
const {Bench}=slint.loadSource(`import {RNav,NavEntry} from "../base/nav.slint";
export component Bench inherits Window {
 width: 280px; height: 400px;
 in-out property <[NavEntry]> rows <=> nav.entries;
 in-out property <[string]> values <=> nav.open-categories;
 public function has(v:string) -> bool { return nav.is-open(v); }
 out property <bool> busy: nav.updating;
 out property <bool> expanded: nav.is-open("G0");
 out property <length> total: nav.height;
 callback toggled(string,bool);
 nav := RNav {
   x: 0px; y: 0px; reduced-motion: true;
   category-toggle(v,b) => { root.toggled(v,b); }
 }
}`,file,{style:'fluent',quiet:true});
const wait=ms=>new Promise(r=>setTimeout(r,ms));
const now=()=>performance.now();
async function run(){
 const deadline=now()+230000;
 for(const n of [31,32,65,129]){
  const ui=new Bench(),ids=Array.from({length:n},(_,i)=>'G'+i);
  ui.rows=new slint.ArrayModel(ids.map(value=>({kind:'category',link:{value,label:value},children:[{label:'Child',value:'C'+value}]})));
  ui.values=new slint.ArrayModel(ids.slice());
  const send=(type,y=20)=>ui.window.dispatchEvent({type,position:{x:100,y},button:'left'});
  ui.window.dispatchEvent({type:'window-active-changed',active:true});
  send('pointer-moved');
  const events=[];
  ui.toggled=(id,on)=>events.push({id,on,time:now()});
  async function settle(count){
   const limit=Math.min(deadline,now()+5000);
   do{
    assert(now()<limit,'timeout '+n+' '+JSON.stringify(events));
    await wait(1);
   }while(ui.busy||events.length<count);
  }
  await wait(100);await settle(0);
  assert.equal(ui.total,n*80);
  for(const pattern of ['single','repeat','distinct']){
   const clicks=pattern==='single'?1:8;
   const calls=[],stable=[];
   for(let i=0;i<10;i++){
    const before=ui.expanded;
    events.length=0;
    const t=now();
    const sequence=[];
    for(let k=0;k<clicks;k++){
      // Derive hit points from the actual expansion state, including pending clicks.
      const row=pattern==='distinct'?k%4:0;
      const y=row===0?20:20+40*row+40*Array.from({length:row},(_,j)=>ui.has('G'+j)).filter(Boolean).length;
      if(pattern==='distinct')send('pointer-moved',y);
      send('pointer-pressed',y);send('pointer-released',y);
      sequence.push('G'+row);
    }
    await settle(clicks);
    const opened=clicks%2?!before:before;
    assert.equal(ui.expanded,opened);
    assert.equal(ui.total,n*80-(opened?0:40));
    const end=now();
    assert.equal(events.length,clicks);
    for(const [k,e] of events.entries()){
      assert.equal(e.id,sequence[k]);assert.equal(e.on,pattern==='distinct'?k>=4:k%2?before:!before);
    }
    if(i>=2){calls.push(events.at(-1).time-t);stable.push(end-t)}
   }
   const summary=a=>{a.sort((x,y)=>x-y);return [(a[3]+a[4])/2,a[7]].map(v=>+v.toFixed(2))};
   console.log(JSON.stringify({n,pattern,clicks,callback:summary(calls),stable:summary(stable)}));
  }
 }
}
slint.runEventLoop({quitOnLastWindowClosed:false});
run().catch(e=>{console.error(e);process.exitCode=1}).finally(()=>slint.quitEventLoop());
