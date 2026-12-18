const fs=require('node:fs')
const assert=require('node:assert/strict')
const {chromium}=require('playwright-core')
const {capture}=require('./stable.cjs')
const version=require('./node_modules/@fluentui/react-components/package.json').version
assert.equal(version,'9.75.0')
const code=require('esbuild').buildSync({entryPoints:['badge.jsx'],bundle:true,write:false,minify:true}).outputFiles[0].text
async function run(){
  const root='../../target/badge'
  fs.mkdirSync(root,{recursive:true})
  const browser=await chromium.launch({channel:'chrome',headless:true})
  const report={version,browser:browser.version(),cases:{}}
  try{
    for(const scheme of ['light','dark'])for(const scale of [1,2]){
      const key=scheme+'-'+scale
      const page=await browser.newPage({viewport:{width:240,height:1640},deviceScaleFactor:scale})
      await page.setContent('<body style="margin:0"><main></main></body>')
      await page.evaluate(v=>window.scheme=v,scheme)
      await page.addScriptTag({content:code})
      await page.waitForSelector('[data-case="40"]')
      const hashes=await capture(page,root+'/'+key+'.png')
      const rows=await page.locator('[data-case]').evaluateAll(nodes=>nodes.map(n=>{
        const el=n.firstElementChild
        if(!el||!el.getClientRects().length)return null
        const {x,y,width,height}=el.getBoundingClientRect()
        const style=getComputedStyle(el)
        const mark=el.querySelector('[data-mark]')?.getBoundingClientRect()
        return {x,y,width,height,stroke:getComputedStyle(el,"::after").borderTopColor,mark:mark?[mark.x,mark.y,mark.width,mark.height]:null,text:el.innerText,background:style.backgroundColor,color:style.color,
          fontSize:style.fontSize,fontWeight:style.fontWeight,lineHeight:style.lineHeight,radius:style.borderRadius}
      }))
      assert.equal(rows.length,41)
      report.cases[key]={hashes,rows}
      await page.close()
    }
    fs.writeFileSync('../../target/badge/badge-react.json',JSON.stringify(report,null,2)+'\n')
  }finally{await browser.close()}
}
run().catch(error=>{console.error(error);process.exitCode=1})
