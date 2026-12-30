const fs=require('node:fs')
const assert=require('node:assert/strict')
const {chromium}=require('playwright-core')
const {capture}=require('./stable.cjs')
const version=require('./node_modules/@fluentui/react-components/package.json').version
assert.equal(version,'9.75.0')
const code=require('esbuild').buildSync({entryPoints:['badges.jsx'],bundle:true,write:false}).outputFiles[0].text
async function run(){
  const root=fs.mkdtempSync('../../target/rust/badges-web-')
  console.log(root)
  const browser=await chromium.launch({channel:'chrome',headless:true})
  try {
    for(const theme of ['light','dark']) for(const scale of [1,2]){
      const key=theme+'-'+scale
      const page=await browser.newPage({viewport:{width:520,height:604},deviceScaleFactor:scale,reducedMotion:'reduce'})
      await page.setContent('<!doctype html><body style="margin:0">')
      await page.evaluate(dark=>window.dark=dark,theme==='dark')
      await page.addScriptTag({content:code})
      await page.waitForSelector('.fui-Badge')
      const rows=await page.locator('.fui-Badge').evaluateAll(nodes=>nodes.map(el=>{
        const {x,y,width,height}=el.getBoundingClientRect()
        const {color,backgroundColor,borderColor,fontSize,fontWeight,lineHeight,borderRadius}=getComputedStyle(el)
        const icon=el.querySelector('.fui-Badge__icon')?.getBoundingClientRect()
        return {icon:icon && {x:icon.x,y:icon.y,width:icon.width,height:icon.height},label:el.textContent,x,y,width,height,color,backgroundColor,borderColor,fontSize,fontWeight,lineHeight,borderRadius,
          stroke:getComputedStyle(el,'::after').borderTopWidth,tabIndex:el.tabIndex}
      }))
      assert.equal(rows.length,76)
      assert.equal(rows[67].width,0)
      assert.equal(rows[67].height,0)
      rows.splice(67,1)
      assert(rows.every(r=>r.tabIndex===-1&&r.x+r.width<=520&&r.y+r.height<=604))
      const frames=await capture(page,root+'/'+key+'.png',{store:root+'/frames'})
      fs.writeFileSync(root+'/'+key+'.json',JSON.stringify({version,browser:browser.version(),frames,rows},null,2))
      await page.close()
    }
  }finally{await browser.close()}
}
run().catch(e=>{console.error(e);process.exitCode=1})
