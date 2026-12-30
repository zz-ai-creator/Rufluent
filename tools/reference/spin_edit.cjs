// Capture reflected attributes independently of editor text and accessibility values.
const fs=require('node:fs')
const assert=require('node:assert/strict')
const {chromium}=require('playwright-core')
const {settle}=require('./stable.cjs')
const version=require('./node_modules/@fluentui/react-components/package.json').version
const code=require('esbuild').buildSync({entryPoints:['spins.jsx'],bundle:true,write:false}).outputFiles[0].text

async function run(){
  assert.equal(version,'9.75.0')
  const formatted=process.argv[2]==='--formatted'
  const decimals=process.argv[2]==='--ax-decimals'
  assert.equal(process.argv.length,formatted||decimals?3:2)
  const root=fs.mkdtempSync(decimals?'../../target/rust/spin-ax-decimals-web-':formatted?'../../target/rust/spin-formatted-web-':'../../target/rust/spin-edit-web-')
  console.log(root)
  const browser=await chromium.launch({channel:'chrome',headless:true})
  try{
    for(const theme of ['light','dark'])for(const scale of [1,2]){
      const page=await browser.newPage({viewport:{width:272,height:512},deviceScaleFactor:scale,offline:true})
      await page.setContent('<!doctype html><body style="margin:0"><div id="app"></div></body>')
      await page.evaluate(d=>window.dark=d,theme==='dark')
      await page.addScriptTag({content:code})
      const input=page.locator('input').first()
      await input.waitFor()
      const cdp=await page.context().newCDPSession(page)
      await cdp.send('Accessibility.enable')
      const states=[]
      const steps=decimals
        ? ['Tab','-1','0','0.01','0.1','0.2','0.25','0.3','1.5','2.01','3.14','4.9999','5','6']
        : formatted
        ? ['Tab','3.5 kg','Enter','  +.75m','Enter','2e-1 s','Enter','4e+','Enter',
           '3,25','Enter','abc2','Enter','1.25h','ArrowUp','2.75L','PageDown',
           '2.50 units','Tab','Shift+Tab','-1.2deg','Escape','2.25V','Enter']
        : ['Tab','9','Escape','Tab','Shift+Tab','ArrowUp','1.5','Escape','ArrowDown','-4','Escape','Home','abc','Escape','End','2.5','Enter']
      const keys=new Set(['Tab','Shift+Tab','Enter','Escape','Home','End','ArrowUp','ArrowDown','PageDown'])
      for(const action of steps){
        if(!keys.has(action)){
          await page.keyboard.press('Control+a')
          await page.keyboard.type(action)
        }else await page.keyboard.press(action)
        await settle(page)
        const dom=await input.evaluate(el=>({
          value:el.value,raw:el.getAttribute('aria-valuenow'),idl:el.ariaValueNow,
          focused:document.activeElement===el,requests:window.requests
        }))
        assert.equal(dom.raw,dom.idl)
        const matches=(await cdp.send('Accessibility.getFullAXTree')).nodes.filter(
          n=>n.role?.value==='spinbutton'&&n.name?.value==='Quantity')
        assert.equal(matches.length,1)
        const ax=matches[0]
        const text=ax.properties.find(p=>p.name==='valuetext')?.value.value
        if(decimals){
          const n=Number(dom.raw)
          assert.equal(dom.raw,action==='Tab'?'2':action)
          assert.equal(ax.value.value,Math.fround(Math.min(5,Math.max(0,n))))
        }
        states.push({action,...dom,accessibleValue:ax.value?.value??null,accessibleText:text??null})
      }
      fs.writeFileSync(root+'/'+theme+'-'+scale+'.json',
        JSON.stringify({version,browser:browser.version(),states},null,2))
      await page.close()
    }
  }finally{await browser.close()}
}
run().catch(e=>{console.error(e);process.exitCode=1})
