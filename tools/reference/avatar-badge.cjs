const fs=require('node:fs')
const assert=require('node:assert/strict')
const {chromium}=require('playwright-core')
const {capture}=require('./stable.cjs')
const version=require('./node_modules/@fluentui/react-components/package.json').version
assert.equal(version,'9.75.0')
const code=require('esbuild').buildSync({entryPoints:['avatar-badge.jsx'],bundle:true,write:false,minify:true}).outputFiles[0].text
async function run(){
  const root='../../target/avatar-badge-web'
  fs.mkdirSync(root,{recursive:true})
  const browser=await chromium.launch({channel:'chrome',headless:true})
  const report={version,browser:browser.version(),cases:{}}
  try{
    for(const scheme of ['light','dark'])for(const scale of [1,2]){
      const key=scheme+'-'+scale
      const page=await browser.newPage({viewport:{width:480,height:160},deviceScaleFactor:scale})
      await page.setContent('<body style="margin:0"><main></main></body>')
      await page.evaluate(v=>window.scheme=v,scheme)
      await page.addScriptTag({content:code})
      await page.waitForSelector('.fui-Avatar')
      const hashes=await capture(page,root+'/'+key+'.png')
      const rows=await page.locator('.fui-Avatar').evaluateAll(nodes=>nodes.map(el=>{
        const rect=node=>{
          const {x,y,width,height}=node.getBoundingClientRect()
          return {x,y,width,height}
        }
        const style=getComputedStyle(el.querySelector('.fui-Avatar__initials'))
        const ring=getComputedStyle(el,'::before')
        const overlay=getComputedStyle(el,'::after')
        const badge=el.querySelector('.fui-Avatar__badge')
        return {badge:rect(badge),mask:style.maskImage,ringMask:ring.maskImage,stroke:ring.borderWidth,ring:ring.borderColor,margin:ring.margin,shadow:overlay.boxShadow,
          opacity:getComputedStyle(el).opacity,box:rect(el),role:el.getAttribute('role'),label:el.getAttribute('aria-labelledby').split(/\s+/).map(id=>{
            const part=document.getElementById(id)
            return part.getAttribute('aria-label')||part.textContent
          }).filter(Boolean).join(' '),
          text:el.innerText,color:style.color,fill:style.backgroundColor,radius:getComputedStyle(el).borderRadius,
          fontSize:style.fontSize,fontWeight:style.fontWeight}
      }))
      assert.equal(rows.length,6)
      report.cases[key]={hashes,rows}
      await page.close()
    }
    fs.writeFileSync(root+'/reference.json',JSON.stringify(report,null,2)+'\n')
  }finally{await browser.close()}
}
run().catch(error=>{console.error(error);process.exitCode=1})
