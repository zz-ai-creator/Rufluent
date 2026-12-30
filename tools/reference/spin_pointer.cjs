const fs=require('node:fs')
const assert=require('node:assert/strict')
const {chromium}=require('playwright-core')
const version=require('./node_modules/@fluentui/react-components/package.json').version
assert.equal(version,'9.75.0')
const code=require('esbuild').buildSync({entryPoints:['spins.jsx'],bundle:true,write:false}).outputFiles[0].text
async function run(){
 const root=fs.mkdtempSync('../../target/rust/spin-pointer-web-')
 console.log(root)
 const cases=[]
 const browser=await chromium.launch({channel:'chrome',headless:true})
 try{
  for(const seq of [['up','up','down','down','up'],['up','up','ArrowUp','up'],['up','Tab','up'],['up','down','down','down'],['ArrowUp','ArrowUp','up']]){
   const page=await browser.newPage({viewport:{width:272,height:512},offline:true})
   await page.setContent('<!doctype html><body style="margin:0"><div id="app"></div></body>')
   await page.addScriptTag({content:code})
   const input=page.locator('input').last()
   await input.waitFor()
   const result=[]
   const points={}
   for(const dir of ['up','down']){
    const b=await page.getByRole('button',{name:'Rejected '+dir}).boundingBox()
    points[dir]=[Math.floor(b.x+b.width/2),Math.floor(b.y+b.height/2)]
   }
   for(const action of seq){
    if(action==='up'||action==='down')await page.getByRole('button',{name:'Rejected '+action}).click()
    else {
     await input.focus()
     await page.keyboard.press(action)
    }
    await page.waitForTimeout(50)
    result.push(await input.evaluate(el=>({
     value:el.value,requests:window.requests.map(r=>r[2]),focus:document.activeElement.ariaLabel
    })))
   }
   cases.push({seq,points,result})
   await page.close()
  }
  fs.writeFileSync(root+'/cases.json',JSON.stringify({version,browser:browser.version(),cases},null,2))
 }finally{await browser.close()}
}
run().catch(e=>{console.error(e);process.exitCode=1})