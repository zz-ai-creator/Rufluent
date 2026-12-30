const fs=require('node:fs')
const assert=require('node:assert/strict')
const {chromium}=require('playwright-core')
const version=require('./node_modules/@fluentui/react-components/package.json').version
assert.equal(version,'9.75.0')
const code=require('esbuild').buildSync({entryPoints:['announce.jsx'],bundle:true,write:false}).outputFiles[0].text
const first=[['Inbox',{}],['Expired',{batchId:'save'}],['Retry',{alert:true}],['Done',{batchId:'save',priority:2}],['   ',{}],['Urgent',{priority:3,polite:true}],['Both',{alert:true,polite:true}]]
const second=[['Export',{priority:1}],['Share',{priority:1}],['Done',{batchId:'save',priority:2}]]
async function run(){
 const out=fs.mkdtempSync('../../target/rust/announce-web-')
 console.log(out)
 const browser=await chromium.launch({channel:'chrome',headless:true})
 try{
  for(const native of [true,false]){
   const page=await browser.newPage()
   page.on('pageerror',e=>console.error(e.message))
   await page.setContent('<!doctype html><div id="app"></div>')
   await page.clock.install({time:new Date('2025-01-01T00:00:00Z')})
   await page.clock.pauseAt(new Date('2025-01-01T00:00:01Z'))
   await page.evaluate(enabled=>{
     window.calls=[];window.intercept=[]
     Object.defineProperty(document,'ariaNotify',{value:enabled?(text,options)=>window.calls.push([text,options]):undefined})
   },native)
   await page.addScriptTag({content:code})
   await page.waitForSelector('button',{state:'attached',timeout:5000})
   await page.clock.runFor(32)
   const states=[]
   async function sample(ms,index,items){
    if(index!==null)await page.evaluate(([i,data])=>{
      window.items=data
      const el=document.querySelectorAll('button')[i]
      el.focus()
      el.click()
    },[index,items])
    if(ms)await page.clock.runFor(ms)
    states.push(await page.evaluate(()=>({focus:document.activeElement.textContent,calls,intercept,regions:[...document.querySelectorAll('[aria-live]')].map(el=>[el.getAttribute('aria-live'),el.textContent])})))
   }
   await sample(0,0,first)
   await sample(1,null)
   await sample(0,1,[['Private',{}]])
   await sample(0,2,second)
   await sample(498,null)
   await sample(1,null)
   await sample(1,null)
   await sample(500,null)
   await page.evaluate(()=>window.detach())
   await sample(501,null)
   fs.writeFileSync(out+'/'+(native?'notify':'dom')+'.json',JSON.stringify({version,browser:browser.version(),first,second,states},null,2))
   await page.close()
  }
 }finally{await browser.close()}
}
run().catch(e=>{console.error(e);process.exitCode=1})
