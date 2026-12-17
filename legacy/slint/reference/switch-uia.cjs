const checkbox=process.argv.includes('--checkbox');
const kind=checkbox?'checkbox':'switch',width=checkbox?768:640;
const schemes=[0];
const {chromium}=require('playwright-core'),path=require('path'),fs=require('fs'),assert=require('node:assert/strict');
const dir=path.resolve(__dirname,'../.local/'+kind+'-uia');
fs.mkdirSync(dir,{recursive:true});
const code=require('esbuild').buildSync({entryPoints:[path.join(__dirname,kind+'.jsx')],loader:{".svg":"dataurl"},write:false,bundle:true,minify:true,define:{'process.env.NODE_ENV':'"production"'}}).outputFiles[0].text;
(async()=>{
 const browser=await chromium.launch({channel:'chrome'});
 try{
 const tests=[];
 const p=await browser.newPage({viewport:{width,height:384}});
 const cdp=await p.context().newCDPSession(p);
 const scale=async percent=>{
   await cdp.send('Emulation.setDeviceMetricsOverride',{width,height:384,mobile:false,deviceScaleFactor:percent/100});
   await p.waitForFunction(v=>devicePixelRatio===v,percent/100);
 };
 await p.setContent('<body style="margin:0"><div id="root"></div>');
 await p.addScriptTag({content:code});
 for(const wide of [false,true])for(const scheme of schemes)for(const rtl of [false,true]){
   const c={id:tests.length,scheme,rtl,wide};
   await p.evaluate(o=>show(o),c);
   await p.waitForTimeout(250);
   assert.equal(await p.getByRole(kind,{name:'Preview'}).count(),checkbox?48:24);
   c.states=[];
   for(const action of ['dpi100','Tab','Space','Tab','Space','dpi125','Space','dpi150','Space','dpi175','Space','dpi200','Space','dpi100',...(checkbox?[2,44]:[4,20])]){
    if(typeof action==='number')await p.locator('input').nth(action).click({force:true});
    else if(action.startsWith('dpi'))await scale(Number(action.slice(3)));
    else await p.keyboard.press(action);
    const rows=await p.locator('input').evaluateAll(list=>list.map(input=>{
     const {x,y,width,height}=input.getBoundingClientRect();
     return [!input.disabled,input.indeterminate?2:Number(input.checked),[x,y,width,height].map(v=>v*devicePixelRatio)];
    }));
    c.states.push({action,percent:await p.evaluate(()=>devicePixelRatio*100),rows});
   }
   tests.push(c);
 }
 fs.writeFileSync(path.join(dir,'tests.json'),JSON.stringify(tests));
 }finally{await browser.close()}
})();
