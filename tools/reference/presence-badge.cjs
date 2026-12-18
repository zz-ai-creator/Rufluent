const fs=require('node:fs')
const assert=require('node:assert/strict')
const {chromium}=require('playwright-core')
const {capture}=require('./stable.cjs')
const version=require('./node_modules/@fluentui/react-components/package.json').version
assert.equal(version,'9.75.0')
const code=require('esbuild').buildSync({entryPoints:['presence-badge.jsx'],bundle:true,write:false,minify:true}).outputFiles[0].text
async function run(){
  const root='../../target/presence-badge'
  fs.mkdirSync(root,{recursive:true})
  const browser=await chromium.launch({channel:'chrome',headless:true})
  const report={version,browser:browser.version(),cases:{}}
  try{
    for(const scheme of ['light','dark'])for(const scale of [1,2]){
      const key=scheme+'-'+scale
      const page=await browser.newPage({viewport:{width:288,height:768},deviceScaleFactor:scale})
      await page.setContent('<body style="margin:0"><main></main></body>')
      await page.evaluate(v=>window.scheme=v,scheme)
      await page.addScriptTag({content:code})
      await page.waitForSelector('.fui-PresenceBadge')
      const hashes=await capture(page,root+'/'+key+'.png')
      const rows=await page.locator('.fui-PresenceBadge').evaluateAll(nodes=>nodes.map((el,index)=>{
        const rect=node=>{
          const {x,y,width,height}=node.getBoundingClientRect()
          return {x,y,width,height}
        }
        const style=getComputedStyle(el)
        if(el.querySelectorAll("path").length!==1)throw Error("Unexpected path count")
        return {...window.rows[index],box:rect(el),viewBox:el.querySelector("svg").getAttribute("viewBox"),icon:rect(el.querySelector("svg")),path:el.querySelector("path").getAttribute("d"),role:el.getAttribute('role'),label:el.getAttribute('aria-label'),
          text:el.innerText,color:style.color,fill:style.backgroundColor,radius:getComputedStyle(el).borderRadius,
          fontSize:style.fontSize,fontWeight:style.fontWeight}
      }))
      assert.equal(rows.length,96)
      report.cases[key]={hashes,rows}
      await page.close()
    }
    fs.writeFileSync('../../target/presence-badge/presence-badge-react.json',JSON.stringify(report,null,2)+'\n')
  }finally{await browser.close()}
}
run().catch(error=>{console.error(error);process.exitCode=1})
