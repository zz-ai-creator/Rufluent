const fs=require('node:fs')
const assert=require('node:assert/strict')
const {chromium}=require('playwright-core')
const {capture}=require('./stable.cjs')
const version=JSON.parse(fs.readFileSync('node_modules/@fluentui/react-components/package.json')).version
assert.equal(version,'9.75.0')
const code=require('esbuild').buildSync({entryPoints:['progress.jsx'],bundle:true,write:false,minify:true}).outputFiles[0].text
async function run(){
  const root='../../.local/m10/progress'
  fs.mkdirSync(root,{recursive:true})
  const browser=await chromium.launch({channel:'chrome',headless:true})
  const report={version,browser:browser.version(),cases:{}}
  try{
    for(const scheme of ['light','dark']) for(const scale of [1,2]){
      const page=await browser.newPage({viewport:{width:240,height:200},deviceScaleFactor:scale})
      await page.setContent('<body style="margin:0"><main></main></body>')
      await page.evaluate(v=>window.scheme=v,scheme)
      await page.addScriptTag({content:code})
      await page.waitForSelector('.fui-ProgressBar')
      const key=scheme+'-'+scale
      report.cases[key]=[]
      for(let step=0;step<5;step++){
        if(step){
          await page.locator('button').click()
          await page.mouse.move(1,1)
          await page.evaluate(()=>new Promise(done=>requestAnimationFrame(()=>requestAnimationFrame(()=>done()))))
        }
        const hashes=await capture(page,root+'/'+key+'-'+step+'.png')
        const rows=await page.locator('[role=progressbar]').evaluateAll(nodes=>nodes.map(el=>{
          function box(n){
            const {x,y,width,height}=n.getBoundingClientRect()
            const {backgroundColor,borderRadius}=getComputedStyle(n)
            return {x,y,width,height,backgroundColor,borderRadius}
          }
          return {name:el.ariaLabel,min:Number(el.getAttribute("aria-valuemin")),max:Number(el.getAttribute("aria-valuemax")),rail:box(el),bar:box(el.querySelector('.fui-ProgressBar__bar')),value:el.getAttribute('aria-valuenow')}
        }))
        assert.equal(rows.length,6)
        report.cases[key].push({hashes,rows})
      }
      await page.close()
    }
    fs.writeFileSync(root+'/reference.json',JSON.stringify(report))
  }finally{await browser.close()}
}
run().catch(e=>{console.error(e);process.exitCode=1})
