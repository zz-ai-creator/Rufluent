const fs=require('node:fs')
const assert=require('node:assert/strict')
const {chromium}=require('playwright-core')
const {capture}=require('./stable.cjs')
const version=require('./node_modules/@fluentui/react-components/package.json').version
assert.equal(version,'9.75.0')
const code=require('esbuild').buildSync({entryPoints:['dividers.jsx'],bundle:true,write:false}).outputFiles[0].text
async function run(){
  const root=fs.mkdtempSync('../../target/rust/dividers-web-')
  console.log(root)
  const browser=await chromium.launch({channel:'chrome',headless:true})
  try {
    for(const theme of ['light','dark']) for(const scale of [1,2]){
      const key=theme+'-'+scale
      const page=await browser.newPage({viewport:{width:512,height:528},deviceScaleFactor:scale,reducedMotion:'reduce'})
      await page.setContent('<!doctype html><body style="margin:0">')
      await page.evaluate(dark=>window.dark=dark,theme==='dark')
      await page.addScriptTag({content:code})
      await page.waitForSelector('.fui-Divider')
      const rows=await page.locator('.fui-Divider').evaluateAll(nodes=>nodes.map(el=>{
        const {x,y,width,height}=el.getBoundingClientRect()
        const {color,fontSize,fontWeight,lineHeight}=getComputedStyle(el)
        const id=el.getAttribute('aria-labelledby')
        const label=id?document.getElementById(id).textContent:null
        if (el.getAttribute('role')!=='separator'||el.tabIndex!==-1) throw Error('separator')
        return {x,y,width,height,color,fontSize,fontWeight,lineHeight,label,
          orientation:el.getAttribute('aria-orientation'),stroke:getComputedStyle(el,'::before').borderTopColor}
      }))
      assert.equal(rows.length,16)
      for (const [i,row] of rows.entries()) {
        const v=i>=8
        assert.equal(row.orientation,v?'vertical':'horizontal')
        assert.equal(row.label,i%4?(v?'V':'H')+(i%8):null)
      }
      const frames=await capture(page,root+'/'+key+'.png',{store:root+'/frames'})
      fs.writeFileSync(root+'/'+key+'.json',JSON.stringify({version,browser:browser.version(),frames,rows},null,2))
      await page.close()
    }
  }finally{await browser.close()}
}
run().catch(e=>{console.error(e);process.exitCode=1})
