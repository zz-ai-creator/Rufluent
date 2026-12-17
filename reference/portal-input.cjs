const vmUtf8=require('../tools/utf8.cjs');
const fs=require('fs'),path=require('path'),assert=require('node:assert/strict');
process.env.SLINT_BACKEND='winit-skia-software';
process.env.SLINT_SCALE_FACTOR='1';
const slint=require('slint-ui'),dir=path.resolve(__dirname,'../.local/portal');
const Probe=slint.loadFile(path.resolve(__dirname,'../gallery/only-portal.slint'),{style:'fluent',quiet:true}).PortalGallery;
const compile=require('../tools/provider.cjs');
const fixture=body=>'export component Check inherits Window { '+body+' }';
assert.throws(()=>compile(fixture('RPortal { mount-node: missing; }')),/unknown mount-node/);
assert.throws(()=>compile(fixture('a := RPortal { mount-node: a; }')),/cyclic/);
assert.match(compile(fixture('if true: Rectangle { RPortal {} }')),/if true: RPortal/);
const customTouch=compile(fixture(`
 RPortalMountNodeProvider {
  capture-click(id)=>{return false;}
  RPortal {
   TouchArea {
    private property <string> click-id:"item";
    private property <bool> stop-click-propagation;
    callback vm-portal-clicked();
    clicked()=>{self.vm-portal-clicked();}
   }
  }
 }`));
slint.loadSource('import {RPortal,RPortalMountNodeProvider} from "../base/portal.slint";\n'+customTouch,
 path.join(__dirname,'custom-touch.slint'),{style:'fluent',quiet:true});
const conditional=compile(fixture('host := Rectangle {} Rectangle { if root.enabled: RPortal { mount-node: host; } }'));
assert.match(conditional,/host := Rectangle \{\s*if root.enabled: RPortal/);
const nested=compile(fixture('a := Rectangle {} b := Rectangle {} RPortalMountNodeProvider { mount-node: a; RPortalMountNodeProvider { mount-node: b; RPortal { width: 17px; } } }'));
assert.match(nested,/b := Rectangle \{\s*RPortal \{ width: 17px;/);
// Lift independent layers without leaving duplicates inside the moving parent.
const lifted=compile(fixture(`
 width:120px; height:80px;
 in property <bool> opened;
 in property <bool> child-open;
 out property <int> count;
 first := Rectangle {}
 second := Rectangle { x:0px; y:0px; width:100px; height:60px; }
 RPortalMountNodeProvider {
  mount-node: first;
  if root.opened: RPortal {
   width: 19px;
   RPortal { width: 21px; }
   RPortalMountNodeProvider {
    mount-node: second;
    if root.child-open: RPortal { width: 23px; height: 23px; x:0px; y:0px; TouchArea {clicked => {root.count+=1;}} }
   }
  }
 }`));
assert.doesNotMatch(lifted,/mount-node:/);
assert.equal(lifted.match(/RPortal\s*\{/g).length,3);
assert.match(lifted,/first := Rectangle \{\s*if root.opened: RPortal[^]*?if root.opened: RPortal \{ width: 21px;/);
assert.match(lifted,/second := Rectangle \{[^]*?if \(root.opened\) && \(root.child-open\): RPortal \{ width: 23px;/);
const repeated=compile(fixture('width:120px; height:80px; out property <int> count; for n in 2: RPortal { RPortal { x:n*12px; y:0px; width:12px; height:12px; TouchArea {clicked => {root.count+=n+1;}} } }'));
assert.equal(repeated.match(/for n in 2: RPortal/g).length,2);
const rowsSource=fixture(`
 width:300px; height:180px;
 in property <bool> open;
 in property <[int]> rows;
 in property <int> hidden;
 in property <int> columns;
 callback hit(int,int,int);
 host := Rectangle { x:20px; y:12px; width:240px; height:128px; }
 if root.open: RPortal {
  for item[index] in root.rows: RPortal {
   if item != root.hidden: RPortal {
    for column in root.columns: RPortal {
     mount-node: host;
     x:column*40px; y:index*32px; width:32px; height:24px;
     TouchArea { clicked => { root.hit(index,item,column); } }
    }
   }
  }
 }`);
const dynamic=compile(rowsSource);
const containers=compile(rowsSource.replaceAll(': RPortal {',': Rectangle {').replace('for column in root.columns: Rectangle {','for column in root.columns: RPortal {'));
assert.throws(()=>compile(fixture('RPortal { mount-node: root.open ? root : absent; }')),/unknown mount-node/);
assert.throws(()=>compile(fixture('RPortal { mount-node: root.open ? root; }')),/expected condition/);
assert.throws(()=>compile(fixture('RPortal { mount-node: root; mount-node: root; }')),/duplicate/);
const targets='mount-node: root.mode == 0 ? left-host : root.mode == 1 ? right-host : root.mode == 2 ? left-host : root;';
const moving=[false,true].map(provided=>compile(fixture(`
 width:260px; height:90px;
 in property <bool> open;
 in property <int> mode;
 callback hit(int);
 left-host := Rectangle { x:80px; y:0px; width:60px; height:40px; }
 right-host := Rectangle { x:160px; y:0px; width:60px; height:40px; }
 RPortalMountNodeProvider {
  ${provided?targets:''}
  if root.open: RPortal {
   ${provided?'':targets}
   x:4px; y:4px; width:32px; height:24px;
   private property <int> count;
   TouchArea { clicked => { parent.count+=1; root.hit(parent.count); } }
  }
 }`)));
const probes=[lifted,repeated,dynamic,containers,...moving].map(src=>{
 return slint.loadSource('import {RPortal,RPortalMountNodeProvider} from "../base/portal.slint";\n'+src,
  path.join(__dirname,'nested-portal.slint'),{style:'fluent',quiet:true}).Check;
});
// Build through the same template dependency resolver used by Gallery hot reload.
const childPath=path.join(dir,'relay-child.slint.in');
const ownerPath=path.join(dir,'relay-window.slint.in');
const childSource=`
 import { RPortal } from "../../base/portal.slint";
 export component Owner inherits Rectangle {
  in property <bool> shown;
  in property <length> top;
  callback picked(int,bool,int);
  if root.shown: RPortal {
   mount-node: @outer;
   x:4px; y:root.top; width:32px; height:24px;
   private property <int> count;
   TouchArea { clicked => { parent.count+=1; root.picked(parent.count,root.rtl,root.theme-index); } }
  }
 }`;
assert.throws(()=>compile(childSource+fixture('Owner {}')),/named instance/);
assert.throws(()=>compile(childSource.replace('mount-node: @outer;', 'mount-node: root; mount-node: @outer;')),/duplicate/);
assert.throws(()=>compile(childSource.replace('mount-node: @outer;', 'mount-node: @outer; mount-node: root;')),/duplicate/);
fs.writeFileSync(childPath,childSource);
fs.writeFileSync(ownerPath,`
 import { Owner as Child } from "relay-child.slint";
 import { RFluentProvider } from "../../base/provider.slint";
 import { RPortal, RPortalMountNodeProvider } from "../../base/portal.slint";
 export component RelayWindow inherits Window {
  width:260px; height:90px;
  in property <bool> open;
  in property <int> mode;
  callback hit(int,bool,int);
  left-host := Rectangle { x:80px; y:0px; width:60px; height:70px; }
  right-host := Rectangle { x:160px; y:0px; width:60px; height:70px; }
  RFluentProvider {
   x:225px; y:50px; width:10px; height:10px; clip:true;
   theme-index:root.mode+1; rtl:root.mode==1;
   RPortalMountNodeProvider {
    ${targets}
    first := Child { shown:root.open; top:4px; picked(n,r,t)=>{root.hit(n,r,t);} }
    second := Child { shown:root.open; top:40px; picked(n,r,t)=>{root.hit(-n,r,t);} }
   }
  }
 }`);
compile.build(ownerPath);
compile.build(ownerPath,{check:true});
const Relay=slint.loadFile(ownerPath.slice(0,-3),{style:'fluent',quiet:true}).RelayWindow;
// The leaf owns both the callback and the theme. Relay through two clipped
// component boundaries without copying the leaf state into either wrapper.
const wrapper=(name,child,file)=>`
 import { ${child} } from "${file}.slint";
 import { RPortalMountNodeProvider } from "../../base/portal.slint";
 export component ${name} inherits Rectangle {
  in property <bool> shown;
  in property <length> top;
  callback picked(int,bool,int);
  clip:true;
  RPortalMountNodeProvider {
   mount-node: @outer;
   part := ${child} {
    shown:root.shown; top:root.top;
    picked(n,r,t)=>{root.picked(n,r,t);}
   }
  }
 }`;
fs.writeFileSync(path.join(dir,'mid.slint.in'),wrapper('Middle','Owner','relay-child'));
fs.writeFileSync(path.join(dir,'outer.slint.in'),wrapper('Outer','Middle','mid'));
const deepPath=path.join(dir,'deep-window.slint.in');
fs.writeFileSync(deepPath,vmUtf8.read(ownerPath).replace('Owner as Child','Outer as Child').replace('relay-child.slint','outer.slint'));
compile.build(deepPath);
compile.build(deepPath,{check:true});
const Deep=slint.loadFile(deepPath.slice(0,-3),{style:'fluent',quiet:true}).RelayWindow;
// A nearer local provider takes precedence over an outer forwarding route.
const localSource=childSource+`
 import { RPortalMountNodeProvider } from "../../base/portal.slint";
 component Container inherits Rectangle {
  callback picked(int);
  local-host := Rectangle { x:40px; y:0px; width:50px; height:50px; }
  RPortalMountNodeProvider {
   mount-node: @outer;
   RPortalMountNodeProvider {
    mount-node: local-host;
    part := Owner { shown:true; top:4px; picked(n,r,t)=>{root.picked(n);} }
   }
  }
 }
 export component Boundary inherits Window {
  width:260px; height:90px;
  out property <int> hits;
  other := Rectangle { x:160px; y:0px; width:50px; height:50px; }
  RPortalMountNodeProvider {
   mount-node: other;
   holder := Container { x:0px; y:0px; width:120px; height:80px; picked(n)=>{root.hits=n;} }
  }
 }`;
const Boundary=slint.loadSource(compile(localSource),path.join(dir,'boundary.slint'),{style:'fluent',quiet:true}).Boundary;
function clickProbe(type,wrapped){
 const touch=type.startsWith('RTouch');
 const link=type.startsWith('RLink');
 const control=link?'RLink':touch?'RFluentButton':type;
 const moduleName=link?'link':'fluent-buttons';
 const target=link?`RLink {
      width:112px; height:64px; text:"Run"; disabled:root.disabled; disabled-focusable:root.stop=="focusable" || root.stop=="both";
      ${type==='RLinkAnchor'?'href:"#run";':type==='RLinkSpan'?'kind:span;':''}
      click-id:"action"; stop-click-propagation:root.stop=="target";
      activated(url)=>{root.log("target:"+self.click-id);}
     }`:`     ${type==='RTouchPassive'?'action := TouchArea':touch?'TouchArea':type} {
      width:${type==='RSplitButton'?120:112}px; height:64px; ${touch?'':'label:"Run"; disabled-focusable:root.stop=="focusable" || root.stop=="both";'}
      ${type==='RSplitButton'?'menu-click-id:"menu"; open-menu=>{root.log("target:menu");}':''} ${type==='RTouchPassive'?'':'click-id:"action";'} enabled:!root.disabled;
      ${type==='RTouchPassive'?'':'stop-click-propagation:root.stop=="target";'}
      ${touch?(type==='RTouchArea'?'clicked=>{root.log("target:"+self.click-id); return;}':''):'activate=>{root.log("target:"+self.click-id);}'}
     }`;
 const derived=wrapped==='derived',manual=derived||wrapped==='manual';
 const key=derived?'Derived'+type:manual?'Manual'+type:type;
 const instance='Wrapper { x:0px;y:0px;width:112px;height:64px;stop:root.stop;disabled:root.disabled;log(id)=>{root.log(id);} }';
 const raw=`
 ${wrapped?'import { Box as Wrapper } from "./box-'+key+'.slint";':''}
 import { RPortal,RPortalMountNodeProvider } from "../base/portal.slint";
 import { ${control} } from "../base/${moduleName}.slint";
 export component PathProbe inherits Window {
  width:320px; height:100px;
  in property <string> stop;
  in property <bool> disabled;
  out property <string> enter:Key.Return;
  callback log(string);
  RPortalMountNodeProvider {
   bubble-click(id)=>{root.log("physical:"+id);return false;}
   ${wrapped?instance:""}
   host := Rectangle {x:120px;y:0px;width:150px;height:80px;}
  }
  outer := RPortalMountNodeProvider {
   capture-click(id)=>{root.log("outer-capture:"+id);return root.stop=="outer-capture";}
   bubble-click(id)=>{root.log("outer-bubble:"+id);return root.stop=="outer-bubble";}
   RPortalMountNodeProvider {
    capture-click(id)=>{root.log("inner-capture:"+id);return root.stop=="inner-capture";}
    bubble-click(id)=>{root.log("inner-bubble:"+id);return root.stop=="inner-bubble";}
    RPortal {
     mount-node:host;
     x:0px; y:0px; width:112px; height:64px;
     ${wrapped?instance:target}
    }
   }
  }
 }`;
 if(wrapped){
  const file=path.join(dir,'wrapped-'+key+'.slint.in');
  const props='in property <string> stop; in property <bool> disabled; callback log(string);';
  const plain=path.join(dir,'box-'+key+'.slint');
  const source=`
   import { ${control} as Action } from "../../base/${moduleName}.slint";
   export component Box inherits Rectangle {
    ${props}
    callback route-capture(string) -> bool;
    callback route-bubble(string);
    ${touch?`TouchArea {
     width:112px; height:64px; enabled:!root.disabled;
     clicked=>{
      if root.route-capture("action") { return; }
      ${type==='RTouchPassive'?'':'root.log("target:action"); if root.stop=="target" { return; }'}
      root.route-bubble("action");
     }
    }`:target.replace(control+' {',`Action {
     route-capture(id)=>{return root.route-capture(id);}
     route-bubble(id)=>{root.route-bubble(id);}`)}
   }`;
  const parent=path.join(dir,'parent-'+key+'.slint');
  if(derived){
   fs.writeFileSync(parent,source.replace('export component Box','component Base') +
    '\ncomponent Child inherits Base {} export { Child as Parent }');
   fs.writeFileSync(path.join(dir,'child-'+key+'.slint'),`
    import { Parent as Imported } from "./parent-${key}.slint";
    export component Derived inherits Imported {}
   `);
   fs.writeFileSync(plain,`export { Derived as Box } from "./child-${key}.slint";`);
  }else if(manual)fs.writeFileSync(plain,source);
  else fs.writeFileSync(plain+'.in',`
   import { ${control} } from "../../base/${moduleName}.slint";
   component Leaf inherits Rectangle { ${props} ${target} }
   export component Box inherits Rectangle { ${props} ${instance.replace('Wrapper','Leaf')} }`);
  fs.writeFileSync(file,raw.replaceAll('../base/','../../base/'));
  const observed=new Set();
  compile.build(file,{observe:p=>observed.add(p)});
  if(manual){
   assert(observed.has(plain));
   if(derived)assert(observed.has(parent));
   else assert.equal(fs.readFileSync(plain,'utf8'),source);
  }
  return slint.loadFile(file.slice(0,-3),{style:'fluent',quiet:true}).PathProbe;
 }
 return slint.loadSource(compile(raw),path.join(__dirname,'click-path.slint'),{style:'fluent',quiet:true}).PathProbe;
}
const wait=ms=>new Promise(resolve=>setTimeout(resolve,ms));
async function run(){
 const click=(ui,x,y=6)=>{
  for(const type of ['pointer-moved','pointer-pressed','pointer-released'])
   ui.window.dispatchEvent({type,position:{x,y},button:'left'});
 };
 const guard=new probes[0](),repeat=new probes[1]();
 for(const ui of [guard,repeat]){
  await wait(30);
  ui.window.dispatchEvent({type:'window-active-changed',active:true});
 }
 for(const [opened,child_open,count] of [[false,true,0],[true,true,1],[true,false,1],[true,true,2],[false,true,2]]){
  Object.assign(guard,{opened,child_open});
  await wait(15);
  click(guard,6);
  assert.equal(guard.count,count,JSON.stringify({opened,child_open,count,actual:guard.count}));
 }
 click(repeat,6);assert.equal(repeat.count,1,'first repeated target');
 click(repeat,18);assert.equal(repeat.count,3);
 guard.hide();repeat.hide();
 for(const Layer of probes.slice(2,4)){
 const layers=new Layer(),hits=[];
 layers.hit=(...args)=>hits.push(args);
 layers.window.dispatchEvent({type:'window-active-changed',active:true});
 let checked=0;
 for(const {props,steps} of vmUtf8.json(path.join(dir,'rows.json'))){
  Object.assign(layers,props);
  await wait(35);
  for(const step of steps){
   click(layers,step.x,step.y);
   assert.deepEqual(hits.splice(0),step.hits,JSON.stringify({props,step}));
   checked++;
  }
 }
 layers.hide();
 assert.equal(checked,72);
 console.log(checked,'nested row and column clicks matched');
 }

 const switches=vmUtf8.json(path.join(dir,'switches.json'));
 let total=0;
 for(const provided of [false,true]){
  const layer=new probes[provided?5:4](),hits=[];
  layer.hit=n=>hits.push(n);
  layer.window.dispatchEvent({type:'window-active-changed',active:true});
  for(const {props,steps} of switches.filter(c=>c.props.provided===provided)){
   layer.mode=props.mode;layer.open=props.open;
   await wait(35);
   for(const step of steps){
    click(layer,step.x,16);
    assert.deepEqual(hits.splice(0),step.hits,JSON.stringify({props,step}));
    total++;
   }
  }
  layer.hide();
 }
 assert.equal(total,144);
 console.log(total,'dynamic target clicks matched');
 for(const Window of [Relay,Deep]){
 const relay=new Window(),events=[];
 relay.hit=(...args)=>events.push(args);
 relay.window.dispatchEvent({type:'window-active-changed',active:true});
 let cross=0;
 for(const {props,steps} of switches.filter(c=>c.props.provided)){
  relay.mode=props.mode;relay.open=props.open;
  await wait(35);
  for(const {x,hits} of steps)for(const direction of [1,-1]){
   click(relay,x,direction===1?16:52);
   assert.deepEqual(events.splice(0),hits.map(n=>[direction*n,props.mode===1,props.mode+1]),JSON.stringify({props,x,direction}));
   cross++;
  }
 }
 relay.hide();
 assert.equal(cross,144);
 console.log(cross,Window===Deep?'three-level':'one-level','cross-component clicks matched');
 }
 const boundary=new Boundary();
 boundary.window.dispatchEvent({type:'window-active-changed',active:true});
 await wait(35);
 click(boundary,180,16);assert.equal(boundary.hits,0);
 click(boundary,60,16);assert.equal(boundary.hits,1);
 boundary.hide();
 // A nested or commented callback must not complete a partial public contract.
 const partial=path.join(dir,'partial.slint');
 fs.writeFileSync(partial,`export component Partial inherits Rectangle {
  callback route-capture(string) -> bool;
  // callback route-bubble(string);
  Rectangle { callback route-bubble(string); }
 }`);
 const entry=path.join(dir,'partial-owner.slint.in');
 fs.writeFileSync(entry,`import { Partial } from "./partial.slint";
 import { RPortal,RPortalMountNodeProvider } from "../../base/portal.slint";
 export component Owner inherits Window {
  host := Rectangle {}
  RPortalMountNodeProvider {
   capture-click(id)=>{return true;}
   RPortal { mount-node:host; Partial {} }
  }
 }`);
 compile.build(entry);
 assert(!fs.readFileSync(entry.slice(0,-3),'utf8').includes('route-capture'));
 // Rebuild the same entry after adding and removing the inherited half.
 const half=path.join(dir,'capture-base.slint');
 const declaration='export component Half inherits Rectangle { callback route-capture(string) -> bool; }';
 fs.writeFileSync(half,declaration);
 fs.writeFileSync(partial,`import { Half } from "./capture-base.slint";
  export component Partial inherits Half { callback route-bubble(string); }`);
 const output=entry.slice(0,-3);
 for(const connected of [true,false,true]){
  fs.writeFileSync(half,connected?declaration:declaration.replace('route-capture','other'));
  const watched=new Set();
  compile.build(entry,{observe:p=>watched.add(p)});
  assert(watched.has(half));
  assert.equal(fs.readFileSync(output,'utf8').includes('route-capture'),connected);
  assert(slint.loadFile(output,{style:'fluent',quiet:true}).Owner);
 }
 for(const wrapped of [false,true,"manual","derived"]){
 const paths=new Map();
 let activations=0;
 for(const {props,steps} of vmUtf8.json(path.join(dir,'clicks.json'))){
  const type=props.kind.startsWith('Split')?'RSplitButton':props.kind==='Button'?'RFluentButton':'R'+props.kind;
  if(!paths.has(type))paths.set(type,clickProbe(type,wrapped));
  const PathProbe=paths.get(type),panel=new PathProbe({stop:props.stop,disabled:props.disabled});
  const log=[];
  panel.log=s=>log.push(s);
  await wait(15);
  panel.window.dispatchEvent({type:'window-active-changed',active:true});
  for(const {input,events} of steps){
   const x=props.kind==='SplitMenu'?228:158;
   if(input==='cancel'){
    for(const type of ['pointer-moved','pointer-pressed'])
     panel.window.dispatchEvent({type,position:{x,y:16},button:'left'});
    for(const type of ['pointer-moved','pointer-released'])
     panel.window.dispatchEvent({type,position:{x:300,y:90},button:'left'});
    assert.deepEqual(events,[]);
   }else if(input==='mouse')click(panel,x,16);
   else {
    const [key,phase]=input.split('-');
    const phases=phase?[phase==='down'?'key-pressed':'key-released']:['key-pressed','key-released'];
    for(const type of phases)panel.window.dispatchEvent({type,text:key==='Enter'?panel.enter:' '});
   }
   await wait(10);
   assert.deepEqual(log.splice(0),events,JSON.stringify({props,input,events,log}));
   activations++;
  }
  if(wrapped){
   click(panel,40,16);
   await wait(10);
   assert.deepEqual(log,props.disabled||props.stop==='focusable'||type==='RTouchPassive'?[]:['target:action'],type);
  }
  panel.hide();
 }
 assert.equal(activations,407);
 console.log(activations,typeof wrapped==='string'?wrapped:wrapped?'wrapped':'direct','portal click paths matched');
 }
 const demo=new Probe({show_moving_panel:true});
 demo.window.dispatchEvent({type:'window-active-changed',active:true});
 for(const [x,expected] of [[280,true],[280,true],[456,false],[456,false]]){
  await wait(45);
  click(demo,x,54);
  assert.equal(demo.route,"capture move target bubble");
  assert.equal(demo.move_right,expected,'Gallery moving panel at '+x);
 }
 demo.hide();
 const rows=[];
 for(const c of vmUtf8.json(path.join(dir,'tests.json'))){
  const ui=new Probe({scheme:c.scheme,reverse:c.reverse});
  await wait(60);ui.window.dispatchEvent({type:'window-active-changed',active:true});
  assert.deepEqual([ui.fallback_x,ui.portal_x,ui.explicit_x],c.boxes.map(b=>b[0]));
  for(const {x,y,expanded,clicks,restored} of c.steps){
   for(const type of ['pointer-moved','pointer-pressed','pointer-released']){
    ui.window.dispatchEvent({type,position:{x,y},button:'left'});
   }
   await wait(35);
   rows.push({id:c.id,x,y,actual:[ui.expanded,ui.clicks,ui.restored],expected:[expanded,clicks,restored]});
  }
 }
 fs.writeFileSync(path.join(dir,'results.json'),JSON.stringify(rows,null,2));
 const bad=rows.filter(r=>JSON.stringify(r.actual)!==JSON.stringify(r.expected));
 console.log(rows.length,'steps',bad.length,'errors',bad.slice(0,2));
 assert.equal(rows.length,108);assert.equal(bad.length,0);
}
slint.runEventLoop({quitOnLastWindowClosed:false});
run().catch(e=>{console.error(e);process.exitCode=1}).finally(()=>slint.quitEventLoop());
