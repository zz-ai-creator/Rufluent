const fs=require('node:fs')
const assert=require('node:assert/strict')
const {chromium}=require('playwright-core')
const {capture}=require('./stable.cjs')
const version=JSON.parse(fs.readFileSync('node_modules/@fluentui/react-components/package.json')).version
assert.equal(version,'9.75.0')
const code=require('esbuild').buildSync({entryPoints:['field.jsx'],bundle:true,write:false,minify:true}).outputFiles[0].text
async function run(){
  const root='../../target/field-web'
  fs.mkdirSync(root,{recursive:true})
  const browser=await chromium.launch({channel:'chrome',headless:true})
  const report={version,browser:browser.version(),cases:{}}
  try{
    for(const orientation of ['vertical','horizontal']) for(const scheme of ['light','dark']) for(const scale of [1,2]){
      const page=await browser.newPage({viewport:{width:orientation==="horizontal"?360:240,height:480},deviceScaleFactor:scale})
      await page.setContent('<body style="margin:0"><main></main></body>')
      await page.evaluate(([s,o])=>{window.scheme=s;window.orientationMode=o},[scheme,orientation])
      await page.addScriptTag({content:code})
      await page.waitForSelector('.fui-Field')
      const key=scheme+'-'+scale+'-'+orientation
      const hashes=await capture(page,root+'/'+key+'.png')
      const rows=await page.locator('.fui-Field').evaluateAll(nodes=>nodes.map(el=>{
        function box(n){
          if(!n) return null
          const {x,y,width,height}=n.getBoundingClientRect()
          const {color,fontSize,lineHeight}=getComputedStyle(n)
          return {x,y,width,height,color,fontSize,lineHeight,text:n.textContent}
        }
        const input=el.querySelector('input')
        const label=el.querySelector('label')
        const described=(input.getAttribute('aria-describedby')||'').split(/\s+/).filter(Boolean)
        const semantics={
          linked: !!input.id && label.htmlFor===input.id,
          required:input.required||input.getAttribute('aria-required')==='true',
          invalid:input.getAttribute('aria-invalid')==='true',
          description:described.map(id=>document.getElementById(id).textContent).join(' '),
          alert:!!el.querySelector('.fui-Field__validationMessage[role="alert"]')
        }
        return {semantics,...Object.fromEntries(Object.entries({root:el,label:el.querySelector('label'),control:el.querySelector('.fui-Input'),
          message:el.querySelector('.fui-Field__validationMessage'),icon:el.querySelector('svg'),hint:el.querySelector('.fui-Field__hint')})
          .map(([name,node])=>[name,box(node)]))}
      }))
      assert.equal(rows.length,5)
      const edits=[]
      for(const label of await page.locator('label').all()){
        await label.click()
        await page.keyboard.type(String.fromCharCode(65+edits.length))
        edits.push(await page.evaluate(()=>({name:document.activeElement.labels[0].textContent,value:document.activeElement.value})))
      }
      report.cases[key]={hashes,rows,edits}
      await page.close()
    }
    report.live=[]
    const page=await browser.newPage({viewport:{width:320,height:480}})
    await page.setContent('<body style="margin:0"><main></main></body>')
    await page.evaluate(()=>window.liveValidation=true)
    await page.addScriptTag({content:code})
    await page.waitForSelector('input')
    for(const action of ['rest','A','Backspace']){
      if(action==='A') await page.keyboard.press('Tab')
      if(action!=='rest') await page.keyboard.press(action)
      const state=await page.locator('input').evaluate(input=>{
        const ids=input.getAttribute('aria-describedby').split(/\s+/)
        return {
          value:input.value, focused:document.activeElement===input,
          description:ids.map(id=>document.getElementById(id).textContent).join(' '),
          invalid:input.getAttribute('aria-invalid')==='true',
          required:input.required||input.getAttribute('aria-required')==='true',
          alerts:Array.from(document.querySelectorAll('[role="alert"]'),node=>node.textContent)
        }
      })
      assert.equal(state.value,action==='A'?'A':'')
      assert.equal(state.focused,action!=='rest')
      assert.deepEqual(state.alerts,action==='A'?[]:['Enter an alias'])
      report.live.push(state)
    }
    await page.close()
    fs.writeFileSync(root+'/reference.json',JSON.stringify(report))
  }finally{await browser.close()}
}
run().catch(e=>{console.error(e);process.exitCode=1})
