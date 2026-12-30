const fs=require('node:fs')
const assert=require('node:assert/strict')
const {chromium}=require('playwright-core')
const {capture}=require('./stable.cjs')
const version=require('./node_modules/@fluentui/react-components/package.json').version
assert.equal(version,'9.75.0')
const code=require('esbuild').buildSync({entryPoints:['tag_direction.jsx'],bundle:true,write:false}).outputFiles[0].text
async function run(){
  const root=fs.mkdtempSync('../../target/rust/tag-direction-web-')
  console.log(root)
  const browser=await chromium.launch({channel:'chrome',headless:true})
  try{
    for(const theme of ['light','dark']) for(const scale of [1,2]){
      const key=theme+'-'+scale
      // Restart a whole profile if Chromium changes pixels while idle.
      // The frame store keeps every failed attempt.
      for(let attempt=1;attempt<=6;attempt++){
        const page=await browser.newPage({offline:true,viewport:{width:988,height:854},deviceScaleFactor:scale,reducedMotion:'reduce'})
        try{
          await page.setContent('<!doctype html><body style="margin:0"><div id="app"></div></body>')
          await page.evaluate(dark=>window.dark=dark,theme==='dark')
          await page.addScriptTag({content:code})
          await page.waitForSelector('.fui-InteractionTagSecondary')
          const states=[]
          for(const direction of ['ltr','rtl','ltr']){
            if(states.length)await page.getByRole('button',{name:'Reverse',exact:true}).evaluate(el=>el.click())
            await page.waitForFunction(dir=>document.querySelector('.fui-FluentProvider .fui-FluentProvider').dir===dir,direction)
            const hashes=await capture(page,root+'/'+key+'-'+states.length+'.png',{caret:"initial"})
            const groups=await page.locator('[data-group]').evaluateAll(cols=>{
              const box=e=>{
                const {x,y,width,height}=e.getBoundingClientRect()
                return {x,y,width,height}
              }
              return cols.map(col=>[...col.children].map(el=>{
                const fields=[...el.querySelectorAll('*')].filter(e=>!e.closest('svg') || e.tagName==='svg')
                return {name:el.classList[0],tag:el.localName,disabled:el.disabled,text:el.textContent,direction:getComputedStyle(el).direction,box:box(el),
                  parts:fields.map(e=>{
                    const s=getComputedStyle(e)
                    return {name:e.classList[0]||e.localName,tag:e.localName,box:box(e),text:e.textContent,disabled:e.disabled,
                      label:e.getAttribute("aria-label"),radius:s.borderRadius,border:[s.borderLeftWidth,s.borderRightWidth],padding:[s.paddingLeft,s.paddingRight],
                      margins:[s.marginLeft,s.marginRight],font:[s.fontSize,s.lineHeight,s.fontWeight]}
                  })}
              }))
            })
            assert.equal(groups.length,3)
            for(const [i,rows] of groups.entries()){
              assert.equal(rows.length,18)
              assert(rows.every(r=>r.direction===[direction,'ltr','rtl'][i] && r.box.y+r.box.height<=850))
            }
            states.push({direction,hashes,groups})
          }
          assert.deepEqual(states[0].groups,states[2].groups)
          fs.writeFileSync(root+'/'+key+'.json',JSON.stringify({version,browser:browser.version(),states},null,1))
          break
        }catch(error){
          if(attempt===6 || !error.message.startsWith('Unstable Web capture:'))throw error
          console.error(key,attempt,error.message)
        }finally{await page.close()}
      }
    }
  }finally{await browser.close()}
}
run().catch(e=>{console.error(e);process.exitCode=1})
