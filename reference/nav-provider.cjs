const {chromium}=require('playwright-core'),path=require('path'),fs=require('fs');
const dir=path.resolve(__dirname,'../.local/nav-provider');
fs.mkdirSync(dir,{recursive:true});
const code=require('esbuild').buildSync({entryPoints:[path.join(__dirname,'nav-provider.jsx')],write:false,bundle:true,minify:true,define:{'process.env.NODE_ENV':'"production"'}}).outputFiles[0].text;
(async()=>{
 const browser=await chromium.launch({channel:'chrome'});
 try{
 const p=await browser.newPage({viewport:{width:300,height:300}});
 await p.setContent('<!doctype html><body style="margin:0"><div id="root"></div>');
 await p.addScriptTag({content:code});
 const tests=[];
 for(let id=0;id<6;id++){
  const cfg={id,scheme:[0,1,7][id%3],rtl:!!(id%2),multiple:id<3,small:!!(id%2),steps:[]};
  await p.evaluate(o=>{document.documentElement.dir=o.rtl?'rtl':'ltr';show(o)},cfg);
  let current="Home";
  for(const [i,label] of ["","Tools","Brush","View","Output","View","Help","Tools"].entries()){
   let pointer;
   if(label){
    const loc=p.getByText(label,{exact:true});
    const b=await loc.boundingBox({timeout:2500});
    pointer=[b.x+b.width/2,b.y+b.height/2];
    await p.mouse.click(...pointer);
    await p.mouse.move(1,1);
    if(!['Tools','View'].includes(label))current=label;
   }
   await p.waitForTimeout(330);
   const data=await p.evaluate(()=>({
    group:window.group,events:events.join(''),
    opened:[...document.querySelectorAll('.fui-NavCategoryItem[aria-expanded=true]')].map(e=>e.textContent).join(''),
    boxes:[...document.querySelectorAll('.fui-NavItem,.fui-NavCategoryItem,.fui-NavSubItem')].map(e=>{const r=e.getBoundingClientRect();return [r.x-8,r.top,r.right+8,r.bottom]})
   }));
   cfg.steps.push({pointer,state:[current,data.group,data.opened,data.events].join('/'),boxes:data.boxes});
   await p.screenshot({path:path.join(dir,id+'-'+i+'.png')});
  }
  tests.push(cfg);
 }
 fs.writeFileSync(path.join(dir,'tests.json'),JSON.stringify(tests));
 }finally{await browser.close()}
})();
