const fs=require('node:fs')
const assert=require('node:assert/strict')
const {chromium}=require('playwright-core')
const {capture}=require('./stable.cjs')
const version=require('./node_modules/@fluentui/react-components/package.json').version
assert.equal(version,'9.75.0')
const code=require('esbuild').buildSync({entryPoints:['fields.jsx'],bundle:true,write:false}).outputFiles[0].text
async function run(){
  const root=fs.mkdtempSync('../../target/rust/fields-web-')
  console.log(root)
  const browser=await chromium.launch({channel:'chrome',headless:true})
  try {
    for(const theme of ['light','dark']) for(const scale of [1,2]) for(const orientation of ['vertical','horizontal']){
      const key=theme+'-'+scale+'-'+orientation
      const page=await browser.newPage({viewport:{width:512,height:512},deviceScaleFactor:scale,reducedMotion:'reduce'})
      await page.setContent('<!doctype html><body style="margin:0">')
      await page.evaluate(dark=>window.dark=dark,theme==='dark')
      await page.addScriptTag({content:code})
      await page.waitForSelector('.fui-Field')
      const button=page.getByRole('button',{name:'Rotate'})
      if(orientation==='horizontal')await button.click()
      const rotation=await button.boundingBox()
      assert(rotation)
      const cdp=await page.context().newCDPSession(page)
      await cdp.send('Accessibility.enable')
      const read=async()=>{
        const rows=await page.locator('.fui-Field').evaluateAll(nodes=>nodes.map(el=>{
          const box=node=>{
            if(!node)return null
            const {x,y,width,height}=node.getBoundingClientRect()
            return {x,y,width,height}
          }
          const label=el.querySelector('label')
          const input=el.querySelector('input,textarea')
          const message=el.querySelector('.fui-Field__validationMessage')
          const hint=el.querySelector('.fui-Field__hint')
          return {label:label.firstChild.textContent,linked:label.control===input,field:box(el),
            labelBox:box(label),editor:box(input),frame:box(input.parentElement),message:box(message),
            hint:box(hint),alert:message?.getAttribute('role')==='alert',value:input.value,
            focused:document.activeElement===input,required:input.required,invalid:input.getAttribute('aria-invalid'),
            rawDescription:(input.getAttribute('aria-describedby')||'').split(' ').filter(Boolean).map(id=>document.getElementById(id).textContent).join(' ')}
        }))
        const {nodes}=await cdp.send('Accessibility.getFullAXTree')
        const inputs=nodes.filter(n=>n.role.value==='textbox')
        assert.equal(inputs.length,rows.length)
        for(const row of rows){
          const node=inputs.find(n=>n.name.value===row.label)
          assert(node,row.label)
          row.description=node.description?.value??''
        }
        return rows
      }
      const rows=await read()
      assert.equal(rows.length,5)
      assert(rows.every(r=>r.linked&&r.field.y+r.field.height<=512))
      const frames=await capture(page,root+'/'+key+'.png',{store:root+'/frames'})
      const live=[]
      for(const label of await page.locator('label').all()){
        await label.click()
        const current=(await read()).find(r=>r.focused)
        assert(current)
        live.push(current)
        if(live.length===1){
          await page.keyboard.type('A')
          live.push((await read())[0])
          await page.keyboard.press('Backspace')
          live.push((await read())[0])
        }
      }
      fs.writeFileSync(root+'/'+key+'.json',JSON.stringify({version,browser:browser.version(),rotation,frames,rows,live},null,2))
      await page.close()
    }
  }finally{await browser.close()}
}
run().catch(e=>{console.error(e);process.exitCode=1})
