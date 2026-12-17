const fs=require('node:fs')
const assert=require('node:assert/strict')
const {chromium}=require('playwright-core')
const {capture}=require('./stable.cjs')
const version=JSON.parse(fs.readFileSync('node_modules/@fluentui/react-components/package.json')).version
assert.equal(version,'9.75.0')
const code=require('esbuild').buildSync({entryPoints:['foundations.jsx'],bundle:true,write:false,minify:true}).outputFiles[0].text
async function run(){
  const root='../../.local/m10/foundations'
  fs.mkdirSync(root,{recursive:true})
  const browser=await chromium.launch({channel:'chrome',headless:true})
  const report={version,browser:browser.version(),cases:{}}
  try{
    for(const scheme of ['light','dark']) for(const scale of [1,2]){
      const page=await browser.newPage({viewport:{width:240,height:360},deviceScaleFactor:scale})
      await page.setContent('<body style="margin:0"><main></main></body>')
      await page.evaluate(v=>window.scheme=v,scheme)
      await page.addScriptTag({content:code})
      await page.waitForSelector('.fui-Avatar')
      const key=scheme+'-'+scale
      const hashes=await capture(page,root+'/'+key+'.png')
      const rows=await page.locator('.fui-FluentProvider > *').evaluateAll(nodes=>nodes.map(el=>{
        const {x,y,width,height}=el.getBoundingClientRect()
        const {color,backgroundColor,fontSize,lineHeight,fontWeight,borderRadius,padding,border}=getComputedStyle(el)
        const line=getComputedStyle(el,'::before').borderTop
        const initials=el.querySelector('.fui-Avatar__initials')
        const initialsColor=initials?getComputedStyle(initials).color:undefined
        return {x,y,width,height,initialsColor,color,backgroundColor,fontSize,lineHeight,fontWeight,borderRadius,padding,border,line,text:el.textContent}
      }))
      assert.equal(rows.length,7)
      report.cases[key]={hashes,rows}
      await page.close()
    }
    fs.writeFileSync(root+'/reference.json',JSON.stringify(report))
  }finally{await browser.close()}
}
run().catch(e=>{console.error(e);process.exitCode=1})
