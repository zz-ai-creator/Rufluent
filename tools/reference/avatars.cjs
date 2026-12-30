const fs=require('node:fs')
const assert=require('node:assert/strict')
const {chromium}=require('playwright-core')
const {capture}=require('./stable.cjs')
const version=require('./node_modules/@fluentui/react-components/package.json').version
assert.equal(version,'9.75.0')
const code=require('esbuild').buildSync({entryPoints:['avatars.jsx'],bundle:true,write:false}).outputFiles[0].text
async function run(){
  const root=fs.mkdtempSync('../../target/rust/avatars-web-')
  console.log(root)
  const browser=await chromium.launch({channel:'chrome',headless:true})
  try {
    for(const theme of ['light','dark']) for(const scale of [1,2]){
      const key=theme+'-'+scale
      const page=await browser.newPage({viewport:{width:896,height:584},deviceScaleFactor:scale,reducedMotion:'reduce'})
      await page.setContent('<!doctype html><body style="margin:0">')
      await page.evaluate(dark=>window.dark=dark,theme==='dark')
      const bands=fs.readFileSync('../../examples/avatars/src/bands.svg').toString('base64')
      await page.evaluate(data=>window.bands='data:image/svg+xml;base64,'+data,bands)
      await page.addScriptTag({content:code})
      await page.waitForFunction(()=>document.querySelectorAll('.fui-Avatar').length===65 &&
        [...document.images].every(el=>el.complete) && document.querySelector('[aria-label="Broken image"] .fui-Avatar__initials'))
      const rows=await page.locator('.fui-Avatar').evaluateAll(nodes=>nodes.map(el=>{
        const {x,y,width,height}=el.getBoundingClientRect()
        const face=el.querySelector('.fui-Avatar__initials')
        const {color,backgroundColor,fontSize,fontWeight,lineHeight,borderRadius}=getComputedStyle(face||el)
        return {label:el.getAttribute('aria-label'),role:el.getAttribute('role'),text:face?.textContent,
          x,y,width,height,color,backgroundColor,fontSize,fontWeight,lineHeight,borderRadius}
      }))
      assert(rows.every(r=>r.role==='img'&&r.label&&r.x+r.width<=896&&r.y+r.height<=584))
      const frames=await capture(page,root+'/'+key+'.png',{store:root+'/frames'})
      fs.writeFileSync(root+'/'+key+'.json',JSON.stringify({version,browser:browser.version(),frames,rows},null,2))
      await page.close()
    }
  }finally{await browser.close()}
}
run().catch(e=>{console.error(e);process.exitCode=1})
