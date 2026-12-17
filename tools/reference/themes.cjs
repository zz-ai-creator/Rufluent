const fs=require('node:fs')
const assert=require('node:assert/strict')
const {chromium}=require('playwright-core')
const version=JSON.parse(fs.readFileSync('node_modules/@fluentui/react-components/package.json')).version
assert.equal(version,'9.75.0')
const api=require('@fluentui/react-components')
const catalog=require('../../catalog/themes.json')
assert.equal(Object.keys(catalog.themes).length,7)
for(const [name,values] of Object.entries(catalog.themes)) assert.deepEqual(values,api[name])
assert.deepEqual(catalog.typography,api.typographyStyles)
const code=require('esbuild').buildSync({entryPoints:['themes.jsx'],bundle:true,write:false,minify:true}).outputFiles[0].text
const dir='../../.local/m10/themes'
fs.mkdirSync(dir,{recursive:true})
async function run(){
  const browser=await chromium.launch({channel:'chrome',headless:true})
  try {
    for(const theme of ['light','dark']) for(const scale of [1,2]){
      const page=await browser.newPage({deviceScaleFactor:scale,viewport:{width:360,height:448}})
      await page.setContent('<body style="margin:0"><main></main></body>')
      await page.evaluate(dark=>window.dark=dark,theme==='dark')
      await page.addScriptTag({content:code})
      const fields=page.locator('button,input')
      await fields.last().waitFor()
      assert.equal(await fields.count(),8)
      await page.evaluate(()=>document.fonts.ready)
      await page.waitForTimeout(300)
      const boxes=await fields.evaluateAll(nodes=>nodes.map(node=>{
        const {x,y,width,height}=(node.closest('.fui-Input') || node).getBoundingClientRect()
        return {label:node.getAttribute('aria-label') || node.textContent,x,y,width,height}
      }))
      const path=dir+'/'+theme+scale
      await page.screenshot({path:path+'-react.png'})
      fs.writeFileSync(path+'.json',JSON.stringify({version,scale,theme,browser:browser.version(),boxes}))
      await page.close()
    }
  } finally {await browser.close()}
}
run().catch(error=>{console.error(error);process.exitCode=1})
