const fs=require('node:fs')
const assert=require('node:assert/strict')
const {chromium}=require('playwright-core')
const {capture}=require('./stable.cjs')
const version=JSON.parse(fs.readFileSync('node_modules/@fluentui/react-components/package.json')).version
assert.equal(version,'9.75.0')
const code=require('esbuild').buildSync({entryPoints:['mixed.jsx'],bundle:true,write:false,minify:true}).outputFiles[0].text
async function run(mode){
  assert.ok(['mixed','binary'].includes(mode))
  const root='../../target/checkbox/'+mode
  fs.mkdirSync(root,{recursive:true})
  const browser=await chromium.launch({channel:'chrome',headless:true})
  const report={version,browser:browser.version(),cases:{}}
  try{
    for(const scheme of ['light','dark']) for(const scale of [1,2]){
      const page=await browser.newPage({viewport:{width:360,height:360},deviceScaleFactor:scale})
      await page.setContent('<body style="margin:0"><main></main></body>')
      await page.evaluate(([v,m])=>{window.scheme=v;window.mixed=m},[scheme,mode==="mixed"])
      await page.addScriptTag({content:code})
      await page.waitForSelector('.fui-Checkbox')
      const states={}
      for(const name of ['rest','hover','press','checked','space','field','locked']){
        if(name==='hover') await page.locator('input').first().hover()
        if(name==='press') await page.mouse.down()
        if(name==='checked'){await page.mouse.up();await page.mouse.move(1,1)}
        if(name==='space') await page.keyboard.press('Space')
        if(name==='field') await page.locator('.fui-Field__label').click({timeout:3000})
        if(name==='locked') await page.locator('input').nth(1).click({force:true})
        await require('./stable.cjs').settle(page)
        const hashes=await capture(page,root+'/'+scheme+'-'+scale+'-'+name+'.png')
        const rows=await page.locator('input').evaluateAll(inputs=>inputs.map(el=>{
          const indicator=el.closest('.fui-Checkbox').querySelector('.fui-Checkbox__indicator')
          const {x,y,width,height}=indicator.getBoundingClientRect()
          const caption=el.closest('.fui-Checkbox').querySelector('.fui-Checkbox__label')
          const range=document.createRange()
          range.selectNodeContents(caption)
          const rect=range.getBoundingClientRect()
          const textBox={x:rect.x,y:rect.y,width:rect.width,height:rect.height}
          const css=getComputedStyle(indicator)
          return {x,y,width,height,textBox,checked:el.indeterminate?'mixed':el.checked,disabled:el.disabled,
            focused:el===document.activeElement,required:el.required,ariaRequired:el.ariaRequired,
            invalid:el.ariaInvalid,labels:Array.from(el.labels,l=>l.textContent),
            descriptions:(el.getAttribute('aria-describedby')||'').split(' ').filter(Boolean).map(id=>document.getElementById(id).textContent),
            stroke:css.borderColor,fill:css.backgroundColor,ink:css.color,path:indicator.querySelector('path')?.getAttribute('d')}
        }))
        assert.equal(rows.length,4)
        states[name]={rows,hashes,changes:await page.evaluate(()=>window.changes)}
      }
      await page.reload()
      await page.setContent('<body style="margin:0"><main></main></body>')
      await page.evaluate(([v,m])=>{window.scheme=v;window.mixed=m},[scheme,mode==="mixed"])
      await page.addScriptTag({content:code})
      await page.waitForSelector('.fui-Checkbox')
      await page.mouse.move(1,1)
      await page.keyboard.press('Tab')
      await require('./stable.cjs').settle(page)
      const tab=await page.locator('.fui-Checkbox').first().evaluate(el=>{
        const style=getComputedStyle(el,'::after')
        const {x,y,width,height}=el.getBoundingClientRect()
        return {focused:el.contains(document.activeElement),border:style.border,radius:style.borderRadius,
          top:style.top,box:{x,y,width,height}}
      })
      assert.ok(tab.focused)
      tab.hashes=await capture(page,root+'/'+scheme+'-'+scale+'-tab.png')
      report.keyboard??={}
      report.keyboard[scheme+'-'+scale]=tab
      report.cases[scheme+'-'+scale]=states
      await page.close()
    }
    fs.writeFileSync(root+'/reference.json',JSON.stringify(report))
  }finally{await browser.close()}
}
run(process.argv[2]||"mixed").catch(e=>{console.error(e);process.exitCode=1})
