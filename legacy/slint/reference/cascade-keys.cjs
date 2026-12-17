const path=require('node:path'),fs=require('node:fs'),assert=require('node:assert/strict');
const dir=path.resolve(__dirname,'../.local/menu');
const file=path.join(dir,'cascade-keys.json');
const wait=ms=>new Promise(resolve=>setTimeout(resolve,ms));
async function record(){
 const code=require('esbuild').buildSync({entryPoints:[path.join(__dirname,'cascade.jsx')],write:false,bundle:true,minify:true,define:{'process.env.NODE_ENV':'"production"'}}).outputFiles[0].text;
 const browser=await require('playwright-core').chromium.launch({channel:'chrome'});
 const tests=[];
 try{
  for(const rtl of [false,true]){
   const forward=rtl?'ArrowLeft':'ArrowRight',back=rtl?'ArrowRight':'ArrowLeft';
   for(const keys of [
    ['e','+Space','-Space','v','Enter','w',back,'Escape',forward,'End','+Space','-Space'],
    ['e',forward,'a','i','v',forward,'w','m','w','Enter'],
    ['End','o','c','q','e',forward,'v',forward,'Escape',back,'Escape'],
    ['e',forward,'+Space','ArrowDown','-Space','+Space','ArrowDown','-Space']
   ]){
    const page=await browser.newPage({viewport:{width:640,height:320}});
    await page.setContent('<body style="margin:0"><div id="root"></div>');
    await page.addScriptTag({content:code});
    await page.evaluate(r=>{document.documentElement.dir=r?'rtl':'ltr';renderMenu(r,r)},rtl);
    await page.getByRole('button').focus();
    const trace=[];
    for(const key of ['ArrowDown',...keys]){
     const method=key.startsWith('+')?'down':key.startsWith('-')?'up':'press';
     await page.keyboard[method](key.replace(/^[+-]/,''));
     await wait(180);
     const state=await page.evaluate(()=>{
      const menus=[...document.querySelectorAll('[role=menu]')];
      const rows=menus.at(-1)?.querySelectorAll('[role=menuitem]')||[];
      return [menus.length,[...rows].indexOf(document.activeElement),chosen.map(id=>id.toLowerCase()),document.activeElement.tagName==='BUTTON'];
     });
     assert(state[0]?state[1]>=0:state[3],key);
     trace.push({key,state});
    }
    tests.push({rtl,trace});await page.close();
   }
  }
 }finally{await browser.close()}
 fs.writeFileSync(file,JSON.stringify(tests));
}
async function replay(){
 process.env.SLINT_BACKEND='winit-skia-software';
 const slint=require('slint-ui');
 const src=path.resolve(__dirname,'../gallery/only-cascade.slint');
 const map={ArrowDown:'DownArrow',ArrowRight:'RightArrow',ArrowLeft:'LeftArrow',End:'End',Space:'Space',Enter:'Return',Escape:'Escape'};
 const fields=Object.entries(map).map(([name,key])=>'out property <string> k'+name+': Key.'+key+';').join(' ');
 const source=fs.readFileSync(src,'utf8').replace('inherits Window {','inherits Window {'+fields+
  ' public function start(){file.focus();} out property <bool> on-trigger:file.focused; out property <int> depth:panel.depth; out property <int> cursor:panel.cursor; callback record(string);').replace('root.last = id;', 'root.last = id; root.record(id);');
 const Probe=slint.loadSource(source,src,{style:'fluent',quiet:true}).CascadeGallery;
 slint.runEventLoop({quitOnLastWindowClosed:false});
 let checks=0;
 try{
  for(const {rtl,trace} of JSON.parse(fs.readFileSync(file,'utf8'))){
   const w=new Probe({rtl,dark:rtl}),calls=[];
   w.record=id=>calls.push(id);
   try{
    w.show();w.window.dispatchEvent({type:'window-active-changed',active:true});w.start();await wait(50);
    for(const {key,state} of trace){
     const k=key.replace(/^[+-]/,''),text=w['k'+k]||k;
     if(!key.startsWith('-'))w.window.dispatchEvent({type:'key-pressed',text});
     if(!key.startsWith('+'))w.window.dispatchEvent({type:'key-released',text});
     await wait(45);
     assert.deepEqual([w.depth,w.cursor,calls,w.on_trigger],state,'step '+checks+' '+key+' rtl='+rtl);
     checks++;
    }
   }finally{w.hide()}
  }
 }finally{slint.quitEventLoop()}
 fs.writeFileSync(file+'.log',checks+' cascade keyboard snapshots passed');
}
async function main(){
 fs.mkdirSync(dir,{recursive:true});
 if(process.argv.includes('--private-desktop'))return replay();
 if(!process.argv.includes('--replay'))await record();
 fs.writeFileSync(file+'.log','');
 const result=require('node:child_process').spawnSync('python',['-c',
  "import sys;sys.path.insert(0,'reference');from hidden_viewer import run_hidden;run_hidden(sys.argv[1],sys.argv[2],'--private-desktop',timeout=90)",
  process.execPath,__filename],{cwd:path.resolve(__dirname,'..'),stdio:'inherit'});
 console.log(fs.readFileSync(file+'.log','utf8'));
 if(result.status!==0)process.exitCode=1;
}
main().catch(e=>{if(process.argv.includes('--private-desktop'))fs.writeFileSync(file+'.log',e.stack);console.error(e);process.exitCode=1});
