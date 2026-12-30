const fs=require('node:fs')
const assert=require('node:assert/strict')
const {chromium}=require('playwright-core')
const {capture}=require('./stable.cjs')
const version=require('./node_modules/@fluentui/react-components/package.json').version
assert.equal(version,'9.75.0')
const code=require('esbuild').buildSync({entryPoints:['personas.jsx'],bundle:true,write:false}).outputFiles[0].text
const rtl=process.argv.includes('--rtl')
const photos=process.argv.includes('--photos')
const badges=rtl||photos||process.argv.includes('--badges')
const photo=photos?'data:image/svg+xml;base64,'+fs.readFileSync('../../examples/personas/src/bands.svg').toString('base64'):null
async function run(){
  const root=fs.mkdtempSync(rtl?'../../target/rust/persona-rtl-web-':photos?'../../target/rust/persona-photos-web-':badges?'../../target/rust/persona-badges-web-':'../../target/rust/personas-web-')
  console.log(root)
  const browser=await chromium.launch({channel:'chrome',headless:true})
  try {
    for(const theme of ['light','dark']) for(const scale of [1,2]){
      const key=theme+'-'+scale
      const page=await browser.newPage({viewport:{width:1100,height:768},deviceScaleFactor:scale,reducedMotion:'reduce'})
      await page.setContent('<!doctype html><body style="margin:0">')
      await page.evaluate(dark=>window.dark=dark,theme==='dark')
      await page.evaluate(value=>window.badges=value,badges)
      await page.evaluate(src=>window.photo=src,photo)
      await page.evaluate(value=>window.rtl=value,rtl)
      await page.addScriptTag({content:code})
      await page.waitForFunction(()=>document.querySelectorAll('.fui-Persona').length===30)
      await page.evaluate(()=>document.fonts.ready)
      if(photos) await page.waitForFunction(()=>document.images.length===24 &&
        [...document.images].every(im=>im.complete&&im.naturalWidth===64))
      const rows=await page.locator('.fui-Persona').evaluateAll(nodes=>nodes.map(el=>{
        const box=node=>{
          const {x,y,width,height}=node.getBoundingClientRect()
          const {fontSize,fontWeight,lineHeight,color}=getComputedStyle(node)
          return {x,y,width,height,fontSize,fontWeight,lineHeight,color}
        }
        const icon=el.querySelector('[role="img"]')
        const badge=icon.querySelector('.fui-Avatar__badge')
        const face=icon.querySelector('img')||icon.querySelector('.fui-Avatar__initials')
        return {initials:icon.querySelector('.fui-Avatar__initials')?.textContent,rtl:getComputedStyle(el).direction==='rtl',photo:!!icon.querySelector('img'),badge:badge&&box(badge),mask:face&&getComputedStyle(face).maskImage,root:box(el),label:icon?.getAttribute('aria-label'),role:icon?.getAttribute('role'),
          icon:icon&&box(icon),lines:[...el.children].filter(n=>n!==icon).map(box)}
      }))
      rows.forEach((r,i)=>{
        assert.equal(r.label,'Person '+(i+1))
        assert.equal(r.role,'img')
        assert.equal(!!r.badge,badges)
        if(rtl){
          assert(r.rtl)
          assert.equal(r.initials,'LA')
          assert.equal(r.badge.x,r.icon.x)
        }
        if(photos){
          assert.equal(r.photo,i%5!==2)
          assert.equal(r.badge.width,[6,10,10,10,12,16][Math.floor(i/5)])
          assert.equal(r.rtl,i%5>=3)
          assert.equal(r.badge.x,r.icon.x+(r.rtl?0:r.icon.width-r.badge.width))
          assert.equal(r.badge.y,r.icon.y+r.icon.height-r.badge.height)
        }
        assert(r.root.x+r.root.width<=220*(1+i%5)&&r.root.y+r.root.height<=128*(1+Math.floor(i/5)))
      })
      const frames=await capture(page,root+'/'+key+'.png',{store:root+'/frames'})
      fs.writeFileSync(root+'/'+key+'.json',JSON.stringify({version,browser:browser.version(),frames,rows},null,2))
      await page.close()
    }
  }finally{await browser.close()}
}
run().catch(e=>{console.error(e);process.exitCode=1})
