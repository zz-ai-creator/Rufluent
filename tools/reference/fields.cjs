const fs=require('node:fs')
const assert=require('node:assert/strict')
const {chromium}=require('playwright-core')
const version=JSON.parse(fs.readFileSync('node_modules/@fluentui/react-components/package.json')).version
assert.equal(version,'9.75.0')
const code=require('esbuild').buildSync({entryPoints:['fields.jsx'],bundle:true,write:false,minify:true}).outputFiles[0].text
const {capture}=require('./stable.cjs')
const dir='../../target/field-appearances'
fs.mkdirSync(dir,{recursive:true})
async function run(){
  const browser=await chromium.launch({channel:'chrome',headless:true})
  try {
    for(const theme of ['light','dark']) for(const scale of [1,2]){
      const page=await browser.newPage({deviceScaleFactor:scale,viewport:{width:360,height:400}})
      await page.setContent('<body style="margin:0"><main></main></body>')
      await page.evaluate(dark=>window.dark=dark,theme==='dark')
      await page.addScriptTag({content:code})
      const fields=page.locator('input,select')
      await fields.last().waitFor()
      assert.equal(await fields.count(),8)
      await page.evaluate(()=>document.fonts.ready)
      await page.waitForTimeout(300)
      const boxes=await fields.evaluateAll(nodes=>nodes.map(node=>{
        const {x,y,width,height}=node.parentElement.getBoundingClientRect()
        return {label:node.getAttribute('aria-label'),x,y,width,height}
      }))
      const path=dir+'/'+theme+scale
      const hashes=await capture(page,path+'-react.png')
      fs.writeFileSync(path+'.json',JSON.stringify({version,scale,theme,browser:browser.version(),boxes,hashes}))
      await page.close()
    }
  } finally {await browser.close()}
}
run().catch(error=>{console.error(error);process.exitCode=1})
