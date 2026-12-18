const fs=require('node:fs')
const assert=require('node:assert/strict')
const {chromium}=require('playwright-core')
const {capture}=require('./stable.cjs')
const version=require('./node_modules/@fluentui/react-components/package.json').version
assert.equal(version,'9.75.0')
const code=require('esbuild').buildSync({entryPoints:['button-contract.jsx'],bundle:true,write:false,minify:true}).outputFiles[0].text
async function run(){
  const root='../../target/button-contract-web'
  fs.mkdirSync(root,{recursive:true})
  const browser=await chromium.launch({channel:'chrome',headless:true})
  const report={version,browser:browser.version(),cases:{}}
  try{
    for(const scheme of ['light','dark'])for(const scale of [1,2]){
      const key=scheme+'-'+scale
      const page=await browser.newPage({viewport:{width:240,height:480},deviceScaleFactor:scale})
      await page.setContent('<body style="margin:0"><main></main></body>')
      await page.evaluate(v=>window.scheme=v,scheme)
      await page.addScriptTag({content:code})
      await page.waitForSelector('.fui-Button')
      const hashes=await capture(page,root+'/'+key+'.png')
      const rows=await page.getByRole('button').evaluateAll(nodes=>nodes.map(el=>{
        const rect=node=>{
          const {x,y,width,height}=node.getBoundingClientRect()
          return {x,y,width,height}
        }
        const icon=el.querySelector('.fui-Button__icon')
        return {name:el.getAttribute('aria-label')||el.textContent,box:rect(el),
          radius:parseFloat(getComputedStyle(el).borderTopLeftRadius),
          icon:icon?rect(icon):null,disabled:el.disabled,ariaDisabled:el.getAttribute('aria-disabled')}
      }))
      assert.equal(rows.length,11)
      const trace=[]
      for(const action of ['Tab','Enter','Tab','Enter','Space','Tab','Enter','Space','Tab','Enter','Space','Shift+Tab']){
        await page.keyboard.press(action)
        trace.push(await page.evaluate(key=>{
          const el=document.activeElement
          return {key,focus:el.getAttribute('aria-label')||el.textContent,events:window.activations.slice()}
        },action))
      }
      assert.deepEqual(trace.filter(t=>t.key.includes('Tab')).map(t=>t.focus),['Save','Pending','Waiting','Small','Waiting'])
      assert.deepEqual(trace.at(-1).events,['Save','Small','Small'])
      report.cases[key]={hashes,rows,trace}
      await page.close()
    }
    fs.writeFileSync(root+'/reference.json',JSON.stringify(report,null,2)+'\n')
  }finally{await browser.close()}
}
run().catch(error=>{console.error(error);process.exitCode=1})
