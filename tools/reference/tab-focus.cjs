const fs=require('node:fs')
const assert=require('node:assert/strict')
const {chromium}=require('playwright-core')
const {capture}=require('./stable.cjs')
const version=JSON.parse(fs.readFileSync('node_modules/@fluentui/react-components/package.json')).version
assert.equal(version,'9.75.0')
const code=require('esbuild').buildSync({entryPoints:['tab-focus.jsx'],bundle:true,write:false,minify:true}).outputFiles[0].text
async function run(){
  const root='../../target/tab-focus'
  fs.mkdirSync(root,{recursive:true})
  const browser=await chromium.launch({channel:'chrome',headless:true})
  const report={version,browser:browser.version(),cases:{}}
  try{
    for(const scheme of ['light','dark']) for(const scale of [1,2]){
      const page=await browser.newPage({viewport:{width:360,height:360},deviceScaleFactor:scale})
      await page.setContent('<body style="margin:0"><main></main></body>')
      await page.evaluate(v=>window.scheme=v,scheme)
      await page.addScriptTag({content:code})
      await page.waitForSelector('.fui-TabList')
      const key=scheme+'-'+scale
      const read=action=>page.evaluate(action=>{
        const all=Array.from(document.querySelectorAll('[role=tab]'))
        return {action,focused:all.indexOf(document.activeElement),changes:window.changes,
          selected:all.flatMap((n,i)=>n.ariaSelected==='true'?[i]:[])}
      },action)
      const trace=[]
      for (const action of ['Tab','ArrowRight','ArrowLeft','Tab','ArrowRight','Enter','Space','Tab','Shift+Tab']){
        await page.keyboard.press(action)
        const row=await read(action)
        if(trace.length===0) row.hashes=await capture(page,root+'/'+key+'.png',{store:root+'/frames'})
        trace.push(row)
      }
      const before=trace.at(-1).changes.length
      for (const name of ['Two 0','Two 0','One 0']){
        await page.getByRole('tab',{name,exact:true}).click()
        trace.push(await read('click:'+name))
      }
      assert.deepEqual(trace.slice(-3).map(row=>row.changes.length-before),[2,3,5])
      report.cases[key]={trace}
      await page.close()
    }
    fs.writeFileSync(root+'/reference.json',JSON.stringify(report))
  }finally{await browser.close()}
}
run().catch(e=>{console.error(e);process.exitCode=1})
