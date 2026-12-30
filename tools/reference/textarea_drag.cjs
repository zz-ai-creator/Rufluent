const fs = require('node:fs')
const path = require('node:path')
const {chromium} = require('playwright-core')
const assert=require('node:assert/strict')
const code=require('esbuild').buildSync({entryPoints:['inputs.jsx'],bundle:true,minify:true,write:false}).outputFiles[0].text
async function main(){
 const browser=await chromium.launch({channel:'chrome',headless:true})
 const root=fs.mkdtempSync('../../target/rust/textarea-drag-web-')
 console.log(root)
 const version=require('./node_modules/@fluentui/react-components/package.json').version
 const results={version,browser:browser.version(),profiles:{}}
 try{
 for(const theme of ['light','dark'])for(const scale of [1,2]){
  assert.equal(version,"9.75.0")
  const page=await browser.newPage({viewport:{width:720,height:660},deviceScaleFactor:scale,reducedMotion:'reduce'})
  await page.setContent('<!doctype html><body style="margin:0">')
  await page.evaluate(dark=>Object.assign(window,{dark,multiline:true}),theme==='dark')
  await page.addScriptTag({content:code})
  await page.waitForSelector('textarea')
  const read=()=>page.locator('textarea').evaluateAll(nodes=>nodes.map(el=>{
   const {x,y,width,height}=el.getBoundingClientRect()
   return {label:el.getAttribute('aria-label'),mode:getComputedStyle(el).resize,x,y,width,height,value:el.value}
  }))
  const before=await read()
  assert.equal(before.length,36)
  const steps=[]
  for(const row of before){
   assert.equal(row.mode,'none')
   const x=row.x+row.width-4,y=row.y+row.height-4
   await page.mouse.move(x,y)
   await page.mouse.down()
   await page.mouse.move(x+12,y+10)
   await page.mouse.up()
   assert.deepEqual(await read(),before)
   steps.push({pointerMove:[x,y]},{pointerDown:[x,y]},{pointerMove:[x+12,y+10]},{pointerUp:[x+12,y+10]},{inspect:row.label})
  }
  results.profiles[theme+'-'+scale]={before,steps}
  await page.close()
 }
 } finally {await browser.close()}
 fs.writeFileSync(path.join(root,'drag-web.json'),JSON.stringify(results))

}
main().catch(e=>{console.error(e);process.exitCode=1})
