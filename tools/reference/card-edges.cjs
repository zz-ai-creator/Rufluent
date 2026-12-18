const fs = require('node:fs')
const assert = require('node:assert/strict')
const {chromium} = require('playwright-core')
const {capture} = require('./stable.cjs')
const version = require('./node_modules/@fluentui/react-components/package.json').version
assert.equal(version,'9.75.0')
const code = require('esbuild').buildSync({entryPoints:['card-edges.jsx'],bundle:true,write:false,minify:true}).outputFiles[0].text

async function run(){
  const root='../../target/card-edges'
  fs.mkdirSync(root,{recursive:true})
  const browser=await chromium.launch({channel:'chrome',headless:true})
  const report={version,browser:browser.version(),cases:{}}
  try {
    for(const scheme of ['light','dark']) for(const scale of [1,2]){
      const key=scheme+'-'+scale
      const page=await browser.newPage({viewport:{width:320,height:840},deviceScaleFactor:scale})
      await page.setContent('<body style="margin:0"><main></main></body>')
      await page.evaluate(s=>window.scheme=s,scheme)
      await page.addScriptTag({content:code})
      await page.waitForSelector('#wrap-header')
      const hashes=await capture(page,root+'/'+key+'.png')
      const boxes=await page.evaluate(()=>Object.fromEntries(Array.from(document.querySelectorAll('main [id]')).filter(n=>n.id && n.id.match(/^(vertical-|horizontal-|floating|wrap|nested-)/)).map(n=>{
        const {x,y,width,height}=n.getBoundingClientRect()
        return [n.id,{x,y,width,height}]
      })))
      assert.equal(Object.keys(boxes).length,19)
      report.cases[key]={hashes,boxes}
      await page.close()
    }
    fs.writeFileSync('../../target/card-edges-react.json',JSON.stringify(report,null,2)+'\n')
  } finally { await browser.close() }
}
run().catch(error=>{console.error(error); process.exitCode=1})
