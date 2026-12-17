const {chromium}=require('playwright-core'),path=require('path'),fs=require('fs');
const extended=process.argv.includes('--extended');
const caret=process.argv.includes('--caret');
const dir=path.resolve(__dirname,caret?'../.local/picker-caret':extended?'../.local/picker-extended':'../.local/picker-keys');
fs.mkdirSync(dir,{recursive:true});
const code=require('esbuild').buildSync({entryPoints:[path.join(__dirname,'tag-picker.jsx')],write:false,bundle:true,minify:true,define:{'process.env.NODE_ENV':'"production"'}}).outputFiles[0].text;
(async()=>{
 const browser=await chromium.launch({channel:'chrome'});
 try{
 const tests=[];
 const routes=[
 ['ArrowDown','ArrowDown','ArrowDown','Enter','ArrowDown','Enter','Escape'],
 ['ArrowUp','Enter','ArrowDown','End','Enter','Escape','Backspace','Backspace'],
 ['ArrowDown','Enter','ArrowDown','ArrowDown','Enter','Escape','prev','prev','next','next','Backspace','Delete','Escape'],
 ['s','t','Enter','Escape','Backspace','Backspace','m','o','Enter','Escape'],
 ['ArrowDown','End','ArrowDown','Home','ArrowUp','PageDown','PageUp','Enter','Escape','Enter','Escape'],
 ['ArrowDown','Enter','Escape','ArrowDown','Enter','Escape','Tab'],
 ['ArrowDown','m','o','wait','a','Enter','Escape'],
 ['ArrowDown','s','s','Enter','Escape','ArrowDown','z','Enter','Escape'],
 ['ArrowDown','Enter','Escape','ArrowDown','ArrowDown','Enter','Escape','ArrowLeft','ArrowRight','ArrowLeft','ArrowLeft','ArrowRight','ArrowRight','Tab'],
 ];
 if(extended){
  routes.length=0;
  for(const text of ['é','設','制','ア','자','δ','п','م','文'])routes.push(['ArrowDown',text,'Enter','Escape']);
  routes.push(['ArrowDown','é','é','wait','é','Enter','Escape']);
  routes.push(['ArrowDown','End','Enter','Escape','ArrowDown','PageDown','Enter','Escape','ArrowDown','Enter','Escape','ArrowDown','ArrowDown','Enter','Escape','ArrowDown','End','ArrowUp','Enter','Escape','Backspace','Backspace','Backspace']);
 }
 if(caret){
  routes.length=0;
  const prefix=['ArrowDown','Enter','a','b'];
  for(const suffix of [
   ['ArrowLeft','ArrowLeft','ArrowLeft','ArrowRight','x'],
   ['ArrowRight','ArrowRight','ArrowLeft','ArrowLeft','ArrowLeft','ArrowLeft','ArrowLeft','Backspace'],
   ['Escape','ArrowLeft','ArrowRight'],
   ['ArrowLeft','ArrowLeft','Backspace','ArrowRight'],
   ['Home','Backspace','Backspace'],
   ['Home','ArrowLeft','ArrowLeft','ArrowRight','ArrowRight'],
   ['ArrowLeft','Backspace','ArrowLeft','ArrowLeft','Delete'],
   ['Home','ArrowRight','ArrowLeft','Backspace','ArrowRight','z'],
  ])routes.push([...prefix,...suffix]);
  for(const text of ['設','é'])for(const direction of ['ArrowLeft','ArrowRight']){
   routes.push(['ArrowDown','Enter',text,'b',direction,'x',direction,direction,'Backspace']);
   routes.push(['ArrowDown','Enter',text,'b',direction,direction,'ArrowLeft','Delete']);
  }
 }
 if(caret){
  for(const text of ['設','é','ab','中文']){
   routes.push(['insert:'+text,'Backspace','x','Escape']);
   routes.push(['ArrowDown','insert:'+text,'Escape']);
  }
  routes.push(['Space','a','Space','b','Escape'],['ArrowDown','Space','Escape']);
 }
 if(caret){
  // Single-line Chrome inputs discard CR and LF. Derive the other edge
  // characters from the same ECMAScript engine as the React reference.
  const whitespace=Array.from({length:65536},(_,i)=>String.fromCharCode(i))
   .filter(c=>c.trim()===''&&c!=='\r'&&c!=='\n');
  if(whitespace.length!==23)throw Error('Unexpected ECMAScript trim set');
  const mixed=whitespace.join('');
  const queries=[...whitespace.map(c=>c+'Des'+c),' '.repeat(96)+'Mo'+' '.repeat(72),
    mixed+'Des'+mixed,mixed,'\u00a0De sign\u3000',' \ufdd0Des ',' \ufdd1aDes ',
    '\u200bDes','Des\u0085','\u180eDes'];
  for(const text of queries)routes.push(['ArrowDown','insert:'+text,'Escape']);
 }
 const p=await browser.newPage({viewport:{width:416,height:340}});
 await p.setContent('<!doctype html><body style="margin:0"><div id="root"></div><button id="next">Next</button>');
 await p.addScriptTag({content:code});
 for(const rtl of [false,true])for(const button of caret?[false]:[false,true])for(const [route,keys] of routes.entries()){
  const id=tests.length,scheme=[0,6,7,8,3,4,1,2,5][route%9],size=['medium','large','extra-large'][route%3];
  const cfg={id,rtl,button,size,scheme,route,multilingual:extended&&route<10,long:extended&&route===10};
  await p.evaluate(o=>show(o),cfg);
  await p.waitForFunction(id=>document.querySelector('[data-test-case]')?.dataset.testCase===String(id),id);
  await p.locator('[role=combobox]').focus();
  const steps=[];
  for(const k of ['base',...keys]){
   const key=k==='prev'?(rtl?'ArrowRight':'ArrowLeft'):k==='next'?(rtl?'ArrowLeft':'ArrowRight'):k;
   if(key.startsWith('insert:'))await p.keyboard.insertText(key.slice(7));
   else if(key==='wait')await p.waitForTimeout(580);else if(key.length===1&&key.charCodeAt(0)>127){
    if(button)await p.evaluate(key=>{
     for(const type of ['keydown','keyup'])document.activeElement.dispatchEvent(new KeyboardEvent(type,{key,bubbles:true,cancelable:true}));
    },key);
    else if(caret){
     // Match native key-pressed/text insertion/key-released. insertText alone
     // omits the keydown that requests opening in React.
     const dispatch=type=>p.evaluate(({type,key})=>document.activeElement.dispatchEvent(
      new KeyboardEvent(type,{key,bubbles:true,cancelable:true})),{type,key});
     if(await dispatch('keydown'))await p.keyboard.insertText(key);
     await dispatch('keyup');
    }else await p.keyboard.insertText(key);
   }else if(key!=='base')await p.keyboard.press(key);
   await p.waitForTimeout(60);
   const state=await p.evaluate(()=>{
    const field=document.querySelector('[role=combobox]'),tags=[...document.querySelectorAll('.fui-Tag')];
    const options=[...document.querySelectorAll('.fui-Option')];
    const open=field.ariaExpanded==='true';
    return [open,open?options.findIndex(el=>el.hasAttribute('data-activedescendant-focusvisible')):-1,tags.indexOf(document.activeElement),tags.map(t=>t.textContent).join('|'),document.querySelector('input')?.value||'',field===document.activeElement||tags.includes(document.activeElement)];
   });
   const selection=caret?await p.locator('input').evaluate(el=>[el.selectionStart,el.selectionEnd]):undefined;
   steps.push({key,state,selection});
  }
  tests.push({...cfg,steps});

 }
 fs.writeFileSync(path.join(dir,'tests.json'),JSON.stringify(tests,null,2));
 }finally{await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1});
