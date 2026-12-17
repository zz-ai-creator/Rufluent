const {chromium}=require('playwright-core'),path=require('path'),fs=require('fs');
const dir=path.resolve(__dirname,'../.local/menu-groups');
fs.mkdirSync(dir,{recursive:true});
const code=require('esbuild').buildSync({entryPoints:[path.join(__dirname,'menu-groups.jsx')],write:false,bundle:true,minify:true,define:{'process.env.NODE_ENV':'"production"'}}).outputFiles[0].text;
(async()=>{
 const browser=await chromium.launch({channel:'chrome'});
 try{
 const p=await browser.newPage({viewport:{width:300,height:252}});
 await p.setContent('<!doctype html><body style="margin:0"><div id="root"></div>');
 await p.addScriptTag({content:code});
 let id=0;
 for(const scheme of [0,1,2,3,4,5,6,7,8])for(const rtl of [false,true])for(const branch of [false,true]){
  const cfg={scheme,rtl,branch};
  await p.evaluate(o=>{window.events='';document.documentElement.dir=o.rtl?'rtl':'ltr';show(o)},{id,...cfg});
  await p.waitForTimeout(240);
  const data=await p.evaluate(()=>{
   const boxes=[...document.querySelectorAll('.fui-MenuGroupHeader,[role=menuitem],.fui-MenuDivider')].map(e=>{const b=e.getBoundingClientRect();return [b.left,b.top,b.right,b.bottom]});
   const ids=[...document.querySelectorAll('[role=group]')].map(e=>e.querySelector('.fui-MenuGroupHeader').id);
   const flags=[...document.querySelectorAll('[role=menuitem]')].map(e=>!!e.querySelector('.fui-MenuItem__submenuIndicator'));
   return {boxes,ids,flags};
  });
  if(!id)console.log(data);
  fs.writeFileSync(path.join(dir,id+'.boxes'),JSON.stringify(data));
  fs.writeFileSync(path.join(dir,id+'.json'),JSON.stringify(cfg));
  await p.screenshot({path:path.join(dir,id+'.png')});
  id++;
 }
 }finally{await browser.close()}
})();
