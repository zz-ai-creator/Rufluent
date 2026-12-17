const path=require('node:path'),fs=require('node:fs');
const {chromium}=require('playwright-core');
const code=require('esbuild').buildSync({entryPoints:[path.join(__dirname,'tree-actions.jsx')],write:false,bundle:true,minify:true,define:{'process.env.NODE_ENV':'"production"'}}).outputFiles[0].text;
const dpi=Number(process.argv[2]||100);
if(![100,125,150].includes(dpi))throw Error('invalid scale');
const controlled=process.argv.includes('--controlled');
const out=path.resolve(__dirname,'../.local/tree-actions/'+(controlled?'controlled-':'')+dpi);
fs.mkdirSync(out,{recursive:true});
(async()=>{
 const browser=await chromium.launch({channel:'chrome',headless:true});
 const cases=[];
 try{
  for(const variant of (controlled?['enabled']:['enabled','disabled','pointer']))for(const dark of [false,true])for(const rtl of [false,true])for(const small of [false,true]){
   const p=await browser.newPage({deviceScaleFactor:dpi/100,viewport:{width:380,height:180}});
   await p.setContent('<!doctype html><body style="margin:0"><div id="root"></div>');
   await p.addScriptTag({content:code});
   const disabled=variant!=='enabled';
   const actions=disabled?[{label:'Edit',disabled:true},{label:'Delete',disabled:true,focusable:true}]:undefined;
   const options={rtl,small,dark,capture:true,mode:'treegrid',actions};
   await p.evaluate(o=>show(o),{...options,visibility:controlled?[true,false]:undefined});
   await p.waitForSelector('[data-row]');
   const sequence=controlled?[['shown'],['swapped'],['hidden-row','Tab'],['hidden-skip','ArrowRight']]:variant==='pointer'?[['pointer-hover'],['pointer-press'],['pointer-released']]:disabled?
    [['disabled-row','Tab'],['disabled-focus','ArrowRight'],['disabled-hover'],['disabled-press'],['disabled-released'],
     ['focusable-hover'],['focusable-press'],['focusable-released']]:
    [['idle'],['row','Tab'],['edit','ArrowRight'],['delete',rtl?'ArrowLeft':'ArrowRight'],['hover'],['press'],['released']];
   for(const [state,key] of sequence){
    if(state==='swapped')await p.evaluate(o=>show(o),{...options,visibility:[false,true]});
    if(key)await p.keyboard.press(key);
    if(state.endsWith('hover')){
     await p.mouse.move(160,small?32:36);
     await p.locator('[data-row="0"] button').nth(state==='focusable-hover'?1:0).hover();
    }
    if(state.endsWith('press'))await p.mouse.down();
    if(state.endsWith('released'))await p.mouse.up();
    await p.waitForTimeout(150);
    const buttons=await p.locator('[data-row="0"] button').evaluateAll(nodes=>nodes.map(n=>{
     const {x,y,width,height}=n.getBoundingClientRect();
     return [x,y,width,height];
    }));
    if(buttons.length!==(controlled?(state==='shown'?2:0):(state==='idle'?0:2)))throw Error('unexpected toolbar visibility');
    if(controlled && await p.locator('[data-row="1"] button').count()!==2-buttons.length)throw Error('second row visibility mismatch');
    const trace=await p.evaluate(()=>({active:document.activeElement.ariaLabel,events:[...window.events]}));
    if(disabled && trace.events.length)throw Error('disabled action invoked');
    if(state==='disabled-focus'&&trace.active!=='Delete')throw Error('focusable button skipped');
    const id=cases.length;
    await p.screenshot({path:path.join(out,id+'.png')});
    cases.push({id,rtl,small,dark,state,buttons,trace});
   }
   await p.close();
  }
 }finally{await browser.close()}
 fs.writeFileSync(path.join(out,'cases.json'),JSON.stringify(cases,null,2));
 console.log(cases.length,'React images');
})().catch(e=>{console.error(e);process.exitCode=1});
