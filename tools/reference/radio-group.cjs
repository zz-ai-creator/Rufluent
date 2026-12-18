const fs=require('node:fs')
const assert=require('node:assert/strict')
const {chromium}=require('playwright-core')
const {capture}=require('./stable.cjs')
const version=JSON.parse(fs.readFileSync('node_modules/@fluentui/react-components/package.json')).version
assert.equal(version,'9.75.0')
const code=require('esbuild').buildSync({entryPoints:['radio-group.jsx'],bundle:true,write:false,minify:true}).outputFiles[0].text
async function run(){
  const root='../../target/radio-group'
  fs.mkdirSync(root,{recursive:true})
  const browser=await chromium.launch({channel:'chrome',headless:true})
  const report={version,browser:browser.version(),cases:{}}
  try{
    for(const scheme of ['light','dark']) for(const scale of [1,2]){
      const page=await browser.newPage({viewport:{width:360,height:320},deviceScaleFactor:scale})
      await page.setContent('<body style="margin:0"><main></main></body>')
      await page.evaluate(v=>window.scheme=v,scheme)
      await page.addScriptTag({content:code})
      await page.waitForSelector('.fui-RadioGroup')
      const key=scheme+'-'+scale
      const hashes=await capture(page,root+'/'+key+'.png')
      const rows=await page.locator('.fui-Radio').evaluateAll(items=>items.map(el=>{
        function box(n){
          const {x,y,width,height}=n.getBoundingClientRect()
          return {x,y,width,height}
        }
        return {root:box(el),indicator:box(el.querySelector('.fui-Radio__indicator')),caption:box(el.querySelector('label'))}
      }))
      assert.equal(rows.length,12)
      const trace=[]
      const focusedFrames={}
      for(const action of ['Tab','ArrowDown','ArrowRight','ArrowLeft','ArrowUp','Tab','Shift+Tab','Home','End','Space']){
        await page.keyboard.press(action)
        if(trace.length<2){
          await require('./stable.cjs').settle(page)
          focusedFrames[action]=await capture(page,root+'/'+key+'-'+action+'.png')
        }
        trace.push(await page.evaluate(key=>({
          key,focused:document.activeElement.labels?.[0]?.textContent??null,
          selected:Array.from(document.querySelectorAll('input:checked'),el=>el.labels[0].textContent),
          changes:window.changes
        }),action))
      }
      const pointer=[]
      await page.evaluate(()=>window.changes=[])
      for(const index of [0,0,2,7,8,9]){
        const rect=await page.locator('.fui-Radio').nth(index).boundingBox()
        await page.mouse.click(rect.x+12,rect.y+12)
        pointer.push(await page.evaluate(index=>({
          index,selected:Array.from(document.querySelectorAll('input:checked'),el=>el.labels[0].textContent),
          changes:window.changes
        }),index))
      }
      await page.evaluate(()=>{window.changes=[];window.showFields()})
      await page.waitForSelector('.fui-Field')
      const fieldLabel=page.locator('.fui-Field__label')
      const group=page.locator('[role=radiogroup]').first()
      assert.equal(await fieldLabel.getAttribute('for'),await group.getAttribute('id'))
      assert.equal(await fieldLabel.getAttribute('id'),await group.getAttribute('aria-labelledby'))
      await fieldLabel.click()
      assert.equal(await page.evaluate(()=>document.activeElement===document.body),true)
      assert.deepEqual(await page.evaluate(()=>window.changes),[])
      const fields=await page.evaluate(()=>{
        function visibleLabel(id) {
          const label=document.getElementById(id).cloneNode(true)
          for(const node of label.querySelectorAll('[aria-hidden="true"]')) node.remove()
          return label.textContent
        }
        const description=n=>(n.getAttribute('aria-describedby')||'').split(/\s+/).filter(Boolean)
          .map(id=>document.getElementById(id).textContent).join(' ')
        return Array.from(document.querySelectorAll('[role=radiogroup]'),g=>({
          name:g.getAttribute('aria-label')||visibleLabel(g.getAttribute('aria-labelledby')),
          description:description(g),invalid:g.ariaInvalid,required:g.ariaRequired,
          items:Array.from(g.querySelectorAll('input'),n=>({label:n.labels[0].textContent,disabled:n.disabled,
            checked:n.checked,required:n.required,description:description(n)}))
        }))
      })
      assert.equal(fields[0].name,'Format*')
      for(const label of ['Rich','Rich','Rejected','Rejected']) await page.getByText(label,{exact:true}).click()
      const result=await page.evaluate(()=>({changes:window.changes,values:Array.from(document.querySelectorAll('input:checked'),n=>n.value)}))
      report.cases[key]={hashes,rows,trace,pointer,focusedFrames,fields,result}
      await page.close()
    }
    fs.writeFileSync(root+'/reference.json',JSON.stringify(report))
  }finally{await browser.close()}
}
run().catch(e=>{console.error(e);process.exitCode=1})
