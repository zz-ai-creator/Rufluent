const fs=require('node:fs')
const assert=require('node:assert/strict')
const {chromium}=require('playwright-core')
const {capture}=require('./stable.cjs')
const version=JSON.parse(fs.readFileSync('node_modules/@fluentui/react-components/package.json')).version
assert.equal(version,'9.75.0')
const code=require('esbuild').buildSync({entryPoints:['icon-component.jsx'],bundle:true,write:false,minify:true}).outputFiles[0].text
async function run(){
  const root='../../target/icons/web'
  fs.mkdirSync(root,{recursive:true})
  const browser=await chromium.launch({channel:'chrome',headless:true})
  const icons=JSON.parse(fs.readFileSync('node_modules/@fluentui/react-icons/package.json')).version
  assert.equal(icons,'2.0.344')
  const report={icons,version,browser:browser.version(),cases:{}}
  try{
    for(const scheme of ['light','dark']) for(const scale of [1,2]){
      const page=await browser.newPage({viewport:{width:240,height:96},deviceScaleFactor:scale})
      await page.setContent('<body style="margin:0"><main></main></body>')
      await page.evaluate(v=>window.scheme=v,scheme)
      await page.addScriptTag({content:code})
      await page.waitForSelector('svg')
      const key=scheme+'-'+scale
      const hashes=await capture(page,root+'/'+key+'.png')
      const rows=await page.locator('svg').evaluateAll(items=>items.map(el=>{
        const {x,y,width,height}=el.getBoundingClientRect()
        return {x,y,width,height,fill:getComputedStyle(el).fill,path:el.querySelector('path').getAttribute('d'),
          role:el.getAttribute('role'),name:el.getAttribute('aria-label'),hidden:el.getAttribute('aria-hidden')}
      }))
      assert.deepEqual(rows.map(r=>r.name),[null,'More','Expand',null])
      assert.deepEqual(rows.map(r=>r.role),[null,'img','img',null])
      assert.deepEqual(rows.map(r=>r.hidden),['true',null,null,'true'])
      assert.deepEqual(rows.map(r=>r.width),[16,20,24,32])
      report.cases[key]={hashes,rows}
      await page.close()
    }
    fs.writeFileSync(root+'/reference.json',JSON.stringify(report))
  }finally{await browser.close()}
}
run().catch(e=>{console.error(e);process.exitCode=1})
