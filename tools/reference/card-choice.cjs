const fs = require('node:fs')
const assert = require('node:assert/strict')
const {chromium} = require('playwright-core')
const {capture} = require('./stable.cjs')
const version = require('./node_modules/@fluentui/react-components/package.json').version
assert.equal(version,'9.75.0')
const code = require('esbuild').buildSync({entryPoints:['card-choice.jsx'],bundle:true,write:false,minify:true}).outputFiles[0].text

async function run(){
  const root='../../target/card-choice'
  fs.mkdirSync(root,{recursive:true})
  const browser=await chromium.launch({channel:'chrome',headless:true})
  const report={version,browser:browser.version(),cases:{}}
  try {
    for(const scheme of ['light','dark']) for(const scale of [1,2]){
      const key=scheme+'-'+scale
      const page=await browser.newPage({viewport:{width:320,height:320},deviceScaleFactor:scale})
      await page.setContent('<body style="margin:0"><main></main></body>')
      await page.evaluate(s=>window.scheme=s,scheme)
      await page.addScriptTag({content:code})
      const cards=page.locator('.fui-Card')
      await cards.first().waitFor()
      const trace=[]
      for(const action of ['rest','Tab','Space','Enter','Tab','Space','Tab','Space','Enter','Tab','Shift+Tab','Local','Rejected','Locked']){
        if(['Local','Rejected','Locked'].includes(action)){
          await cards.filter({hasText:action}).click({force:true})
        }else if(action!=='rest')await page.keyboard.press(action)
        const file=key+'-'+trace.length
        const hashes=await capture(page,root+'/'+file+'.png')
        const rows=await cards.evaluateAll(nodes=>nodes.map(n=>{
          const input=n.querySelector('input')
          const {x,y,width,height}=n.getBoundingClientRect()
          const css=getComputedStyle(n)
          return {name:input.getAttribute('aria-label'),checked:input.checked,disabled:input.disabled,
            focused:document.activeElement===input,role:n.getAttribute('role'),x,y,width,height,
            background:css.backgroundColor,border:getComputedStyle(n,'::after').borderColor,shadow:css.boxShadow}
        }))
        assert.equal(rows.length,4)
        trace.push({action,hashes,rows,changes:await page.evaluate(()=>window.changes)})
      }
      report.cases[key]=trace
      await page.close()
    }
    const probe=await browser.newPage()
    await probe.setContent('<main></main>')
    await probe.evaluate(()=>window.probe=true)
    await probe.addScriptTag({content:code})
    await probe.getByRole('checkbox').focus()
    const actions=[]
    for(const key of ['Space','Enter','button']){
      if(key==='button') await probe.getByRole(key).click({force:true})
      else await probe.keyboard.press(key)
      actions.push([key,await probe.evaluate(()=>window.changes.splice(0))])
    }
    assert.deepEqual(actions,[
      ['Space',[['root','INPUT'],['click',true],['change',true]]],
      ['Enter',[['keydown',false]]],
      ['button',[['child'],['root','BUTTON']]]
    ])
    report.actions=actions
    console.log(JSON.stringify(actions))
    await probe.close()
    fs.writeFileSync('../../target/card-choice-react.json',JSON.stringify(report,null,2)+'\n')
  } finally { await browser.close() }
}
run().catch(error=>{console.error(error); process.exitCode=1})
