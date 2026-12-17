const fs=require('node:fs')
const assert=require('node:assert/strict')
const {chromium}=require('playwright-core')
const {capture}=require('./stable.cjs')
const version=JSON.parse(fs.readFileSync('node_modules/@fluentui/react-components/package.json')).version
assert.equal(version,'9.75.0')
const code=require('esbuild').buildSync({entryPoints:['menu.jsx'],bundle:true,write:false,minify:true}).outputFiles[0].text
async function run(){
  const root='../../.local/m10/menu-keys'
  fs.mkdirSync(root,{recursive:true})
  const browser=await chromium.launch({channel:'chrome',headless:true})
  const report={version,browser:browser.version(),cases:{}}
  try{
    const traces={
      tab:['Tab','Enter','Tab'],
      before:['Tab','Tab','Enter','Shift+Tab'],
      reverse:['Tab','Enter','Shift+Tab'],
      disabled:['Tab','Enter','ArrowDown','Enter','Escape'],
      cycle:['Tab','Enter','End','Home','ArrowUp','ArrowDown','Enter'],
      space:['Tab','Space','ArrowDown','ArrowDown','Space']
    }
    for(const [name,keys] of Object.entries(traces)){
      const page=await browser.newPage({viewport:{width:360,height:360}})
      await page.setContent('<body style="margin:0"><main></main></body>')
      await page.evaluate(()=>window.scheme='light')
      await page.addScriptTag({content:code})
      await page.waitForSelector('.fui-Button')
      if(name==='before') await page.locator('main').evaluate(main=>{
        const button=document.createElement('button')
        button.textContent='Before'
        main.before(button)
      })
      const steps=[]
      for(const key of keys){
        await page.keyboard.press(key)
        await page.evaluate(()=>new Promise(done=>requestAnimationFrame(()=>requestAnimationFrame(()=>done()))))
        await require('./stable.cjs').settle(page)
        steps.push(await page.evaluate(key=>({key,events:window.events,
          opened:!!document.querySelector('[role=menu]'),
          focus:document.activeElement===document.body?null:document.activeElement.innerText}),key))
      }
      report.cases[name]=steps
      console.log(name,steps.map(s=>[s.focus,s.opened]),steps.at(-1).events)
      await page.close()
    }
    fs.writeFileSync('../../catalog/menu-keys-react.json',JSON.stringify(report,null,2)+'\n')
  }finally{await browser.close()}
}
run().catch(e=>{console.error(e);process.exitCode=1})
