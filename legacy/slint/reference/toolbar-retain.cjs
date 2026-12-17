const {chromium}=require('playwright-core'),path=require('path'),fs=require('fs');
const dir=path.resolve(__dirname,'../.local/toolbar');
fs.mkdirSync(dir,{recursive:true});
const code=require('esbuild').buildSync({entryPoints:[path.join(__dirname,'toolbar-retain.jsx')],loader:{".svg":"dataurl"},write:false,bundle:true,minify:true,define:{'process.env.NODE_ENV':'"production"'}}).outputFiles[0].text;
(async()=>{
 const browser=await chromium.launch({channel:'chrome'});
 try{
 const cases=[];
 for(const rtl of [false,true])for(const controlled of [false,true]){
   const p=await browser.newPage();
   await p.setContent('<div id="root"></div>');
   await p.addScriptTag({content:code});
   const config={rtl,controlled,order:'abcr',style:'xca',align:'l'};
   const steps=[];
   for(const op of ['=abcr','?','b','r','=bxlr','x','=abcxlr','c','l','=x','x','=bcr','b','!','c','=abcxlr','a','r']){
     if(op.startsWith('=')||op==='!'||op==='?'){
       if(op==='?'){if(!controlled){config.style='b';config.align='r'}}
       else if(op==='!'){config.style=[...Array.from({length:80},(_,i)=>'hidden'+i),'b','x'];config.align='r'}
       else config.order=op.slice(1);
       await p.evaluate(c=>show(c),config);
     }else await p.getByRole('lr'.includes(op)?'radio':'button',{name:op,exact:true}).click({timeout:2000});
     const state=await p.evaluate(()=>({changes:window.changes,checked:[...document.querySelectorAll('[aria-pressed=true],[aria-checked=true]')].map(e=>e.textContent).join('')}));
     steps.push({op,...state});
   }
   cases.push({rtl,controlled,steps});
   await p.close();
 }
 fs.writeFileSync(path.join(dir,'retain.json'),JSON.stringify(cases));
 }finally{await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1});
