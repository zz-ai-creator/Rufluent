const {chromium}=require('playwright-core'),path=require('path'),fs=require('fs'),assert=require('node:assert/strict');
const icons=process.argv.includes('--icons'),provider=icons||process.argv.includes('--provider');
const dir=path.resolve(__dirname,icons?'../.local/breadcrumb-icons':provider?'../.local/breadcrumb-provider':'../.local/breadcrumb');
fs.mkdirSync(dir,{recursive:true});
const code=require('esbuild').buildSync({entryPoints:[path.join(__dirname,icons?'breadcrumb-icons.jsx':'breadcrumb.jsx')],loader:{".svg":"dataurl"},write:false,bundle:true,minify:true,define:{'process.env.NODE_ENV':'"production"'}}).outputFiles[0].text;
(async()=>{
 const browser=await chromium.launch({channel:'chrome'});
 try{
 const tests=[];
 for(let scheme=0;scheme<(provider?9:2);scheme++)for(const rtl of [false,true]){
 const p=await browser.newPage({viewport:{width:480,height:240}});
 await p.setContent('<body style="margin:0"><div id="root"></div>');
 await p.addScriptTag({content:code});
   const c={id:tests.length,scheme,dark:scheme===1,rtl,steps:[]};
   await p.mouse.move(0,0);
   c.boxes=await p.evaluate(o=>{document.activeElement.blur();events.length=0;return show(o)},c);
   if(icons){
    assert.equal(c.boxes.length,27);
    for(const i of [0,9,18]){
     assert.equal(c.boxes[i].w,c.boxes[i].h);
     assert.equal(c.boxes[i+4].disabled,'true');
     assert.equal(c.boxes[i+8].current,'page');
     assert.equal(c.boxes[i+8].disabled,'true');
    }
   }
   const save=async name=>{await p.waitForTimeout(150);await p.screenshot({path:path.join(dir,'react-'+c.id+'-'+name+'.png')})};
   await save('base');
   if(scheme>1){tests.push(c);await p.close();continue}
   c.keys=icons?Array.from({length:15},()=>['Tab','Enter','Space']).flat():
     ['Tab','Enter','Space','Tab','Enter','Space','Tab','Enter','Space','Tab'];
   c.pressed=[];
   for(const k of c.keys){
     await p.keyboard.down(k);
     c.pressed.push(await p.evaluate(()=>events.length));
     await p.keyboard.up(k);
     c.steps.push(await p.evaluate(()=>[document.activeElement.getAttribute("aria-label")||document.activeElement.textContent,events.length,document.activeElement.closest("nav").getAttribute("aria-label")]));
     if(c.steps.length===1)await save('focus');
   }
   c.pointers=icons?[0,1,2,3,4]:[0,3];
   for(const j of c.pointers){
     await p.locator('.fui-BreadcrumbButton').nth(j).hover();
     await save('hover'+j);
     await p.mouse.down();await save('down'+j);await p.mouse.up();
   }
   c.events=await p.evaluate(()=>events);
   tests.push(c);await p.close();
 }
 fs.writeFileSync(path.join(dir,'tests.json'),JSON.stringify(tests));
 }finally{await browser.close()}
})();
