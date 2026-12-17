const {chromium}=require('playwright-core'),path=require('path'),fs=require('fs'),assert=require('node:assert/strict');
const percent=Number(process.argv[2]||100);
assert([100,125,150,175,200].includes(percent));
const dir=path.resolve(__dirname,percent===100?'../.local/badges':'../.local/badge-dpi/'+percent);
fs.mkdirSync(dir,{recursive:true});
const code=require('esbuild').buildSync({entryPoints:[path.join(__dirname,'badges.jsx')],write:false,bundle:true,minify:true,define:{'process.env.NODE_ENV':'"production"'}}).outputFiles[0].text;
(async()=>{
 const browser=await chromium.launch({channel:'chrome'});
 try{
 const p=await browser.newPage({locale:"en-US",deviceScaleFactor:percent/100,viewport:{width:896,height:752}});
 p.setDefaultTimeout(3000);
 await p.setContent('<body style="margin:0"><div id="root"></div>');
 await p.addScriptTag({content:code});
 for(const dark of [false,true])for(const shape of ['circular','rounded','square'])for(const out of [false,true]){
  await p.evaluate(args=>show(...args),[dark,shape,out]);await p.waitForTimeout(100);
  const name=[+dark,shape,+out].join('-');
  await p.screenshot({path:path.join(dir,name+'.png')});
  const data=await p.locator('.fui-FluentProvider > div > :first-child').evaluateAll(xs=>xs.map(x=>{
    const b=x.getBoundingClientRect(),s=getComputedStyle(x);
    return [b.x,b.y,b.width,b.height,x.textContent,s.fontSize,s.backgroundColor,s.color,x.getAttribute('aria-label'),getComputedStyle(x,'::after').borderTopColor];
  }));
  assert.equal(data.length,128);
  fs.writeFileSync(path.join(dir,name+'.json'),JSON.stringify(data));
  for(let i=80;i<128;i+=8){
   assert.deepEqual(data.slice(i+3,i+8).map(c=>c[4]),['7','0','','','99+']);
   assert.equal(data[i+5][2],0);
   assert.equal(data[i+6][2],6);
  }
 }
 if(percent!==100)return;
 const cases=[];
 for(const size of ['tiny','extra-small','small','medium','large','extra-large'])
 for(const count of [-3,0,1,2.5,9,10,99,100,101])
 for(const options of [{},{showZero:true},{dot:true},{overflowCount:9},{overflowCount:2.5},{children:'Pinned'},{children:0},{children:''},{children:'A',dot:true}])
  cases.push({size,count,...options});
 await p.evaluate(cases=>window.counters(cases),cases);
 const counters=p.locator('.fui-CounterBadge');
 await counters.nth(cases.length-1).waitFor({state:'attached'});
 const states=await counters.evaluateAll(nodes=>nodes.map(el=>{
  const b=el.getBoundingClientRect();
  return {text:el.textContent,visible:getComputedStyle(el).display!=='none',w:b.width,h:b.height};
 }));
 assert.equal(states.length,cases.length);
 fs.writeFileSync(path.join(dir,'counter-states.json'),JSON.stringify({cases,states}));
 }finally{await browser.close()}
})();
