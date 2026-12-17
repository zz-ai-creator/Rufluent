const {chromium}=require('playwright-core'),path=require('path'),fs=require('fs'),assert=require('node:assert/strict');

const forced=process.argv.includes('--forced');
const pointer=forced||process.argv.includes('--pointer');
const dir=path.resolve(__dirname,forced?'../.local/swatch-forced':pointer?'../.local/swatch-pointer':'../.local/swatch-tab');
fs.mkdirSync(dir,{recursive:true});
const code=require('esbuild').buildSync({entryPoints:[path.join(__dirname,'swatch-grid.jsx')],loader:{".svg":"base64"},write:false,bundle:true,minify:true,define:{'process.env.NODE_ENV':'"production"'}}).outputFiles[0].text;
(async()=>{
 const browser=await chromium.launch({channel:'chrome'});
 try{
 const tests=[];
 const p=await browser.newPage({viewport:{width:480,height:240}});
 await p.setContent('<body style="margin:0"><div id="root"></div>');
 await p.addScriptTag({content:code});
 for(const dark of [false,true])for(const rtl of [false,true])for(const size of ['medium','small','large','extra-small']){
  if(forced)await p.emulateMedia({forcedColors:'active',colorScheme:dark?'dark':'light'});
  const c={id:tests.length,tab:true,forced,rtl,size,dark,steps:[]};
  c.boxes=await p.evaluate(o=>show(o),c);
  const keys=['Tab','ArrowRight','End','Tab','Space','Tab','Enter','Tab','Tab','Tab','Tab','Tab','Space','Tab','Enter','Shift+Tab','Shift+Tab','Space'];
  const mouse=['Tab','move:2','down:2','move:-1','up:-1','Tab','click:2','Tab','click:9','Tab','Shift+Tab','click:1','move:0','down:0','up:0','move:0','down:0','up:0','move:3','down:3','up:3','move:-1','Shift+Tab'];
  for(const action of pointer?mouse:keys){
   const [key,index]=action.split(':');
   let target;
   if(index===undefined)await p.keyboard.press(key);
   else{
    const [,x,y,w,h]=c.boxes[+index]??['',2,2,0,0];
    target=[x+w/2,y+h/2];
    await p.mouse.move(...target);
    if(key==='click')await p.mouse.click(...target);
    if(key==='down')await p.mouse.down();
    if(key==='up')await p.mouse.up();
    await p.waitForTimeout(120);
   }
   const state=await p.evaluate(()=>[document.activeElement.ariaLabel||'-',events.join(''),document.querySelector('[aria-selected=true],[aria-checked=true]')?.ariaLabel].join('/'));
   const styles=forced?await p.evaluate(()=>{
    if(!matchMedia('(forced-colors: active)').matches)throw new Error('Forced colors inactive');
    return [...document.querySelectorAll('button,.fui-EmptySwatch')].map(el=>{
     const s=getComputedStyle(el);
     const icon=el.querySelector('svg');
     return [s.backgroundColor,s.borderColor,s.boxShadow,s.outlineColor,s.forcedColorAdjust,
       icon?getComputedStyle(icon).fill:null];
    });
   }):undefined;
   c.steps.push({key,target,state,styles});
   await p.screenshot({path:path.join(dir,'react-'+c.id+'-'+(c.steps.length-1)+'.png')});
  }
  console.log(c.id,c.steps.map(s=>s.state.split('/')[0]).join(','),c.steps.at(-1).state);
  tests.push(c);
 }
 fs.writeFileSync(path.join(dir,'tests.json'),JSON.stringify(tests));
 }finally{await browser.close()}
})();
