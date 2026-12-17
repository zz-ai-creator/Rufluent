const {chromium}=require('playwright-core');
const path=require('node:path'),fs=require('node:fs'),assert=require('node:assert/strict');
const code=require('esbuild').buildSync({stdin:{resolveDir:__dirname,loader:'jsx',contents:`
 import React from 'react';
 import {createRoot} from 'react-dom/client';
 import {flushSync} from 'react-dom';
 import {Spinner,FluentProvider,webLightTheme} from '@fluentui/react-components';
 const slots=createRoot(document.getElementById('slots'));
 window.slots=({position,hidden,delay,caption,removed})=>flushSync(()=>slots.render(removed?null:
  <FluentProvider theme={webLightTheme}>
   <Spinner label={caption||undefined} aria-label="Fallback" aria-description="Please wait" labelPosition={position}
     spinner={hidden?null:undefined} delay={delay} style={{width:240}}/>
  </FluentProvider>));
 const root=createRoot(document.getElementById('root'));
 window.show=step=>flushSync(()=>root.render(<FluentProvider theme={webLightTheme}>
   <Spinner label={step===3?"Ready":"Loading"} delay={[0,30000,200,30000,0][step]}/>
 </FluentProvider>));
`},bundle:true,write:false,define:{'process.env.NODE_ENV':'"production"'}}).outputFiles[0].text;
(async()=>{
 const browser=await chromium.launch({channel:'chrome'});
 try{
  const p=await browser.newPage();
  await p.setContent('<div id="root"></div><div id="slots"></div>');
  await p.addScriptTag({content:code});
  const frames=[];
  for(let step=0;step<5;step++){
    await p.evaluate(s=>show(s),step);
    const bar=p.getByRole('progressbar');
    assert.equal(await bar.count(),1);
    const visible=step!==1;
    await bar.locator('.fui-Spinner__spinner').waitFor({state:visible?'visible':'detached',timeout:2500});
    const name=await bar.innerText();
    assert.equal(name,['Loading','','Loading','Ready','Loading'][step]);
    assert.equal(await p.getByRole('progressbar',{name,exact:true}).count(),1);
    frames.push({step,visible,name});
  }
  const {Probe}=require('slint-ui').loadSource(`
   import {RSpinner,SpinnerPosition} from "../base/spinner.slint";
   export component Probe inherits Window {
    in property <bool> hidden;
    in property <bool> delayed;
    in property <string> caption;
    in property <int> position;
    item := RSpinner { width:240px; label:root.caption; aria-label:"Fallback"; running:false;
      spinner-visible:!root.hidden; delay:root.delayed ? 30000ms : 0ms;
      label-position:[SpinnerPosition.after,SpinnerPosition.before,SpinnerPosition.above,SpinnerPosition.below][root.position]; }
    out property <length> extent:item.preferred-height;
    out property <string> name:item.accessible-name;
    out property <bool> ring:item.ring-shown;
   }`,path.join(__dirname,'spinner-slot.slint'),{quiet:true,style:'fluent'});
  const ui=new Probe();
  let count=0;
  for(const [position,key] of ['after','before','above','below'].entries())
   for(const hidden of [false,true])for(const delayed of [false,true])for(const caption of ['Loading','']){
    Object.assign(ui,{position,hidden,delayed,caption});
    await p.evaluate(data=>window.slots(data),{position:key,hidden,delay:delayed?30000:0,caption});
    const bar=p.locator('#slots [role="progressbar"]');
    assert.equal(await p.locator('#slots').getByRole('progressbar',{name:ui.name,exact:true}).count(),1);
    assert.equal(await bar.locator('.fui-Spinner__spinner').count(),Number(ui.ring));
    assert.equal(await bar.evaluate(el=>el.offsetHeight),ui.extent,JSON.stringify({position,hidden,delayed,caption}));
    count++;
   }
  console.log(count,'Spinner delayed names, optional rings and layout comparisons passed');
  if(process.argv.includes('--uia')){
   const names=JSON.parse(fs.readFileSync(path.resolve(__dirname,'../.local/skeleton-uia/spinners.json'),'utf8'));
   assert.equal(names.length,7);
   for(const [step,name] of names.entries()){
    await p.evaluate(data=>window.slots(data),{removed:step===5,delay:step===0||step===4?30000:0,
      caption:step===2?'':'Loading',hidden:step===3,position:'after'});
    const region=p.locator('#slots');
    assert.equal(await region.getByRole('progressbar').count(),Number(step!==5));
    if(step===5)assert.equal(name,null);
    else {
     assert.equal(await region.getByRole('progressbar',{name,exact:true}).count(),1);
     assert.equal(await region.getByRole('progressbar').getAttribute('aria-description'),'Please wait');
    }
   }
   console.log('Seven live Spinner UIA transitions matched React');
  }
  const dir=path.resolve(__dirname,'../.local/spinner');
  fs.mkdirSync(dir,{recursive:true});
  fs.writeFileSync(path.join(dir,'delay.json'),JSON.stringify(frames));
 }finally{await browser.close();}
})();
