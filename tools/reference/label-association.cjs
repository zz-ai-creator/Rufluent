const fs=require('node:fs')
const assert=require('node:assert/strict')
const {chromium}=require('playwright-core')
const {capture}=require('./stable.cjs')
const version=JSON.parse(fs.readFileSync('node_modules/@fluentui/react-components/package.json')).version
assert.equal(version,'9.75.0')
const code=require('esbuild').buildSync({entryPoints:['label-association.jsx'],bundle:true,write:false,minify:true}).outputFiles[0].text
async function run(){
  const root='../../.local/m10/label-association'
  fs.mkdirSync(root,{recursive:true})
  const browser=await chromium.launch({channel:'chrome',headless:true})
  const report={version,browser:browser.version(),cases:{}}
  try{
    for(const scheme of ['light','dark']) for(const scale of [1,2]){
      const page=await browser.newPage({viewport:{width:240,height:120},deviceScaleFactor:scale})
      await page.setContent('<body style="margin:0"><main></main></body>')
      await page.evaluate(v=>window.scheme=v,scheme)
      await page.addScriptTag({content:code})
      await page.waitForSelector('label')
      const key=scheme+'-'+scale
      const hashes=await capture(page,root+'/'+key+'.png')
      const trace=[]
      for(const label of ['Permissions','Space','Restricted']){
        if(label==='Space') await page.keyboard.press('Space')
        else {
          const box=await page.locator('label[aria-label="'+label+'"]').boundingBox()
          await page.mouse.click(box.x+box.width/2,box.y+box.height/2)
        }
        trace.push(await page.evaluate(action=>({
          action, focus:document.activeElement.id,
          access:document.querySelector('#access').checked,
          locked:document.querySelector('#locked').checked, changes:window.changes.slice()
        }),label))
      }
      assert.deepEqual(trace.map(t=>t.changes),[[true],[true,false],[true,false]])
      report.cases[key]={hashes,trace}
      await page.close()
    }
    fs.writeFileSync(root+'/reference.json',JSON.stringify(report,null,2)+'\n')
  }finally{await browser.close()}
}
run().catch(e=>{console.error(e);process.exitCode=1})
