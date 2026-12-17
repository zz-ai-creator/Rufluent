const vmUtf8=require('../tools/utf8.cjs');
const path=require('path'),assert=require('node:assert/strict');
process.env.SLINT_BACKEND='winit-skia-software';
const slint=require('slint-ui'),file=path.resolve(__dirname,'../gallery/only-drawer-focus.slint');
const keys={Enter:'Return',Escape:'Escape',Shift:'Shift',Tab:'Tab'};
const fields=Object.entries(keys).map(([name,key])=>'out property <string> k'+name+': Key.'+key+';').join('\n');
// Represent Chrome's document boundary in the test host only, after the portal.
const boundary=`    // A non-modal portal follows the page controls. Chrome then tabs to the document boundary.
    document-end := FocusScope {
        enabled: root.opened && root.variant == 2;
        focus-on-click: false;
        focus-on-tab-navigation: true;
        width: 0px; height: 0px;
    }
`;
const src=vmUtf8.read(file)
 .replace('    if root.variant == 4:',boundary+'    if root.variant == 4:')
 .replace('active: trigger.focused','active: document-end.has-focus ? "BODY" : trigger.focused')
 .replace('private property <bool> opened','out property <bool> opened').replace('inherits Window {','inherits Window {'+fields).replace('private property <string> active','out property <string> active').replace('private property <string> events','out property <string> events');
const Probe=slint.loadSource(src,file,{style:'fluent',quiet:true}).FocusDemo;
const wait=ms=>new Promise(resolve=>setTimeout(resolve,ms));
async function run(){
 const dir=path.resolve(__dirname,'../.local/drawer-focus');
 const tests=vmUtf8.json(path.join(dir,'dynamic.json'));
 assert.equal(tests.length,32);
 assert.equal(new Set(tests.map(c=>[c.mode,c.rtl,c.compact,c.footerless,c.change].join('/'))).size,32);
 let count=0;
 const errors=[];
 for(const c of tests){
   const ui=new Probe({variant:c.mode==='modal'?0:2,rtl:c.rtl,compact:c.compact,footerless:c.footerless,reduced_motion:true});
   const send=e=>ui.window.dispatchEvent(e);
   await wait(90);
   send({type:'window-active-changed',active:true});
   for(const [i,s] of c.steps.entries()){
     if(['enabled','disabled','absent'].includes(s.key))ui.tail=s.key;
     else {
       const keys=s.key.split('+').map(k=>ui['k'+k]);
       for(const text of keys)send({type:'key-pressed',text});
       for(const text of keys.reverse())send({type:'key-released',text});
     }
     await wait(65);
     const actual=[ui.active,ui.events,ui.opened],expected=[s.focus,s.events,s.open];
     if(JSON.stringify(actual)!==JSON.stringify(expected))errors.push([c.id,i,s.key,actual,expected]);
     count++;
   }
 }
 console.log(count,errors.length,JSON.stringify(errors.slice(0,4)));
 assert.equal(count,564);
 assert.equal(errors.length,0);
}
slint.runEventLoop({quitOnLastWindowClosed:false});
run().catch(e=>{console.error(e);process.exitCode=1}).finally(()=>slint.quitEventLoop());
