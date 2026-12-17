const vmUtf8=require('../tools/utf8.cjs');
const fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict');
process.env.SLINT_BACKEND='winit-skia-software';
const slint=require('slint-ui');
const suite=process.argv[4]||'menu-trigger',picker=suite==='tag-picker'||suite==='tag-picker-scroll',checks=suite==='tree-select',tree=suite==='tree'||suite==='tree-search',drawer=suite==='nav-drawer',edge=suite==='nav-edge',nav=suite==='nav',split=suite==='nav-split'||suite==='nav-nested',grid=suite.startsWith('grid'),selection=suite==='table-select';
const dir=path.resolve(__dirname,'../.local',suite);
const fixture=path.resolve(__dirname,picker?'../gallery/only-tag-picker.slint':checks?'../gallery/only-tree-select.slint':tree?'../gallery/only-tree.slint':drawer?'../gallery/only-nav-drawer.slint':edge?'../gallery/only-nav-edge.slint':nav?'../gallery/only-nav.slint':split?'../gallery/only-nav-split.slint':selection?'../gallery/only-table-select.slint':grid?'../gallery/only-grid.slint':'../gallery/only-menu-trigger.slint');
const test=vmUtf8.json(path.join(dir,'tests.json'))[Number(process.argv[2])];
const keys={ContextMenu:'Menu',F10:'F10',PageUp:'PageUp',PageDown:'PageDown',Backspace:'Backspace',Control:'Control',Shift:'Shift',Delete:'Delete',Tab:'Tab',ArrowDown:'DownArrow',ArrowUp:'UpArrow',ArrowRight:'RightArrow',
 ArrowLeft:'LeftArrow',Space:'Space',Enter:'Return',Escape:'Escape',Home:'Home',End:'End'};
const fields=Object.entries(keys).map(([name,key])=>'out property <string> k'+name+': Key.'+key+';').join('\n');
const src=vmUtf8.read(fixture).replace('inherits Window {','inherits Window {'+fields);
const ui=new (slint.loadSource(src,fixture,{style:'fluent',quiet:true})[picker?'PickerDemo':checks?'TreeSelectDemo':tree?'TreeDemo':drawer?'DrawerDemo':edge?'NavEdge':nav?'Navigation':split?'SplitNavSample':selection?'TableSelectExamples':grid?'GridSample':'TriggerExample'])();
if(picker){
 if(test.long||test.top!==undefined){ui.anchor_y=test.top;ui.anchor_x=test.left}
 ui.long_list=!!test.long;
 for(const field of ['dark','rtl','size','button'])ui[field]=test[field]}else if(checks){for(const field of ['dark','rtl','small','single'])ui[field]=test[field]}else if(tree){ui.search=!!test.search;for(const field of ['dark','rtl','small','appearance'])ui[field]=test[field]}else if(drawer){for(const field of ['dark','rtl','small'])ui[field]=test[field];ui.at_end=test.end}else if(edge){for(const field of ['dark','rtl','small','end'])ui[field]=test[field]}else if(nav){for(const field of ['dark','rtl','small','multiple'])ui[field]=test[field]}else if(split){for(const field of ['dark','rtl','small','slots','nested'])ui[field]=test[field]??false}else if(selection){for(const field of ['dark','rtl','flex'])ui[field]=test[field]}else if(grid){
 for(const field of ['dark','rtl','mode','single','plain','partial','appearance','subtle','staticHeader']){
  if(test[field]!==undefined)ui[field==='staticHeader'?'static_header':field]=test[field];
 }
 ui.grouped=suite==='grid-actions';
}else for(const field of ['dark','arrow','disabled','hover','context','persist'])ui[field]=test[field];
const send=event=>ui.window.dispatchEvent(event);
const wait=ms=>new Promise(resolve=>setTimeout(resolve,ms));
async function replay(){
 await wait(tree||checks||picker?1600:350);
 send({type:"window-active-changed",active:true});
 // Keep the initial point distinct from the explicit move-away step.
 send({type:"pointer-moved",position:test.context && test.steps.some(s=>s.key==='Shift+F10')?{x:1,y:1}:{x:2,y:2}});
 for(const [i,step] of test.steps.entries()){
  const {key,target}=Array.isArray(step.key)?{key:'click',target:step.key}:step;
  if(target){
   const [x,y]=target,position={x,y};
   if(edge&&key==='hover'){
    send({type:'pointer-moved',position:{x:x+(test.rtl?80:-80),y}});
    await wait(180);
   }
   send({type:'pointer-moved',position});
   if(selection||['click','outside','right','pick'].includes(key)){
    const button=key==='right'?'right':'left';
    send({type:'pointer-pressed',position,button});
    await wait(32);
    send({type:'pointer-released',position,button});
    if(grid||selection||nav||drawer)send({type:'pointer-moved',position:{x:1,y:1}});
   }
  }else if(edge&&key==='bottom'){
   const position={x:step.body[0]+100,y:120};
   send({type:'pointer-scrolled',position,deltaX:0,deltaY:-1000});
   send({type:'pointer-moved',position:{x:1,y:1}});
  }else if(key&&key!=='base'){
   const seq=key.split('+').map(k=>k.length===1?k:ui['k'+k]);assert(seq.every(Boolean),key);
   for(const text of seq)send({type:'key-pressed',text});
   await wait(32);
   for(const text of seq.reverse())send({type:'key-released',text});
  }
  await wait(checks?220:drawer?(['closed','reopen'].includes(step.frame)?420:190):edge?550:nav?(step.frame?220:100):(grid||selection)?95:test.hover?875:test.nested?430:split?200:320);
  const marker=path.join(dir,'ready-'+process.argv[3]+'-'+i);
  fs.writeFileSync(marker,'');
  const deadline=Date.now()+6500;
  while(fs.existsSync(marker)){
   if(Date.now()>deadline)throw Error('No capture acknowledgement for '+i);
   await wait(15);
  }
 }
}
ui.show();
ui.window.physicalPosition={x:12,y:48};
slint.runEventLoop();
replay().catch(e=>{console.error(e);process.exitCode=1}).finally(()=>{ui.hide();slint.quitEventLoop()});
