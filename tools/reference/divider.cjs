const fs=require('node:fs')
const assert=require('node:assert/strict')
const {chromium}=require('playwright-core')
const {capture}=require('./stable.cjs')
const version=require('./node_modules/@fluentui/react-components/package.json').version
assert.equal(version,'9.75.0')
const code=require('esbuild').buildSync({entryPoints:['divider.jsx'],bundle:true,write:false,minify:true}).outputFiles[0].text
async function run(){
  const root='../../target/divider'
  fs.mkdirSync(root,{recursive:true})
  const browser=await chromium.launch({channel:'chrome',headless:true})
  const report={version,browser:browser.version(),cases:{}}
  try{
    for(const scheme of ['light','dark'])for(const scale of [1,2]){
      const key=scheme+'-'+scale
      const page=await browser.newPage({viewport:{width:480,height:1024},deviceScaleFactor:scale})
      await page.setContent('<body style="margin:0"><main></main></body>')
      await page.evaluate(v=>window.scheme=v,scheme)
      await page.addScriptTag({content:code})
      await page.waitForSelector('.fui-Divider')
      const hashes=await capture(page,root+'/'+key+'.png')
      const rows=await page.locator('.fui-Divider').evaluateAll(nodes=>nodes.map(el=>{
        const rect=node=>{
          const {x,y,width,height}=node.getBoundingClientRect()
          return {x,y,width,height}
        }
        const wrap=el.querySelector('.fui-Divider__wrapper')
        const style=getComputedStyle(el)
        return {box:rect(el),wrapper:wrap?rect(wrap):null,role:el.getAttribute('role'),
          orientation:el.getAttribute('aria-orientation'),labelled:!!wrap&&el.getAttribute('aria-labelledby')===wrap.id,
          text:el.innerText,color:style.color,stroke:getComputedStyle(el,'::before').borderTopColor,
          minHeight:style.minHeight,fontSize:style.fontSize,fontWeight:style.fontWeight}
      }))
      assert.equal(rows.length,16)
      report.cases[key]={hashes,rows}
      await page.close()
    }
    fs.writeFileSync('../../target/divider/divider-react.json',JSON.stringify(report,null,2)+'\n')
  }finally{await browser.close()}
}
run().catch(error=>{console.error(error);process.exitCode=1})
