const fs=require('node:fs')
const assert=require('node:assert/strict')
const {chromium}=require('playwright-core')
const {capture}=require('./stable.cjs')
const version=require('./node_modules/@fluentui/react-components/package.json').version
assert.equal(version,'9.75.0')
const code=require('esbuild').buildSync({entryPoints:['choice_direction.jsx'],bundle:true,write:false}).outputFiles[0].text
async function run(){
  const root=fs.mkdtempSync('../../target/rust/choice-direction-web-')
  console.log(root)
  const browser=await chromium.launch({channel:'chrome',headless:true})
  try{
    for(const theme of ['light','dark']) for(const scale of [1,2]){
      const key=theme+'-'+scale
      const page=await browser.newPage({offline:true,viewport:{width:988,height:854},deviceScaleFactor:scale,reducedMotion:'reduce'})
      await page.setContent('<!doctype html><body style="margin:0"><div id="app"></div></body>')
      await page.evaluate(dark=>window.dark=dark,theme==='dark')
      await page.addScriptTag({content:code})
      await page.waitForSelector('.fui-Select')
      const states=[]
      for(const direction of ['ltr','rtl','ltr']){
        if(states.length)await page.getByRole('button',{name:'Reverse',exact:true}).evaluate(el=>el.click())
        await page.waitForFunction(dir=>document.querySelector('.fui-FluentProvider .fui-FluentProvider').dir===dir,direction)
        const hashes=await capture(page,root+'/'+key+'-'+states.length+'.png')
        const groups=await page.locator('[data-group]').evaluateAll(cols=>{
          const box=e=>{
            const {x,y,width,height}=e.getBoundingClientRect()
            return {x,y,width,height}
          }
          return cols.map(col=>[...col.children].map(el=>{
            const fields=[...el.querySelectorAll('*')].filter(e=>!e.closest('svg') || e.tagName==='svg')
            return {name:el.classList[0],minWidth:getComputedStyle(el).minWidth,direction:getComputedStyle(el).direction,box:box(el),
              parts:fields.map(e=>{
                const s=getComputedStyle(e)
                return {name:e.classList[0]||e.localName,box:box(e),text:e.textContent,
                  label:e.getAttribute("aria-label"),value:e.value,checked:e.checked,mixed:e.indeterminate,padding:[s.paddingLeft,s.paddingRight],
                  margins:[s.marginLeft,s.marginRight],font:[s.fontSize,s.lineHeight,s.fontWeight]}
              })}
          }))
        })
        assert.equal(groups.length,3)
        for(const [i,rows] of groups.entries()){
          assert.equal(rows.length,15)
          assert(rows.every(r=>r.direction===[direction,'ltr','rtl'][i] && r.box.y+r.box.height<=850))
        }
        states.push({direction,hashes,groups})
      }
      assert.deepEqual(states[0],states[2])
      fs.writeFileSync(root+'/'+key+'.json',JSON.stringify({version,browser:browser.version(),states},null,1))
      await page.close()
    }
  }finally{await browser.close()}
}
run().catch(e=>{console.error(e);process.exitCode=1})
