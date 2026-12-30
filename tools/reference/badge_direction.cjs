const fs=require('node:fs')
const assert=require('node:assert/strict')
const {chromium}=require('playwright-core')
const {capture}=require('./stable.cjs')
const version=require('./node_modules/@fluentui/react-components/package.json').version
assert.equal(version,'9.75.0')
const code=require('esbuild').buildSync({entryPoints:['badge_direction.jsx'],bundle:true,write:false}).outputFiles[0].text
async function run(){
  const root=fs.mkdtempSync('../../target/rust/badge-direction-web-')
  console.log(root)
  const browser=await chromium.launch({channel:'chrome',headless:true})
  try{
    for(const theme of ['light','dark']) for(const scale of [1,2]){
      const key=theme+'-'+scale
      const page=await browser.newPage({offline:true,viewport:{width:340,height:580},deviceScaleFactor:scale,reducedMotion:'reduce'})
      await page.setContent('<!doctype html><body style="margin:0"><div id="app"></div></body>')
      await page.evaluate(dark=>window.dark=dark,theme==='dark')
      await page.addScriptTag({content:code})
      await page.waitForSelector('.fui-Badge')
      const states=[]
      for(const direction of ['ltr','rtl','ltr']){
        if(states.length)await page.getByRole('button',{name:'Reverse',exact:true}).evaluate(el=>el.click())
        await page.waitForFunction(dir=>document.querySelector('.fui-FluentProvider .fui-FluentProvider').dir===dir,direction)
        const hashes=await capture(page,root+'/'+key+'-'+states.length+'.png')
        const rows=await page.locator('.fui-Badge').evaluateAll(nodes=>{
          const box=el=>{
            const {x,y,width,height}=el.getBoundingClientRect()
            return {x,y,width,height}
          }
          return nodes.map(el=>{
            const css=getComputedStyle(el)
            const icon=el.querySelector('.fui-Badge__icon')
            const style=getComputedStyle(icon)
            const label=el.textContent
            const font={fontSize:parseFloat(css.fontSize),fontWeight:+css.fontWeight,lineHeight:parseFloat(css.lineHeight)}
            return {label,box:box(el),direction:css.direction,icon:box(icon),font,
              margins:[style.marginLeft,style.marginRight],tabIndex:el.tabIndex,
              hidden:icon.firstElementChild.getAttribute('aria-hidden')}
          })
        })
        assert.equal(rows.length,42)
        assert.equal(rows.filter(r=>r.label).length,24)
        assert(rows.every(r=>r.tabIndex===-1 && r.hidden==='true' && r.box.y+r.box.height<=576))
        states.push({direction,hashes,rows})
      }
      assert.deepEqual(states[0],states[2])
      fs.writeFileSync(root+'/'+key+'.json',JSON.stringify({version,browser:browser.version(),states},null,1))
      console.log(key,states.slice(0,2).map(s=>[0,14,28].map(i=>[s.rows[i].direction,...s.rows[i].margins])))
      await page.close()
    }
  }finally{await browser.close()}
}
run().catch(e=>{console.error(e);process.exitCode=1})
