const fs=require('node:fs')
const assert=require('node:assert/strict')
const {chromium}=require('playwright-core')
const {settle}=require('./stable.cjs')
const code=require('esbuild').buildSync({entryPoints:['card_targets.jsx'],bundle:true,write:false}).outputFiles[0].text
async function run(){
  const root=fs.mkdtempSync('../../target/rust/card-targets-web-')
  console.log(root)
  const browser=await chromium.launch({channel:'chrome',headless:true})
  try {
    const page=await browser.newPage({viewport:{width:400,height:400},reducedMotion:'reduce'})
    await page.setContent('<!doctype html><body style="margin:0"><div id="app"></div></body>')
    await page.addScriptTag({content:code})
    await page.waitForSelector('button')
    assert.equal(require('./node_modules/@fluentui/react-components/package.json').version,'9.75.0')
    const states=[]
    for(const action of ['rest','Tab','Tab','Tab','Tab','Manual','Disabled','Child','Report','Pin','Report','Done']){
      let point
      if(action==='Tab') await page.keyboard.press(action)
      else if(action!=='rest'){
        const b=await page.getByText(action,{exact:true}).boundingBox()
        point=[Math.round(b.x+Math.min(24,b.width/2)),Math.round(b.y+b.height/2)]
        await page.mouse.click(...point)
      }
      await settle(page)
      const state=await page.evaluate(()=>({
        history:document.querySelector('#history').textContent,
        checks:[...document.querySelectorAll('input')].map(e=>e.checked),
        focus:document.activeElement===document.body?null:document.activeElement.closest('button,.fui-Card')?.getAttribute('aria-label')||document.activeElement.textContent
      }))
      console.log(action,point,state)
      states.push({action,point,...state})
    }
    fs.writeFileSync(root+'/states.json',JSON.stringify(states,null,2))
    const scenario=[]
    for (const {action,point,focus,checks,history} of states) {
      assert.equal(checks.length,1)
      if (point) scenario.push({pointerDown:point},{pointerUp:point})
      else if (action==='Tab') scenario.push({key:'Tab'})
      const selector={label:'Targets',role:'Checkbox'}
      scenario.push({assertVisible:history},
        focus==='Targets'?{assertSemantics:{...selector,focused:true}}:{assertFocused:focus},
        {assertSemantics:{...selector,checked:checks[0]}})
    }
    assert.deepEqual(scenario,JSON.parse(fs.readFileSync('../../examples/cards/targets.json','utf8')))
  } finally { await browser.close() }
}
run().catch(e=>{console.error(e);process.exitCode=1})
